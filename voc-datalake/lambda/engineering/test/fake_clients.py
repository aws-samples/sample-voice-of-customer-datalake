"""Test support: fake AWS clients the engineering suites share (a recorded call, the voc-engineering rows)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


def recorded(asked: list[dict[str, Any]], request: dict[str, Any], error: Exception | None) -> None:
    """A fake client's call: ``request`` kept in ``asked``, then ``error`` raised when there is one."""
    asked.append(request)
    if error is not None:
        raise error


class RecordingGets:
    """A table's ``get_item``: each request kept in ``asked``, then ``error`` raised when there is one, else the row
    ``item`` finds for it answered (None: no such row)."""

    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.asked: list[dict[str, Any]] = []

    def item(self, request: dict[str, Any]) -> dict[str, Any] | None:
        """The row ``request`` reads (each fake's own)."""
        raise NotImplementedError

    def get_item(self, **request: Any) -> dict[str, Any]:
        recorded(self.asked, request, self.error)
        found = self.item(request)
        return {} if found is None else {'Item': found}


@dataclass
class FakeEventBus:
    """EventBridge's ``put_events`` (boto3's ``Entries`` keyword): each entry kept in ``entries``, a refused one too;
    ``fails`` answers every entry refused (``FailedEntryCount`` 1, ``InternalFailure``)."""

    fails: bool = False
    entries: list[dict[str, Any]] = field(default_factory=list)

    def put_events(self, Entries: list[dict[str, Any]]) -> dict[str, Any]:  # (boto3's keyword)
        self.entries.extend(Entries)
        if self.fails:
            return {'FailedEntryCount': 1, 'Entries': [{'ErrorCode': 'InternalFailure'}]}
        return {'FailedEntryCount': 0, 'Entries': [{'EventId': 'e-1'}]}


@dataclass
class RecordingPuts:
    """An S3 client's ``put_object``: each request kept in ``sent``, its ``Body`` left out."""

    sent: list[dict[str, Any]] = field(default_factory=list)

    def put_object(self, **request: Any) -> None:
        self.sent.append({key: value for key, value in request.items() if key != 'Body'})


@dataclass
class OnceObjects:
    """The workspace store's create-only ``put_once`` of JSON objects: each body kept in ``objects`` by its key, a key
    held already refused (False); a body of another content type is a wrong call (``ValueError``)."""

    objects: dict[str, str] = field(default_factory=dict)

    def put_once(self, key: str, body: str, content_type: str) -> bool:
        if content_type != 'application/json':
            raise ValueError(f'put_once of a {content_type} body: only JSON objects are written here')
        if key in self.objects:
            return False
        self.objects[key] = body
        return True


@dataclass
class RecordingReads:
    """The workspace store's ``read_bytes``: each (key, limit) kept in ``reads``, then ``error`` raised when there is
    one, else ``data`` answered (None: no such object)."""

    data: bytes | None = None
    error: Exception | None = None
    reads: list[tuple[str, int]] = field(default_factory=list)

    def read_bytes(self, key: str, limit: int) -> bytes | None:
        self.reads.append((key, limit))
        if self.error is not None:
            raise self.error
        return self.data


@dataclass
class FakeRows:
    """A low-level DynamoDB client's ``put_item`` and consistent ``get_item`` of one table's rows (``table``), by
    (pk, sk); ``error``: raised by a read instead of its answer."""

    items: dict[tuple[str, str], dict[str, Any]] = field(default_factory=dict)
    error: Exception | None = None
    table: str = 'voc-engineering'

    def _check(self, table: str, consistent: bool = True) -> None:
        if (table, consistent) != (self.table, True):
            raise AssertionError(f'a call on {table} (consistent: {consistent}), not a consistent one on {self.table}')

    def put_item(self, *, TableName: str, Item: dict[str, Any]) -> None:
        self._check(TableName)
        self.items[(Item['pk']['S'], Item['sk']['S'])] = Item

    def get_item(self, *, TableName: str, Key: dict[str, Any], ConsistentRead: bool) -> dict[str, Any]:
        self._check(TableName, ConsistentRead)
        if self.error is not None:
            raise self.error
        found = self.items.get((Key['pk']['S'], Key['sk']['S']))
        return {} if found is None else {'Item': found}
