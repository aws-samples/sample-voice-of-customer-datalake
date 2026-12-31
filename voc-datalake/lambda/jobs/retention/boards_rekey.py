"""voc-retention: an erased +1 is RE-KEYED, not just stripped (docs/feature-requests.md -> Erasure).

A +1's id is derived from the supporter's email (``support_id_for``: sha256(request id, email)), so
removing the email alone would leave a key anyone who knows the email can recompute. The boards
phase therefore moves the de-identified +1 to a NEW support id, in ONE TransactWriteItems. The new id is the
erasure's own (shared/feature_requests_store.py ``erased_support_id``: HMAC-SHA256 keyed by the job's secret, from
boards.py ``erasure_key_id``, over the request's id and the old id), so no one without that secret can rebuild it
from what a board shows, and one erasure gives every place's +1 of the request the same new key (the shared key, B5;
default's copy keeps the deployment's sort key, so the old id is the same):

- Put the de-identified row under ``SUP#{new id}`` (same request, same field values, ``is_reporter``
  and ``created_at`` kept, no email, no name, ``deidentified_at`` set), only where none is;
- Delete the old ``SUP#{old id}`` row, only while it is still the row as read (since 7.72.03: its ``updated_at``
  unchanged, so an edit between the read and the write is never lost; the boards phase reads it again and tries
  again, at most ``boards.MAX_TRIES`` times, then fails the job, ``SupportKeptChanging``).

The request row stores no support id (its own id is random), so nothing else carries the old id. A +1 the
migration copied into default carries the old key in its copy marker ``migrated_from``: the re-key REWRITES it to the
new key (``migrated_from.sk`` = ``SUP#{new id}``, its ``pk`` as it was) and keeps its time (shared/migration_writes.py
``MIGRATED_AT``), so no attribute names the old, address-derived id (D5) and the re-keyed row stays the migration's
copy of the deployment's re-keyed +1, which one erasure re-keys to the same key: M3's delta meets it there and puts it
again over it (scripts/workspaces/migration_feature_boards.py, "an erased +1 counts once"). The time must stay:
the engine takes a row at a copy's key for the migration's own only with ``MIGRATED_AT`` beside a matching
``migrated_from`` (scripts/workspaces/migration_copy.py ``_ours``), so without it the delta would stop on the shared
key instead of putting the copy again. A row with no ``migrated_from`` (the deployment's own, or a workspace's never
copied) gets none.
A workspace's +1 (``WS#{ws}#FR#{id}``, 7.455.00's boards) is re-keyed inside its own partition: every read, key and
recount here takes the row's place (``workspace``, read from its ``pk`` by the boards phase, shared/retention.py
``item_scope``).
The tombstone names the new id only. The request's totals are then recomputed by the store's own
``recompute_totals``: a de-identified +1 still counts as one supporter (``compute_totals``).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import CONDITION_FAILED, TRANSACTION_CONFLICT
from shared.exceptions import ConflictError, NotFoundError
from shared.feature_boards_store import get_board
from shared.feature_requests_store import (
    DEIDENTIFIED_FIELD,
    board_id_of,
    get_request,
    get_support,
    recompute_totals,
    support_key,
)
from shared.logging import logger
from shared.migration_writes import MIGRATED_FROM
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

# What the re-keyed row drops: the person, and the old key / id it is replaced under. A copy's ``migrated_from``,
# which names the old, email-derived key (``SUP#{sha256(request, email)}``), is not kept as read: it is rewritten to
# the new key (``_copy_marker``); its time stays (the module docstring says why: migration_copy.py ``_ours``).
_DROPPED: Final = frozenset({'email', 'name', 'pk', 'sk', 'support_id', MIGRATED_FROM})


def _copy_marker(row: Mapping[str, Any], request_id: str, support_id: str) -> dict[str, Any]:
    """The copy marker the re-keyed row keeps: a copy's ``migrated_from`` pointing at the new key (its ``pk``, the
    deployment's request partition, as it was; its ``sk`` the deployment's for the new id, ``support_key``'s); none for
    a row the migration did not copy."""
    source = row.get(MIGRATED_FROM)
    if not isinstance(source, Mapping) or 'pk' not in source:
        return {}
    return {MIGRATED_FROM: {'pk': source['pk'], 'sk': support_key(request_id, support_id)['sk']}}


def request_id_of(row: Mapping[str, Any]) -> str:
    """The row's request id: its ``request_id``, else the part of its ``pk`` after ``FR#`` (``FR#{id}``, or
    ``WS#{ws}#FR#{id}`` in a workspace)."""
    return str(row.get('request_id') or str(row['pk']).rpartition('FR#')[2])


def deidentified_support(row: Mapping[str, Any], support_id: str, also: frozenset[str] = frozenset(), *,
                         workspace: WorkspaceScope | None = None) -> dict[str, Any]:
    """The +1 under ``support_id`` in its place (``workspace``, the deployment's when None): every value but the
    person's (and ``also``: its ``contact_email`` when the erased address is that too, 7.72.00), the old key and the
    old id; a copy's marker pointing at the new key (``_copy_marker``)."""
    request_id = request_id_of(row)
    now = now_iso()
    kept = {key: value for key, value in row.items() if key not in _DROPPED | also}
    return {**kept, **_copy_marker(row, request_id, support_id),
            **support_key(request_id, support_id, workspace=workspace), 'support_id': support_id,
            'request_id': request_id, DEIDENTIFIED_FIELD: now, 'updated_at': now}


def current_support(table: Any, request_id: str, support_id: str, *,
                    workspace: WorkspaceScope | None = None) -> dict[str, Any] | None:
    """The +1 as stored now in its place (the store's consistent read), or None when it is gone."""
    try:
        return get_support(table, request_id, support_id, workspace=workspace)
    except NotFoundError:
        return None


class SupportKeptChanging(RuntimeError):
    """A +1 changed between its read and every one of the boards phase's re-key tries: the job fails, naming its
    request (never the +1's id, which derives from the supporter's address, nor the address), and an admin reruns it."""


#: ``rekey``'s outcomes: moved; the old row gone (removed or re-keyed meanwhile: nothing to do); the old row changed
#: since it was read (or the transaction met a concurrent write, or the new id was taken: read it again and retry).
SUPPORT_REKEYED: Final = 'support_rekeyed'
SUPPORT_GONE: Final = 'support_gone'
SUPPORT_CHANGED: Final = 'support_changed'
#: (8.00.00 review) The new key already holds a +1 (a rerun of the same job, the person's +1 given again since its
#: first re-key: the same secret, request and old id give the same new id); the caller derives another id.
SUPPORT_TAKEN: Final = 'support_taken'
_NEW_ROW: Final = 0  # the Put's place in the transaction
_OLD_ROW: Final = 1  # the Delete's place in the transaction, and so in ``CancellationReasons``
_RETRIED: Final = frozenset({'None', CONDITION_FAILED, TRANSACTION_CONFLICT})


def _cancelled(error: ClientError) -> str:
    """What a cancelled re-key's ``CancellationReasons`` say: ``SUPPORT_GONE`` when the Delete's condition failed with
    no old row returned (``ReturnValuesOnConditionCheckFailure``: the row is not there), ``SUPPORT_TAKEN`` when only the
    Put's failed (the new key holds a +1 already), ``SUPPORT_CHANGED`` for every other condition failure or conflict,
    and missing or short reasons (the caller's next read decides); any other code raises the error."""
    reasons = list(error.response.get('CancellationReasons') or [])
    if not {str(reason.get('Code') or 'None') for reason in reasons} <= _RETRIED:
        raise error
    old = reasons[_OLD_ROW] if len(reasons) > _OLD_ROW else {}
    if old.get('Code') == CONDITION_FAILED and not old.get('Item'):
        return SUPPORT_GONE
    if reasons and reasons[_NEW_ROW].get('Code') == CONDITION_FAILED and str(old.get('Code') or 'None') == 'None':
        return SUPPORT_TAKEN
    return SUPPORT_CHANGED


def rekey(table: Any, row: Mapping[str, Any], support_id: str, also: frozenset[str] = frozenset(), *,
          workspace: WorkspaceScope | None = None) -> str:
    """Move the +1 ``row`` (read by ``current_support``) to ``support_id`` without its email and name (and ``also``):
    ``SUPPORT_REKEYED``, ``SUPPORT_GONE`` or ``SUPPORT_CHANGED``.

    The Delete of the old row holds only while it is the row as read (7.72.03): its ``updated_at`` the one read
    (``attribute_not_exists`` when it had none; the store's writers of a +1 set it), so an edit landing after the read
    cancels the move instead of being overwritten by the read's values; the cancellation's reasons tell a gone row
    from a changed one (``_cancelled``)."""
    old_key = {'pk': row['pk'], 'sk': row['sk']}
    seen = row.get('updated_at')
    unchanged = ('attribute_exists(pk) AND updated_at = :seen' if seen is not None
                 else 'attribute_exists(pk) AND attribute_not_exists(updated_at)')
    delete: dict[str, Any] = {'TableName': table.name, 'Key': old_key, 'ConditionExpression': unchanged,
                              'ReturnValuesOnConditionCheckFailure': 'ALL_OLD'}
    if seen is not None:
        delete['ExpressionAttributeValues'] = {':seen': seen}
    try:
        table.meta.client.transact_write_items(TransactItems=[
            {'Put': {'TableName': table.name,
                     'Item': deidentified_support(row, support_id, also, workspace=workspace),
                     'ConditionExpression': 'attribute_not_exists(pk)'}},
            {'Delete': delete},
        ])
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') == 'TransactionCanceledException':
            return _cancelled(error)
        raise
    return SUPPORT_REKEYED


def recount(table: Any, request_id: str, *, workspace: WorkspaceScope | None = None) -> None:
    """Recompute the request's totals with its board's template, in its place; a request deleted meanwhile is
    skipped."""
    request = get_request(table, request_id, workspace=workspace)
    if request is None:
        return
    board = get_board(table, board_id_of(request), workspace=workspace)
    template = str((board or {}).get('template', ''))
    try:
        recompute_totals(table, request_id, template, workspace=workspace)
    except (NotFoundError, ConflictError) as error:
        # The +1 is already re-keyed and still counts; the next change to the request recounts it.
        logger.warning('Board totals not recomputed after an erasure', extra={'request_id': request_id,
                                                                              'reason': type(error).__name__})
