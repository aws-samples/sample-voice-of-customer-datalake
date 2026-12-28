"""A person's opt-in email for agent runs that wait for them (docs/autonomous-agents.md "When a run needs a human";
docs/account-vs-admin.md, Account → Preferences), shared by the settings API's ``/settings/my-decision-email``
(shared/agent_decision_mail_routes.py) and the mail worker (agents/decision_mail/handler.py).

The owner's decision (G258, 2026-12-26): email goes out for one thing only, an agent run that stops in ``needs_human``,
to the people who see its decision card on Home who asked for it, and only on a deployment with ``-c emailFrom``
(``ENABLED_ENV``, set by the CDK with the flag and never without it). Nothing else the app tells a person goes by email.

Rows (voc-aggregates), each scope its own: the deployment's partition ``AGENTMAIL``, a workspace's
``WS#{ws}#AGENTMAIL`` (``partition``), which its hard delete sweeps with its settings and its export leaves out (each
member's own choice):

- ``USER#{sub}`` — the person's opt-in in that scope: ``enabled``, ``language`` (the UI language they saved it in, one
  of the 9), ``username`` (for the worker's Cognito re-check), ``site_url`` (the app's address for the scope, from the
  API's CORS origin and the workspace's path, as the brief's subscriber row), ``updated_at``. Off by default: no row
  reads ``enabled: false``. Turning it off keeps the row with ``enabled: false`` (nothing is deleted).
- ``SENT#{run_id}#{sub}`` — the run's email to that person, claimed by a conditional put before the send, so a run that
  enters ``needs_human`` is mailed to each person once (a conductor redrive or a duplicate hand-off sends nothing more).
  ``ttl`` 30 days.
- ``DAY#{day}#{sub}`` — how many such emails the person got that UTC day, at most ``MAX_PER_DAY``. ``ttl`` 2 days.

Only ids, a language, a username and the scope's address are stored: no review, no model output, no email address
(the worker reads the address from Cognito at each send).
"""
from __future__ import annotations

import os
from collections.abc import Iterator, Mapping
from datetime import datetime, timedelta
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.briefing_prefs import LANGUAGES
from shared.dynamo_values import text_field
from shared.dynamodb_errors import is_conditional_check_failure
from shared.exceptions import AuthorizationError, ValidationError
from shared.ingest_tables import scoped_calls
from shared.request_body import require_known_change
from shared.scoped_query import iter_partition
from shared.ws_repo import USER_PARTITION_PREFIX, WorkspaceScope

#: The deployment's partition, and the part of a workspace's (``WS#{ws}#AGENTMAIL``).
AGENT_MAIL_PK: Final = 'AGENTMAIL'
PREFERENCE_PREFIX: Final = USER_PARTITION_PREFIX
SENT_PREFIX: Final = 'SENT#'
DAY_PREFIX: Final = 'DAY#'
#: Set to ``ENABLED_VALUE`` on the settings API by the CDK with ``-c emailFrom`` only (lib/stacks/api-data-lambdas.ts).
ENABLED_ENV: Final = 'AGENT_DECISION_MAIL'
ENABLED_VALUE: Final = 'on'
#: The most decision emails one person gets in one scope in one UTC day.
MAX_PER_DAY: Final = 10
SENT_TTL: Final = timedelta(days=30)
DAY_TTL: Final = timedelta(days=2)
DEFAULT_LANGUAGE: Final = 'en'
FIELDS: Final = ('enabled', 'language')
#: The most opted-in rows one run's send reads (a bound on its reads: the scope's admins and an owner are far fewer).
MAX_CANDIDATES: Final = 500
NOT_AVAILABLE: Final = 'Agent decision emails are not available in this deployment'


def available(env: Mapping[str, str] | None = None) -> bool:
    """Whether this deployment sends them (``-c emailFrom``)."""
    return (os.environ if env is None else env).get(ENABLED_ENV, '') == ENABLED_VALUE


def partition(*, workspace: WorkspaceScope | None) -> str:
    """The scope's partition: ``AGENTMAIL``, or the workspace's ``WS#{ws}#AGENTMAIL``."""
    return AGENT_MAIL_PK if workspace is None else workspace.key(AGENT_MAIL_PK)


def preference_key(sub: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': partition(workspace=workspace), 'sk': f'{PREFERENCE_PREFIX}{sub}'}


def sent_key(run_id: str, sub: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': partition(workspace=workspace), 'sk': f'{SENT_PREFIX}{run_id}#{sub}'}


def day_key(day: str, sub: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': partition(workspace=workspace), 'sk': f'{DAY_PREFIX}{day}#{sub}'}


def validate_changes(body: Mapping[str, Any]) -> dict[str, Any]:
    """A PUT's changes: ``enabled`` (true or false) and/or ``language`` (one of the UI languages); 400 otherwise."""
    require_known_change(body, FIELDS)
    changes: dict[str, Any] = {}
    if 'enabled' in body:
        if not isinstance(body['enabled'], bool):
            raise ValidationError('enabled must be true or false')
        changes['enabled'] = body['enabled']
    if 'language' in body:
        language = body['language']
        if not isinstance(language, str) or language not in LANGUAGES:
            raise ValidationError(f"language must be one of: {', '.join(LANGUAGES)}")
        changes['language'] = language
    return changes


def language_of(row: Mapping[str, Any]) -> str:
    """The row's language, English when it names none of the UI languages."""
    language = text_field(row, 'language')
    return language if language in LANGUAGES else DEFAULT_LANGUAGE


def preference_view(row: Mapping[str, Any] | None, *, is_available: bool) -> dict[str, Any]:
    """What the route answers: whether the deployment sends them, the person's choice and its language."""
    stored = row or {}
    return {'available': is_available, 'enabled': is_available and stored.get('enabled') is True,
            'language': language_of(stored), 'updated_at': text_field(stored, 'updated_at')}


def get_preference(table: Any, sub: str, *, workspace: WorkspaceScope | None) -> dict[str, Any] | None:
    item = scoped_calls(table, workspace).get_item(Key=preference_key(sub, workspace=workspace)).get('Item')
    return item if isinstance(item, dict) else None


def put_preference(table: Any, *, sub: str, username: str, changes: Mapping[str, Any], now: datetime,
                   workspace: WorkspaceScope | None, site_url: str) -> dict[str, Any]:
    """Save ``changes`` over the stored choice (refused, 403, on a deployment that sends none) and answer the view."""
    if not available():
        raise AuthorizationError(NOT_AVAILABLE)
    stored = get_preference(table, sub, workspace=workspace) or {}
    item: dict[str, Any] = {
        **preference_key(sub, workspace=workspace), 'sub': sub, 'username': username,
        'enabled': changes.get('enabled', stored.get('enabled') is True),
        'language': changes.get('language', language_of(stored)), 'updated_at': now.isoformat(),
    }
    if site_url:
        item['site_url'] = site_url
    scoped_calls(table, workspace).put_item(Item=item)
    return preference_view(item, is_available=True)


def opted_in(table: Any, *, workspace: WorkspaceScope | None) -> Iterator[dict[str, Any]]:
    """The scope's opt-in rows that are on (at most ``MAX_CANDIDATES`` read), in sort-key order."""
    for row in iter_partition(workspace, table, 'pk', partition(workspace=workspace), sort_prefix=PREFERENCE_PREFIX,
                              max_items=MAX_CANDIDATES):
        sub = row.get('sub')
        # (the stored sub must be the one its key names: a row is never mailed to anyone else)
        if row.get('enabled') is True and isinstance(sub, str) and sub and row.get('sk') == f'{PREFERENCE_PREFIX}{sub}':
            yield row


def claim_run(table: Any, run_id: str, sub: str, *, now: datetime, workspace: WorkspaceScope | None) -> bool:
    """The run's one email to ``sub``: True when this call claimed it (no earlier claim), False when one exists."""
    try:
        scoped_calls(table, workspace).put_item(
            Item={**sent_key(run_id, sub, workspace=workspace), 'sent_at': now.isoformat(),
                  'ttl': int((now + SENT_TTL).timestamp())},
            ConditionExpression='attribute_not_exists(pk)')
    except ClientError as exc:
        if is_conditional_check_failure(exc):
            return False
        raise
    return True


def count_today(table: Any, sub: str, *, now: datetime, workspace: WorkspaceScope | None) -> bool:
    """One more of ``sub``'s emails of the UTC day in the scope: True when it fits under ``MAX_PER_DAY``."""
    try:
        scoped_calls(table, workspace).update_item(
            Key=day_key(now.strftime('%Y-%m-%d'), sub, workspace=workspace),
            UpdateExpression='ADD #count :one SET #ttl = :ttl',
            ConditionExpression='attribute_not_exists(#count) OR #count < :max',
            ExpressionAttributeNames={'#count': 'count', '#ttl': 'ttl'},
            ExpressionAttributeValues={':one': 1, ':max': MAX_PER_DAY, ':ttl': int((now + DAY_TTL).timestamp())})
    except ClientError as exc:
        if is_conditional_check_failure(exc):
            return False
        raise
    return True
