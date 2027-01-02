"""A table whose delete records cannot be written (8.00.00, G115): the doubles the record-first tests share.

Every delete is recorded before it runs (shared/delete_audit.py ``record_before_delete``), so a test proves that a
record refused (as a throttle or a missing grant would refuse it) deletes nothing. The refusal is only for the
``AUDIT#delete`` partition: every other put of the table goes through, so the delete's own writes are not stopped by
the double, only by the code.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any, Final
from unittest.mock import patch

from botocore.exceptions import ClientError

#: The partition of the records the doubles refuse.
DELETE_RECORDS_PK: Final = 'AUDIT#delete'


def throttled_put() -> ClientError:
    """The error a refused put raises: a throttle, which no caller treats as a taken key."""
    return ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}},
                       'PutItem')


def refusing_delete_records(real_put: Callable[..., Any]) -> Callable[..., Any]:
    """A ``put_item`` (``patch.object(table, 'put_item', side_effect=...)``) that refuses every delete record and puts
    the rest with ``real_put``, the table's own method read before the patch."""
    def put_item(**kwargs: Any) -> Any:
        if kwargs['Item']['pk'] == DELETE_RECORDS_PK:
            raise throttled_put()
        return real_put(**kwargs)

    return put_item


class RefusingDeleteRecords:
    """``table``, but its puts of a delete record are refused: for a module that holds its table in a global
    (``patch.object(module, 'projects_table', RefusingDeleteRecords(table))``)."""

    def __init__(self, table: Any) -> None:
        self._table = table
        self.put_item = refusing_delete_records(table.put_item)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._table, name)


def refused_delete_records() -> Any:
    """``with refused_delete_records():`` every delete record's write is refused, whichever table object a route
    builds for it (shared/delete_audit.py ``_put_new``, the one put of a record)."""
    return patch('shared.delete_audit._put_new', side_effect=throttled_put())


def delete_record_rows(table: Any) -> list[dict[str, Any]]:
    """Every delete record of ``table``, whole, read strongly consistent (a scan: the rows' own order)."""
    return [row for row in table.scan(ConsistentRead=True)['Items'] if row['pk'] == DELETE_RECORDS_PK]


def delete_records(table: Any) -> list[tuple[str, str]]:
    """Every delete record of ``table``, as ``(kind, sk)`` pairs in order."""
    rows = table.query(KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': DELETE_RECORDS_PK})['Items']
    return sorted((str(row['kind']), str(row['sk'])) for row in rows)
