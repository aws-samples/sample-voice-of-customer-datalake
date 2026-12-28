"""DynamoDB pagination: every item of a Query, following ``LastEvaluatedKey``.

The one place a plain "read the whole result" walk lives (``iter_query``), and the walk that stops at a
row cap or a spent budget (``read_capped``). Loops that carry a client cursor or another early exit keep
their own code.

Normalised at the boundary: non-dict items are skipped, and a malformed page
or cursor ends the walk. Lazy: a caller that stops early (or reaches
``max_items``) reads no further page. The caller's ``kwargs`` are never mutated.
"""
from collections.abc import Callable, Iterable, Iterator, Mapping
from typing import Any, Final

#: A Query that reads each row's key alone (``pk``, ``sk``): the workspace hard delete's conversations, projects' rows
#: and memory events, which are only deleted (the delete role's Query on voc-conversations requires it,
#: lib/stacks/workspace-delete-worker.ts), and a workspace's Radar owner list (jobs/retention/radar_walk.py).
KEYS_ONLY: Final = {'Select': 'SPECIFIC_ATTRIBUTES', 'ProjectionExpression': '#pk, #sk',
                    'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk'}}


def iter_query(table: Any, kwargs: Mapping[str, Any], *, max_items: int | None = None,
               max_pages: int | None = None) -> Iterator[dict]:
    """Yield the items of ``table.query(**kwargs)`` across every page (at most ``max_items``, from at most
    ``max_pages`` pages: a filtered read's bound, whose pages may hold no item)."""
    if (max_items is not None and max_items <= 0) or (max_pages is not None and max_pages <= 0):
        return
    request = dict(kwargs)
    yielded = 0
    pages = 0
    while True:
        response = table.query(**request)
        pages += 1
        if not isinstance(response, dict):
            return
        page_items = response.get('Items')
        for item in page_items if isinstance(page_items, list) else ():
            if not isinstance(item, dict):
                continue
            yield item
            yielded += 1
            if yielded == max_items:
                return
        cursor = response.get('LastEvaluatedKey')
        if not isinstance(cursor, dict) or not cursor or pages == max_pages:
            return
        request['ExclusiveStartKey'] = cursor


def query_all(table: Any, kwargs: Mapping[str, Any], *, max_items: int | None = None,
              max_pages: int | None = None) -> list[dict]:
    """``iter_query`` materialised: call it inside any ``try`` that guards the reads."""
    return list(iter_query(table, kwargs, max_items=max_items, max_pages=max_pages))


def count_query(table: Any, kwargs: Mapping[str, Any]) -> int:
    """How many items ``table.query(**kwargs)`` matches across every page (``Select='COUNT'``:
    after any ``FilterExpression``, no item is read back)."""
    request = {**kwargs, 'Select': 'COUNT'}
    total = 0
    while True:
        response = table.query(**request)
        if not isinstance(response, dict):
            return total
        count = response.get('Count')
        total += count if isinstance(count, int) else 0
        cursor = response.get('LastEvaluatedKey')
        if not isinstance(cursor, dict) or not cursor:
            return total
        request['ExclusiveStartKey'] = cursor


def read_capped[T](query: Callable[[dict[str, Any]], Mapping[str, Any]], request: Mapping[str, Any], room: int,
                   exhausted: Callable[[], bool], rows_of: Callable[[Mapping[str, Any]], Iterable[T]]
                   ) -> tuple[list[T], bool]:
    """``query``'s pages from ``request`` (each page's rows are ``rows_of(page)``) until ``room`` rows are read or
    ``exhausted()`` says the budget is spent, at a page boundary: ``(at most room rows, stopped early)``."""
    rows: list[T] = []
    page_request = dict(request)
    while True:
        response = query(page_request)
        rows.extend(rows_of(response))
        last_key = response.get('LastEvaluatedKey')
        if not last_key:
            return rows[:room], len(rows) > room
        if len(rows) >= room or exhausted():
            return rows[:room], True
        page_request['ExclusiveStartKey'] = last_key
