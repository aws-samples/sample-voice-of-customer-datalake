"""The engagement settings row (``SETTINGS`` / ``engagement`` in voc-participants).

Read by the engagement API (sending, people creation) and by the board's PreSignUp
trigger (``auth/board_triggers.py``: only an email whose domain is listed may sign
up). Stdlib + a boto3 Table only, so the trigger bundle needs nothing else.

In a workspace (7.448.00, working) its rows are the workspace's own, ``WS#{ws}#SETTINGS`` / ``engagement`` and
``WS#{ws}#SETTINGS`` / ``board_audience`` (``settings_key``, ``board_audience_key``: the participants' prefix,
shared/scoped_keys.py ``scoped_pk``, built from the scope's own ``key`` so no other module is imported): a person
added in a workspace is judged by them (shared/participants_store.py ``upsert_person``), a workspace's boards write
its ``board_audience`` (7.511.00) and its ``company`` boards read its company domains, and the board pool's trigger
reads a named, active workspace's two rows (7.513.00, auth/board_triggers.py). The settings route and the asks still
read the deployment's row (their workspace forms are their own slices).

Fields and defaults:
    company_domains        lower-case domains, at most 20 (empty = nobody may join the board)
    allow_external_people  people outside company_domains may be added (default true)
    daily_send_cap         emails per UTC day, 1-5000 (default 500); in a workspace at most the deployment's
                           workspace_daily_max (``in_workspace``: a stored larger cap counts as that maximum)
    sender_name            the From display name, at most 80 (default = the brand name)
    workspace_daily_max    the deployment's row only: the most one workspace's daily_send_cap may be, 1-5000 (default
                           1000; 8.00.00), set by the deployment's administrators, so no one workspace's asks use up
                           the 5,000 a day every scope shares (shared/participants_asks.py DEPLOYMENT_DAILY_CEILING)
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:  # the scope's type only: the trigger bundle ships no workspace module
    from shared.ws_repo import WorkspaceScope

SETTINGS_PARTITION: Final = 'SETTINGS'
SETTINGS_KEY: Final = {'pk': SETTINGS_PARTITION, 'sk': 'engagement'}
MAX_DOMAINS: Final = 20
MAX_SENDER_NAME: Final = 80
DEFAULT_DAILY_CAP: Final = 500
MIN_DAILY_CAP: Final = 1
MAX_DAILY_CAP: Final = 5000
#: The most one workspace's ``daily_send_cap`` may be until the deployment's administrators set another
#: (``workspace_daily_max``, 8.00.00): a fifth of the 5,000 every scope shares.
DEFAULT_WORKSPACE_DAILY_MAX: Final = 1000
#: The settings only the deployment's row holds (refused in a workspace's).
DEPLOYMENT_FIELDS: Final = ('workspace_daily_max',)
FALLBACK_SENDER_NAME: Final = 'Customer research'
_DOMAIN: Final = re.compile(r'^(?=.{1,253}\Z)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+\Z')
_FIELDS: Final = ('company_domains', 'allow_external_people', 'daily_send_cap', 'sender_name', *DEPLOYMENT_FIELDS)


def defaults(brand_name: str = '') -> dict[str, Any]:
    return {
        'company_domains': [],
        'allow_external_people': True,
        'daily_send_cap': DEFAULT_DAILY_CAP,
        'sender_name': (brand_name or FALLBACK_SENDER_NAME)[:MAX_SENDER_NAME],
        'workspace_daily_max': DEFAULT_WORKSPACE_DAILY_MAX,
    }


def _stored_domains(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [entry for entry in value if isinstance(entry, str) and _DOMAIN.match(entry)][:MAX_DOMAINS]


def _stored_cap(value: object, default: int = DEFAULT_DAILY_CAP) -> int:
    """A stored cap (DynamoDB answers a Decimal), clamped; ``default`` for anything unreadable."""
    if isinstance(value, bool) or not isinstance(value, int | Decimal):
        return default
    return min(max(int(value), MIN_DAILY_CAP), MAX_DAILY_CAP)


def from_item(item: Mapping[str, Any] | None, brand_name: str = '') -> dict[str, Any]:
    """The effective settings: the stored row read leniently over the defaults."""
    settings = defaults(brand_name)
    if not item:
        return settings
    settings['company_domains'] = _stored_domains(item.get('company_domains'))
    if isinstance(item.get('allow_external_people'), bool):
        settings['allow_external_people'] = item['allow_external_people']
    settings['daily_send_cap'] = _stored_cap(item.get('daily_send_cap', DEFAULT_DAILY_CAP))
    settings['workspace_daily_max'] = _stored_cap(item.get('workspace_daily_max'), DEFAULT_WORKSPACE_DAILY_MAX)
    sender = item.get('sender_name')
    if isinstance(sender, str) and sender.strip():
        settings['sender_name'] = sender.strip()[:MAX_SENDER_NAME]
    for meta in ('updated_at', 'updated_by'):
        if isinstance(item.get(meta), str):
            settings[meta] = item[meta]
    return settings


def in_workspace(own: Mapping[str, Any], deployment: Mapping[str, Any]) -> dict[str, Any]:
    """A workspace's effective settings (``own``, its row read by ``from_item``) under the deployment's (``deployment``):
    its ``daily_send_cap`` at most the deployment's ``workspace_daily_max``, that maximum as ``daily_send_max``, and no
    deployment-only field."""
    maximum = int(deployment.get('workspace_daily_max') or DEFAULT_WORKSPACE_DAILY_MAX)
    settings = {name: value for name, value in own.items() if name not in DEPLOYMENT_FIELDS}
    settings['daily_send_cap'] = min(int(own.get('daily_send_cap') or DEFAULT_DAILY_CAP), maximum)
    settings['daily_send_max'] = maximum
    return settings


def settings_partition(*, workspace: WorkspaceScope | None) -> str:
    """The settings rows' partition: ``SETTINGS``, else the workspace's ``WS#{ws}#SETTINGS``."""
    return SETTINGS_PARTITION if workspace is None else workspace.key(SETTINGS_PARTITION)


def settings_key(*, workspace: WorkspaceScope | None) -> dict[str, str]:
    """The engagement settings row of the deployment, or of ``workspace``."""
    return {'pk': settings_partition(workspace=workspace), 'sk': SETTINGS_KEY['sk']}


def load_settings(table: Any, brand_name: str = '', *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The effective settings of the deployment, or of ``workspace`` (its own row; the defaults while it has none).

    In a workspace ``table`` is the participants' layer's view of it (``scoped_calls(table, workspace)``), which
    refuses a key outside the workspace: this module cannot import the layer (the PreSignUp trigger's bundle ships it
    alone, lib/stacks/core-board-auth.ts), so its callers pass the view (7.454.01)."""
    return from_item(table.get_item(Key=settings_key(workspace=workspace)).get('Item'), brand_name)


def validated_domains(value: object, field: str = 'company_domains', max_items: int = MAX_DOMAINS) -> list[str]:
    """A de-duplicated list of lower-case domains (a leading ``@`` dropped); ValueError otherwise.
    Also the rule of a feedback board's allowed domains (shared/feature_boards_audience.py)."""
    if not isinstance(value, list) or len(value) > max_items:
        raise ValueError(f'{field} must be a list of at most {max_items} domains')
    domains: list[str] = []
    for entry in value:
        domain = entry.strip().lower().removeprefix('@') if isinstance(entry, str) else ''
        if not _DOMAIN.match(domain):
            raise ValueError(f'{field} entries must be domains like example.com')
        if domain not in domains:
            domains.append(domain)
    return domains


def _validated_cap(value: object, field: str = 'daily_send_cap', maximum: int = MAX_DAILY_CAP,
                   where: str = '') -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not MIN_DAILY_CAP <= value <= maximum:
        raise ValueError(f'{field} must be a whole number from {MIN_DAILY_CAP} to {maximum}{where}')
    return value


def _validated_sender(value: object) -> str:
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > MAX_SENDER_NAME:
        raise ValueError(f'sender_name must be 1-{MAX_SENDER_NAME} characters')
    return value.strip()


def validate_changes(body: object, *, workspace_max: int | None) -> dict[str, Any]:
    """The settings fields present in ``body``, validated; ValueError (a 400) otherwise. ``workspace_max``: None for the
    deployment's row; for a workspace's, the deployment's ``workspace_daily_max``, the most its ``daily_send_cap`` may
    be (and a deployment-only field is refused there)."""
    if not isinstance(body, dict):
        raise ValueError('the request body must be a JSON object')
    unknown = sorted(set(body) - set(_FIELDS))
    if unknown:
        raise ValueError(f'unknown settings field: {unknown[0]}')
    if workspace_max is not None and (named := sorted(set(body) & set(DEPLOYMENT_FIELDS))):
        raise ValueError(f"{named[0]} is the deployment's setting: its administrators set it outside a workspace")
    changes: dict[str, Any] = {}
    if 'company_domains' in body:
        changes['company_domains'] = validated_domains(body['company_domains'])
    if 'allow_external_people' in body:
        if not isinstance(body['allow_external_people'], bool):
            raise ValueError('allow_external_people must be true or false')
        changes['allow_external_people'] = body['allow_external_people']
    if 'daily_send_cap' in body:
        changes['daily_send_cap'] = (_validated_cap(body['daily_send_cap']) if workspace_max is None else
                                     _validated_cap(body['daily_send_cap'], maximum=workspace_max,
                                                    where=' in a workspace'))
    if 'workspace_daily_max' in body:
        changes['workspace_daily_max'] = _validated_cap(body['workspace_daily_max'], 'workspace_daily_max')
    if 'sender_name' in body:
        changes['sender_name'] = _validated_sender(body['sender_name'])
    return changes


def domain_of(email_lc: str) -> str:
    return email_lc.rsplit('@', 1)[-1]


def is_company_email(settings: Mapping[str, Any], email_lc: str) -> bool:
    """Exact domain match (a subdomain is a different domain): the board's sign-up rule."""
    return domain_of(email_lc) in settings.get('company_domains', [])


def may_add_person(settings: Mapping[str, Any], email_lc: str) -> bool:
    return bool(settings.get('allow_external_people')) or is_company_email(settings, email_lc)


# ── The boards' sign-up audience (SETTINGS / board_audience) ─────────────────
# Rewritten by the engagement API (shared/feature_boards_audience.py) on every board save, archive
# and delete: the union over the NON-archived boards. ``company``: some board admits the company
# domains; ``anyone``: some board admits any verified email; ``domains`` / ``emails``: the union of
# the ``list`` boards' allowed domains and addresses.

BOARD_AUDIENCE_KEY: Final = {'pk': SETTINGS_PARTITION, 'sk': 'board_audience'}


def board_audience_key(*, workspace: WorkspaceScope | None) -> dict[str, str]:
    """The board audience row of the deployment, or of ``workspace`` (D2: a workspace's boards write their own,
    shared/feature_boards_audience.py ``write_derived_row``, 7.511.00; the trigger reads a workspace's by its id, spelled
    in auth/board_triggers.py for the bundle, 7.513.00)."""
    return {'pk': settings_partition(workspace=workspace), 'sk': BOARD_AUDIENCE_KEY['sk']}


def _strings(value: object) -> frozenset[str]:
    return frozenset(entry for entry in value if isinstance(entry, str)) if isinstance(value, list) else frozenset()


def audience_from_item(item: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The stored audience row read leniently; None when no board was ever saved (before boards:
    the one company board, so the company domains alone decide)."""
    if not item:
        return None
    return {'company': item.get('company') is True, 'anyone': item.get('anyone') is True,
            'domains': _strings(item.get('domains')), 'emails': _strings(item.get('emails'))}


def board_audience_admits(audience: Mapping[str, Any] | None, settings: Mapping[str, Any], email_lc: str) -> bool:
    """May ``email_lc`` sign up to the board pool: some non-archived board would admit it."""
    if audience is None:
        return is_company_email(settings, email_lc)
    if audience['anyone'] or email_lc in audience['emails'] or domain_of(email_lc) in audience['domains']:
        return True
    return bool(audience['company']) and is_company_email(settings, email_lc)
