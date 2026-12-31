"""A connection's own benchmark cases (8.00.00, G251): ``voc-bench/1`` cases an administrator adds for one repository
connection, which the benchmark of a coach's version for that connection runs beside the shipped ones.

Rows in ``voc-engineering``, one partition per connection, in the engineering scope (``<ws>``: the deployment's
``default`` or a workspace's id, shared/engineering_scope.py)::

    WS#<ws>#BENCH#<connection> / HEAD#<case>               the case's current version, its kind, title, retired or not
    WS#<ws>#BENCH#<connection> / CASE#<case>#V<nnnnnn>     a version: the case (record and fixture files), who, when,
                                                           why; create-only

Nothing is overwritten or deleted (D1): a change is a new version, written in one transaction with its ``HEAD``, whose
condition is the version the administrator's screen showed (``expected_version``, 0 for a new case), so two edits never
cross; retiring a case is a version of its own (``retired``), which the benchmark no longer runs and which a later
version brings back. A case is checked before it is stored exactly as the session loads it (benchmark/exchange.py
``checked_case``: every bound, path and link rule of a shipped case), so a case the session would refuse is never
stored. At most ``MAX_LIVE_CASES`` live cases a connection (the benchmark runs at most that many,
``exchange.MAX_CONNECTION_CASES``).

The Agents API writes them (shared/agents_engineering_bench_routes.py: administrators only); the runtime reads the live
ones (``live_cases``) into a benchmark's request (runtime/benchmark_run.py).
"""
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

from engineering.benchmark.cases import BenchmarkError
from engineering.benchmark.exchange import MAX_CONNECTION_CASES, ConnectionCase, checked_case
from engineering.benchmark.limits import CASE_ID
from engineering.rows import KindedError, create_only, get_row, partition_rows, string_attr, transact_or_refuse
from engineering.workspace.layout import CONNECTION
from shared.timestamps import now_iso

MAX_LIVE_CASES: Final = MAX_CONNECTION_CASES
#: (8.00.00 review) The most cases a connection keeps, retired ones included (a retirement is a version: HEAD rows are
#: never deleted, D1): a new id past it is refused (an administrator gives a retired case's id a new version instead),
#: so the list's one read of the HEAD rows always reads them all, and the live cases are counted among all of them.
MAX_CASE_IDS: Final = 200
MAX_VERSION: Final = 999_999
MAX_REASON: Final = 2_000
MAX_BY: Final = 200


class CaseRefused(KindedError):
    """A case or a change refused: ``invalid`` (400), ``not_found`` (404) or ``conflict`` (409)."""


def bench_pk(ws: str, connection: str) -> str:
    """The connection's cases' partition (``LeadingKeys`` ``WS#<scope>#BENCH#*`` in the grants, ``default`` and one
    workspace id)."""
    if not CONNECTION.fullmatch(connection):
        raise CaseRefused('invalid', 'a connection id is its letters, digits and hyphens')
    return f'WS#{ws}#BENCH#{connection}'


def _case_id(case_id: str) -> str:
    if not CASE_ID.match(case_id):
        raise CaseRefused('invalid', 'a case id is lower case letters, digits and hyphens, at most 63')
    return case_id


@dataclass(frozen=True)
class CaseLine:
    """A case as the list shows it: its current version, kind and title, whether it is retired, who and when."""

    id: str
    version: int
    kind: str
    title: str
    retired: bool
    by: str
    at: str

    def view(self) -> dict[str, Any]:
        return {'id': self.id, 'version': self.version, 'kind': self.kind, 'title': self.title,
                'retired': self.retired, 'by': self.by, 'at': self.at}


def _line(item: dict[str, Any]) -> CaseLine:
    return CaseLine(id=string_attr(item, 'case_id'), version=int(item.get('version', {}).get('N', '0')),
                    kind=string_attr(item, 'kind'), title=string_attr(item, 'title'),
                    retired=bool(item.get('retired', {}).get('BOOL', False)), by=string_attr(item, 'by'),
                    at=string_attr(item, 'at'))


def _now() -> str:
    return now_iso()


@dataclass(frozen=True)
class CaseStore:
    client: Any
    table: str
    now: Callable[[], str] = _now

    def lines(self, ws: str, connection: str) -> list[CaseLine]:
        """The connection's cases, by id (one bounded Query of their ``HEAD`` rows)."""
        rows = partition_rows(self.client, self.table, bench_pk(ws, connection), 'HEAD#', max_items=MAX_CASE_IDS)
        return sorted((_line(row) for row in rows), key=lambda line: line.id)

    def live_cases(self, ws: str, connection: str) -> tuple[ConnectionCase, ...]:
        """The connection's live cases at their current versions, by id, at most ``MAX_LIVE_CASES``; a stored case that
        no longer reads is left out (it is checked again in the session anyway)."""
        found: list[ConnectionCase] = []
        for line in self.lines(ws, connection):
            if line.retired or len(found) >= MAX_LIVE_CASES:
                continue
            row = get_row(self.client, self.table, self._key(ws, connection, f'CASE#{line.id}#V{line.version:06d}'))
            try:
                found.append(ConnectionCase.from_json(json.loads(str((row or {}).get('case', {}).get('S', '')))))
            except (ValueError, BenchmarkError):
                continue
        return tuple(found)

    def _key(self, ws: str, connection: str, sk: str) -> dict[str, Any]:
        return {'pk': {'S': bench_pk(ws, connection)}, 'sk': {'S': sk}}

    def save(self, ws: str, connection: str, case_id: str, *, expected_version: int, case: ConnectionCase | None,
             by: str, reason: str = '') -> CaseLine:
        """A new version of the case (``case``) or its retirement (``case`` None), on the version the screen showed
        (``expected_version``, 0: a new case). ``CaseRefused`` for a case that does not load (``invalid``), past the
        live cases' bound, a retirement of a case not stored (``not_found``) or a version that moved (``conflict``)."""
        _case_id(case_id)
        if type(expected_version) is not int or not 0 <= expected_version < MAX_VERSION:
            raise CaseRefused('invalid', 'expected_version is the version the screen showed, 0 for a new case')
        if not by or len(by) > MAX_BY or len(reason) > MAX_REASON:
            raise CaseRefused('invalid', f'a change names who made it, and a reason of at most {MAX_REASON} characters')
        lines = {line.id: line for line in self.lines(ws, connection)}
        head = get_row(self.client, self.table, self._key(ws, connection, f'HEAD#{case_id}'))
        current = None if head is None else _line(head)
        if current is None and len(lines) >= MAX_CASE_IDS:
            raise CaseRefused('invalid', f'a connection keeps at most {MAX_CASE_IDS} cases, retired ones included: '
                              'give a retired case a new version instead')
        kind, title = self._checked(case, case_id, current)
        live = sum(1 for line in lines.values() if not line.retired and line.id != case_id)
        if case is not None and live >= MAX_LIVE_CASES:
            raise CaseRefused('invalid', f'a connection runs at most {MAX_LIVE_CASES} cases of its own: retire one '
                              'first')
        line = CaseLine(case_id, expected_version + 1, kind, title, case is None, by, self.now())
        version, at, retired = line.version, line.at, line.retired
        row = {**self._key(ws, connection, f'CASE#{case_id}#V{version:06d}'), 'case_id': {'S': case_id},
               'version': {'N': str(version)}, 'retired': {'BOOL': retired}, 'by': {'S': by}, 'at': {'S': at}}
        if case is not None:
            row['case'] = {'S': json.dumps(case.to_json(), ensure_ascii=False, separators=(',', ':'))}
        if reason:
            row['reason'] = {'S': reason}
        items = [create_only(row, self.table), self._head(ws, connection, line, expected_version)]
        transact_or_refuse(self.client, items, CaseRefused('conflict', 'the case changed since you opened it: read it '
                                                                       'again'))
        return line

    def _head(self, ws: str, connection: str, line: CaseLine, expected_version: int) -> dict[str, Any]:
        """The ``HEAD`` row's put, held to the version the screen showed (none for a new case)."""
        item = {**self._key(ws, connection, f'HEAD#{line.id}'), 'case_id': {'S': line.id},
                'version': {'N': str(line.version)}, 'kind': {'S': line.kind}, 'title': {'S': line.title},
                'retired': {'BOOL': line.retired}, 'by': {'S': line.by}, 'at': {'S': line.at}}
        put: dict[str, Any] = {'TableName': self.table, 'Item': item, 'ConditionExpression': 'attribute_not_exists(pk)'}
        if expected_version:
            put.update(ConditionExpression='version = :seen',
                       ExpressionAttributeValues={':seen': {'N': str(expected_version)}})
        return {'Put': put}

    @staticmethod
    def _checked(case: ConnectionCase | None, case_id: str, current: CaseLine | None) -> tuple[str, str]:
        """The case's kind and title: the new version's, checked as the session loads it; a retirement's the
        current one's."""
        if case is None:
            if current is None:
                raise CaseRefused('not_found', f'no case {case_id} to retire')
            return current.kind, current.title
        if case.id != case_id:
            raise CaseRefused('invalid', "the case's id is the one its path names")
        try:
            loaded = checked_case(case)
        except (BenchmarkError, OSError) as refused:
            raise CaseRefused('invalid', f'the case does not load: {refused}'[:500]) from None
        return loaded.kind, loaded.title
