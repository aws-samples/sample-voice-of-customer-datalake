"""A goal report's two learning sections (8.00.00): what the agents learned in the run, and what improved since the
last run (plan v3, CHANGE 2 G), read from the record only, never from events.

- **Learned**: the run's learning loop outcomes, its ``LEARNED#<key>`` rows (``learning/loop.py``, create-only, one per
  failure the retrospective took to the coach): the version the coach proposed or why not, and the lesson drafted in
  agent memory (its id and ``drafted``, ``confirmed`` or why not). A proposal and a draft wait for an administrator:
  the report says what was learned, never that it was applied.
- **Improved**: for each skill version the run's agents ran (``AGENT#`` rows' ``skill_version``, ``<role>@<n>``), this
  run's scorecard row (``WS#<ws>#SCORE#<connection>#<role>#<version>`` / ``RUN#<run>``, ``learning/scorecard.py``)
  beside the newest earlier one of the same role: the same version's previous run, else (the run's version is new)
  the previous version's newest run. Its pass rate (tasks done over the tasks it ended), attempts, people needed and
  cost, then and now. A role with no earlier run says so; a run whose scorecards are not written yet (the report built
  before its retrospective) says that.

Bounded: one Query of the run's ``LEARNED#`` rows (at most ``MAX_LEARNED``) and, per skill version (at most one per
agent role, 14), one GetItem and at most two one-item Queries.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from decimal import Decimal
from typing import Any, Final

from engineering.learning.retrospective import VERSION_LABEL
from engineering.learning.scorecard import ScorecardError, score_pk
from engineering.rows import amount_attr, get_row, run_rows_between, string_attr
from shared.agent_ids import RUN_SK_PREFIX

#: The learning loop's outcomes one report lists (the loop takes at most three failures a run to the coach).
MAX_LEARNED: Final = 20
_RUN: Final = RUN_SK_PREFIX
#: The counts compared, as the scorecard row names them.
_COUNTS: Final = ('tasks_done', 'tasks_failed', 'needs_human', 'attempts')
NOT_WRITTEN: Final = "this run's scorecard is not written yet"
NO_EARLIER: Final = 'no earlier run of this role'


def learned(client: Any, table: str, ws: str, run_id: str) -> list[dict[str, Any]]:
    """The run's learning loop outcomes, oldest key first."""
    rows = run_rows_between(client, table, ws, run_id, 'LEARNED#', 'LEARNED#\uffff', MAX_LEARNED)
    return [{'failure': string_attr(row, 'sk').removeprefix('LEARNED#'),
             'proposed_version': int(amount_attr(row, 'proposed_version')) or None,
             'coach': string_attr(row, 'coach'), 'memory_id': string_attr(row, 'memory_id') or None,
             'lesson': string_attr(row, 'lesson')} for row in rows]


def _line(row: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """A scorecard row's figures, None for none."""
    if row is None:
        return None
    counts = {name: int(amount_attr(row, name)) for name in _COUNTS}
    ended = counts['tasks_done'] + counts['tasks_failed'] + counts['needs_human']
    return {'run_id': string_attr(row, 'run_id'), 'version': string_attr(row, 'version'), **counts,
            'pass_rate': None if ended == 0 else round(counts['tasks_done'] / ended, 4),
            'cost_usd': str(amount_attr(row, 'cost_usd'))}


def _newest_before(client: Any, table: str, pk: str, before: str | None) -> dict[str, Any] | None:
    """The partition's newest run row, older than ``before`` (a run's own sort key; None: any)."""
    if before is None:
        condition, values = 'pk = :pk AND begins_with(sk, :run)', {':pk': {'S': pk}, ':run': {'S': _RUN}}
    else:
        condition, values = ('pk = :pk AND sk BETWEEN :run AND :before',
                             {':pk': {'S': pk}, ':run': {'S': _RUN}, ':before': {'S': before}})
    items = client.query(TableName=table, KeyConditionExpression=condition, ExpressionAttributeValues=values,
                         ScanIndexForward=False, Limit=2, ConsistentRead=True).get('Items', [])
    return next((item for item in items if string_attr(item, 'sk') != before), None)


def _previous_version(version: str) -> str:
    """``<role>@<n-1>`` for ``<role>@<n>`` (n above 1), else ''."""
    role, _, number = version.rpartition('@')
    return f'{role}@{int(number) - 1}' if number.isdigit() and int(number) > 1 else ''


def _compared(now: dict[str, Any] | None, before: dict[str, Any] | None) -> dict[str, Any]:
    """What moved from ``before`` to ``now``: each count's and the pass rate's change, the cost's."""
    if now is None or before is None:
        return {}
    moved: dict[str, Any] = {name: now[name] - before[name] for name in _COUNTS}
    if now['pass_rate'] is not None and before['pass_rate'] is not None:
        moved['pass_rate'] = round(now['pass_rate'] - before['pass_rate'], 4)
    moved['cost_usd'] = str(Decimal(now['cost_usd']) - Decimal(before['cost_usd']))
    return moved


def improved(client: Any, table: str, ws: str, run_id: str, connection: str,
             versions: Iterable[tuple[str, str]]) -> list[dict[str, Any]]:
    """Per ``(role, skill version)`` the run's agents ran, this run against the newest earlier one (module doc)."""
    out: list[dict[str, Any]] = []
    own = f'{_RUN}{run_id}'
    for role, version in sorted(set(versions)):
        if not VERSION_LABEL.fullmatch(version):
            continue
        try:
            pk = score_pk(ws, connection, role, version)
        except ScorecardError:
            continue
        now = _line(get_row(client, table, {'pk': {'S': pk}, 'sk': {'S': own}}))
        before = _line(_newest_before(client, table, pk, own))
        earlier = _previous_version(version)
        if before is None and earlier:
            before = _line(_newest_before(client, table, score_pk(ws, connection, role, earlier), None))
        out.append({'role': role, 'version': version, 'now': now, 'before': before,
                    'changed': _compared(now, before), 'note': _note(now, before)})
    return out


def _note(now: dict[str, Any] | None, before: dict[str, Any] | None) -> str:
    """Why a role's comparison is missing a side ('' when it has both)."""
    if now is None:
        return NOT_WRITTEN
    return NO_EARLIER if before is None else ''
