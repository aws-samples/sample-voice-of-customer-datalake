"""Morning-brief rows in the aggregates table (shared by the settings API and the worker).

Keys (docs/briefing.md):

- ``BRIEF#{sub}`` / ``{local day}`` — one personal brief per user per day: the cards,
  the headline, ``status`` (``pending | ready | failed``), ``card_state`` (``{card_id:
  seen | dismissed | acted}``, kept across a same-day refresh because card ids are
  stable for the same fact on the same day) and ``feedback_marker``.
- ``BRIEFORG#{scope_hash}`` / ``{UTC day}`` — the org layer of one scope group (users
  with identical category + source access), built once per group per day.
- ``BRIEFSUB`` / ``USER#{sub}`` — the subscriber index the dispatcher reads; only
  users with the scheduled brief ON have a row, so an idle deployment reads nothing.
- ``BRIEFCITE#{feedback_id}`` / ``{brief pk}#{brief sk}`` (8.00.00) — the citation index: one row per review a
  brief row cites, so an erasure finds the rows citing a review by Query (shared/briefing_citations.py; docs/briefing.md
  "Erasure"); a workspace's are its one ``WS#{ws}#BRIEFCITE`` partition.
- ``BRIEFINDEX`` / ``CITATIONS`` (8.00.00) — voc-retention's backfill of the index for the rows written before it
  (jobs/retention/brief_backfill.py): where its walk is, and whether it is done.

Those are the deployment's rows (a request that names no workspace, a deployment before its migration). A workspace's
brief is its own (8.00.00, 3h-S10): one partition, ``WS#{ws}#BRIEF`` (``brief_partition``), holding its members'
briefs ``USER#{sub}#{local day}``, its scope groups' org layers ``ORG#{scope_hash}#{UTC day}``, its subscriber index
``SUB#{sub}`` and its members' preferences ``PREF#{sub}`` (shared/briefing_prefs.py). A person in two workspaces has
one brief, one set of preferences and one subscription in each, and the hard delete removes the partition whole
(jobs/workspace_delete/sweeps.py). Every call on a workspace's rows goes through the workspace's own view
(shared/ingest_tables.py ``scoped_calls``, shared/scoped_query.py ``query_partition``), which refuses any other key.
A brief row also carries its ``day`` (in a workspace the sort key holds more than the day).
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any, Final

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.brief_cards import CODE_TITLE_FIELD
from shared.category_access import CategoryScope
from shared.dynamo_values import as_count, plain, text_field
from shared.erasure_mark import ERASED_MARK_FIELD
from shared.exceptions import NotFoundError, ValidationError
from shared.ingest_tables import scoped_calls
from shared.memory_policy import parse_datetime
from shared.metric_keys import DAILY_TOTAL_PK, metric_partition
from shared.request_body import reject_unknown_fields
from shared.scoped_query import SortRange, query_partition
from shared.timestamps import ISO_DAY_RE
from shared.update_expressions import set_clause
from shared.ws_repo import USER_PARTITION_PREFIX, WorkspaceScope

BRIEF_PK_PREFIX: Final = 'BRIEF#'
ORG_PK_PREFIX: Final = 'BRIEFORG#'
SUBSCRIBERS_PK: Final = 'BRIEFSUB'
SUBSCRIBER_SK_PREFIX: Final = USER_PARTITION_PREFIX
#: The partition of voc-retention's backfill row of the citation index (module docstring).
INDEX_PK: Final = 'BRIEFINDEX'
#: A workspace's one brief partition (``WS#{ws}#BRIEF``) and the sort-key prefixes of its four kinds of row.
WORKSPACE_PART: Final = 'BRIEF'
READER_SK_PREFIX: Final = USER_PARTITION_PREFIX
ORG_SK_PREFIX: Final = 'ORG#'
WORKSPACE_SUBSCRIBER_SK_PREFIX: Final = 'SUB#'
PREFERENCES_SK_PREFIX: Final = 'PREF#'
#: The brief's env contract, read by the settings API (subscriptions) and the worker (mail, recipients).
TOPIC_ENV: Final = 'BRIEFING_TOPIC_ARN'
USER_POOL_ENV: Final = 'USER_POOL_ID'

STATUS_PENDING: Final = 'pending'
STATUS_READY: Final = 'ready'
STATUS_FAILED: Final = 'failed'
STATUSES: Final = (STATUS_PENDING, STATUS_READY, STATUS_FAILED)

CARD_STATES: Final = ('seen', 'dismissed', 'acted')
MAX_CARD_STATE_CHANGES: Final = 50
#: No new reviews and a brief younger than this: a refresh answers "up to date".
DEBOUNCE: Final = timedelta(minutes=15)
#: A pending build older than this is dead (the worker failed without saying so).
PENDING_TIMEOUT: Final = timedelta(minutes=15)

#: The mark an erasure leaves on a row whose words it cleared (shared/brief_redaction.py ``MARK_FIELD``; its one
#: spelling: shared/erasure_mark.py).
ERASED_FIELD: Final = ERASED_MARK_FIELD

_CARD_ID_RE: Final = re.compile(r'^[a-z][a-z0-9_]{0,40}_[0-9a-f]{16}\Z')


def brief_partition(workspace: WorkspaceScope) -> str:
    """``WS#{ws}#BRIEF``: every brief row of the workspace (module docstring)."""
    return workspace.key(WORKSPACE_PART)


def brief_key(sub: str, day: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """``sub``'s brief of ``day``: the deployment's ``BRIEF#{sub}`` / day, or the workspace's ``USER#{sub}#{day}``."""
    if workspace is None:
        return {'pk': f'{BRIEF_PK_PREFIX}{sub}', 'sk': day}
    return {'pk': brief_partition(workspace), 'sk': f'{READER_SK_PREFIX}{sub}#{day}'}


def org_key(scope_hash: str, day: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """A scope group's org layer of ``day``, in the deployment's or the workspace's rows."""
    if workspace is None:
        return {'pk': f'{ORG_PK_PREFIX}{scope_hash}', 'sk': day}
    return {'pk': brief_partition(workspace), 'sk': f'{ORG_SK_PREFIX}{scope_hash}#{day}'}


def trending_title(label: str, current: object) -> str:
    """A trending topic card's code-written title (briefing/providers.py ``trending_cards``); an erasure puts it back
    when it clears a row's model words and the card stored no code title (shared/brief_redaction.py)."""
    return f'{label} is trending: {current} reviews this week'


def subscriber_key(sub: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    """``sub``'s row of the subscriber index the dispatcher reads (the deployment's, or the workspace's)."""
    if workspace is None:
        return {'pk': SUBSCRIBERS_PK, 'sk': f'{SUBSCRIBER_SK_PREFIX}{sub}'}
    return {'pk': brief_partition(workspace), 'sk': f'{WORKSPACE_SUBSCRIBER_SK_PREFIX}{sub}'}


def subscriber_query(workspace: WorkspaceScope | None) -> tuple[str, str | None]:
    """The subscriber index's partition and its rows' sort-key prefix (None: the whole partition)."""
    if workspace is None:
        return SUBSCRIBERS_PK, None
    return brief_partition(workspace), WORKSPACE_SUBSCRIBER_SK_PREFIX


def scope_hash(scope: CategoryScope) -> str:
    """Stable id of a scope group: users whose category AND source access are identical."""
    canonical = json.dumps(scope.to_dict(), sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:24]


def feedback_marker(aggregates_table: Any, now: datetime, *, workspace: WorkspaceScope | None) -> str:
    """``{UTC day}:{reviews processed that day}`` — changes whenever a review lands (in ``workspace``: its own count)."""
    day = now.astimezone(UTC).strftime('%Y-%m-%d')
    key = {'pk': metric_partition(workspace, DAILY_TOTAL_PK), 'sk': day}
    item = scoped_calls(aggregates_table, workspace).get_item(Key=key).get('Item') or {}
    return f'{day}:{as_count(item.get("count"))}'


def latest_brief(aggregates_table: Any, sub: str, *, workspace: WorkspaceScope | None) -> dict | None:
    """The newest personal brief row of ``sub`` (any day) in the deployment's or the workspace's rows, or None."""
    if workspace is None:
        page = aggregates_table.query(
            KeyConditionExpression=Key('pk').eq(f'{BRIEF_PK_PREFIX}{sub}'),
            ScanIndexForward=False, Limit=1,
        )
    else:
        page = query_partition(workspace, aggregates_table, 'pk', brief_partition(workspace),
                               sort=SortRange('sk', 'begins_with', f'{READER_SK_PREFIX}{sub}#'),
                               ScanIndexForward=False, Limit=1)
    items = page.get('Items') or []
    return items[0] if items and isinstance(items[0], dict) else None


def previous_org_row(aggregates_table: Any, scope_hash_value: str, before_day: str, *,
                     workspace: WorkspaceScope | None) -> dict | None:
    """The scope group's newest org layer of a UTC day before ``before_day`` (projected to ``generated_at``), or
    None: the deployment's ``BRIEFORG#{hash}`` partition, or the workspace's ``ORG#{hash}#…`` rows."""
    if workspace is None:
        page = aggregates_table.query(
            KeyConditionExpression=Key('pk').eq(f'{ORG_PK_PREFIX}{scope_hash_value}') & Key('sk').lt(before_day),
            ScanIndexForward=False, Limit=1, ProjectionExpression='generated_at',
        )
        rows = page.get('Items') or []
    else:
        prefix = f'{ORG_SK_PREFIX}{scope_hash_value}#'
        # BETWEEN is inclusive: the day itself may come back first, so two rows are read and it is left out.
        page = query_partition(workspace, aggregates_table, 'pk', brief_partition(workspace),
                               sort=SortRange('sk', 'between', prefix, f'{prefix}{before_day}'),
                               ScanIndexForward=False, Limit=2, ProjectionExpression='sk, generated_at')
        rows = [row for row in page.get('Items') or [] if str(row.get('sk')) < f'{prefix}{before_day}']
    return rows[0] if rows and isinstance(rows[0], dict) else None


def effective_status(item: Mapping[str, Any], now: datetime) -> str:
    """The stored status, with a pending build past ``PENDING_TIMEOUT`` read as failed."""
    status = item.get('status')
    if status == STATUS_PENDING:
        requested = parse_datetime(item.get('requested_at'))
        if requested is None or now - requested > PENDING_TIMEOUT:
            return STATUS_FAILED
    return str(status) if status in STATUSES else STATUS_FAILED


def _card_states(item: Mapping[str, Any]) -> dict[str, str]:
    raw = item.get('card_state')
    if not isinstance(raw, Mapping):
        return {}
    return {str(k): str(v) for k, v in raw.items() if v in CARD_STATES}


def brief_view(item: Mapping[str, Any] | None, now: datetime) -> dict[str, Any]:
    """The ``GET /settings/my-briefing/brief`` body (``status: 'none'`` before the first brief)."""
    if not isinstance(item, Mapping):
        return {'status': 'none', 'day': None, 'generated_at': None, 'requested_at': None,
                'headline': '', 'summary': '', 'language': None, 'cards': [], 'card_state': {}}
    # The stored code title is the erasure's (shared/brief_redaction.py), not the reader's.
    cards = [{name: value for name, value in plain(card).items() if name != CODE_TITLE_FIELD}
             for card in item.get('cards') or [] if isinstance(card, Mapping)]
    return {
        'status': effective_status(item, now),
        'day': text_field(item, 'day') or text_field(item, 'sk'),
        'generated_at': text_field(item, 'generated_at'),
        'requested_at': text_field(item, 'requested_at'),
        'headline': text_field(item, 'headline') or '',
        'summary': text_field(item, 'summary') or '',
        'language': text_field(item, 'language'),
        'cards': cards,
        'card_state': _card_states(item),
    }


def settings_marker(settings: Mapping[str, Any]) -> str:
    """Fingerprint of the preferences that change a brief's WORDS (language, custom instructions).

    Stored on every built brief, so a Refresh after the reader changed either rebuilds instead of
    answering ``up_to_date`` with a brief written for the old settings.
    """
    canonical = json.dumps({'language': settings.get('language'), 'instructions': settings.get('instructions') or ''},
                           sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:16]


def is_up_to_date(item: Mapping[str, Any] | None, marker: str, now: datetime, settings: str | None = None) -> bool:
    """A ready brief younger than ``DEBOUNCE``, with no review processed since it was built and (when
    ``settings`` is given) built for the reader's current ``settings_marker``."""
    if not isinstance(item, Mapping) or item.get('status') != STATUS_READY or ERASED_FIELD in item:
        return False  # (an erasure cleared its words: shared/brief_redaction.py; a Refresh writes them again)
    if settings is not None and item.get('settings_marker') != settings:
        return False
    generated = parse_datetime(item.get('generated_at'))
    return generated is not None and now - generated < DEBOUNCE and item.get('feedback_marker') == marker


def is_building(item: Mapping[str, Any] | None, now: datetime) -> bool:
    return isinstance(item, Mapping) and effective_status(item, now) == STATUS_PENDING


def mark_pending(aggregates_table: Any, sub: str, day: str, now: datetime, *,
                 workspace: WorkspaceScope | None) -> dict:
    """Flag the brief of ``day`` as being rebuilt and return the row; its cards stay readable meanwhile."""
    response = scoped_calls(aggregates_table, workspace).update_item(
        Key=brief_key(sub, day, workspace=workspace),
        UpdateExpression='SET #status = :pending, requested_at = :now, #day = :day, '
                         'card_state = if_not_exists(card_state, :empty)',
        ExpressionAttributeNames={'#status': 'status', '#day': 'day'},
        ExpressionAttributeValues={':pending': STATUS_PENDING, ':now': now.isoformat(), ':day': day, ':empty': {}},
        ReturnValues='ALL_NEW',
    )
    return response.get('Attributes') or {}


def mark_failed(aggregates_table: Any, sub: str, day: str, now: datetime, *,
                workspace: WorkspaceScope | None) -> None:
    """The build could not run (or crashed): readers stop waiting for it."""
    scoped_calls(aggregates_table, workspace).update_item(
        Key=brief_key(sub, day, workspace=workspace),
        UpdateExpression='SET #status = :failed, failed_at = :now, #day = :day',
        ExpressionAttributeNames={'#status': 'status', '#day': 'day'},
        ExpressionAttributeValues={':failed': STATUS_FAILED, ':now': now.isoformat(), ':day': day},
    )


def validate_card_states(body: Mapping[str, Any]) -> tuple[str, dict[str, str]]:
    """``(day, {card_id: state})`` from ``{day, states}``; 400 on anything else."""
    reject_unknown_fields(body, ('day', 'states'))
    day = body.get('day')
    if not isinstance(day, str) or not ISO_DAY_RE.match(day):
        raise ValidationError('day must be YYYY-MM-DD')
    states = body.get('states')
    if not isinstance(states, Mapping) or not states:
        raise ValidationError('states must be a non-empty object of card id to state')
    if len(states) > MAX_CARD_STATE_CHANGES:
        raise ValidationError(f'At most {MAX_CARD_STATE_CHANGES} cards per call')
    for card, state in states.items():
        if not isinstance(card, str) or not _CARD_ID_RE.match(card):
            raise ValidationError('states has an invalid card id')
        if state not in CARD_STATES:
            raise ValidationError(f"state must be one of: {', '.join(CARD_STATES)}")
    return day, {str(k): str(v) for k, v in states.items()}


def set_card_states(aggregates_table: Any, sub: str, day: str, states: Mapping[str, str], *,
                    workspace: WorkspaceScope | None) -> dict[str, str]:
    """Record the caller's card states on their own brief of ``day`` (in ``workspace``); 404 when there is none."""
    sets, names, values = set_clause(states, path='card_state.', name='#c', value=':s')
    try:
        response = scoped_calls(aggregates_table, workspace).update_item(
            Key=brief_key(sub, day, workspace=workspace), UpdateExpression=f'SET {sets}',
            ConditionExpression='attribute_exists(card_state)',
            ExpressionAttributeNames=names, ExpressionAttributeValues=values,
            ReturnValues='ALL_NEW',
        )
    except ClientError as exc:
        if is_conditional_check_failure(exc):
            raise NotFoundError('No brief for that day') from exc
        raise
    return _card_states(response.get('Attributes') or {})
