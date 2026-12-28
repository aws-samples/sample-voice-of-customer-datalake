"""In-memory DynamoDB table doubles for unit tests that need no condition evaluated (moto_tables.py when they do)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable
from typing import Any


class KeyedItems:
    """A ``pk`` + ``sk`` table held in a dict (``items``, by key), with boto3's ``Key=`` / ``Item=`` shape: a read of
    an absent row is an empty answer, a put replaces the row."""

    def __init__(self, items: Iterable[dict[str, Any]] = ()) -> None:
        self.items: dict[tuple[str, str], dict[str, Any]] = {(item['pk'], item['sk']): item for item in items}

    def get_item(self, Key: dict[str, Any], **_kwargs: Any) -> dict[str, Any]:
        item = self.items.get((Key['pk'], Key['sk']))
        return {'Item': item} if item is not None else {}

    def put_item(self, Item: dict[str, Any], **_kwargs: Any) -> dict[str, Any]:
        self.items[(Item['pk'], Item['sk'])] = Item
        return {}


class RecordedReads(ABC):
    """A table double that records each ``get_item`` request whole (``reads``) and answers the row ``answer`` gives
    for its ``Key`` (``None``: an empty answer). Subclasses say what each key holds."""

    def __init__(self) -> None:
        self.reads: list[dict[str, Any]] = []

    def get_item(self, **request: Any) -> dict[str, Any]:
        self.reads.append(request)
        row = self.answer(request['Key'])
        return {} if row is None else {'Item': row}

    @abstractmethod
    def answer(self, key: dict[str, Any]) -> dict[str, Any] | None:
        """The row stored at ``key``, or ``None``."""
