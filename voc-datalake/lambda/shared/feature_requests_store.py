"""Requests and their supports on the feedback boards, in voc-feature-requests (docs/feature-requests.md).

``FR#{id}`` / ``META`` is the request (its board in ``board_id``: absent = the seeded board, so
requests filed before boards read as the Sales board's; its board-field values in ``fields``);
``FR#{id}`` / ``SUP#{id}`` one support (a +1, its field values as top-level attributes, the
shape from before boards). Creating a request writes META, the reporter's own support
(``is_reporter``) and the board's ``request_count`` in one transaction. ``totals`` on META are
RECOMPUTED from the support rows (the keys per board template, ``TEMPLATE_TOTALS``) after every
change and written with a ``version`` condition, retried once on a conflict.

**A workspace's requests** (``workspace``): every key and the listing partition under ``WS#{ws}#``
(shared/scoped_keys.py ``scoped_pk``: ``WS#{ws}#FR#{id}``, gsi1 ``WS#{ws}#FRS``), its board the workspace's
(shared/feature_boards_store.py); the deployment's, ``workspace=None``, are as they were.
"""
from __future__ import annotations

import hashlib
import hmac
import random
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import (
    CONDITION_FAILED,
    TRANSACTION_CONFLICT,
    cancellation_codes,
    cancelled_by_condition,
    is_conditional_check_failure,
)
from shared.deployment_digest import keyed_digest
from shared.dynamo_paging import count_query, query_all
from shared.dynamo_values import as_count
from shared.engagement_common import (
    ID_HEX_BYTES,
    conditional_write,
    new_id,
    now_iso,
    optional_text,
    public_fields,
    required_text,
    update_existing,
)
from shared.exceptions import ConflictError, NotFoundError
from shared.feature_board_fields import SUPPORT_FIELD_KEYS, TEMPLATE_TOTALS, template_of
from shared.feature_boards_store import BOARD_NOT_FOUND, SEEDED_BOARD_ID, board_key
from shared.indexes import FEATURE_REQUESTS_LISTING_INDEX
from shared.scoped_keys import scoped_pk
from shared.ws_repo import WorkspaceScope

REQUEST_PREFIX: Final = 'fr'
SUPPORT_PREFIX: Final = 'sup'
REQUESTS_PARTITION: Final = 'FRS'
MAX_TITLE: Final = 160
MAX_DESCRIPTION: Final = 4000
MAX_NAME: Final = 160
MAX_REQUESTS_LISTED: Final = 1000
MAX_SUPPORTS: Final = 2000
# ``FR#{id}`` / ``ENRICH#{enriched_at}#{sha}``: one kept enrichment result (shared/feature_requests_enrich.py).
ENRICHMENT_VERSION_SK_PREFIX: Final = 'ENRICH#'
REQUEST_NOT_FOUND: Final = 'Feature request not found'
SUPPORT_NOT_FOUND: Final = 'Support not found'
ALREADY_SUPPORTED: Final = 'already_supported'
#: Set on a request's META (the time) while its delete runs (7.508.00, B4c): a new +1 is refused from then on, so none lands after
#: the delete read the +1s it deletes and outlives the request unlisted (a workspace's own erasure walks the listing).
DELETING: Final = 'delete_started_at'
#: ``put_beside_request``'s and ``update_meta_beside``'s answers.
WRITTEN: Final = 'written'
ALREADY_THERE: Final = 'already_there'
REQUEST_GONE: Final = 'request_gone'
#: How many times a write that met a transaction on a request's META is tried: a +1's or a kept enrichment's
#: transaction holds the META (its check), so a plain write of it then fails with ``TransactionConflictException`` and
#: another such transaction is cancelled with ``TransactionConflict``; botocore retries neither.
CONFLICT_TRIES: Final = 3
_TRANSACTION_CONFLICT_ERROR: Final = 'TransactionConflictException'
#: How many reads a delete makes of the request's rows before it gives up (each one after the deletes of the last): a
#: re-key that moved a +1 between a read and its deletes left a new row, which the next read takes.
MAX_DELETE_PASSES: Final = 5


def _pause(attempt: int) -> None:
    """A short, jittered wait before the next try of a write that met a transaction (a test patches it out)."""
    time.sleep(random.uniform(0.02, 0.06) * (attempt + 1))  # noqa: S311 (a jitter, not a secret)


def _retry_conflict[T](write: Callable[[], T], conflicted: Callable[[ClientError], bool]) -> T:
    """Run ``write``, again after ``_pause`` while it fails with an error ``conflicted`` names, at most
    ``CONFLICT_TRIES`` times; any other error (a failed condition included: never retried), and the last conflict, is
    raised."""
    for attempt in range(CONFLICT_TRIES):
        try:
            return write()
        except ClientError as error:
            if not conflicted(error) or attempt + 1 == CONFLICT_TRIES:
                raise
            _pause(attempt)
    raise RuntimeError('unreachable: the last try returns or raises')


def _met_a_transaction(error: ClientError) -> bool:
    return error.response.get('Error', {}).get('Code') == _TRANSACTION_CONFLICT_ERROR


def _cancelled_by_conflict(error: ClientError) -> bool:
    """A transaction cancelled by another write of one of its items, none of its conditions failing."""
    codes = cancellation_codes(error)
    return TRANSACTION_CONFLICT in codes and CONDITION_FAILED not in codes


def write_meta[T](write: Callable[[], T]) -> T:
    """Run one write of a request's META (``write``), again when it met a transaction holding the META (a +1's or a
    kept enrichment's check, ``put_beside_request``): ``_retry_conflict``. Every writer of a META goes through it."""
    return _retry_conflict(write, _met_a_transaction)
# Bookkeeping, not request content: the row version and the enrichment backfill's lease.
_HIDDEN: Final = frozenset({'version', 'enrich_queued_at', DELETING})
# Set on a +1 an erasure re-keyed without its email (jobs/retention/boards_rekey.py): it still counts once.
DEIDENTIFIED_FIELD: Final = 'deidentified_at'


def request_pk(request_id: str, *, workspace: WorkspaceScope | None = None) -> str:
    """A request's partition in its scope (``FR#{id}``, under ``WS#{ws}#`` in a workspace)."""
    return scoped_pk(workspace, f'FR#{request_id}')


def requests_partition(*, workspace: WorkspaceScope | None = None) -> str:
    """The requests' listing partition (gsi1pk) of a scope."""
    return scoped_pk(workspace, REQUESTS_PARTITION)


def request_key(request_id: str, *, workspace: WorkspaceScope | None = None) -> dict[str, str]:
    return {'pk': request_pk(request_id, workspace=workspace), 'sk': 'META'}


def support_key(request_id: str, support_id: str, *, workspace: WorkspaceScope | None = None) -> dict[str, str]:
    return {'pk': request_pk(request_id, workspace=workspace), 'sk': f'SUP#{support_id}'}


def supporters_of(request: Mapping[str, Any]) -> int:
    """The request's ``totals.supporters`` (a DynamoDB number reads as a Decimal), 0 when absent."""
    totals = request.get('totals')
    return as_count(totals.get('supporters')) if isinstance(totals, Mapping) else 0


def board_id_of(request: Mapping[str, Any]) -> str:
    board_id = request.get('board_id')
    return board_id if isinstance(board_id, str) and board_id else SEEDED_BOARD_ID


def empty_totals(template: str) -> dict[str, Any]:
    return {key: (None if key == 'avg_rating' else 0) for key in TEMPLATE_TOTALS[template_of(template)]}


def request_view(item: Mapping[str, Any], template: str) -> dict[str, Any]:
    view = public_fields(item, _HIDDEN)
    keys = TEMPLATE_TOTALS[template_of(template)]
    raw = view.get('totals')
    stored: dict[str, Any] = raw if isinstance(raw, dict) else {}
    view['totals'] = {**empty_totals(template), **{key: stored[key] for key in keys if key in stored}}
    view['board_id'] = board_id_of(item)
    view['fields'] = view['fields'] if isinstance(view.get('fields'), dict) else {}
    return view


def support_view(item: Mapping[str, Any]) -> dict[str, Any]:
    view = public_fields(item, frozenset())
    view['fields'] = {key: view[key] for key in SUPPORT_FIELD_KEYS if key in view}
    return view


def request_text(body: Mapping[str, Any], *, partial: bool, description_required: bool) -> dict[str, Any]:
    """Title (≤ 160, required) and description (≤ 4000, required when ``description_required``, the
    board template's rule in ``shared.feature_board_fields``): on every board."""
    fields: dict[str, Any] = {}
    if not partial or 'title' in body:
        fields['title'] = required_text(body, 'title', MAX_TITLE)
    if not partial or 'description' in body:
        read = required_text if description_required else optional_text
        fields['description'] = read(body, 'description', MAX_DESCRIPTION) or ''
    return fields


def poster_name(body: Mapping[str, Any]) -> str:
    return optional_text(body, 'name', MAX_NAME) or ''


# ── Reads ─────────────────────────────────────────────────────────────────────

def get_request(table: Any, request_id: str, *, workspace: WorkspaceScope | None = None) -> dict[str, Any] | None:
    item = table.get_item(Key=request_key(request_id, workspace=workspace), ConsistentRead=True).get('Item')
    return item if isinstance(item, dict) else None


def require_request(table: Any, request_id: str, *, workspace: WorkspaceScope | None = None) -> dict[str, Any]:
    item = get_request(table, request_id, workspace=workspace)
    if item is None:
        raise NotFoundError(REQUEST_NOT_FOUND)
    return item


def supports_of(table: Any, request_id: str, *, workspace: WorkspaceScope | None = None) -> list[dict[str, Any]]:
    """The request's supports, oldest first."""
    rows = query_all(table, {
        'KeyConditionExpression': 'pk = :pk AND begins_with(sk, :s)',
        'ExpressionAttributeValues': {':pk': request_pk(request_id, workspace=workspace), ':s': 'SUP#'},
        'ConsistentRead': True,
    }, max_items=MAX_SUPPORTS)
    return sorted(rows, key=lambda row: str(row.get('created_at', '')))


def list_requests(table: Any, *, workspace: WorkspaceScope | None = None) -> list[dict[str, Any]]:
    """Every request of every board of the scope, newest first (``gsi1``)."""
    return query_all(table, {
        'IndexName': FEATURE_REQUESTS_LISTING_INDEX, 'KeyConditionExpression': 'gsi1pk = :p',
        'ExpressionAttributeValues': {':p': requests_partition(workspace=workspace)}, 'ScanIndexForward': False,
    }, max_items=MAX_REQUESTS_LISTED)


def requests_of_board(table: Any, board_id: str, *, workspace: WorkspaceScope | None = None) -> list[dict[str, Any]]:
    """The board's requests, newest first (at most ``MAX_REQUESTS_LISTED`` OF THIS BOARD)."""
    return board_requests(table, board_id, limit=MAX_REQUESTS_LISTED, newest_first=True, workspace=workspace)


def _board_requests_query(board_id: str, workspace: WorkspaceScope | None) -> dict[str, Any]:
    """The scope's gsi1 ``FRS`` partition filtered to one board (the seeded board also owns every request
    without ``board_id``, the ones filed before boards)."""
    condition = 'board_id = :b'
    if board_id == SEEDED_BOARD_ID:
        condition += ' OR attribute_not_exists(board_id)'
    return {'IndexName': FEATURE_REQUESTS_LISTING_INDEX, 'KeyConditionExpression': 'gsi1pk = :p',
            'FilterExpression': condition,
            'ExpressionAttributeValues': {':p': requests_partition(workspace=workspace), ':b': board_id}}


def board_requests(table: Any, board_id: str, *, limit: int, newest_first: bool = False,
                   workspace: WorkspaceScope | None = None) -> list[dict[str, Any]]:
    """Up to ``limit`` of the board's requests, oldest first by default. Pages the whole ``FRS``
    partition until ``limit`` match, so it never depends on how many OTHER boards' requests exist."""
    kwargs = {**_board_requests_query(board_id, workspace), 'ScanIndexForward': not newest_first}
    return query_all(table, kwargs, max_items=limit)


def has_requests(table: Any, board_id: str, *, workspace: WorkspaceScope | None = None) -> bool:
    return bool(board_requests(table, board_id, limit=1, workspace=workspace))


def count_board_requests(table: Any, board_id: str, *, workspace: WorkspaceScope | None = None) -> int:
    return count_query(table, _board_requests_query(board_id, workspace))


# ── Totals ────────────────────────────────────────────────────────────────────

def _sales_totals(supports: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """Distinct customers (case-insensitive) and the USD sums per impact."""
    totals = {'customers': len({str(row.get('customer', '')).strip().lower()
                                for row in supports if str(row.get('customer', '')).strip()}),
              'committed_usd': 0, 'at_risk_usd': 0}
    for row in supports:
        amount = int(row.get('amount_usd') or 0)
        if row.get('impact') == 'committed':
            totals['committed_usd'] += amount
        elif row.get('impact') == 'at_risk':
            totals['at_risk_usd'] += amount
    return totals


def _supporter_count(supports: Sequence[Mapping[str, Any]]) -> int:
    """Distinct emails (case-insensitive), plus one per de-identified +1 (no email left to compare)."""
    emails = {str(row['email']).lower() for row in supports if row.get('email')}
    erased = sum(1 for row in supports if not row.get('email') and row.get(DEIDENTIFIED_FIELD))
    return len(emails) + erased


def compute_totals(supports: Sequence[Mapping[str, Any]], template: str = 'sales',
                   values: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The template's totals. ``supporters``: distinct supporter emails, plus each +1 an erasure
    de-identified (``DEIDENTIFIED_FIELD``: one person, no email left). Sales adds customers and
    the committed / at-risk dollars; service adds ``affected`` (the reporter's ``affected_count``,
    at least 1, plus every other supporter); beta adds ``avg_rating`` (the request's rating)."""
    values = values or {}
    supporters = _supporter_count(supports)
    totals: dict[str, Any] = {'supporters': supporters}
    kind = template_of(template)
    if kind == 'sales':
        totals.update(_sales_totals(supports))
    elif kind == 'service':
        totals['affected'] = max(as_count(values.get('affected_count')), 1) + max(supporters - 1, 0)
    elif kind == 'beta':
        totals['avg_rating'] = as_count(values.get('rating')) or None
    return totals


def _write_totals(table: Any, request_id: str, totals: Mapping[str, Any], version: int,
                  workspace: WorkspaceScope | None) -> dict[str, Any]:
    response = write_meta(lambda: table.update_item(
        Key=request_key(request_id, workspace=workspace),
        UpdateExpression='SET totals = :t, version = :next, updated_at = :now',
        ConditionExpression='attribute_exists(pk) AND version = :v',
        ExpressionAttributeValues={':t': dict(totals), ':v': version, ':next': version + 1, ':now': now_iso()},
        ReturnValues='ALL_NEW',
    ))
    return response['Attributes']


TOTALS_ATTEMPTS: Final = 2
TOTALS_CONFLICT: Final = 'The request changed while it was being updated. Please retry.'


def recompute_totals(table: Any, request_id: str, template: str = 'sales', *,
                     workspace: WorkspaceScope | None = None) -> dict[str, Any]:
    """Recompute and store ``totals`` (version-conditional, retried once); the new META."""
    for _ in range(TOTALS_ATTEMPTS):
        meta = require_request(table, request_id, workspace=workspace)
        values = meta.get('fields') if isinstance(meta.get('fields'), dict) else {}
        totals = compute_totals(supports_of(table, request_id, workspace=workspace), template, values)
        try:
            return _write_totals(table, request_id, totals, int(meta.get('version') or 0), workspace)
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
    raise ConflictError(TOTALS_CONFLICT)


# ── Writes ────────────────────────────────────────────────────────────────────

def support_id_for(request_id: str, email: str) -> str:
    """The id of ``email``'s +1 on the request: ``sup_`` + the first 16 hex of
    sha256(request id, lowercased email). One person = one key, so a conditional put refuses a
    second +1 even when two arrive at once. Supports from before this rule keep random ids (the
    routes still refuse those by reading). The email is already in every support view, so the
    hash discloses nothing new."""
    digest = hashlib.sha256(f'{request_id}\n{email.strip().lower()}'.encode()).hexdigest()
    return f'{SUPPORT_PREFIX}_{digest[:ID_HEX_BYTES * 2]}'


def erased_support_id(secret: bytes, request_id: str, old_support_id: str) -> str:
    """The id an erasure re-keys a +1 to (jobs/retention/boards_rekey.py): ``sup_`` + the first 16 hex of
    HMAC-SHA256(key=``secret``, the request id, unit separator, the +1's old id), shaped as every support id
    (``is_id``). ``secret`` is the erasure job's own (jobs/retention/boards.py ``erasure_key_id``: 32 random bytes kept
    on its job row, never shown), so no one can rebuild the id from what a board shows (a request id, a job's id, its
    time) and tie one erased person's +1s together. One job gives the deployment's +1 and default's copy of it the same
    id (the same secret, request and old id: the copy keeps the source's sort key), so M3's delta meets that copy at
    the same key (scripts/workspaces/migration_feature_boards.py); two +1s of one person on one request (an old random
    id beside an address-derived one) get two ids. The old id may derive from the address (``support_id_for``); keyed
    by the secret, the new one discloses nothing of it."""
    digest = hmac.new(secret, f'{request_id}\x1f{old_support_id}'.encode(), hashlib.sha256).hexdigest()
    return f'{SUPPORT_PREFIX}_{digest[:ID_HEX_BYTES * 2]}'


def support_ref(request_id: str, support_id: str) -> str:
    """(8.00.00, G104) How a +1's delete record names the +1 (``target.support_ref``): ``sup_`` + the first 16 hex of
    HMAC-SHA256(the deployment's digest key, the request id, unit separator, the support id), shaped as every support
    id. The support id may derive from its supporter's address (``support_id_for``), so a record that kept it would let
    anyone who knows the address tell that this person removed a +1 here; the deployment's key hides it. Records
    written before 8.00.00 keep ``support_id``: an erasure by email of that address replaces it
    (jobs/retention/support_audit_ids.py)."""
    keyed = keyed_digest(f'{request_id}\x1f{support_id}', length=ID_HEX_BYTES * 2)
    return f'{SUPPORT_PREFIX}_{keyed}'


def new_support(request_id: str, fields: Mapping[str, Any], email: str, *, is_reporter: bool,
                workspace: WorkspaceScope | None = None) -> dict[str, Any]:
    support_id = support_id_for(request_id, email) if email else new_id(SUPPORT_PREFIX)
    now = now_iso()
    return {**support_key(request_id, support_id, workspace=workspace), 'support_id': support_id, 'request_id': request_id,
            **fields, 'email': email, 'is_reporter': is_reporter, 'created_at': now, 'updated_at': now}


def create_request(table: Any, board: Mapping[str, Any], meta_fields: Mapping[str, Any],
                   support: Mapping[str, Any], reporter: tuple[str, str], *,
                   workspace: WorkspaceScope | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    """META (``meta_fields``: title, description, status, fields) + the reporter's support + the
    board's ``request_count``, in one transaction, in the board's scope; ``(META, support)``. ``reporter``: (email,
    name)."""
    email, name = reporter
    request_id = new_id(REQUEST_PREFIX)
    now = now_iso()
    board_id = str(board['board_id'])
    sup = new_support(request_id, support, email, is_reporter=True, workspace=workspace)
    values = meta_fields.get('fields') or {}
    meta = {**request_key(request_id, workspace=workspace), 'request_id': request_id, **meta_fields, 'board_id': board_id,
            'reporter_email': email, 'reporter_name': name, 'created_at': now, 'updated_at': now,
            'totals': compute_totals([sup], str(board.get('template', '')), values), 'version': 0,
            'gsi1pk': requests_partition(workspace=workspace), 'gsi1sk': f'{now}#{request_id}'}
    absent = 'attribute_not_exists(pk)'
    try:
        table.meta.client.transact_write_items(TransactItems=[
            {'Put': {'TableName': table.name, 'Item': meta, 'ConditionExpression': absent}},
            {'Put': {'TableName': table.name, 'Item': sup, 'ConditionExpression': absent}},
            {'Update': {'TableName': table.name, 'Key': board_key(board_id, workspace=workspace),
                        'UpdateExpression': 'ADD request_count :one', 'ConditionExpression': 'attribute_exists(pk)',
                        'ExpressionAttributeValues': {':one': 1}}},
        ])
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
            raise NotFoundError(BOARD_NOT_FOUND) from error  # the board was deleted meanwhile
        raise
    return meta, sup


def update_request(table: Any, request_id: str, fields: Mapping[str, Any], *,
                   workspace: WorkspaceScope | None = None) -> dict[str, Any]:
    """SET ``fields`` (at least one) on META, bumping ``version`` so a concurrent recompute retries."""
    return write_meta(lambda: update_existing(table, request_key(request_id, workspace=workspace), fields,
                                              REQUEST_NOT_FOUND, bump_version=True))


def delete_request(table: Any, request: Mapping[str, Any], *, workspace: WorkspaceScope | None = None,
                   before_delete: Callable[[list[dict[str, Any]]], object] | None = None) -> None:
    """The request, every support and kept enrichment, and one off its board's ``request_count`` (never below 0).
    ``before_delete`` is given each pass's rows (read after the mark, so every +1 the pass deletes) before they go:
    the raw copies' sweep rows (shared/feature_requests_raw_gone.py ``delete_with_copies_found``).
    First its META is marked ``DELETING`` (while it still stands), so a +1 that lands from then on is refused
    (``put_support``) and one that landed before is among the supports read next; the META goes last, so a delete cut
    short leaves the request listed, its rows reachable, and running it again finishes."""
    request_id = str(request['request_id'])
    marked = write_meta(lambda: conditional_write(
        table.update_item, Key=request_key(request_id, workspace=workspace),
        UpdateExpression='SET #deleting = :now', ConditionExpression='attribute_exists(pk)',
        ExpressionAttributeNames={'#deleting': DELETING}, ExpressionAttributeValues={':now': now_iso()}))
    if not marked:
        return  # already gone (a delete finished it): nothing to delete, no decrement of the board again
    # Every row of the partition but the META, uncapped, read again until a read finds none: an erasure's re-key
    # (boards_rekey.py) commits only while the +1 it moves is there, so one that landed between a read and its deletes
    # put its new row before them, which the next read takes. New rows beside the request are refused from the mark
    # on (``put_beside_request``). Past MAX_DELETE_PASSES the delete stops with the request still listed (its rows
    # reachable, new ones refused), and running it again goes on; then the META.
    for attempt in range(MAX_DELETE_PASSES):
        rows = _partition_rows(table, request_id, workspace)
        if not rows:
            break
        if attempt + 1 == MAX_DELETE_PASSES:
            raise RuntimeError("the request's rows kept changing while it was deleted: run the delete again")
        if before_delete is not None:
            before_delete(rows)
        _delete_rows(table, rows)
    write_meta(lambda: table.delete_item(Key=request_key(request_id, workspace=workspace)))
    conditional_write(table.update_item, Key=board_key(board_id_of(request), workspace=workspace),
                      UpdateExpression='ADD request_count :minus',
                      ConditionExpression='attribute_exists(pk) AND request_count > :zero',
                      ExpressionAttributeValues={':minus': -1, ':zero': 0})


def get_support(table: Any, request_id: str, support_id: str, *,
                workspace: WorkspaceScope | None = None) -> dict[str, Any]:
    item = table.get_item(Key=support_key(request_id, support_id, workspace=workspace), ConsistentRead=True).get('Item')
    if not isinstance(item, dict):
        raise NotFoundError(SUPPORT_NOT_FOUND)
    return item


def put_support(table: Any, item: Mapping[str, Any], *, replacing: bool = False) -> None:
    """Write a support row. New: only where none is (ConflictError ``already_supported`` when the
    person's +1 landed meanwhile, ``support_id_for``), and only while its request's META stands and is not being
    deleted (NotFoundError ``REQUEST_NOT_FOUND``; 7.508.00, B4c: one transaction, so no +1 outlives its request
    unlisted). ``replacing``: only over the row that is still there (NotFoundError when a concurrent delete removed
    it, so an edit never brings a deleted +1 back)."""
    if not replacing:
        _put_new_support(table, item)
        return
    if not conditional_write(table.put_item, Item=dict(item), ConditionExpression='attribute_exists(pk)'):
        raise NotFoundError(SUPPORT_NOT_FOUND)


def _put_new_support(table: Any, item: Mapping[str, Any]) -> None:
    """The new +1, beside its request (``put_beside_request``)."""
    answer = put_beside_request(table, item)
    if answer == ALREADY_THERE:
        raise ConflictError(ALREADY_SUPPORTED)
    if answer == REQUEST_GONE:
        raise NotFoundError(REQUEST_NOT_FOUND)


def put_beside_request(table: Any, item: Mapping[str, Any]) -> str:
    """Put ``item`` (a +1, a kept enrichment: a row in its request's partition) only where none is, and only while
    the request's META stands and is not being deleted, in one transaction (7.508.00, B4c), so no row outlives its
    request unlisted; ``WRITTEN``, ``ALREADY_THERE`` or ``REQUEST_GONE``. A transaction cancelled by another write of
    the META is tried again (``_retry_conflict``); any other cancellation, and the last conflict, is raised, never
    answered as a condition."""
    try:
        _retry_conflict(lambda: table.meta.client.transact_write_items(TransactItems=[
            {'Put': {'TableName': table.name, 'Item': dict(item), 'ConditionExpression': 'attribute_not_exists(pk)'}},
            {'ConditionCheck': {'TableName': table.name, 'Key': {'pk': item['pk'], 'sk': 'META'},
                                'ConditionExpression': 'attribute_exists(pk) AND attribute_not_exists(#deleting)',
                                'ExpressionAttributeNames': {'#deleting': DELETING}}},
        ]), _cancelled_by_conflict)
    except ClientError as error:
        # The request first: a row already there beside a request that is gone or going answers the request.
        if cancelled_by_condition(error, 1):
            return REQUEST_GONE
        if cancelled_by_condition(error, 0):
            return ALREADY_THERE
        raise
    return WRITTEN


def update_meta_beside(table: Any, update: Mapping[str, Any], item: Mapping[str, Any]) -> str:
    """``update`` of a request's META (an ``Update`` entry's fields: ``Key``, its expression and its own condition) and
    ``item`` put beside it where none is, in one transaction (8.00.00, TENETS.md D1): both land or neither does, so a
    kept enrichment never misses its stored result. ``WRITTEN``, ``ALREADY_THERE`` (``item`` was there: nothing
    written) or ``REQUEST_GONE`` (the update's condition refused). A transaction cancelled by another write of the
    META is tried again (``_retry_conflict``); any other cancellation, and the last conflict, is raised."""
    try:
        _retry_conflict(lambda: table.meta.client.transact_write_items(TransactItems=[
            {'Update': {'TableName': table.name, **dict(update)}},
            {'Put': {'TableName': table.name, 'Item': dict(item), 'ConditionExpression': 'attribute_not_exists(pk)'}},
        ]), _cancelled_by_conflict)
    except ClientError as error:
        if cancelled_by_condition(error, 0):
            return REQUEST_GONE
        if cancelled_by_condition(error, 1):
            return ALREADY_THERE
        raise
    return WRITTEN


def _partition_rows(table: Any, request_id: str, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """Every row of the request's partition but its META (its +1s, kept enrichments, any other), its keys and what
    names its raw folder (a +1's id and ``created_at``), uncapped and strongly consistent: a delete reads them all,
    however many."""
    rows = query_all(table, {'KeyConditionExpression': 'pk = :pk',
                             'ExpressionAttributeValues': {':pk': request_pk(request_id, workspace=workspace)},
                             'ProjectionExpression': '#pk, #sk, #support, #created',
                             'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#support': 'support_id',
                                                          '#created': 'created_at'},
                             'ConsistentRead': True})
    return [row for row in rows if row.get('sk') != 'META']


def _delete_rows(table: Any, rows: Sequence[Mapping[str, Any]]) -> None:
    with table.batch_writer() as batch:
        for row in rows:
            batch.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})


def delete_support(table: Any, request_id: str, support_id: str, *, workspace: WorkspaceScope | None = None) -> None:
    table.delete_item(Key=support_key(request_id, support_id, workspace=workspace))
