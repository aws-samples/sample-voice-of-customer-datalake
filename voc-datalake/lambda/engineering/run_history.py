"""A run's history rows and the notes people typed on them (8.00.00, stream A5; TENETS.md D1, D4, D5).

A run keeps who changed what and when as rows of their own (D4): ``RUNLOG#…`` (its status changes, a person's signals,
a caps raise: runtime/runs.py, runtime/run_caps_raise.py) and ``TASKLOG#…`` (each move of a task on its board:
board/model.py ``Move``), each create-only. Since 8.00.00 they are audit rows, in the run's own audit partition,
``WS#<ws>#AUDIT#engineering#run#<run>`` (``history_pk``), sort keys as before: the audit-row guard
(lib/utils/audit-row-guard.ts) lets their writers (the supervisor, the delivery function, the start function, the board)
put them and no role change or delete them, and a person is named there by their Cognito ``sub`` alone (the board's
``human:<sub>``), never a name or an address, so an erasure has nothing in them to rewrite. A workspace's export holds
them (its Scan reads every ``WS#{ws}#`` row), its hard delete keeps them, as every ``WS#{ws}#AUDIT#…`` row.

What a person typed (a signal's note, a caps raise's reason, a block's reason) is never on such a row: it is a row of
its own in the run's partition (which is no audit partition), ``WS#<ws>#RUN#<run>`` / ``NOTE#<the log row's sort key>`` (``{pk, sk, note}``), written
in the same transaction, create-only, which an erasure by email can redact (jobs/retention/engineering_actors.py, the
free-text rule) while the log row stays as it was written. The log row names it by ``note_sk``.

The rows written before 8.00.00 stay in the run's partition as they were, their note inline (``note`` on a
``RUNLOG#`` row, ``reason`` on a ``TASKLOG#`` one), where the erasure still rewrites them. Every reader reads both
partitions (``typed_history_rows``; the monitor's run origin, monitor.py ``origin``; the erasure's walk,
jobs/retention/engineering_actors.py).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any, Final

from engineering.rows import partition_rows, run_pk

__all__ = ['history_pk', 'plain_rows', 'typed_history_rows', 'typed_rows']

#: The family of a run's audit partition under its scope (lib/stacks/engineering-core-writes.ts and the audit-row guard
#: name it too).
RUN_HISTORY_FAMILY: Final = 'AUDIT#engineering#run'

#: A note row's sort-key prefix, in the run's partition.
NOTE_PREFIX: Final = 'NOTE#'
#: The note row's text, and the log row's attribute that names its note row.
NOTE: Final = 'note'
NOTE_SK: Final = 'note_sk'


def note_sk(log_sk: str) -> str:
    """The sort key of the note row of the log row ``log_sk``."""
    return f'{NOTE_PREFIX}{log_sk}'


def history_pk(ws: str, run_id: str) -> str:
    """The run's audit partition, where its history rows are written since 8.00.00."""
    return f'WS#{ws}#{RUN_HISTORY_FAMILY}#{run_id}'


def plain_rows(log: Mapping[str, Any], field: str, ws: str, run_id: str) -> list[dict[str, Any]]:
    """A history row of plain values (a resource table's, or its client's transactions: runs.py), as it is written:
    in the run's audit partition without ``field`` and, when ``field`` held text, the note row after it."""
    row = {**log, 'pk': history_pk(ws, run_id)}
    text = row.pop(field, None)
    if not isinstance(text, str) or not text:
        return [row]
    row[NOTE_SK] = note_sk(str(log['sk']))
    return [row, {'pk': run_pk(ws, run_id), 'sk': row[NOTE_SK], NOTE: text}]


def typed_rows(log: Mapping[str, Any], field: str, ws: str, run_id: str) -> list[dict[str, Any]]:
    """``plain_rows`` for a low-level item (``{'S': …}``: the board's)."""
    row = {**log, 'pk': {'S': history_pk(ws, run_id)}}
    text = row.pop(field, {}).get('S', '')
    if not text:
        return [row]
    row[NOTE_SK] = {'S': note_sk(str(log['sk']['S']))}
    return [row, {'pk': {'S': run_pk(ws, run_id)}, 'sk': row[NOTE_SK], NOTE: {'S': text}}]


def _joined(rows: Iterable[dict[str, Any]], notes: Mapping[str, str], field: str) -> list[dict[str, Any]]:
    """Each low-level row with its note's text back in ``field`` (a note gone reads as none; a redacted one as it is)."""
    out = []
    for row in rows:
        ref = row.get(NOTE_SK, {}).get('S', '')
        out.append({**row, field: {'S': notes[ref]}} if ref in notes else row)
    return out


def typed_history_rows(client: Any, table: str, ws: str, run_id: str, prefix: str,
                       field: str) -> list[dict[str, Any]]:
    """Every history row of the run whose sort key starts with ``prefix`` (``RUNLOG#``, ``TASKLOG#``), in sort-key
    order: those written before 8.00.00 in its partition, their note inline, and those since in its audit partition,
    each with its note's text in ``field`` (one Query of each partition, and one of its notes when any row names one)."""
    old = partition_rows(client, table, run_pk(ws, run_id), prefix)
    new = partition_rows(client, table, history_pk(ws, run_id), prefix)
    notes: dict[str, str] = {}
    if any(NOTE_SK in row for row in new):
        notes = {str(row['sk']['S']): str(row.get(NOTE, {}).get('S', ''))
                 for row in partition_rows(client, table, run_pk(ws, run_id), note_sk(prefix))}
    return sorted([*old, *_joined(new, notes, field)], key=lambda row: str(row['sk']['S']))
