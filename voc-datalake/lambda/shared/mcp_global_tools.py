"""The tool catalogue of the GLOBAL MCP server (``api/mcp_global_handler.py``).

Every tool is a thin translation from MCP arguments to ONE route of the domain
Lambda that owns the data (``shared.mcp_delegate``): metrics, settings, memory,
projects, agents (and, since 7.53.00, the engineering runs: shared/mcp_global_tools_engineering.py), engagement (the
feedback boards), radar, feedback edits, integrations (source status) or, since 7.63.00, the feedback forms (read only:
since 7.104.00 a form's list, definition, Results, responses and report, shared/mcp_global_tools_forms.py), and,
since 7.104.00 too, a project's product description (shared/mcp_global_tools_product.py). The tool
never reads a table itself, so the route's own
validation, category filtering and per-project access rules apply to the call,
evaluated for the token's minter (never admin, capped at editor).

What this module adds on top of the route is only what a bearer credential needs:

* strict argument validation, so caller text never becomes a path segment
  (``is_path_id``) or an unbounded body;
* ``write`` / ``admin_only`` / ``project_scoped`` / ``engineering_op`` flags the handler gates on
  (token scope, the admin-minted check for ``agents_run`` and the engineering tools, the project pin);
* output projections that drop storage keys and signed URLs — a credential
  pasted into a third-party client must not carry pre-signed CDN links out.

``DOMAIN_FUNCTION_ENV`` names the environment variable each domain's function
name arrives in; ``lib/stacks/api-stack-mcp-global.test.ts`` keeps it, every
route below and the role's invoke grant in step with the stack.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from shared.dimension_config import DIMENSION_KEY_RE, MAX_DIMENSIONS, parse_dims_param
from shared.document_sections import SECTION_ORDER, newest_edit_first, row_section
from shared.email_intake_settings import EMAIL_INTAKE_SOURCE
from shared.form_contact_policy import is_contact_answer
from shared.library_keys import is_item_id
from shared.mcp_global_kit import (
    BOOL_SCHEMA,
    DOMAIN_AGENTS,
    DOMAIN_ENGAGEMENT,
    DOMAIN_FEEDBACK_EDIT,
    DOMAIN_FORMS,
    DOMAIN_INTEGRATIONS,
    DOMAIN_MEMORY,
    DOMAIN_METRICS,
    DOMAIN_PROJECTS,
    DOMAIN_RADAR,
    DOMAIN_SETTINGS,
    ID_SCHEMA,
    PROJECT_ID_SCHEMA,
    FollowUp,
    GlobalTool,
    InvalidToolArgument,
    RouteRequest,
    bool_arg,
    id_arg,
    int_arg,
    public,
    require_project,
    rows_at,
    schema,
    stripped,
    text_arg,
)
from shared.mcp_global_tokens import is_path_id
from shared.mcp_global_tools_engineering import ENGINEERING_TOOLS
from shared.mcp_global_tools_forms import FORMS_TOOLS
from shared.mcp_global_tools_product import PRODUCT_TOOLS
from shared.mcp_global_tools_steps import STEP_TOOLS
from shared.mcp_global_tools_work import WORK_TOOLS
from shared.prototype_pins import STATUSES as PIN_STATUSES

DOMAIN_FUNCTION_ENV: Final[dict[str, str]] = {
    DOMAIN_METRICS: 'METRICS_FUNCTION',
    DOMAIN_SETTINGS: 'SETTINGS_FUNCTION',
    DOMAIN_MEMORY: 'MEMORY_FUNCTION',
    DOMAIN_PROJECTS: 'PROJECTS_FUNCTION',
    DOMAIN_AGENTS: 'AGENTS_FUNCTION',
    DOMAIN_ENGAGEMENT: 'ENGAGEMENT_FUNCTION',
    DOMAIN_RADAR: 'RADAR_FUNCTION',
    DOMAIN_FEEDBACK_EDIT: 'FEEDBACK_EDIT_FUNCTION',
    DOMAIN_INTEGRATIONS: 'INTEGRATIONS_FUNCTION',
    DOMAIN_FORMS: 'FORMS_FUNCTION',
}

MAX_DAYS: Final = 9999           # shared.api.MAX_FEEDBACK_WINDOW_DAYS; 0 = all time
DEFAULT_DAYS: Final = 30
MAX_LIST_LIMIT: Final = 100
DEFAULT_LIST_LIMIT: Final = 20
MAX_FILTER_LENGTH: Final = 64
MAX_QUERY_LENGTH: Final = 500
MAX_MEMORY_K: Final = 20
DEFAULT_MEMORY_K: Final = 8
MAX_TITLE_LENGTH: Final = 200
MAX_DOCUMENT_CHARS: Final = 200_000
MIN_SEARCH_QUERY_LENGTH: Final = 2  # /feedback/search refuses shorter queries
MAX_RUNS_LIMIT: Final = 50          # agents_handler.MAX_RUNS_PAGE
DEFAULT_RUNS_LIMIT: Final = 5
METRIC_VIEWS: Final[tuple[str, ...]] = ('summary', 'sentiment', 'categories', 'sources', 'personas', 'dimensions',
                                         'github', 'entities')
# The views a route other than `/metrics/{view}` serves: the filter values with their counts.
_VIEW_PATHS: Final[dict[str, str]] = {'entities': '/feedback/entities'}
# `feedback_get include_similar`: at most this many neighbours, each with a bounded text.
MAX_SIMILAR: Final = 5
MAX_SIMILAR_TEXT_CHARS: Final = 500
# `projects_get persona_ids` (8.00.00): the personas' evidence pack, within the route's bounds (shared/persona_grounding.py
# MAX_PACK_PERSONAS, MAX_FRESH and MAX_QUESTION_CHARS; test_mcp_global_tools_mutation.py keeps them equal). The pack is
# a read despite its POST (view, as the stream's focus groups call it); `fresh_for` is one persona's freshness count.
MAX_PACK_PERSONAS: Final = 6
MAX_FRESH_EVIDENCE: Final = 8
MAX_EVIDENCE_QUESTION_CHARS: Final = 2000
_SIMILAR_FIELDS: Final[tuple[str, ...]] = ('feedback_id', 'source_platform', 'source_created_at', 'category',
                                           'sentiment_label', 'urgency', 'rating', 'title', 'problem_summary')
# `company_get_context` (8.00.00): its two extra reads, each a flag (docs/company-context.md → MCP).
CONTEXT_FLAGS: Final[tuple[str, ...]] = ('design_system', 'my_objectives')
DESIGN_SYSTEM_FIELDS: Final[tuple[str, ...]] = ('tokens', 'guidelines', 'components', 'updated_at')
DESIGN_REFERENCE_FIELDS: Final[tuple[str, ...]] = ('id', 'kind', 'title', 'status', 'extracted_summary', 'updated_at')
# Post-query filters every feedback/metrics route takes (docs/dimensions.md); `dims` is serialised.
ITEM_FILTERS: Final[tuple[str, ...]] = ('channel', 'tag')
# `feature_requests_search` (GET /feature-requests/search): the slim item, a page of at most 50, a window of
# at most 3650 days (0 = all time), board / category / status as comma lists.
FEATURE_REQUEST_FIELDS: Final[tuple[str, ...]] = ('request_id', 'board_id', 'title', 'description', 'status',
                                                  'supporters', 'category', 'sentiment', 'problem_summary',
                                                  'created_at')
FEATURE_REQUEST_FILTERS: Final[tuple[str, ...]] = ('board', 'category', 'status')
MAX_FEATURE_REQUEST_LIMIT: Final = 50
DEFAULT_FEATURE_REQUEST_LIMIT: Final = 25
MAX_FEATURE_REQUEST_DAYS: Final = 3650
MAX_FEATURE_REQUEST_FILTER_LENGTH: Final = 500
MAX_FEATURE_REQUEST_TEXT_CHARS: Final = 1000
# `documents_list_prototype_feedback` (GET /projects/{id}/prototypes/{doc}/feedback, shared/prototype_feedback.py):
# the answer field by field; the last fields of a pin and of an item (its text, its replies) are never sent for a
# flagged one, so instruction-shaped tester text does not reach a model through the tool; nor does an anchor field
# the route names in an item's `unsafe_fields`, or a group's route unless its `route_unsafe` is exactly False.
_FEEDBACK_FIELDS: Final[tuple[str, ...]] = ('document_id', 'versions_read', 'partial', 'cut',
                                            'older_versions_unread', 'pin_count')
_FEEDBACK_ITEM_FIELDS: Final[tuple[str, ...]] = ('item_id', 'pin_ids', 'count', 'first_at', 'text')
_FEEDBACK_PIN_FIELDS: Final[tuple[str, ...]] = ('pin_id', 'document_id', 'version', 'status', 'created_at',
                                                'addressed_by', 'text', 'replies')
# A pin's replies as the assistant's tool gives them: the newest five, each capped; the comment capped too.
_FEEDBACK_REPLIES: Final = 5
_FEEDBACK_TEXT_CHARS: Final = 600
_FEEDBACK_REPLY_CHARS: Final = 300
_FEEDBACK_PLACE_CHARS: Final = 200
# The contact fields of a stored feedback item that a project-pinned token never reads (7.104.00, ``without_contact``):
# the metadata keys a person's address and name are kept under (the feedback-form submit route's ``submitter_email`` and
# ``submitter_name``, the email inbox's sender ``email``; an erasure by email matches the two addresses,
# shared/source_policy.py ``EMAIL_METADATA_FIELDS``), a form response's contact_info answers (``is_contact_answer``)
# and an email inbox item's top-level ``author``, its sender's name or address (email_intake/compose.py). Nothing
# else: the rest of an item is what its source's PII policy stored.
CONTACT_METADATA_KEYS: Final[tuple[str, ...]] = ('email', 'submitter_email', 'submitter_name')

# ── Argument readers ────────────────────────────────────────────────────────
def _dims_arg(args: Mapping[str, Any]) -> str | None:
    """``dims`` ({key: value}) as the routes' ``key:value,…`` query parameter; empty is None."""
    value = args.get('dims')
    if value is None:
        return None
    if not isinstance(value, Mapping) or not all(isinstance(v, str) for v in value.values()):
        raise InvalidToolArgument('dims must be an object of dimension key to value strings')
    serialised = ','.join(f'{key}:{text.strip()}' for key, text in value.items())
    try:
        parse_dims_param(serialised)
    except ValueError as error:
        raise InvalidToolArgument(str(error)) from error
    return serialised or None


def _item_filters(args: Mapping[str, Any]) -> dict[str, Any]:
    """channel, tag and dims, validated; None values are dropped by the delegate."""
    filters: dict[str, Any] = {name: text_arg(args, name, max_length=MAX_FILTER_LENGTH) for name in ITEM_FILTERS}
    filters['dims'] = _dims_arg(args)
    return filters


_DAYS = {'type': 'integer', 'minimum': 0, 'maximum': MAX_DAYS, 'default': DEFAULT_DAYS,
         'description': '0 = all time.'}
_LIMIT = {'type': 'integer', 'minimum': 1, 'maximum': MAX_LIST_LIMIT, 'default': DEFAULT_LIST_LIMIT}
_FILTER = {'type': 'string', 'maxLength': MAX_FILTER_LENGTH}
_ITEM_FILTERS = {
    'channel': _FILTER, 'tag': _FILTER,
    'dims': {'type': 'object', 'maxProperties': MAX_DIMENSIONS,
             'propertyNames': {'pattern': DIMENSION_KEY_RE.pattern.replace('\\Z', '$')},
             'additionalProperties': {'type': 'string', 'maxLength': MAX_FILTER_LENGTH},
             'description': 'All must match.'},
}
# ── Projections ─────────────────────────────────────────────────────────────
def _document_summary(document: Mapping[str, Any]) -> dict:
    return {key: document.get(key) for key in
            ('document_id', 'document_type', 'title', 'base_title', 'version', 'created_at', 'updated_at')
            if document.get(key) is not None}


def _document_sections(payload: object) -> list[dict]:
    """The read's documents in the four sections, in SECTION_ORDER (an empty one kept), last edit first inside each.

    A legacy row with no ``document_type`` is in its sort key's section (``row_section``).
    """
    grouped: dict[str, list[Mapping[str, Any]]] = {section: [] for section in SECTION_ORDER}
    for document in rows_at(payload, 'documents'):
        if isinstance(document, Mapping):
            grouped[row_section(document)].append(document)
    return [{'section': section, 'documents': [_document_summary(row) for row in newest_edit_first(rows)]}
            for section, rows in grouped.items()]


def _project_overview(payload: object, _args: Mapping[str, Any]) -> dict:
    project = payload.get('project') if isinstance(payload, Mapping) else None
    return {
        'project': public(project),
        'personas': [{'persona_id': p.get('persona_id'), 'name': p.get('name'), 'tagline': p.get('tagline')}
                     for p in rows_at(payload, 'personas') if isinstance(p, Mapping)],
        # Since 8.00.00 the sections alone: the flat `documents` list 6.16.00 deprecated is gone (docs/mcp.md).
        'document_sections': _document_sections(payload),
    }


def _one_document(payload: object, args: Mapping[str, Any]) -> object:
    """The document by id from the project's read; with ``lineage``, the lineage route's answer as it is (8.00.00)."""
    if args.get('lineage') is True:
        return stripped(payload, args)
    wanted = args.get('document_id')
    for document in rows_at(payload, 'documents'):
        if isinstance(document, Mapping) and document.get('document_id') == wanted:
            return {'document': public(document)}
    raise InvalidToolArgument(f'document {wanted} is not in this project')


def _document_written(payload: object, args: Mapping[str, Any]) -> object:
    """The saved version; a restore's (which may be a prototype's) through ``public``, so no signed URL leaves."""
    if args.get('restore_from') is None or not isinstance(payload, Mapping):
        return stripped(payload, args)
    return {**{key: payload[key] for key in ('success', 'unchanged') if key in payload},
            'document': public(payload.get('document'))}


def _feedback_reply(reply: Mapping[str, Any]) -> dict:
    """One reply: its name, text (capped) and time; an AI reason (Incorporate's Not done) keeps ``kind: 'ai'``,
    so a client never reads it as a person's words."""
    view = {'name': reply.get('name'), 'text': _clipped(reply.get('text'), _FEEDBACK_REPLY_CHARS), 'at': reply.get('at')}
    return {**view, 'kind': 'ai'} if reply.get('kind') == 'ai' else view


def _feedback_pin(pin: Mapping[str, Any]) -> dict:
    """One pin of the feedback answer; a flagged one (or one not marked unflagged) without text and replies."""
    flagged = pin.get('flagged') is not False
    view = {key: pin.get(key) for key in _FEEDBACK_PIN_FIELDS[:-2]}
    if not flagged:
        replies = [r for r in rows_at(pin, 'replies') if isinstance(r, Mapping)][-_FEEDBACK_REPLIES:]
        view |= {'text': _clipped(pin.get('text'), _FEEDBACK_TEXT_CHARS),
                 'replies': [_feedback_reply(r) for r in replies]}
    return {**view, 'flagged': flagged}


def _clipped(value: object, limit: int) -> object:
    """A text field within ``limit`` characters (as the assistant's tool caps it); anything else as it is."""
    return value if not isinstance(value, str) or len(value) <= limit else value[:limit - 1] + '…'


def _feedback_item(item: Mapping[str, Any]) -> dict:
    """One item; a flagged one (instruction-shaped text) keeps only its ids, place and pins' status."""
    flagged = item.get('flagged') is not False
    keys = _FEEDBACK_ITEM_FIELDS[:-1] if flagged else _FEEDBACK_ITEM_FIELDS
    anchor = item.get('anchor')
    # Never a field the route judged unsafe for a model (an unmarked item: none of its text), nor a flagged item's
    # element text: as the assistant's tool gives it.
    raw_unsafe = item.get('unsafe_fields')
    unsafe = set(raw_unsafe) if isinstance(raw_unsafe, list) else {'route', 'selector', 'text_snippet'}
    anchor_keys = [key for key in ('route', 'selector', 'text_snippet')
                   if key not in unsafe and not (flagged and key == 'text_snippet')]
    view = {key: item.get(key) for key in keys}
    if 'text' in view:
        view['text'] = _clipped(view['text'], _FEEDBACK_TEXT_CHARS)
    return {
        **view, 'flagged': flagged,
        'anchor': {key: _clipped(anchor.get(key), _FEEDBACK_PLACE_CHARS) for key in anchor_keys}
        if isinstance(anchor, Mapping) else {},
        'pins': [_feedback_pin(p) for p in rows_at(item, 'pins') if isinstance(p, Mapping)],
    }


def _prototype_feedback(payload: object, _args: Mapping[str, Any]) -> dict:
    """The route's answer, field by field, with no text or reply of a flagged item or pin."""
    answer = payload if isinstance(payload, Mapping) else {}
    return {
        **{key: answer.get(key) for key in _FEEDBACK_FIELDS},
        'groups': [{'route': '' if group.get('route_unsafe') is not False else group.get('route'),
                    'items': [_feedback_item(i) for i in rows_at(group, 'items') if isinstance(i, Mapping)]}
                   for group in rows_at(answer, 'groups') if isinstance(group, Mapping)],
    }


def _project_list(payload: object, _args: Mapping[str, Any]) -> dict:
    projects = [public(p) for p in rows_at(payload, 'projects') if isinstance(p, Mapping)]
    return {'count': len(projects), 'projects': projects}


def _pinned_project_list(payload: object, pin: str) -> object:
    """``projects_list`` for a token pinned to ``pin``: only its project."""
    if not isinstance(payload, Mapping) or not isinstance(payload.get('projects'), list):
        return payload
    projects = [p for p in payload['projects'] if isinstance(p, Mapping) and p.get('project_id') == pin]
    return {**payload, 'projects': projects, 'count': len(projects)}


def _metadata_without_contact(metadata: Mapping[str, Any]) -> dict[str, Any]:
    """``metadata`` without ``CONTACT_METADATA_KEYS`` and without the contact_info answers of its ``form_answers``
    (shared/form_contact_policy.py ``is_contact_answer``)."""
    kept = {key: value for key, value in metadata.items() if key not in CONTACT_METADATA_KEYS}
    answers = kept.get('form_answers')
    if isinstance(answers, Mapping):
        kept['form_answers'] = {qid: answer for qid, answer in answers.items() if not is_contact_answer(answer)}
    return kept


def without_contact(item: object) -> object:
    """A stored feedback item without its contact fields: ``metadata`` without ``CONTACT_METADATA_KEYS`` and without
    the contact_info answers of its ``form_answers``, and an email inbox item without its top-level ``author``. The
    inbox item is told by its ``source_platform``, which the inbox sets on every item it queues and no PII policy
    changes; ``metadata.email`` is not the inbox's alone (the queue schema takes it from any producer). Anything else
    as it is."""
    if not isinstance(item, Mapping):
        return item
    inbox_author = item.get('source_platform') == EMAIL_INTAKE_SOURCE and 'author' in item
    metadata = item.get('metadata')
    if not inbox_author and not isinstance(metadata, Mapping):
        return item
    out = {key: value for key, value in item.items() if not (inbox_author and key == 'author')}
    if isinstance(metadata, Mapping):
        out['metadata'] = _metadata_without_contact(metadata)
    return out


def _item_without_contact(payload: object, _pin: str) -> object:
    """``feedback_get`` for a pinned token: the item ``without_contact``."""
    return without_contact(payload)


def _items_without_contact(payload: object, _pin: str) -> object:
    """``feedback_search`` for a pinned token: each of its ``items`` ``without_contact``."""
    if not isinstance(payload, Mapping) or not isinstance(payload.get('items'), list):
        return payload
    return {**payload, 'items': [without_contact(item) for item in payload['items']]}


def _feature_requests(payload: object, args: Mapping[str, Any]) -> object:
    """The search answer as slim items only: no field added upstream reaches the client unreviewed.

    ``boards: true`` answered the board list instead: its rows without storage keys.
    """
    if args.get('boards') is True:
        return stripped(payload, args)
    items = []
    for row in rows_at(payload, 'items'):
        if not isinstance(row, Mapping):
            continue
        item = {key: row[key] for key in FEATURE_REQUEST_FIELDS if row.get(key) is not None}
        for key in ('title', 'description', 'problem_summary'):
            if isinstance(item.get(key), str):
                item[key] = item[key][:MAX_FEATURE_REQUEST_TEXT_CHARS]
        items.append(item)
    total = payload.get('total') if isinstance(payload, Mapping) else None
    truncated = payload.get('truncated') if isinstance(payload, Mapping) else None
    return {'count': len(items), 'total': total if isinstance(total, int) and not isinstance(total, bool) else len(items),
            'truncated': truncated is True, 'items': items}


# ── Board-route claims ──────────────────────────────────────────────────────
# The board routes (shared/engagement_identity.board_viewer) read the caller's pool from the verified
# `iss` claim and need a verified email. A global token's minter is always an APP-pool user: tokens are
# minted at /connect/tokens behind the app-pool authorizer, and the minter is re-checked in that pool
# (USER_POOL_ID) on every call. So the issuer is THIS function's own app pool, from its environment —
# never the request, and never the board pool, which therefore cannot be claimed through MCP. The email
# and name are the MINTER's, read from Cognito on this call (a verified email only): a request or +1 made
# over MCP is the person's, exactly as if they posted it in the app, so one person supports a request once
# however many tokens they hold. The subject stays the credential (`mcp:<token_id>`), so the token is still
# traceable. An app-pool caller's board scope never depends on its email (every non-archived board), and
# `cognito:groups` stays empty: never admin.


@dataclass(frozen=True)
class MinterIdentity:
    """The token minter's verified email and display name, as Cognito holds them now."""

    email: str
    name: str


def app_pool_issuer(pool_id: str) -> str | None:
    """The Cognito issuer of ``pool_id`` (``<region>_<id>``), or None when it is not a pool id."""
    region, sep, rest = pool_id.partition('_')
    if not sep or not region or not rest:
        return None
    return f'https://cognito-idp.{region}.amazonaws.com/{pool_id}'


def board_route_claims(claims: Mapping[str, str], minter: MinterIdentity | None, pool_id: str) -> dict[str, str]:
    """``claims`` plus the app-pool issuer and the minter's verified email and name; unchanged when either the
    issuer or the minter is unknown.

    Fail closed: without them the board route refuses the call (403), it never widens it.
    """
    issuer = app_pool_issuer(pool_id)
    if issuer is None or minter is None:
        return dict(claims)
    return {**claims, 'iss': issuer, 'email': minter.email, 'name': minter.name, 'email_verified': 'true'}


# ── Builders ────────────────────────────────────────────────────────────────
def _search_feedback(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    query = text_arg(args, 'query', max_length=MAX_QUERY_LENGTH)
    filters: dict[str, Any] = {
        'days': int_arg(args, 'days', default=DEFAULT_DAYS, low=0, high=MAX_DAYS),
        'limit': int_arg(args, 'limit', default=DEFAULT_LIST_LIMIT, low=1, high=MAX_LIST_LIMIT),
    }
    for name in ('category', 'sentiment', 'source'):
        filters[name] = text_arg(args, name, max_length=MAX_FILTER_LENGTH)
    filters.update(_item_filters(args))
    # shared/item_filters.py: `urgent=1` keeps only high-urgency items, on both routes, with every other filter.
    filters['urgent'] = '1' if bool_arg(args, 'urgent') else None
    if query and len(query) >= MIN_SEARCH_QUERY_LENGTH:
        return RouteRequest(DOMAIN_METRICS, 'GET', '/feedback/search', query={'q': query, **filters})
    return RouteRequest(DOMAIN_METRICS, 'GET', '/feedback', query=filters)


def _get_feedback(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    bool_arg(args, 'include_similar')
    return RouteRequest(DOMAIN_METRICS, 'GET', f"/feedback/{id_arg(args, 'feedback_id')}")


def _slim_similar(payload: object) -> list[dict]:
    """``/feedback/{id}/similar`` as at most ``MAX_SIMILAR`` slim rows with a bounded ``text``."""
    rows = []
    for item in [i for i in rows_at(payload, 'items') if isinstance(i, Mapping)][:MAX_SIMILAR]:
        row = {key: item[key] for key in _SIMILAR_FIELDS if item.get(key) is not None}
        text = item.get('original_text')
        if isinstance(text, str):
            row['text'] = text[:MAX_SIMILAR_TEXT_CHARS]
        rows.append(row)
    return rows


def _similar_follow_up(args: Mapping[str, Any]) -> tuple[FollowUp, ...]:
    if args.get('include_similar') is not True:
        return ()
    request = RouteRequest(DOMAIN_METRICS, 'GET', f"/feedback/{id_arg(args, 'feedback_id')}/similar",
                           query={'limit': MAX_SIMILAR})
    return (FollowUp('similar', request, _slim_similar),)


def _get_metrics(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    view = args.get('view', 'summary')
    if view not in METRIC_VIEWS:
        raise InvalidToolArgument(f'view must be one of: {", ".join(METRIC_VIEWS)}')
    query: dict[str, Any] = {'days': int_arg(args, 'days', default=DEFAULT_DAYS, low=0, high=MAX_DAYS),
                             'source': text_arg(args, 'source', max_length=MAX_FILTER_LENGTH),
                             **_item_filters(args)}
    if view == 'dimensions':
        key = text_arg(args, 'key', max_length=MAX_FILTER_LENGTH, required=True)
        if not DIMENSION_KEY_RE.match(key or ''):
            raise InvalidToolArgument('key must be a dimension key (from feedback_list_dimensions)')
        query['key'] = key
    return RouteRequest(DOMAIN_METRICS, 'GET', _VIEW_PATHS.get(view, f'/metrics/{view}'), query=query)


def _list_categories(_args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    return RouteRequest(DOMAIN_SETTINGS, 'GET', '/settings/categories')


def _list_dimensions(_args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    return RouteRequest(DOMAIN_SETTINGS, 'GET', '/settings/dimensions')


def _company_context(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    for flag in CONTEXT_FLAGS:
        bool_arg(args, flag)
    return RouteRequest(DOMAIN_SETTINGS, 'GET', '/settings/company-context')


def _deep_public(value: object) -> object:
    """``value`` without storage keys or any key naming a URL, at every depth (a design reference's previews and the
    logo are signed links)."""
    if isinstance(value, Mapping):
        return {key: _deep_public(item) for key, item in public(value).items()}
    if isinstance(value, list):
        return [_deep_public(item) for item in value]
    return value


def _design_system(payload: object) -> dict:
    """``GET /settings/design-system`` as a client may read it: tokens, guidelines, components and when they changed;
    each reference by its id, kind, title, status and summary only (never its extracted design, a file key or a signed
    preview); and whether a design tool is connected, as two booleans (its tokens never leave the API)."""
    body = payload if isinstance(payload, Mapping) else {}
    view = {key: _deep_public(body[key]) for key in DESIGN_SYSTEM_FIELDS if key in body}
    view['references'] = [{key: row[key] for key in DESIGN_REFERENCE_FIELDS if row.get(key) is not None}
                          for row in rows_at(body, 'references') if isinstance(row, Mapping)]
    raw = body.get('integrations')
    integrations = raw if isinstance(raw, Mapping) else {}
    view['integrations'] = {tool: integrations.get(tool) is True for tool in ('figma', 'github')}
    return view


def _context_follow_ups(args: Mapping[str, Any]) -> tuple[FollowUp, ...]:
    """``design_system: true`` and ``my_objectives: true`` each add one read, joined under its name (a refused one is
    ``{name}_error``). ``my_objectives`` are the token minter's own: ``GET /settings/my-context`` reads the person the
    credential acts for, from the stored token row (api/settings_handler.py ``_objectives_owner``), never another's."""
    follow_ups: list[FollowUp] = []
    if args.get('design_system') is True:
        follow_ups.append(FollowUp('design_system', RouteRequest(DOMAIN_SETTINGS, 'GET', '/settings/design-system'),
                                   _design_system))
    if args.get('my_objectives') is True:
        follow_ups.append(FollowUp('my_objectives', RouteRequest(DOMAIN_SETTINGS, 'GET', '/settings/my-context'),
                                   _deep_public))
    return tuple(follow_ups)


def _search_memory(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    query = text_arg(args, 'query', max_length=MAX_QUERY_LENGTH, required=True)
    k = int_arg(args, 'k', default=DEFAULT_MEMORY_K, low=1, high=MAX_MEMORY_K)
    return RouteRequest(DOMAIN_MEMORY, 'POST', '/memory/retrieve', body={'query': query, 'k': k})


def _list_projects(_args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    return RouteRequest(DOMAIN_PROJECTS, 'GET', '/projects')


def _project_route(project: str | None) -> RouteRequest:
    return RouteRequest(DOMAIN_PROJECTS, 'GET', f'/projects/{require_project(project)}')


def _pack_body(args: Mapping[str, Any]) -> dict[str, Any]:
    """``persona_ids`` (1 to MAX_PACK_PERSONAS path-safe ids), ``limit`` and ``question`` as the pack route takes them."""
    ids = args.get('persona_ids')
    if not isinstance(ids, list) or not 1 <= len(ids) <= MAX_PACK_PERSONAS or not all(is_path_id(i) for i in ids):
        raise InvalidToolArgument(f'persona_ids must list 1 to {MAX_PACK_PERSONAS} persona ids')
    body: dict[str, Any] = {'persona_ids': list(ids), 'limit': int_arg(args, 'limit', default=MAX_FRESH_EVIDENCE, low=0,
                                                                      high=MAX_FRESH_EVIDENCE)}
    question = text_arg(args, 'question', max_length=MAX_EVIDENCE_QUESTION_CHARS)
    if question:
        body['question'] = question
    return body


def _get_project(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    """The project; with ``persona_ids`` their evidence pack instead (POST …/personas/evidence-pack, a view read), with
    ``fresh_for`` one persona's freshness count (GET …/evidence-freshness): the focus groups' reads, folded in to keep
    tools/list small (8.00.00)."""
    persona_ids, fresh_for = args.get('persona_ids'), args.get('fresh_for')
    if persona_ids is not None and fresh_for is not None:
        raise InvalidToolArgument('give persona_ids or fresh_for, not both')
    if persona_ids is None and (args.get('question') is not None or args.get('limit') is not None):
        raise InvalidToolArgument('question and limit go with persona_ids')
    if fresh_for is not None:
        p, persona = require_project(project), id_arg(args, 'fresh_for')
        return RouteRequest(DOMAIN_PROJECTS, 'GET', f'/projects/{p}/personas/{persona}/evidence-freshness')
    if persona_ids is not None:
        body = _pack_body(args)
        p = require_project(project)
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/personas/evidence-pack', body=body)
    return _project_route(project)


def _project_read(payload: object, args: Mapping[str, Any]) -> object:
    """The overview, or (``persona_ids`` / ``fresh_for``) the pack or the count as the route answered, keys hidden."""
    if args.get('persona_ids') is not None or args.get('fresh_for') is not None:
        return stripped(payload, args)
    return _project_overview(payload, args)


def _get_document(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    document_id = id_arg(args, 'document_id')
    if bool_arg(args, 'lineage'):
        # Its cited sentences and their reviews' Silver rows and raw keys (shared/document_lineage.py, G138).
        path = f'/projects/{require_project(project)}/documents/{document_id}/lineage'
        return RouteRequest(DOMAIN_PROJECTS, 'GET', path)
    return _project_route(project)


def _list_prototype_feedback(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    document_id = id_arg(args, 'document_id')
    status = args.get('status')
    if status is not None and status not in PIN_STATUSES:
        raise InvalidToolArgument(f'status must be one of: {", ".join(PIN_STATUSES)}')
    return RouteRequest(DOMAIN_PROJECTS, 'GET',
                        f'/projects/{require_project(project)}/prototypes/{document_id}/feedback',
                        query={'status': status})


def _create_document(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    body = {
        'document_type': 'custom',
        'title': text_arg(args, 'title', max_length=MAX_TITLE_LENGTH, required=True),
        'content': text_arg(args, 'content', max_length=MAX_DOCUMENT_CHARS, required=True),
    }
    return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{require_project(project)}/documents', body=body)


def _update_document(args: Mapping[str, Any], project: str | None) -> RouteRequest:
    """A new version: the new ``title`` / ``content`` (PUT), or (``restore_from``, 8.00.00) an earlier version's content
    saved again as the newest (POST …/versions/{version}/restore; a prototype's Back to vN). The route gates both:
    a PR/FAQ / PRD only for people working AI-driven (an MCP token is an autonomous caller, shared/ai_writing.py)."""
    document_id = id_arg(args, 'document_id')
    if args.get('restore_from') is not None:
        if args.get('title') is not None or args.get('content') is not None:
            raise InvalidToolArgument('give restore_from alone, or a new title and/or content')
        version = id_arg(args, 'restore_from')
        p = require_project(project)
        # No edit_id: a PR/FAQ, PRD or prototype restore is keyed on the restored version (a repeat is the same
        # version); a custom document's adds a revision per call, and the delegate never retries (mcp_delegate).
        return RouteRequest(DOMAIN_PROJECTS, 'POST', f'/projects/{p}/documents/{document_id}/versions/{version}/restore',
                            body={})
    body = {name: value for name, value in (
        ('title', text_arg(args, 'title', max_length=MAX_TITLE_LENGTH)),
        ('content', text_arg(args, 'content', max_length=MAX_DOCUMENT_CHARS)),
    ) if value is not None}
    if not body:
        raise InvalidToolArgument('give a new title, new content, or both')
    return RouteRequest(DOMAIN_PROJECTS, 'PUT', f'/projects/{require_project(project)}/documents/{document_id}',
                        body=body)


def _list_agents(_args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    return RouteRequest(DOMAIN_AGENTS, 'GET', '/agents')


def _get_agent_run(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    """One run by ``run_id``; without it, the agent's newest runs (so a caller can find the latest)."""
    agent_id = id_arg(args, 'agent_id')
    if args.get('run_id') in (None, ''):
        limit = int_arg(args, 'limit', default=DEFAULT_RUNS_LIMIT, low=1, high=MAX_RUNS_LIMIT)
        return RouteRequest(DOMAIN_AGENTS, 'GET', f'/agents/{agent_id}/runs', query={'limit': limit})
    return RouteRequest(DOMAIN_AGENTS, 'GET', f"/agents/{agent_id}/runs/{id_arg(args, 'run_id')}")


def _search_feature_requests(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    if bool_arg(args, 'boards'):
        # The boards the minter can see (GET /feature-requests/boards), folded in to keep tools/list small.
        return RouteRequest(DOMAIN_ENGAGEMENT, 'GET', '/feature-requests/boards')
    query: dict[str, Any] = {
        'q': text_arg(args, 'query', max_length=MAX_QUERY_LENGTH),
        'limit': int_arg(args, 'limit', default=DEFAULT_FEATURE_REQUEST_LIMIT, low=1, high=MAX_FEATURE_REQUEST_LIMIT),
    }
    for name in FEATURE_REQUEST_FILTERS:
        query[name] = text_arg(args, name, max_length=MAX_FEATURE_REQUEST_FILTER_LENGTH)
    days = int_arg(args, 'days', default=0, low=0, high=MAX_FEATURE_REQUEST_DAYS)
    query['days'] = days or None  # 0 = all time: no window sent
    return RouteRequest(DOMAIN_ENGAGEMENT, 'GET', '/feature-requests/search', query=query)


#: Items one library search names, as one chat message mentions at most (shared/library_routes.py takes up to 5).
MAX_LIBRARY_ITEMS: Final = 3


def _search_library(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    """The library's passages for ``query`` (shared/library_routes.py ``library_context``, no file: ``native_slots`` 0),
    in the named items (ids or slugs) or, without them, in those whose metadata shares the query's words."""
    query = text_arg(args, 'query', max_length=MAX_QUERY_LENGTH, required=True)
    items = args.get('items')
    if items is not None and (not isinstance(items, list) or not 1 <= len(items) <= MAX_LIBRARY_ITEMS
                              or not all(isinstance(item, str) and item.strip() for item in items)):
        raise InvalidToolArgument(f'items must list 1 to {MAX_LIBRARY_ITEMS} item ids or slugs')
    named = [item.strip().removeprefix('#') for item in items or []]
    ids = [item for item in named if is_item_id(item)]
    slugs = [item.lower() for item in named if not is_item_id(item)]
    body: dict[str, Any] = {'query': query, 'native_slots': 0,
                            **({'item_ids': ids} if ids else {}), **({'slugs': slugs} if slugs else {})}
    return RouteRequest(DOMAIN_PROJECTS, 'POST', '/projects/library/context', body=body)


def _run_agent(args: Mapping[str, Any], _project: str | None) -> RouteRequest:
    return RouteRequest(DOMAIN_AGENTS, 'POST', f"/agents/{id_arg(args, 'agent_id')}/run")


# ── Catalogue ───────────────────────────────────────────────────────────────
# Every name starts with its area (AREAS), so a client that lists or searches tools finds an area's tools
# together; each description says what the tool does, its nouns and verbs, when to use it and its key
# arguments (the whole list's budget: test_mcp_global_tools_budget.py).
AREAS: Final[tuple[str, ...]] = ('feedback', 'forms', 'memory', 'company', 'projects', 'product', 'documents', 'library',
                                 'agents', 'engineering', 'feature_requests', 'radar', 'prioritization', 'insights')

_CATALOGUE: Final[tuple[GlobalTool, ...]] = (
    GlobalTool(
        'feedback_search', 'Search customer feedback',
        'Search customer feedback (reviews, ratings, survey and form answers, support messages) by `query` (2+ '
        'characters), or list the newest: the evidence for claims about customers. Filters: `days`, `category`, '
        '`sentiment` (positive, negative, neutral, mixed), `source`, `channel`, `tag`, `dims` '
        '(feedback_list_dimensions), `urgent: true` (high urgency), `limit`. Cite each feedback_id.',
        schema({'query': {'type': 'string', 'maxLength': MAX_QUERY_LENGTH}, 'days': _DAYS, 'limit': _LIMIT,
                 'category': _FILTER, 'sentiment': _FILTER, 'source': _FILTER, 'urgent': BOOL_SCHEMA, **_ITEM_FILTERS}),
        _search_feedback, stripped, pinned_shape=_items_without_contact),
    GlobalTool(
        'feedback_get', 'Get one feedback item',
        'A feedback item (review) in full by `feedback_id`: text, source, date, rating, sentiment, category, '
        f'urgency, persona, dimensions, tags. `include_similar: true` adds up to {MAX_SIMILAR} similar items (short '
        'text): isolated or a pattern?',
        schema({'feedback_id': ID_SCHEMA, 'include_similar': BOOL_SCHEMA}, ('feedback_id',)), _get_feedback, stripped,
        follow_ups=_similar_follow_up, pinned_shape=_item_without_contact),
    GlobalTool(
        'feedback_get_metrics', 'Get feedback metrics',
        'Count and trend feedback over `days` by `view`: summary (volume, sentiment, daily series), sentiment, '
        'categories, sources, personas, dimensions (per value of dimension `key`), github (issues per release and '
        'label) or entities (filter values in use, counted). Filters: `source`, `channel`, `tag`, `dims`. Prefer it '
        'to counting search results.',
        schema({'view': {'type': 'string', 'enum': list(METRIC_VIEWS), 'default': 'summary'}, 'days': _DAYS,
                 'key': _FILTER, 'source': _FILTER, **_ITEM_FILTERS}),
        _get_metrics),
    GlobalTool(
        'feedback_list_categories', 'List feedback categories',
        'The feedback categories you can see, with descriptions and subcategories: the `category` names of '
        'feedback_search and feedback_edit.',
        schema({}), _list_categories),
    GlobalTool(
        'feedback_list_dimensions', 'List feedback dimensions',
        'The feedback dimensions (key, label, allowed values; e.g. product, module): the keys and values of `dims` '
        'and of the dimensions `key` of feedback_get_metrics.',
        schema({}), _list_dimensions),
    GlobalTool(
        'memory_search', 'Search memory',
        'Semantic search of the company and personal memory you can see (decisions, facts, preferences, lessons), '
        'before proposing something.',
        schema({'query': {'type': 'string', 'maxLength': MAX_QUERY_LENGTH},
                 'k': {'type': 'integer', 'minimum': 1, 'maximum': MAX_MEMORY_K, 'default': DEFAULT_MEMORY_K}}, ('query',)),
        _search_memory),
    GlobalTool(
        'company_get_context', 'Get company context',
        "The company's vision and strategic objectives, to align a proposal, PR/FAQ, PRD or prioritization with. "
        '`design_system: true` adds its tokens, guidelines and components; `my_objectives: true` your own objectives '
        'and KPIs.',
        schema(dict.fromkeys(CONTEXT_FLAGS, BOOL_SCHEMA)), _company_context, follow_ups=_context_follow_ups),
    GlobalTool(
        'projects_list', 'List projects',
        'The research projects you can see: names and each `project_id`.',
        schema({}), _list_projects, _project_list, pinned_shape=_pinned_project_list),
    GlobalTool(
        'projects_get', 'Get a project',
        'A research project: details, personas (id, name, tagline), `document_sections` prd, prfaq, prototypes, '
        'documents, last edit first (ids, types, titles, versions; bodies via documents_get). '
        f'`persona_ids` (1-{MAX_PACK_PERSONAS}): their evidence pack instead (cited, refreshed, fresh reviews; '
        f'`question` ranks the fresh, `limit` 0-{MAX_FRESH_EVIDENCE} each); `fresh_for` a persona id: how '
        'many new matching reviews it lacks.',
        schema({'project_id': PROJECT_ID_SCHEMA,
                'persona_ids': {'type': 'array', 'items': ID_SCHEMA, 'minItems': 1, 'maxItems': MAX_PACK_PERSONAS},
                'question': {'type': 'string', 'maxLength': MAX_EVIDENCE_QUESTION_CHARS},
                'limit': {'type': 'integer', 'minimum': 0, 'maximum': MAX_FRESH_EVIDENCE},
                'fresh_for': ID_SCHEMA}),
        _get_project, _project_read, project_scoped=True),
    GlobalTool(
        'documents_get', 'Get a document',
        'Read a document by `document_id`: type, title, version, content; `lineage`: cited reviews, S3 keys.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA, 'lineage': {'type': 'boolean'}},
               ('document_id',)),
        _get_document, _one_document, project_scoped=True),
    GlobalTool(
        'documents_list_prototype_feedback', 'List prototype feedback',
        'Testers\' pins on every version of prototype `document_id`, by screen, folded ("3 testers said this"), '
        'with replies, status, version, pin ids; optional `status`. `partial` names versions not fully read; a '
        'flagged item has no text.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA,
                'status': {'type': 'string', 'enum': list(PIN_STATUSES)}}, ('document_id',)),
        _list_prototype_feedback, _prototype_feedback, project_scoped=True),
    GlobalTool(
        'library_search', 'Search the library',
        'Passages answering `query` from the Documents Library (uploaded reports, transcripts, decks; not '
        f'feedback), in `items` (up to {MAX_LIBRARY_ITEMS} ids or slugs) or the items whose title or tags match; '
        'cite [#slug p.N].',
        schema({'query': {'type': 'string', 'maxLength': MAX_QUERY_LENGTH},
                'items': {'type': 'array', 'maxItems': MAX_LIBRARY_ITEMS, 'items': {'type': 'string'}}},
               ('query',)),
        _search_library, stripped),
    # A feedback form's list, definition, Results, responses and report, read only (shared/mcp_global_tools_forms.py).
    *FORMS_TOOLS,
    GlobalTool(
        'agents_list', 'List agents',
        'The autonomous agents you can see, with status and `agent_id`.',
        schema({}), _list_agents, stripped),
    GlobalTool(
        'agents_get_run', 'Get agent runs',
        "An agent's run by `agent_id` and `run_id` (from agents_run): status, current step, project, error; "
        'without `run_id`, its newest runs (`limit`).',
        schema({'agent_id': ID_SCHEMA, 'run_id': ID_SCHEMA,
                 'limit': {'type': 'integer', 'minimum': 1, 'maximum': MAX_RUNS_LIMIT,
                           'default': DEFAULT_RUNS_LIMIT}}, ('agent_id',)),
        _get_agent_run, stripped),
    GlobalTool(
        'feature_requests_search', 'Search feature requests',
        'Feature requests (ideas) on feedback boards, with +1 counts (`supporters`). NOT customer reviews: never in '
        'feedback counts or metrics; cite as [FR:<request_id>]. `query`; `board`, `category`, `status` (comma '
        'lists); `days`; `limit`. `boards: true` lists the boards.',
        schema({'query': {'type': 'string', 'maxLength': MAX_QUERY_LENGTH},
                 'board': {'type': 'string', 'maxLength': MAX_FEATURE_REQUEST_FILTER_LENGTH,
                           'description': 'Board id or slug.'},
                 'category': {'type': 'string', 'maxLength': MAX_FEATURE_REQUEST_FILTER_LENGTH},
                 'status': {'type': 'string', 'maxLength': MAX_FEATURE_REQUEST_FILTER_LENGTH},
                 'days': {'type': 'integer', 'minimum': 0, 'maximum': MAX_FEATURE_REQUEST_DAYS, 'default': 0,
                          'description': '0 = all time.'},
                 'limit': {'type': 'integer', 'minimum': 1, 'maximum': MAX_FEATURE_REQUEST_LIMIT,
                           'default': DEFAULT_FEATURE_REQUEST_LIMIT},
                 'boards': BOOL_SCHEMA}),
        _search_feature_requests, _feature_requests, board_route=True),
    GlobalTool(
        'documents_create', 'Create a document',
        'Create a markdown document (notes, analysis, report) in a project you can edit: `title`, `content`; cite '
        'the feedback ids its claims rest on. Needs the user and the project owner to work AI-driven.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'title': {'type': 'string', 'maxLength': MAX_TITLE_LENGTH},
                 'content': {'type': 'string', 'maxLength': MAX_DOCUMENT_CHARS}}, ('title', 'content')),
        _create_document, stripped, write=True, project_scoped=True),
    GlobalTool(
        'documents_update', 'Update a document',
        'A new version of `document_id`: a new `title` and/or `content` (a PRD or PR/FAQ keeps its series title; '
        'no prototype HTML), or `restore_from` an earlier version (its document_id; r<N> for a custom document) '
        'saved again as the newest. A PRD, PR/FAQ or custom document needs the user and the project owner to work '
        'AI-driven.',
        schema({'project_id': PROJECT_ID_SCHEMA, 'document_id': ID_SCHEMA,
                 'title': {'type': 'string', 'maxLength': MAX_TITLE_LENGTH},
                 'content': {'type': 'string', 'maxLength': MAX_DOCUMENT_CHARS},
                 'restore_from': ID_SCHEMA}, ('document_id',)),
        _update_document, _document_written, write=True, project_scoped=True),
    GlobalTool(
        'agents_run', 'Run an agent',
        'Start an agent run now by `agent_id` (it spends model budget); follow it with agents_get_run.',
        schema({'agent_id': ID_SCHEMA}, ('agent_id',)), _run_agent, stripped, write=True, admin_only=True),
    # Methodology steps, their jobs, Revise from comments, Radar and feedback edits (mcp_global_tools_steps.py).
    *STEP_TOOLS,
    # The feedback catalogue and sources, Prioritization, board writes and the leadership view
    # (shared/mcp_global_tools_work.py).
    *WORK_TOOLS,
    # A project's product description: its form, sources, extract and proposal (7.104.00,
    # shared/mcp_global_tools_product.py).
    *PRODUCT_TOOLS,
    # The engineering runs, for an administrator's write token only (7.53.00, shared/mcp_global_tools_engineering.py).
    *ENGINEERING_TOOLS,
)


def area_of(name: str) -> str | None:
    """The area a tool name starts with (``feedback_search`` → ``feedback``), or None."""
    return next((area for area in AREAS if name.startswith(f'{area}_')), None)


def _area_rank(tool: GlobalTool) -> int:
    area = area_of(tool.name)
    return AREAS.index(area) if area is not None else len(AREAS)


#: tools/list's order: by area (AREAS), and within an area in catalogue order.
TOOLS: Final[tuple[GlobalTool, ...]] = tuple(sorted(_CATALOGUE, key=_area_rank))
TOOLS_BY_NAME: Final[dict[str, GlobalTool]] = {tool.name: tool for tool in TOOLS}


def tool_named(name: object) -> GlobalTool | None:
    """The listed tool a ``tools/call`` of ``name`` runs, or None for any other name, one that is not text included.

    Only a listed name runs (8.00.00): the names before 6.10.00 and the old ``generate`` with ``step: revise`` are
    unknown tools now (docs/mcp.md → Removed in 8.00.00).
    """
    return TOOLS_BY_NAME.get(name) if isinstance(name, str) else None
