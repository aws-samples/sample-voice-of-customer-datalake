"""A project's prioritization row count, kept beside its rows (8.00.00, G232; api/projects_handler.py).

    pk = PRIORITIZATION (a workspace's: WS#{ws}#PRIORITIZATION)
    sk = ROWCOUNT#{project_id}   rows (how many ROW# records of the project the board holds), project_id, updated_at

Counting a project's rows used to walk the board's whole ``ROW#`` keyspace and filter on ``project_id`` (the compose's
bound and the default-row delete's sibling fence): past about 250 large rows a page the walk crossed its page budget and
both failed for every project at once. The count now moves in the same transaction as each row it counts: a compose and
the default-row create add one (``increment_entry``, the compose's bound in its condition, so two composes can no longer
both pass a bound one row away), a delete takes one off (``decrement_entry``, a default row's only while another row is
left). A count missing (a project prioritised before 8.00.00, or a workspace whose board was copied without it) is
computed once with the old walk and written only if still absent (``ensure_row_count``); every row write after that
moves it.

The sort key never starts ``ROW#`` (``ROW_COUNT_SK_PREFIX``), so the row readers' ``begins_with(sk, 'ROW#')`` and the
page read's split (it skips a key it does not know) never take it for a row; the board's copy into a workspace copies it
as it is (scripts/workspaces/migration_board.py), and the workspace's delete sweeps it with the partition.
"""
from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.exceptions import ServiceError
from shared.prioritization_keys import ROW_COUNT_FIELD, ROW_COUNT_SK_PREFIX
from shared.timestamps import now_iso

__all__ = ['decrement_entry', 'ensure_row_count', 'increment_entry', 'read_row_count', 'row_count_key']

_COUNT_NAMES: Final = {'#rows': ROW_COUNT_FIELD, '#updated_at': 'updated_at'}


def row_count_key(board_pk: str, project_id: str) -> dict[str, str]:
    """The count row of ``project_id`` on the board ``board_pk`` (the request's scope's, ``_board_pk``)."""
    if not project_id:
        raise ValueError('a row count needs a project id')
    return {'pk': board_pk, 'sk': f'{ROW_COUNT_SK_PREFIX}{project_id}'}


def read_row_count(table: Any, board_pk: str, project_id: str) -> int | None:
    """The stored count (strongly consistent: it gates writes), None when none is stored or it is not a number."""
    item = table.get_item(Key=row_count_key(board_pk, project_id), ConsistentRead=True).get('Item') or {}
    value = item.get(ROW_COUNT_FIELD)
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        return None
    return int(value)


def ensure_row_count(table: Any, board_pk: str, project_id: str, count_rows: Callable[[], int]) -> int:
    """The project's count: the stored one, or ``count_rows()`` (the walk of the board's rows) written only if no
    count is stored meanwhile (another writer's is then read back). A count every later row write moves."""
    stored = read_row_count(table, board_pk, project_id)
    if stored is not None:
        return stored
    counted = count_rows()
    try:
        table.put_item(Item={**row_count_key(board_pk, project_id), ROW_COUNT_FIELD: counted,
                             'project_id': project_id, 'updated_at': now_iso()},
                       ConditionExpression='attribute_not_exists(sk)')
    except ClientError as error:
        if error.response.get('Error', {}).get('Code') != 'ConditionalCheckFailedException':
            raise
        stored = read_row_count(table, board_pk, project_id)
        if stored is None:
            raise ServiceError("Failed to read the project's prioritization row count") from error
        return stored
    return counted


def increment_entry(table: Any, board_pk: str, project_id: str, *, bound: int | None) -> dict[str, Any]:
    """The count's ``Update`` in a row create's transaction: one more, on a stored count, and with ``bound`` only while
    the project holds fewer than ``bound`` rows (the compose's limit; the default row has none)."""
    condition = 'attribute_exists(#rows)'
    values: dict[str, Any] = {':one': 1, ':now': now_iso()}
    if bound is not None:
        condition += ' AND #rows < :bound'
        values[':bound'] = bound
    return {'Update': {
        'TableName': table.name, 'Key': row_count_key(board_pk, project_id),
        'UpdateExpression': 'SET #rows = #rows + :one, #updated_at = :now',
        'ConditionExpression': condition, 'ExpressionAttributeNames': dict(_COUNT_NAMES),
        'ExpressionAttributeValues': values,
    }}


def decrement_entry(table: Any, board_pk: str, project_id: str, *, keep: int | None) -> dict[str, Any]:
    """The count's ``Update`` in a row delete's transaction: one less, on a stored count, and with ``keep`` only while
    the project holds more than ``keep`` rows (1 for a default row: it is never deleted as the project's only row;
    None: no lower bound, so a count left low by a writer outside these routes never blocks a delete)."""
    condition = 'attribute_exists(#rows)'
    values: dict[str, Any] = {':one': 1, ':now': now_iso()}
    if keep is not None:
        condition += ' AND #rows > :keep'
        values[':keep'] = keep
    return {'Update': {
        'TableName': table.name, 'Key': row_count_key(board_pk, project_id),
        'UpdateExpression': 'SET #rows = #rows - :one, #updated_at = :now',
        'ConditionExpression': condition, 'ExpressionAttributeNames': dict(_COUNT_NAMES),
        'ExpressionAttributeValues': values,
    }}
