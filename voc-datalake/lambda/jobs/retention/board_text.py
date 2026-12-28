"""voc-retention: an erasure by email takes the address out of the feedback boards' free text (8.00.00, G90; TENETS.md
D5; docs/feature-requests.md -> Erasure).

A board request or +1 is the board's shared content; the person who filed or supported it is de-identified by
boards.py. Text other people typed can name the erased address too: a request's ``title`` and ``description``, and its
``fields`` ``customer``, ``deal``, ``steps`` and ``note``; a +1's own ``customer``, ``deal`` and ``note``
(shared/feature_board_fields.py). Each such text loses the address itself (shared/erasure_redact.py: the literal,
case-insensitive, becomes ``[removed]``; the words around it stay), whoever filed the row.

The walk is boards.py's: its reads also return the rows whose text could hold the address (``candidates``, a request or
+1 of a request partition holding any of these fields: the case-insensitive match is decided here, in Python, not by
DynamoDB's case-sensitive ``contains``), projected to these fields (``PROJECTION_NAMES``), and the page keeps only the
rows the person's own rule or ``holds`` matches. For a row whose text holds the address, boards.py puts, before any
row of the page changes, this job's own record of the field (``job_tombstone``, field ``FREE_TEXT_FIELD``: the
request, the job and its legal basis, never the address or the text), deletes every version of the row's raw copies
(a raw object is write-once and cannot lose a word: the contact-only match's rule, 7.72.00), rewrites the texts
(``rewrite``: one UpdateItem conditioned on each text as read; a row changed meanwhile is read again, at most
``MAX_TRIES`` times, then the job fails, ``RowKeptChanging``), and sweeps the raw folder again. A row matched only by
its text is not the person's: it gets no id tombstone and marks no lineage. Each row rewritten counts once in
``free_text_redacted``.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from functools import partial
from typing import Any, Final

from boto3.dynamodb.conditions import Attr, ConditionBase
from botocore.exceptions import ClientError

from jobs.retention.deidentify import MAX_TRIES, RowKeptChanging
from shared.aws import is_conditional_check_failure
from shared.dynamo_values import value_at
from shared.erasure_redact import LiteralRedactor
from shared.feature_board_fields import TEXT_FIELD_LIMITS
from shared.feature_requests_raw_gone import ERASED_AT
from shared.feature_requests_store import MAX_DESCRIPTION, MAX_TITLE
from shared.timestamps import now_iso

__all__ = ['FREE_TEXT_FIELD', 'PROJECTION_NAMES', 'BoardText', 'candidates', 'projection_paths']

#: The field a job's own record of a free-text change names (boards.py ``job_tombstone``).
FREE_TEXT_FIELD: Final = 'free_text'
#: A request's free text (``fields.*`` its template's text fields) and a +1's (top level), each with its bound.
REQUEST_TEXT: Final = (('title',), ('description',), ('fields', 'customer'), ('fields', 'deal'), ('fields', 'steps'),
                       ('fields', 'note'))
SUPPORT_TEXT: Final = (('customer',), ('deal',), ('note',))
_LIMITS: Final = {'title': MAX_TITLE, 'description': MAX_DESCRIPTION, **TEXT_FIELD_LIMITS}
#: The placeholders the reads' projection adds for these paths' names (``#fields`` is boards.py's own).
PROJECTION_NAMES: Final = {f'#t_{path[-1]}': path[-1] for path in (*REQUEST_TEXT, *SUPPORT_TEXT)}
_REQUEST_SK: Final = 'META'
SUPPORT_SK_PREFIX: Final = 'SUP#'


def projection_paths() -> list[str]:
    """The projection's paths of every free text, a request's and a +1's (``#fields`` names ``fields``)."""
    top = dict.fromkeys(f'#t_{path[0]}' for path in (*REQUEST_TEXT, *SUPPORT_TEXT) if len(path) == 1)
    return [*top, *(f'#fields.#t_{path[1]}' for path in REQUEST_TEXT if len(path) == 2)]


def _in_a_request_partition() -> ConditionBase:
    """A request's partition, the deployment's (``FR#…``) or a workspace's (``WS#{ws}#FR#…``): never a board's own
    ``BOARD#`` rows, whose ``META`` shares the request's sort key."""
    return Attr('pk').begins_with('FR#') | (Attr('pk').begins_with('WS#') & Attr('pk').contains('#FR#'))


def candidates() -> ConditionBase:
    """The rows whose free text could hold the address: a request (its ``title`` is required) or a +1 with any text
    field, in a request partition. ``holds`` decides on each, case-insensitively."""
    support = Attr('sk').begins_with(SUPPORT_SK_PREFIX) & (
        Attr('customer').exists() | Attr('deal').exists() | Attr('note').exists())
    return _in_a_request_partition() & (Attr('sk').eq(_REQUEST_SK) | support)


def _run_now(call: Callable[[], bool]) -> bool:
    """A row's write run as it is (no store's retry around it)."""
    return call()


class BoardText:
    """One erasure's free-text rule for board rows (the module docstring)."""

    def __init__(self, value: str) -> None:
        self._text = LiteralRedactor(value)

    @staticmethod
    def _paths(row: Mapping[str, Any]) -> tuple[tuple[str, ...], ...]:
        return REQUEST_TEXT if row.get('sk') == _REQUEST_SK else SUPPORT_TEXT

    def holds(self, row: Mapping[str, Any]) -> bool:
        """Whether any of the row's free text holds the address."""
        return any(self._text.holds(value_at(row, path)) for path in self._paths(row))

    def changes(self, row: Mapping[str, Any]) -> dict[tuple[str, ...], tuple[str, str]]:
        """Each text path that holds the address: its text as read and as rewritten."""
        found: dict[tuple[str, ...], tuple[str, str]] = {}
        for path in self._paths(row):
            text = value_at(row, path)
            if isinstance(text, str) and self._text.holds(text):
                found[path] = (text, self._text.text(text, _LIMITS.get(path[-1]))[0])
        return found

    def rewrite(self, table: Any, row: Mapping[str, Any], read: Callable[[], Mapping[str, Any] | None],
                write: Callable[[Callable[[], bool]], bool] = _run_now) -> bool:
        """The row's texts rewritten without the address while each is still as read (``read``: the row again,
        strongly consistent, projected as the walk's reads; ``write``: how a write of this row is run, a request's META
        through its store's retry); whether it was rewritten (False: it holds no address, or is gone)."""
        current: Mapping[str, Any] | None = row
        for _try in range(MAX_TRIES):
            if current is None:
                return False
            found = self.changes(current)
            if not found:
                return False
            if write(partial(_update, table, current, found)):
                return True
            current = read()
        if current is not None and self.changes(current):
            raise RowKeptChanging('A board row kept changing while an address was being erased from its text')
        return False


def _update(table: Any, row: Mapping[str, Any], found: Mapping[tuple[str, ...], tuple[str, str]]) -> bool:
    """One UpdateItem: each path SET to its new text, conditioned on the row being there and each text as read; False
    when the row changed or went meanwhile."""
    names: dict[str, str] = {}
    values: dict[str, Any] = {}
    sets, conditions = [], ['attribute_exists(pk)']
    for n, (path, (old, new)) in enumerate(found.items()):
        placeholders = [f'#p{n}_{m}' for m in range(len(path))]
        names.update(zip(placeholders, path, strict=True))
        target = '.'.join(placeholders)
        values[f':o{n}'], values[f':n{n}'] = old, new
        sets.append(f'{target} = :n{n}')
        conditions.append(f'{target} = :o{n}')
    # (8.00.00, G82) the change's time, which a route's late archive of the row is judged by
    # (shared/feature_requests_raw_gone.py ``archived_late``)
    names['#erased'], values[':erased'] = ERASED_AT, now_iso()
    sets.append('#erased = :erased')
    try:
        table.update_item(Key={'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='SET ' + ', '.join(sets),
                          ConditionExpression=' AND '.join(conditions), ExpressionAttributeNames=names,
                          ExpressionAttributeValues=values)
    except ClientError as error:
        if is_conditional_check_failure(error):
            return False
        raise
    return True
