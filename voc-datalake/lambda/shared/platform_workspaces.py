"""The platform console's workspaces: create and list (docs/multi-workspace.md, "Control plane").

Platform admins only; the routes (``POST /platform/workspaces``, ``GET /platform/workspaces``) live in
lambda/api/workspaces_handler.py, which checks the caller live first (shared/platform_admin.py).

Creating a workspace is ONE DynamoDB transaction (all or nothing), every put conditional on a new key:

    SLUG#{slug}     / META              workspace_id, created_at: the slug guard (taken: 409, nothing written)
    WS#{ws}         / META              name, slug, status active, created_by, created_at, secret_status ready
    WS#{ws}         / MEMBER#{sub}      role admin, invited_by (the creator), joined_at
    USER#{sub}      / WS#{ws}           name, slug, role admin: the creator's "my workspaces" row
    WORKSPACES      / {name}#{ws}       workspace_id, name, slug, status, created_at, secret_status: the listing row
    AUDIT#WS#{ws}   / {iso}#{random}    kind workspace_created, actor, at, slug (under the audit-row guard)
    PLUGIN#{plugin} / WS#{ws}           enabled_by (the creator), enabled_at: one per plugin the deployment offers
                                        (7.40.00: every plugin starts on in a new workspace; Workspace settings
                                        turns one off; shared/workspace_plugin_settings.py)

A trial (7.71.00, ``trial`` in the body: shared/trials.py, docs/multi-workspace.md "Trial workspaces") puts the same
``trial`` map on ``META`` and the listing row, and one more audit row in the same transaction, kind ``trial_created``
(actor, at, days, expires_at, the pack asked for). The expiry's hourly tick (voc-trial-expiry) reads the listing
row's copy to find the trials that are due.

The migration into ``default`` (M2b, scripts/workspaces/migrate_copy.py ``create-default``) creates default through
``create_default``: the slug guard, ``META``, the listing row and the audit row only, status ``migrating``.

No row written here carries ``ttl`` (lib/customer-data-deletes.test.ts pins it): only ``INVITE#`` rows expire, and the
one exception, the member notice's 24 h guard ``WS#{ws}`` / ``NOTICE#{sub}`` (shared/member_notice.py; 7.92.00, for
the owner to agree), which holds only ``sent_at`` and ``ttl`` (shared/test/test_platform_workspaces.py pins it).

The listing partition ``WORKSPACES`` is sorted by the name (case-folded) and then the id, so the list is one paged
Query, never a Scan. It is a single partition read only by platform admins and written once per created
workspace, far under a partition's limits. A rename (shared/workspace_rename.py) moves the listing row to its new
sort key, stamped ``renamed_at``; a status change (the hard delete) updates it.

Nothing else is made for a new workspace (decision 19): its plugin credentials are SSM Parameter Store
SecureStrings, one per plugin, created by the first save in the workspace (shared/workspace_credentials.py),
so no secret is created here and the create cannot leave a workspace without one. ``secret_status`` is written
``ready`` on ``META`` and the listing row, and the create answers it, only because the platform API's answer and
list carry it since 6.09.00 (``GET /platform/workspaces``): nothing in the app gates on it any more, and the field
goes when the platform routes drop it.
"""
from __future__ import annotations

import secrets
import time
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError

from shared.aws import consistent_item
from shared.dynamo_paging import iter_query
from shared.exceptions import ConflictError, ValidationError
from shared.feedback_cursor import TABLE_KEY_FIELDS, decode_key_cursor, encode_key_cursor
from shared.ids import is_key_collision
from shared.indexes import WORKSPACES_LISTING_BY_ID_INDEX
from shared.logging import logger
from shared.migration_freeze import deployment_frozen
from shared.migration_mark import FaultyGuard, MalformedMark, mark_names, mark_names_without_a_guard
from shared.request_body import reject_unknown_fields, validated_text
from shared.timestamps import now_iso
from shared.trial_state import TRIAL, TRIAL_CREATED, NewTrial, parse_trial, trial_summary
from shared.workspace import ACTIVE, audit_key, audit_sort_key, is_workspace_id, text_fields, ws_key
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG, MIGRATING, RESERVED_WORKSPACE_SLUGS, WORKSPACE_SLUG
from shared.workspace_plugin_settings import plugin_key
from shared.ws_repo import STATUS_READ_ATTRIBUTES

NAME_MAX_CHARS: Final = 80
LISTING_PK: Final = 'WORKSPACES'
#: A listing row's stamp of its last rename (shared/workspace_rename.py, 7.43.00): a retention walk of the listing that
#: began before it reads the row again (jobs/retention/workspaces.py), as it does one whose ``created_at`` is later.
RENAMED_AT: Final = 'renamed_at'
WORKSPACE_CREATED: Final = 'workspace_created'
#: META's ``secret_status``, always ``ready`` since decision 19 (the module docstring): kept for the platform API.
CREDENTIALS_READY: Final = 'ready'
SLUG_TAKEN: Final = 'That slug is taken: choose another'
#: Crockford base32: 0-9 and A-Z without I, L, O and U.
_CROCKFORD: Final = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
_TIME_BITS: Final = 48
_RANDOM_BITS: Final = 80
_FRESH: Final = 'attribute_not_exists(pk)'
#: A transaction holds at most 100 items: the creation's six rows, a trial's audit row, and one per plugin of the
#: deployment.
MAX_PLUGINS_AT_CREATE: Final = 93


@dataclass(frozen=True)
class NewWorkspace:
    """A validated create request."""

    name: str
    slug: str
    #: A trial (7.71.00): its length and starter pack, or None for a workspace with no end.
    trial: NewTrial | None = None


def validated_workspace_name(value: object) -> str:
    """A workspace's name (a create's, a rename's): 1 to ``NAME_MAX_CHARS`` characters once trimmed, no control
    character; a 400 that says what to fix otherwise."""
    name = validated_text(value, 'name', NAME_MAX_CHARS, required=True)
    if any(unicodedata.category(char) == 'Cc' for char in name):
        raise ValidationError('name must not contain control characters')
    return name


def parse_new_workspace(body: Mapping[str, Any]) -> NewWorkspace:
    """``{name, slug, trial?}`` validated, or a 400 that says what to fix."""
    reject_unknown_fields(body, ('name', 'slug', 'trial'))
    name = validated_workspace_name(body.get('name'))
    slug = body.get('slug')
    if not isinstance(slug, str) or not WORKSPACE_SLUG.fullmatch(slug):
        raise ValidationError('slug must be 3 to 40 characters of a-z, 0-9 and "-", not starting or ending with "-"')
    if slug in RESERVED_WORKSPACE_SLUGS:
        raise ValidationError(f'slug "{slug}" is reserved: choose another')
    return NewWorkspace(name=name, slug=slug, trial=parse_trial(body.get('trial')))


def new_workspace_id(now_ms: int | None = None) -> str:
    """``ws_`` + a ULID: 48 bits of milliseconds then 80 random bits, as 26 Crockford base32 characters (first 0-7)."""
    millis = time.time_ns() // 1_000_000 if now_ms is None else now_ms
    value = ((millis & ((1 << _TIME_BITS) - 1)) << _RANDOM_BITS) | secrets.randbits(_RANDOM_BITS)
    return 'ws_' + ''.join(_CROCKFORD[(value >> shift) & 31] for shift in range(125, -1, -5))


def listing_sort_key(name: str, ws: str) -> str:
    """The listing row's sort key: the name case-folded, then the id (the hard delete finds the row by it,
    shared/workspace_deletes.py)."""
    return f'{name.casefold()}#{ws}'


def _put(table_name: str, item: dict[str, Any]) -> dict[str, Any]:
    return {'Put': {'TableName': table_name, 'Item': item, 'ConditionExpression': _FRESH}}


def _creation_items(table_name: str, new: NewWorkspace, ws: str, creator: str, at: str,
                    plugins: Sequence[str] = (), trial: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """The transaction's puts (see the module docstring); the slug guard is first, so a 409 reads index 0. ``trial``:
    the map of a trial (shared/trial_state.py ``new_trial``), on META and the listing row, and its audit row."""
    base = {'name': new.name, 'slug': new.slug}
    on_trial = {TRIAL: dict(trial)} if trial is not None else {}
    enabled = [{**plugin_key(plugin, ws), 'enabled_by': creator, 'enabled_at': at} for plugin in plugins]
    trial_audit = [] if trial is None else [{
        'pk': audit_key(ws), 'sk': audit_sort_key(at), 'kind': TRIAL_CREATED, 'actor': creator, 'at': at,
        'days': trial['days'], 'expires_at': trial['expires_at'], 'pack': trial['pack']}]
    return [_put(table_name, item) for item in (
        {'pk': f'SLUG#{new.slug}', 'sk': 'META', 'workspace_id': ws, 'created_at': at},
        {'pk': ws_key(ws), 'sk': 'META', **base, 'status': ACTIVE, 'created_by': creator, 'created_at': at,
         'secret_status': CREDENTIALS_READY, **on_trial},
        {'pk': ws_key(ws), 'sk': f'MEMBER#{creator}', 'role': 'admin', 'invited_by': creator, 'joined_at': at},
        {'pk': f'USER#{creator}', 'sk': f'WS#{ws}', **base, 'role': 'admin'},
        {'pk': LISTING_PK, 'sk': listing_sort_key(new.name, ws), 'workspace_id': ws, **base, 'status': ACTIVE,
         'created_at': at, 'secret_status': CREDENTIALS_READY, **on_trial},
        {'pk': audit_key(ws), 'sk': audit_sort_key(at), 'kind': WORKSPACE_CREATED, 'actor': creator, 'at': at,
         'slug': new.slug},
        *trial_audit,
        *enabled,
    )]


#: The migration into ``default`` (docs/multi-workspace.md, M2) creates default as its own actor. Who ran it is in the
#: step's own report, never on default's rows: a workspace's export copies its ``META`` and audit rows whole, and an
#: operator's account is the deployment's, not the workspace's.
MIGRATION_ACTOR: Final = 'migration'
DEFAULT_WORKSPACE_NAME: Final = 'Default'


def _default_creation_items(table_name: str, ws: str, at: str, created_at: str) -> list[dict[str, Any]]:
    """The puts that create ``default`` for the migration (M2): the slug guard first, as a workspace's create (a 409
    reads index 0), then ``META`` and the listing row with status ``migrating`` (listed in the platform console,
    entered by nobody), and its audit row. No member and no plugin: M2's member pass adds the members, M3's routes
    step default's plugins. ``created_at`` (``META``'s and the listing row's) is the deployment's first possible item
    time, before ``at``, so an erasure's day walk of default (shared/reprocess_slices.py ``first_walk_day``) starts
    before every copied item; the guard and the audit row keep ``at``, when default was made."""
    base = {'name': DEFAULT_WORKSPACE_NAME, 'slug': DEFAULT_WORKSPACE_SLUG}
    made = {'created_at': created_at, 'secret_status': CREDENTIALS_READY}
    return [_put(table_name, item) for item in (
        {'pk': f'SLUG#{DEFAULT_WORKSPACE_SLUG}', 'sk': 'META', 'workspace_id': ws, 'created_at': at},
        {'pk': ws_key(ws), 'sk': 'META', **base, 'status': MIGRATING, 'created_by': MIGRATION_ACTOR, **made},
        {'pk': LISTING_PK, 'sk': listing_sort_key(DEFAULT_WORKSPACE_NAME, ws), 'workspace_id': ws, **base,
         'status': MIGRATING, **made},
        {'pk': audit_key(ws), 'sk': audit_sort_key(at), 'kind': WORKSPACE_CREATED, 'actor': MIGRATION_ACTOR,
         'at': at, 'slug': DEFAULT_WORKSPACE_SLUG},
    )]


def create_default(table: Any, created_at: str, *, ws: str | None = None) -> str:
    """Create ``default`` for the migration in one transaction (``_default_creation_items``, ``created_at`` its
    backdated creation time) and return its id; ConflictError when the slug is taken (nothing written). ``ws``: the
    id the caller drew first, also the request's token, so botocore's retry of a create whose answer was lost succeeds
    within this call (a rerun of the M2 step draws a new id: it finds default by its slug and reuses it)."""
    ws = ws or new_workspace_id()
    _write_creation(table, ws, _default_creation_items(table.name, ws, now_iso(), created_at))
    logger.info('Default created for the migration', extra={'workspace_id': ws})
    return ws


#: What ``migrating_default`` reads: the slug guard's workspace, then that workspace's status, then under M3's freeze
#: the mark; with no default the freeze row and, under it, the mark (each a projected, strongly consistent GetItem:
#: LOCKSTEP with lib/stacks/retention-worker.ts: the guard, the status, the freeze row and the mark reads).
DEFAULT_GUARD_KEY: Final[Mapping[str, str]] = {'pk': f'SLUG#{DEFAULT_WORKSPACE_SLUG}', 'sk': 'META'}
DEFAULT_GUARD_ATTRIBUTES: Final = ('pk', 'sk', 'workspace_id')


def guard_default(table: Any) -> str | None:
    """The workspace the ``default`` slug's guard names, or None (no guard, or one naming no workspace id): one
    strongly consistent GetItem, ``DEFAULT_GUARD_ATTRIBUTES`` only (the retention worker's grant). A failed read
    raises."""
    ws = (consistent_item(table, DEFAULT_GUARD_KEY, DEFAULT_GUARD_ATTRIBUTES) or {}).get('workspace_id')
    return ws if isinstance(ws, str) and is_workspace_id(ws) else None


def _status(table: Any, ws: str) -> object:
    """Workspace ``ws``'s ``META`` status (None when there is no ``META``): one strongly consistent GetItem."""
    return (consistent_item(table, {'pk': ws_key(ws), 'sk': 'META'}, tuple(STATUS_READ_ATTRIBUTES)) or {}).get('status')


def migrating_default(table: Any) -> str | None:
    """The migration's ``default`` while its rows are copies of the deployment's (docs/multi-workspace.md, addition
    1): the workspace the ``default`` slug's guard names, while its ``META`` reads ``migrating`` (only
    ``create_default`` writes that status), or, once M3's mark names it as where the deployment moved
    (shared/migration_mark.py, M3-4: default is ``active`` from then on), still that workspace while M3's freeze row
    stands (shared/migration_freeze.py), from the mark to the opening of writes; else None. A deployment erasure that
    stays the deployment's (by name, a whole source) reaches those copies too: M2's window, built in 7.345.00,
    extended past the mark to the opening of writes (7.460.00; the lead's 05:12 decision (a)). It ends there because
    from then on default's partitions also hold its own new data, which a deployment-scope erasure must never reach
    (D8): a deployment-scope erasure that runs after writes open, whenever it was queued (one queued under the freeze
    included), is refused, named, at its run (7.461.00: jobs/retention/handler.py ``DeploymentMoved``, through
    shared/migration_mark.py ``deployment_moved``), and default's own erasure reaches the deployment's old keys (the
    design's other direction: jobs/retention/handler.py ``_as_the_deployment``, 7.469.00). Under the freeze, a mark
    row that names no workspace id, or names another workspace than the guard's, raises (shared/migration_mark.py
    ``MalformedMark``, 7.476.00 and 7.483.00): M3 marks the guard's default only, so such a row is a fault, never
    read as no mark, which would miss default's copies. Without the freeze the mark is not read. With no default (no
    guard row, or one naming no workspace) the guard and then the freeze are read (two reads), and under the freeze the
    mark too: under the freeze it raises ``FaultyGuard``, with a mark or not (7.496.00: M3's freeze stands only once
    M2 made default, and nothing removes or rewrites the guard, so it is a fault; the commit review on b07934dd6), and
    ``GuardAndMarkFaulty`` for a malformed mark (the double fault: its text names both rows); with no freeze, no
    default. Two to four strongly consistent GetItems; a failed read raises (never read as no default)."""
    holder = guard_default(table)
    if holder is None:
        # no default to reach, unless the freeze stands: it stands only once M2 made default (M3's, before or after
        # the mark), and nothing removes or rewrites the guard (the hard delete keeps it with its id), so a guard row
        # naming no workspace, or none at all, under it is a fault (voc-lead's F-1 (a)): stop the erasure, never miss
        # default's copies. The freeze is read only now; the mark only to name the double fault
        if deployment_frozen(table):
            mark_names_without_a_guard(table)   # GuardAndMarkFaulty for a malformed mark
            raise FaultyGuard('the slug guard names no workspace under the cut-over freeze')
        return None
    status = _status(table, holder)
    if status == MIGRATING:
        return holder
    # under the freeze only, and strictly: a faulty mark raises (fails closed), never reaches nothing
    if not deployment_frozen(table):
        return None
    return holder if marks_the_default(table, holder) else None


def marks_the_default(table: Any, default: str) -> bool:
    """Whether M3's mark names ``default`` (the slug guard's): no mark, False; a malformed one, or one naming another
    workspace, ``MalformedMark`` (7.476.00, 7.483.00: M3 marks the guard's default only, so either is a fault, never
    read as no mark, which would let an erasure miss default's copies). The one home of that rule, for
    ``migrating_default`` and the retention worker's reverse reach (jobs/retention/handler.py ``_as_the_deployment``).
    One strongly consistent GetItem; a failed read raises."""
    marked = mark_names(table)
    if marked is not None and marked != default:
        raise MalformedMark('the mark names no default the slug guard holds')
    return marked == default


def active_default(table: Any) -> str | None:
    """The workspace holding the ``default`` slug once it is ``active`` (7.475.00), else None (no such workspace, or
    one still migrating: the deployment's jobs reach its copies then). The holder may be a workspace made before
    7.110.00 that took the slug, not the migration's (``is_migrations_default`` tells them apart). The same two
    strongly consistent GetItems as ``migrating_default``'s first two; a failed read raises."""
    holder, status = _default_holder(table)
    return holder if status == ACTIVE else None


def _default_holder(table: Any) -> tuple[str | None, object]:
    """The ``default`` slug's guard's workspace and its ``META`` status, or ``(None, None)`` with no valid guard."""
    ws = guard_default(table)
    if ws is None:
        return None, None
    return ws, _status(table, ws)


#: M2's run records in voc-aggregates, and the create-default step's (LOCKSTEP with scripts/workspaces/migrate_copy.py
#: ``MIGRATION_RUNS_PARTITION``, ``CREATE_DEFAULT`` and ``CREATED``: test_default_whole_source_erasure.py).
MIGRATION_RUNS_PARTITION: Final = 'MIGRATION#runs'
CREATE_DEFAULT_STEP: Final = 'create-default'
CREATED_OUTCOME: Final = 'created'


def is_migrations_default(aggregates: Any, ws: str) -> bool:
    """Whether ``ws`` is the workspace M2's create-default step made (7.475.00): its run record in voc-aggregates
    (``MIGRATION#runs``, step ``create-default``, outcome ``created``, ``workspace_id``) names it. A workspace an admin
    made, one that took the ``default`` slug before 7.110.00 included, never has one. The partition holds one row per
    applied M2 step; read strongly consistent, every page, the rows filtered (a failed read raises). A create whose
    record could not be written (its report says ``run_recorded: false``) reads as not the migration's: fail closed."""
    rows = iter_query(aggregates, {
        'KeyConditionExpression': Key('pk').eq(MIGRATION_RUNS_PARTITION),
        'FilterExpression': Attr('step').eq(CREATE_DEFAULT_STEP) & Attr('outcome').eq(CREATED_OUTCOME),
        'ProjectionExpression': 'workspace_id',
        'ConsistentRead': True,
    })
    return any(row.get('workspace_id') == ws for row in rows)


def _write_creation(table: Any, ws: str, items: list[dict[str, Any]]) -> None:
    """A creation's one transaction, its token the workspace's id; ConflictError when its slug guard (index 0) is
    taken. The token makes botocore's retry of a create whose answer was lost succeed (DynamoDB keeps it idempotent
    for 10 minutes) instead of failing its own slug guard as a false 409."""
    try:
        table.meta.client.transact_write_items(TransactItems=items, ClientRequestToken=ws)
    except ClientError as exc:
        if is_key_collision(exc, put_index=0):
            raise ConflictError(SLUG_TAKEN) from exc
        raise


def create_workspace(table: Any, new: NewWorkspace, creator: str, plugins: Sequence[str] = (), *,
                     ws: str | None = None, trial: Mapping[str, Any] | None = None) -> str:
    """Write the new workspace in one transaction, every plugin of ``plugins`` (the deployment's) on, and return its
    id (``ws`` when the caller drew it first); 409 when the slug is taken. ``trial``: a
    trial's map (shared/trial_state.py ``new_trial``)."""
    if len(plugins) > MAX_PLUGINS_AT_CREATE:
        raise ValueError(f'at most {MAX_PLUGINS_AT_CREATE} plugins fit in the creation transaction')
    ws = ws or new_workspace_id()
    _write_creation(table, ws, _creation_items(table.name, new, ws, creator, now_iso(), plugins, trial))
    logger.info('Workspace created', extra={'workspace_id': ws, 'trial': trial is not None})
    return ws


def listing_ids_by_id_page(table: Any, *, limit: int | None, start: Mapping[str, Any] | None,
                           created_since: str | None = None) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """(8.00.00, W7b) One page of the listing in workspace-id order (its index ``gsi1-listing-by-id``: the listing
    row's ``workspace_id``, which a rename keeps, so a rename never moves a workspace across a walk's cursor), for a
    job that walks every workspace (voc-retention): its rows (``workspace_id``, ``created_at``), and the key the next
    page starts from (None at the end); ``limit`` None: a page of up to 1 MB read. ``created_since``: only the rows
    created from then (a re-walk pass, which pages by DynamoDB's own read limit, the filter applied after it). An index
    is read eventually consistent: a workspace created in the moment before a page is read may be on the next pass."""
    request: dict[str, Any] = {
        'IndexName': WORKSPACES_LISTING_BY_ID_INDEX, 'KeyConditionExpression': '#pk = :pk',
        'ProjectionExpression': '#pk, #sk, #ws, #created',
        'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#ws': 'workspace_id', '#created': 'created_at'},
        'ExpressionAttributeValues': {':pk': LISTING_PK},
    }
    if limit is not None:
        request['Limit'] = limit
    if created_since is not None:
        request['FilterExpression'] = '#created >= :since'
        request['ExpressionAttributeValues'][':since'] = created_since
    if start:
        request['ExclusiveStartKey'] = dict(start)
    response = table.query(**request)
    last = response.get('LastEvaluatedKey')
    return [dict(row) for row in response.get('Items', [])], dict(last) if isinstance(last, Mapping) and last else None


#: The key a page of ``listing_ids_by_id_page`` resumes from names the index's sort key too (a walk's cursor from
#: before 8.00.00 W7b, the listing's own, does not).
LISTING_BY_ID_KEY: Final = ('pk', 'sk', 'workspace_id')


def list_workspaces(table: Any, *, limit: int, cursor: str | None) -> tuple[list[dict[str, Any]], str | None]:
    """One page of every workspace ``[{id, name, slug, status, created_at, secret_status, trial}]`` by name, and the next
    page's cursor (``trial``: the listing row's copy, shared/trial_state.py ``trial_summary``; None for no trial).

    One Query of the listing partition (never a Scan). ``ValueError`` for a cursor that did not come from it. A
    row whose id is not well formed is left out and counted in the log.
    """
    request: dict[str, Any] = {
        'KeyConditionExpression': 'pk = :pk',
        'ExpressionAttributeValues': {':pk': LISTING_PK},
        'Limit': limit,
        # A workspace created a moment ago is listed at once.
        'ConsistentRead': True,
    }
    if cursor:
        request['ExclusiveStartKey'] = decode_key_cursor(cursor, TABLE_KEY_FIELDS, ('pk', LISTING_PK))
    response = table.query(**request)
    workspaces = []
    for row in response.get('Items', []):
        ws, name, slug, status, created_at, secret_status = text_fields(
            row, 'workspace_id', 'name', 'slug', 'status', 'created_at', 'secret_status')
        if is_workspace_id(ws):
            workspaces.append({'id': ws, 'name': name, 'slug': slug, 'status': status, 'created_at': created_at,
                               'secret_status': secret_status, 'trial': trial_summary(row.get(TRIAL))})
    if left_out := len(response.get('Items', [])) - len(workspaces):
        logger.warning('Left out malformed workspace listing rows', extra={'count': left_out})
    last = response.get('LastEvaluatedKey')
    sk = last.get('sk') if isinstance(last, Mapping) else None
    return workspaces, encode_key_cursor({'pk': LISTING_PK, 'sk': sk}) if isinstance(sk, str) and sk else None
