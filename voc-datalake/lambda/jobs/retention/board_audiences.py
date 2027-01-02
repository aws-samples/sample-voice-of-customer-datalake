"""voc-retention: an erasure by email takes the address off a ``list`` board's audience (8.00.00, G83; TENETS.md D5;
docs/feature-requests.md -> Erasure).

A feedback board's ``audience`` (voc-feature-requests, ``BOARD#{id}`` / ``META``, a workspace's ``WS#{ws}#BOARD#{id}``)
keeps ``emails``, the exact addresses a ``list`` board admits (shared/feature_boards_audience.py: lower-cased,
de-duplicated; kept for every mode, read by a ``list`` board only). Every board save also rewrites the scope's sign-up
row in voc-participants (``SETTINGS`` / ``board_audience``, a workspace's ``WS#{ws}#SETTINGS``), whose ``emails`` is
the union over the scope's non-archived boards: the board pool's PreSignUp trigger reads it. Both name the person.

An erasure by email (the boards phase, boards.py) reaches them in the scopes the phase walks: the deployment's Scan
returns every place's board whose ``audience.emails`` holds the address (``board_condition``: the deployment's boards,
each workspace's, and the migrating default's copies, M2's ``feature-boards`` step), and a workspace's own job reads its
own boards from their listing (gsi1 ``WS#{ws}#BOARDS``, keys only) once its request listing ends (``workspace_boards``).
For each board, in order:

1. this job's record, before anything of the page changes, put only if new: ``AUDIT#tombstone#feature_requests`` /
   ``[{ws}#]{board id}#audience#{job}`` (the job, its legal basis, ``field: audience.emails``, the board's id and a
   workspace board's ``workspace_id``; never the address), and the board's workspace's exports closed (exports.py);
2. the address taken out of the board's ``audience.emails`` (the other addresses, their order and every other field
   kept; ``updated_at`` too: the board was not edited), in one UpdateItem conditioned on the list as read, read again
   and tried again at most ``MAX_TRIES`` times (then the job fails: ``AudienceKeptChanging``);
3. the address taken out of the scope's sign-up row the same way (the union is rebuilt by the next board save, and the
   erasure removed the address from every board of the scope), so the board pool no longer admits it by the address.

Counted in ``board_items_deidentified`` (one per board changed). A board that lists the address by its domain only is
left: a domain names no one. Load: the deployment's boards are read by the Scan the phase already makes (no read more);
a workspace's job reads one listing page per 100 of its boards and one GetItem each, after its requests.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, ConditionBase, Key
from botocore.exceptions import ClientError

from jobs.retention.copies import tombstone_record
from shared import retention
from shared.aws import is_conditional_check_failure
from shared.dynamo_paging import iter_query
from shared.feature_boards_store import board_key, boards_partition
from shared.feature_requests_raw import FEATURE_REQUESTS_SOURCE
from shared.indexes import FEATURE_REQUESTS_LISTING_INDEX, GSI1_ROW_KEYS
from shared.ingest_tables import scoped_calls
from shared.participants_settings import board_audience_key
from shared.ws_repo import WORKSPACE_KEY_PREFIX, WorkspaceScope

__all__ = ['AudienceEraser', 'board_condition', 'is_board', 'workspace_boards']

#: A board row's partition (``BOARD#{id}``, under ``WS#{ws}#`` in a workspace) and sort key.
_BOARD_PREFIX: Final = board_key('')['pk']
_BOARD_SK: Final = board_key('')['sk']
AUDIENCE: Final = 'audience'
_EMAILS: Final = 'emails'
#: The boards' listing reads (gsi1): keys alone, as the request listing's (boards.py ``LISTING_KEYS``).
_LISTING_KEYS: Final = GSI1_ROW_KEYS
PAGE_SIZE: Final = 100
#: A board's audience changed between its read and the update: read again and tried again, at most this many times.
MAX_TRIES: Final = 3


class AudienceKeptChanging(RuntimeError):
    """A board's audience (or a sign-up row) kept changing while an address was taken out of it."""


def is_board(row: Mapping[str, Any]) -> bool:
    """Whether ``row`` is a board's ``META`` (the deployment's ``BOARD#…``, or a workspace's ``WS#{ws}#BOARD#…``)."""
    pk, sk = row.get('pk'), row.get('sk')
    if not isinstance(pk, str) or sk != _BOARD_SK:
        return False
    try:
        place = retention.item_scope(row)
    except ValueError:
        return False
    return pk.removeprefix(place.prefix if place is not None else '').startswith(_BOARD_PREFIX)


def board_condition(address: str) -> ConditionBase:
    """The Scan's clause of a board (any place's) whose ``audience.emails`` lists ``address`` (lower-cased, as the
    boards store it)."""
    place = Attr('pk').begins_with(_BOARD_PREFIX) | (Attr('pk').begins_with(WORKSPACE_KEY_PREFIX)
                                                    & Attr('pk').contains(f'#{_BOARD_PREFIX}'))
    return place & Attr('sk').eq(_BOARD_SK) & Attr(f'{AUDIENCE}.{_EMAILS}').contains(address)


def workspace_boards(table: Any, workspace: WorkspaceScope, address: str) -> tuple[list[dict[str, Any]], int]:
    """``workspace``'s own boards whose ``audience.emails`` lists ``address`` (every page of its boards' listing, keys
    alone, then each board's ``META`` read by key), and how many rows it read."""
    names = {f'#{name}': name for name in _LISTING_KEYS}
    kwargs: dict[str, Any] = {
        'IndexName': FEATURE_REQUESTS_LISTING_INDEX, 'Limit': PAGE_SIZE, 'Select': 'SPECIFIC_ATTRIBUTES',
        'KeyConditionExpression': Key('gsi1pk').eq(boards_partition(workspace=workspace)),
        'ProjectionExpression': ', '.join(names), 'ExpressionAttributeNames': names}
    found: list[dict[str, Any]] = []
    read = 0
    for row in iter_query(table, kwargs):
        read += 1
        if not is_board(row) or retention.item_scope(row) != workspace:
            continue
        board = _read(table, row)
        if board is not None and address in _emails(board):
            found.append(board)
    return found, read


def _read(table: Any, row: Mapping[str, Any]) -> dict[str, Any] | None:
    """A board's keys and audience, strongly consistent; None when it is gone."""
    item = table.get_item(Key={'pk': row['pk'], 'sk': row['sk']}, ConsistentRead=True,
                          ProjectionExpression='#pk, #sk, #a',
                          ExpressionAttributeNames={'#pk': 'pk', '#sk': 'sk', '#a': AUDIENCE}).get('Item')
    return dict(item) if item else None


def _emails(row: Mapping[str, Any]) -> list[str]:
    audience = row.get(AUDIENCE)
    emails = audience.get(_EMAILS) if isinstance(audience, Mapping) else None
    return [entry for entry in emails if isinstance(entry, str)] if isinstance(emails, list) else []


def _without(table: Any, key: Mapping[str, str], path: tuple[str, ...], address: str,
             read: Callable[[], list[str] | None]) -> bool:
    """Take ``address`` out of the list at ``path`` of the row at ``key`` (``read()`` its current value), conditioned
    on the list as read; False when the row is gone or no longer lists it. Tried again on a change, at most
    ``MAX_TRIES`` times."""
    names = {f'#p{n}': part for n, part in enumerate(path)}
    where = '.'.join(names)
    for _attempt in range(MAX_TRIES):
        current = read()
        if current is None or address not in current:
            return False
        try:
            table.update_item(Key=dict(key), UpdateExpression=f'SET {where} = :new',
                              ConditionExpression=f'{where} = :old', ExpressionAttributeNames=names,
                              ExpressionAttributeValues={':new': [e for e in current if e != address],
                                                         ':old': current})
        except ClientError as exc:
            if not is_conditional_check_failure(exc):
                raise
        else:
            return True
    raise AudienceKeptChanging('A board audience kept changing while an address was being erased from it')


class AudienceEraser:
    """Takes the address off the matched boards of one page (``record`` first, then ``erase``), counting into
    ``run`` (``board_items_deidentified``)."""

    def __init__(self, run: dict[str, Any], tables: Mapping[str, Any], boards_table: Any, address: str) -> None:
        self._run, self._aggregates, self._boards = run, tables['aggregates'], boards_table
        self._participants = tables.get('participants')
        self._address = address

    def record(self, row: Mapping[str, Any], now: str) -> None:
        """This job's record of the address taken off the board, naming no address: keyed by the board's place, the
        board and the job (``[{ws}#]{board id}#audience#{job}``), put only if new, so a page read again (a hand-over, a
        retry, the workspace job's final listing page) writes no second record, and a later erasure meeting the board
        again keeps its own. A migrating default's copy of a board (the same id) keeps its own record beside the
        deployment board's."""
        board_id = str(row['pk']).rsplit(_BOARD_PREFIX, 1)[-1]
        place = retention.item_scope(row)
        job = self._run.get('job_id') or self._run['run_id']
        key = f'{board_id}#audience#{job}' if place is None else f'{place.ws}#{board_id}#audience#{job}'
        try:
            self._aggregates.put_item(Item={
                **tombstone_record(self._run, FEATURE_REQUESTS_SOURCE, key, FEATURE_REQUESTS_SOURCE, now,
                                   action='deidentified'),
                'board_id': board_id, 'field': f'{AUDIENCE}.{_EMAILS}',
                **({} if place is None else {'workspace_id': place.ws})},
                ConditionExpression='attribute_not_exists(pk)')
        except ClientError as exc:
            if not is_conditional_check_failure(exc):
                raise

    def erase(self, row: Mapping[str, Any]) -> bool:
        """The address off the board's audience, then off its scope's sign-up row; whether the board changed."""
        changed = _without(self._boards, {'pk': row['pk'], 'sk': row['sk']}, (AUDIENCE, _EMAILS), self._address,
                           lambda: _current(_read(self._boards, row)))
        if self._participants is not None:
            place = retention.item_scope(row)
            settings = scoped_calls(self._participants, place)
            key = board_audience_key(workspace=place)
            _without(settings, key, (_EMAILS,), self._address, lambda: _signup_emails(settings, key))
        return changed


def _current(board: Mapping[str, Any] | None) -> list[str] | None:
    return None if board is None else _emails(board)


def _signup_emails(settings: Any, key: Mapping[str, str]) -> list[str] | None:
    """The sign-up row's ``emails`` as stored (None when the row or the list is absent)."""
    item = settings.get_item(Key=dict(key), ConsistentRead=True, ProjectionExpression='#pk, #sk, #e',
                             ExpressionAttributeNames={'#pk': 'pk', '#sk': 'sk', '#e': _EMAILS}).get('Item')
    emails = (item or {}).get(_EMAILS)
    return list(emails) if isinstance(emails, list) else None
