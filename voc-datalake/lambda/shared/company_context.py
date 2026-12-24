"""Company context, personal objectives and the company design system.

Storage (aggregates table):

    SETTINGS#company_context / config   vision (markdown) + objectives — admins edit, everyone reads
    USERCTX#{sub}            / config   one user's own objectives + KPIs (self only)
    SETTINGS#design_system   / config   tokens + guidelines + logo_url — admins edit, everyone reads
    SETTINGS#design_system   / REF#{id} one design reference (screenshot | html | figma | github | website)

A workspace's own rows (docs/multi-workspace.md, "Per-workspace configuration"): ``WS#{ws}#SETTINGS#company_context``
and ``WS#{ws}#USERCTX#{sub}`` (``company_context_key``, ``my_context_key``), and its design system,
``WS#{ws}#SETTINGS#design_system`` / ``config`` and ``REF#{id}`` (``design_system_key``, ``reference_key``). The
settings routes reach them through the projects seam (api/settings_handler.py ``_context_scope``), so they flip with
projects: until then every route passes ``workspace=None``. The keys, reads and writes take the workspace
keyword-only with no default since S1c-b (the store guard), so the deployment's calls say ``workspace=None``. Every
read and write of a workspace's row goes through its view of the table (shared/ingest_tables.py ``table_view``), so
a key outside it is refused before DynamoDB.

References are sibling ROWS rather than a list on the config item so the async
Figma/GitHub refresh can update one reference without a read-modify-write
racing an admin saving tokens. A design-system read is therefore one Query on
the partition.

This module owns validation (every write path calls `validate_*`), the read
helpers every Lambda may use, and the DATA-block builders injected into model
prompts (`company_context_block`, `design_system_block`). The builders never
raise and return '' when nothing is configured, so a prompt built for an
unconfigured deployment is byte-identical to one built before this existed.

Owners of the routes: `api/settings_handler.py`. Consumers of the blocks: the
document generator (PRD / PR-FAQ / prototype), the agents runtime and the
stream assistant's company tools.
"""
from __future__ import annotations

import re
import uuid
from collections.abc import Callable, Mapping
from datetime import date
from typing import Any, Final

from boto3.dynamodb.conditions import Key

from shared.css_values import (  # re-exported: the token editor's ONE rule set
    is_css_color,
    is_css_length,
    is_font_family,
    is_font_weight,
)
from shared.design_components import components_text, validate_components
from shared.dynamo_paging import query_all
from shared.exceptions import ValidationError
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.prompt_safety import data_block, injection_findings
from shared.request_body import validated_text
from shared.scope_names import HiddenNames, scoped_company_context, scoped_design_system
from shared.scoped_keys import scoped_pk
from shared.timestamps import ISO_DAY_RE
from shared.workspace_config import config_key, get_config_item, get_scoped_item, put_config_item
from shared.workspace_settings import settings_key
from shared.ws_repo import WorkspaceScope, user_context_owners_pk

COMPANY_CONTEXT_PK = 'SETTINGS#company_context'
DESIGN_SYSTEM_PK = 'SETTINGS#design_system'
CONFIG_SK = 'config'
REFERENCE_SK_PREFIX = 'REF#'


def user_context_pk(sub: str) -> str:
    return f'USERCTX#{sub}'


def company_context_key(*, workspace: WorkspaceScope | None) -> dict[str, str]:
    """The company context's row: the deployment's, or the workspace's (``WS#{ws}#SETTINGS#company_context``,
    shared/workspace_settings.py as for every workspace kind of settings)."""
    if workspace is None:
        return {'pk': COMPANY_CONTEXT_PK, 'sk': CONFIG_SK}
    return settings_key(workspace.ws, 'company_context')


def my_context_key(sub: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """A person's own objectives' row: ``USERCTX#{sub}``, or theirs inside the workspace (``WS#{ws}#USERCTX#{sub}``).
    Only the ``config`` row moves: onboarding and briefing preferences keep the deployment's ``USERCTX#{sub}``."""
    return {'pk': scoped_pk(workspace, user_context_pk(sub)), 'sk': CONFIG_SK}


#: The design system's kind of workspace settings (``WS#{ws}#SETTINGS#design_system``, shared/workspace_settings.py).
DESIGN_SYSTEM_KIND = 'design_system'


_DESIGN_SYSTEM_DEPLOYMENT_KEY: Final = {'pk': DESIGN_SYSTEM_PK, 'sk': CONFIG_SK}


def design_system_key(*, workspace: WorkspaceScope | None) -> dict[str, str]:
    """The design system's ``config`` row: the deployment's ``SETTINGS#design_system``, or the workspace's
    (``WS#{ws}#SETTINGS#design_system``, shared/workspace_config.py ``config_key``)."""
    return config_key(DESIGN_SYSTEM_KIND, _DESIGN_SYSTEM_DEPLOYMENT_KEY, workspace)


def reference_key(ref_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """One design reference's row, ``REF#{id}`` in the design system's partition (the workspace's when given)."""
    return {'pk': design_system_key(workspace=workspace)['pk'], 'sk': f'{REFERENCE_SK_PREFIX}{ref_id}'}


# ── Limits ───────────────────────────────────────────────────────────────────
MAX_VISION_CHARS = 20_000
MAX_COMPANY_OBJECTIVES = 50
MAX_PERSONAL_OBJECTIVES = 20
MAX_KPIS_PER_OBJECTIVE = 10
MAX_TITLE_CHARS = 200
MAX_DESCRIPTION_CHARS = 2_000
MAX_KPI_FIELD_CHARS = 120
MAX_GUIDELINES_CHARS = 20_000
MAX_TOKEN_ENTRIES = 40
MAX_TOKEN_NAME_CHARS = 60
MAX_URL_CHARS = 2_048
MAX_REFERENCES = 50
MAX_SUMMARY_CHARS = 4_000

# Prompt budgets for the two blocks (characters). Sized so both together stay
# well under a single PER_DOC_CAP-sized spec document in the prototype prompt.
COMPANY_BLOCK_CAP = 12_000
DESIGN_BLOCK_CAP = 12_000
#: The share of DESIGN_BLOCK_CAP the "Components:" section may take; the guidelines are cut first to leave it.
DESIGN_COMPONENTS_BUDGET = 4_000

HORIZONS = ('long', 'quarter', 'date')
REFERENCE_KINDS = ('screenshot', 'html', 'figma', 'github', 'website')
UPLOAD_KINDS = ('screenshot', 'html')
LINK_KINDS = ('figma', 'github', 'website')

_ID_RE = re.compile(r'^[a-z]{2,4}_[0-9a-f]{12}\Z')


def new_id(prefix: str) -> str:
    """``{prefix}_`` + 12 hex — the id shape every row in this module uses."""
    return f'{prefix}_{uuid.uuid4().hex[:12]}'


# ── Field validators ─────────────────────────────────────────────────────────

def _text(value: object, field: str, limit: int, *, required: bool = False) -> str:
    text = validated_text(value, field, limit, required=required)
    findings = injection_findings(text)
    if findings:
        raise ValidationError(
            f'{field} contains text that looks like instructions to the AI '
            f'({", ".join(findings)}); rephrase it as plain content'
        )
    return text


def _list(value: object, field: str, limit: int) -> list:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValidationError(f'{field} must be a list')
    if len(value) > limit:
        raise ValidationError(f'{field} may hold at most {limit} entries')
    return value


def _object(value: object, field: str) -> dict:
    if not isinstance(value, dict):
        raise ValidationError(f'{field} must be an object')
    return value


def _due(value: object, field: str) -> str | None:
    if value in (None, ''):
        return None
    if not isinstance(value, str) or not ISO_DAY_RE.fullmatch(value):
        raise ValidationError(f'{field} must be a date (YYYY-MM-DD)')
    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValidationError(f'{field} is not a real date') from exc
    return value


def _item_id(value: object, prefix: str) -> str:
    """Keep a client-supplied id of the right shape (so edits keep identity), else mint one."""
    if isinstance(value, str) and _ID_RE.fullmatch(value) and value.startswith(f'{prefix}_'):
        return value
    return new_id(prefix)


def _unique_objective_ids(objectives: list[dict]) -> None:
    ids = [i['id'] for i in objectives]
    if len(ids) != len(set(ids)):
        raise ValidationError('objectives ids must be unique')


def https_url(value: object, field: str) -> str | None:
    """An https URL (≤ 2048 chars) or None. Other schemes are refused."""
    if value in (None, ''):
        return None
    if not isinstance(value, str) or len(value) > MAX_URL_CHARS:
        raise ValidationError(f'{field} must be a URL of at most {MAX_URL_CHARS} characters')
    url = value.strip()
    if not re.fullmatch(r'https://[^\s/$.?#][^\s]*', url, re.IGNORECASE):
        raise ValidationError(f'{field} must be an https:// URL{_scheme_note(url)}')
    return url


def _scheme_note(url: str) -> str:
    """'; ftp:// addresses are not read' when ``url`` names another scheme, else ''."""
    scheme = re.match(r'([a-z][a-z\d+.-]*)://', url, re.IGNORECASE)
    if scheme is None or scheme.group(1).lower() == 'https':
        return ''
    return f'; {scheme.group(1).lower()}:// addresses are not read'


# ── Company context ──────────────────────────────────────────────────────────

def _objective_core(obj: dict, field: str) -> dict[str, Any]:
    """The id, title and description every objective (company or personal) carries."""
    return {
        'id': _item_id(obj.get('id'), 'obj'),
        'title': _text(obj.get('title'), f'{field}.title', MAX_TITLE_CHARS, required=True),
        'description': _text(obj.get('description'), f'{field}.description', MAX_DESCRIPTION_CHARS),
    }


def _company_objective(raw: object, index: int) -> dict:
    field = f'objectives[{index}]'
    obj = _object(raw, field)
    horizon = obj.get('horizon', 'long')
    if horizon not in HORIZONS:
        raise ValidationError(f'{field}.horizon must be one of: {", ".join(HORIZONS)}')
    due = _due(obj.get('due'), f'{field}.due')
    if horizon == 'date' and not due:
        raise ValidationError(f'{field}.due is required when horizon is "date"')
    out: dict[str, Any] = {**_objective_core(obj, field), 'horizon': horizon}
    if due:
        out['due'] = due
    return out


def validate_company_context(body: dict) -> dict:
    """``{vision, objectives}`` from a PUT body, validated and normalised."""
    objectives = [
        _company_objective(o, i)
        for i, o in enumerate(_list(body.get('objectives'), 'objectives', MAX_COMPANY_OBJECTIVES))
    ]
    _unique_objective_ids(objectives)
    return {
        'vision': _text(body.get('vision'), 'vision', MAX_VISION_CHARS),
        'objectives': objectives,
    }


def _kpi(raw: object, field: str) -> dict:
    kpi = _object(raw, field)
    target = kpi.get('target')
    if isinstance(target, bool) or not isinstance(target, (str, int, float)):
        raise ValidationError(f'{field}.target must be a number or a string')
    out: dict[str, Any] = {
        'name': _text(kpi.get('name'), f'{field}.name', MAX_KPI_FIELD_CHARS, required=True),
        # Strings stay strings ("< 2 s"); numbers are stored as their string
        # form too, so DynamoDB never sees a float and the wire type is stable.
        'target': _text(str(target), f'{field}.target', MAX_KPI_FIELD_CHARS, required=True),
    }
    unit = _text(kpi.get('unit'), f'{field}.unit', MAX_KPI_FIELD_CHARS)
    if unit:
        out['unit'] = unit
    return out


def _personal_objective(raw: object, index: int) -> dict:
    field = f'objectives[{index}]'
    obj = _object(raw, field)
    out: dict[str, Any] = {
        **_objective_core(obj, field),
        'kpis': [
            _kpi(k, f'{field}.kpis[{j}]')
            for j, k in enumerate(_list(obj.get('kpis'), f'{field}.kpis', MAX_KPIS_PER_OBJECTIVE))
        ],
    }
    due = _due(obj.get('due'), f'{field}.due')
    if due:
        out['due'] = due
    return out


def validate_my_context(body: dict) -> dict:
    """``{objectives}`` for one user's personal context."""
    objectives = [
        _personal_objective(o, i)
        for i, o in enumerate(_list(body.get('objectives'), 'objectives', MAX_PERSONAL_OBJECTIVES))
    ]
    _unique_objective_ids(objectives)
    return {'objectives': objectives}


# ── Design system ────────────────────────────────────────────────────────────

def _token_name(raw: object, field: str) -> str:
    return _text(raw, field, MAX_TOKEN_NAME_CHARS, required=True)


def _named_values(value: object, field: str, is_valid: Callable[[object], bool], what: str) -> list[dict]:
    out = []
    for i, raw in enumerate(_list(value, field, MAX_TOKEN_ENTRIES)):
        entry = _object(raw, f'{field}[{i}]')
        token_value = entry.get('value')
        if not is_valid(token_value):
            raise ValidationError(f'{field}[{i}].value must be {what}')
        out.append({'name': _token_name(entry.get('name'), f'{field}[{i}].name'), 'value': str(token_value).strip()})
    return out


def _typography(value: object) -> list[dict]:
    out = []
    for i, raw in enumerate(_list(value, 'tokens.typography', MAX_TOKEN_ENTRIES)):
        field = f'tokens.typography[{i}]'
        entry = _object(raw, field)
        family = entry.get('family')
        if not isinstance(family, str) or not is_font_family(family):
            raise ValidationError(f'{field}.family must be a font-family list (letters, digits, spaces, commas, quotes)')
        row: dict[str, Any] = {'role': _token_name(entry.get('role'), f'{field}.role'), 'family': family.strip()}
        size = entry.get('size')
        if size not in (None, ''):
            if not is_css_length(size):
                raise ValidationError(f'{field}.size must be a CSS length such as 16px or 1rem')
            row['size'] = size.strip()
        weight = entry.get('weight')
        if weight not in (None, ''):
            if not is_font_weight(weight):
                raise ValidationError(f'{field}.weight must be 100-900 or normal/bold')
            row['weight'] = str(weight).strip()
        out.append(row)
    return out


def validate_design_system(body: dict) -> dict:
    """``{tokens, guidelines, components, logo_url}`` from a PUT body, validated and normalised
    (components: ``shared.design_components``, ≤ 30)."""
    tokens_raw = body.get('tokens') if body.get('tokens') is not None else {}
    tokens = _object(tokens_raw, 'tokens')
    out_tokens: dict[str, list] = {
        'colors': _named_values(tokens.get('colors'), 'tokens.colors', is_css_color, 'a CSS colour (#hex, rgb(), hsl() or a keyword)'),
        'typography': _typography(tokens.get('typography')),
    }
    for optional in ('spacing', 'radius'):
        if tokens.get(optional) is not None:
            out_tokens[optional] = _named_values(
                tokens.get(optional), f'tokens.{optional}', is_css_length, 'a CSS length such as 8px or 0.5rem')
    result: dict[str, Any] = {
        'tokens': out_tokens,
        'guidelines': _text(body.get('guidelines'), 'guidelines', MAX_GUIDELINES_CHARS),
        'components': validate_components(body.get('components')),
    }
    logo_url = https_url(body.get('logo_url'), 'logo_url')
    if logo_url:
        result['logo_url'] = logo_url
    return result


def validate_reference_request(body: dict) -> dict:
    """``{kind, title, url?}`` for a new design reference."""
    kind = body.get('kind')
    if kind not in REFERENCE_KINDS:
        raise ValidationError(f'kind must be one of: {", ".join(REFERENCE_KINDS)}')
    out: dict[str, Any] = {
        'kind': kind,
        'title': _text(body.get('title'), 'title', MAX_TITLE_CHARS, required=True),
    }
    url = https_url(body.get('url'), 'url')
    if kind in LINK_KINDS and not url:
        raise ValidationError(f'url is required for a {kind} reference')
    if url:
        out['url'] = url
    return out


# ── Reads ────────────────────────────────────────────────────────────────────

def dict_entries(value: object) -> list:
    """The dict members of a stored list (anything else, or a non-list, is dropped)."""
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def get_company_context(table: Any, *, workspace: WorkspaceScope | None) -> dict:
    """Public view ``{vision, objectives, updated_at, updated_by_username}`` (the workspace's when given)."""
    item = get_scoped_item(table, company_context_key(workspace=workspace), workspace)
    return {
        'vision': item.get('vision') if isinstance(item.get('vision'), str) else '',
        'objectives': dict_entries(item.get('objectives')),
        'updated_at': item.get('updated_at'),
        'updated_by_username': item.get('updated_by_username'),
    }


def get_my_context(table: Any, sub: str, *, workspace: WorkspaceScope | None) -> dict:
    """One user's ``{objectives, updated_at}`` (the row is keyed by their sub; inside the workspace when given)."""
    item = get_scoped_item(table, my_context_key(sub, workspace=workspace), workspace)
    return {'objectives': dict_entries(item.get('objectives')), 'updated_at': item.get('updated_at')}


def put_company_context(table: Any, clean: Mapping[str, Any], *, updated_at: str, updated_by_username: str | None,
                        workspace: WorkspaceScope | None) -> None:
    """Replace the company context (``clean``: ``validate_company_context``'s), the workspace's when given."""
    table_view(workspace, table).put_item({**company_context_key(workspace=workspace), **clean,
                                            'updated_at': updated_at, 'updated_by_username': updated_by_username})


def put_my_context(table: Any, sub: str, clean: Mapping[str, Any], *, updated_at: str,
                   workspace: WorkspaceScope | None) -> None:
    """Replace a person's own objectives (``clean``: ``validate_my_context``'s), inside the workspace when given.
    In a workspace the person's row in its list of objectives owners goes first (shared/ws_repo.py
    ``user_context_owners_pk``), so no objectives row exists that the workspace's hard delete cannot find."""
    view = table_view(workspace, table)
    if workspace is not None:
        view.put_item({'pk': user_context_owners_pk(workspace), 'sk': sub})
    view.put_item({**my_context_key(sub, workspace=workspace), **clean, 'updated_at': updated_at})


def reference_view(item: dict) -> dict:
    """The public shape of one reference row (no keys, no internal fields)."""
    view = {
        'id': item.get('id'),
        'kind': item.get('kind'),
        'title': item.get('title', ''),
        'status': item.get('status', 'pending'),
        'created_at': item.get('created_at'),
        'updated_at': item.get('updated_at'),
    }
    for optional in ('url', 's3_key', 'extracted_summary', 'error', 'fetched_at', 'content_type'):
        if item.get(optional):
            view[optional] = item[optional]
    if isinstance(item.get('extracted_design'), dict):
        view['extracted_design'] = item['extracted_design']
    return view


def _reference_rows(table: Any, workspace: WorkspaceScope | None) -> list[dict]:
    """Every ``REF#`` row of the design system's partition (the workspace's, through its view of the table)."""
    if workspace is None:
        return query_all(table, {
            'KeyConditionExpression': Key('pk').eq(DESIGN_SYSTEM_PK) & Key('sk').begins_with(REFERENCE_SK_PREFIX),
        })
    return list(table_view(workspace, table).iter_query(
        'pk', design_system_key(workspace=workspace)['pk'], sort_condition='begins_with(#sk, :ref)',
        ExpressionAttributeNames={'#sk': 'sk'}, ExpressionAttributeValues={':ref': REFERENCE_SK_PREFIX}))


def list_references(table: Any, *, include_archived: bool = False, workspace: WorkspaceScope | None) -> list[dict]:
    """Every reference row of the design system (the workspace's when given), oldest first (ids are random, so sort
    on created_at)."""
    items = _reference_rows(table, workspace)
    if not include_archived:
        items = [i for i in items if i.get('status') != 'archived']
    items.sort(key=lambda i: str(i.get('created_at') or ''))
    return [reference_view(i) for i in items]


def get_reference(table: Any, ref_id: object, *, workspace: WorkspaceScope | None) -> dict | None:
    """The stored reference of the design system (the workspace's when given), or None — ``ref_id`` may come
    straight off a request path, and another scope's id is None, as one that exists nowhere."""
    if not isinstance(ref_id, str) or not _ID_RE.fullmatch(ref_id):
        return None
    return get_scoped_item(table, reference_key(ref_id, workspace=workspace), workspace) or None


def get_design_system_row(table: Any, *, workspace: WorkspaceScope | None) -> dict:
    """The design system's stored ``config`` row (the workspace's when given), ``{}`` when none was saved; an
    eventually consistent read, as before."""
    return get_config_item(table, DESIGN_SYSTEM_KIND, _DESIGN_SYSTEM_DEPLOYMENT_KEY, workspace, consistent=False)


def put_design_system(table: Any, fields: Mapping[str, Any], *, workspace: WorkspaceScope | None) -> None:
    """Replace the design system's ``config`` row with ``fields`` (the workspace's when given, through its view;
    ``fields`` naming the key is a ValueError)."""
    put_config_item(table, DESIGN_SYSTEM_KIND, _DESIGN_SYSTEM_DEPLOYMENT_KEY, workspace, fields)


def get_design_system(table: Any, *, include_archived: bool = False, workspace: WorkspaceScope | None) -> dict:
    """Public view without ``integrations`` (the handler adds those from the secret): the workspace's own when given
    (a workspace that saved none has none; the deployment's is never its default)."""
    item = get_design_system_row(table, workspace=workspace)
    raw_tokens = item.get('tokens')
    tokens = raw_tokens if isinstance(raw_tokens, dict) else {}
    view: dict[str, Any] = {
        'tokens': {
            'colors': dict_entries(tokens.get('colors')),
            'typography': dict_entries(tokens.get('typography')),
            **{k: dict_entries(tokens.get(k)) for k in ('spacing', 'radius') if k in tokens},
        },
        'guidelines': item.get('guidelines') if isinstance(item.get('guidelines'), str) else '',
        'components': dict_entries(item.get('components')),
        'references': list_references(table, include_archived=include_archived, workspace=workspace),
        'updated_at': item.get('updated_at'),
    }
    if item.get('logo_url'):
        view['logo_url'] = item['logo_url']
    return view


# ── Prompt blocks ────────────────────────────────────────────────────────────

_HORIZON_LABELS = {'long': 'long-term', 'quarter': 'this quarter', 'date': 'dated'}


def _objective_line(obj: dict) -> str:
    qualifiers = [q for q in (
        _HORIZON_LABELS.get(str(obj.get('horizon')), ''),
        f'due {obj["due"]}' if obj.get('due') else '',
    ) if q]
    head = f'- {str(obj.get("title") or "").strip()}'
    if qualifiers:
        head += f' ({", ".join(qualifiers)})'
    description = str(obj.get('description') or '').strip()
    return f'{head}: {description}' if description else head


def _kpi_line(kpi: dict) -> str:
    unit = f' {kpi["unit"]}' if kpi.get('unit') else ''
    return f'    - KPI {kpi.get("name", "")}: target {kpi.get("target", "")}{unit}'


def company_context_text(company: dict, personal: dict | None = None) -> str:
    """The plain-text body of the company-context block ('' when empty)."""
    parts: list[str] = []
    vision = str(company.get('vision') or '').strip()
    if vision:
        parts.append(f'Company vision:\n{vision}')
    objectives = dict_entries(company.get('objectives'))
    if objectives:
        parts.append('Company objectives:\n' + '\n'.join(_objective_line(o) for o in objectives))
    own = dict_entries((personal or {}).get('objectives'))
    if own:
        lines = []
        for obj in own:
            lines.append(_objective_line(obj))
            lines.extend(_kpi_line(k) for k in dict_entries(obj.get('kpis')))
        parts.append("The requesting user's own objectives:\n" + '\n'.join(lines))
    return '\n\n'.join(parts)[:COMPANY_BLOCK_CAP]


def _token_lines(tokens: dict) -> list[str]:
    lines: list[str] = []
    colors = dict_entries(tokens.get('colors'))
    if colors:
        lines.append('Colours: ' + '; '.join(f'{c.get("name")} = {c.get("value")}' for c in colors))
    typography = dict_entries(tokens.get('typography'))
    if typography:
        rows = []
        for t in typography:
            extras = ', '.join(str(t[k]) for k in ('size', 'weight') if t.get(k))
            rows.append(f'{t.get("role")} = {t.get("family")}' + (f' ({extras})' if extras else ''))
        lines.append('Typography: ' + '; '.join(rows))
    for key, label in (('spacing', 'Spacing'), ('radius', 'Corner radius')):
        entries = dict_entries(tokens.get(key))
        if entries:
            lines.append(f'{label}: ' + '; '.join(f'{e.get("name")} = {e.get("value")}' for e in entries))
    return lines


def design_system_text(design: dict) -> str:
    """The plain-text body of the design-system block ('' when empty).

    Order: tokens, guidelines, components, then the reference summaries, within
    ``DESIGN_BLOCK_CAP``. The components section takes at most ``DESIGN_COMPONENTS_BUDGET``
    (each component cut to its share); long guidelines are cut so it still fits. Only READY
    references with a summary are included; archived, pending and failed ones contribute nothing.
    """
    raw_tokens = design.get('tokens')
    tokens = raw_tokens if isinstance(raw_tokens, dict) else {}
    token_lines = _token_lines(tokens)
    tokens_part = 'Design tokens:\n' + '\n'.join(token_lines) if token_lines else ''
    components_part = components_text(design.get('components'), DESIGN_COMPONENTS_BUDGET)
    guidelines = str(design.get('guidelines') or '').strip()
    if guidelines and components_part:
        room = DESIGN_BLOCK_CAP - len(tokens_part) - len(components_part) - len('Guidelines:\n') - 4
        guidelines = guidelines[:max(room, 0)].rstrip()
    summaries = [
        f'- {r.get("title")} ({r.get("kind")}): {str(r.get("extracted_summary")).strip()[:MAX_SUMMARY_CHARS]}'
        for r in dict_entries(design.get('references'))
        if r.get('status') == 'ready' and r.get('extracted_summary')
    ]
    parts = [
        tokens_part,
        f'Guidelines:\n{guidelines}' if guidelines else '',
        components_part,
        'Reference summaries (extracted from the company\'s designs):\n' + '\n'.join(summaries) if summaries else '',
    ]
    return '\n\n'.join(p for p in parts if p)[:DESIGN_BLOCK_CAP]


def company_context_block(table: Any, sub: str | None = None, hidden: HiddenNames | None = None, *,
                          workspace: WorkspaceScope | None) -> str:
    """``<company_context>`` DATA block (company vision/objectives + the user's own) or ''.

    ``hidden``: the category names the reader may not see — vision paragraphs and
    company objectives naming one are left out (``shared.scope_names``).
    ``workspace``: whose rows are read (None: the deployment's): a workspace's company context and a person's own
    objectives in it, never the deployment's (3h-S8; a workspace with none gets ''). Required, as the feedback
    window's is: a caller that names no scope fails rather than reading the deployment's into a workspace's prompt.
    Never raises: a missing table or a failed read costs the prompt this block,
    never the generation.
    """
    if table is None:
        return ''
    try:
        company = scoped_company_context(get_company_context(table, workspace=workspace), hidden)
        personal = get_my_context(table, sub, workspace=workspace) if sub else None
    except Exception as e:  # noqa: BLE001 - optional prompt context must never fail a generation
        logger.warning(f'Company context unavailable for prompt: {type(e).__name__}')
        return ''
    return data_block('company_context', company_context_text(company, personal))


def design_system_block(table: Any, hidden: HiddenNames | None = None, *, workspace: WorkspaceScope | None) -> str:
    """``<design_system>`` DATA block (tokens + guidelines + ready reference summaries) or ''.

    ``hidden``: the category names the reader may not see — guideline paragraphs, token
    entries and references naming one are left out (``shared.scope_names``), the same rule
    ``company_context_block`` applies to the vision and objectives.
    ``workspace``: whose design system is read (None: the deployment's), never another scope's in its place.
    """
    if table is None:
        return ''
    try:
        design = scoped_design_system(get_design_system(table, workspace=workspace), hidden)
    except Exception as e:  # noqa: BLE001 - optional prompt context must never fail a generation
        logger.warning(f'Design system unavailable for prompt: {type(e).__name__}')
        return ''
    return data_block('design_system', design_system_text(design))
