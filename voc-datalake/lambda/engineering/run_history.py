"""A run's history rows, who made each change and the notes people typed on them (8.00.00, streams A5 and R3A;
TENETS.md D1, D4, D5).

A run keeps who changed what and when as rows of their own (D4): ``RUNLOG#…`` (its status changes, a person's signals,
a caps raise: runtime/runs.py, runtime/run_caps_raise.py) and ``TASKLOG#…`` (each move of a task on its board:
board/model.py ``Move``), each create-only. Since 8.00.00 they are audit rows, in the run's own audit partition,
``WS#<ws>#AUDIT#engineering#run#<run>`` (``history_pk``), sort keys as before: the audit-row guard
(lib/utils/audit-row-guard.ts) lets their writers (the supervisor, the delivery function, the start function, the board)
put them and no role change or delete them. So such a row names nobody: who made the change is a row of its own in the
run's partition (which is no audit partition), ``WS#<ws>#RUN#<run>`` / ``ACTOR#<the log row's sort key>``
(``{pk, sk, actor}``: the person's Cognito ``sub``, the board's ``human:<sub>``, an agent's id or the supervisor's
label), written in the same transaction, create-only; the log row names it by ``actor_sk``, a reference that is unique
in the run and says nothing of the person. An erasure by email rewrites that row's ``actor`` to the erased marker
(jobs/retention/engineering_actors.py, the owner's option C of 2026-12-08): the run's history still says that a person
did each thing and when, never who, while the log row stays as it was written. Every actor goes there, a platform's
too, so a reader never has to judge which value is a person's. A workspace's export holds both rows (its Scan reads
every ``WS#{ws}#`` row); its hard delete keeps the audit rows, as every ``WS#{ws}#AUDIT#…`` row, and deletes the
run's partition, the actor rows with it.

What a person typed (a signal's note, a caps raise's reason, a block's reason) is never on such a row either: it is a
row of its own in the run's partition, ``WS#<ws>#RUN#<run>`` / ``NOTE#<the log row's sort key>`` (``{pk, sk, note}``),
written in the same transaction, create-only, which an erasure by email can redact (the free-text rule) while the log
row stays as it was written. The log row names it by ``note_sk``.

The rows written before 8.00.00 stay in the run's partition as they were, their actor and note inline (``note`` on a
``RUNLOG#`` row, ``reason`` on a ``TASKLOG#`` one), where the erasure still rewrites them. Every reader reads both
partitions (``typed_history_rows``, each new row with its actor and note back in place; the monitor's run origin,
monitor.py ``origin``; the erasure's walk, jobs/retention/engineering_actors.py).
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
#: (R3A) An actor row's sort-key prefix, in the run's partition (jobs/retention/engineering_actors.py walks it).
ACTOR_PREFIX: Final = 'ACTOR#'
#: The actor row's value (the log row's ``actor`` as it was given), and the log row's reference to its actor row.
ACTOR: Final = 'actor'
ACTOR_SK: Final = 'actor_sk'


def note_sk(log_sk: str) -> str:
    """The sort key of the note row of the log row ``log_sk``."""
    return f'{NOTE_PREFIX}{log_sk}'


def actor_sk(log_sk: str) -> str:
    """The sort key of the actor row of the log row ``log_sk``."""
    return f'{ACTOR_PREFIX}{log_sk}'


def history_pk(ws: str, run_id: str) -> str:
    """The run's audit partition, where its history rows are written since 8.00.00."""
    return f'WS#{ws}#{RUN_HISTORY_FAMILY}#{run_id}'


def plain_rows(log: Mapping[str, Any], field: str | None, ws: str, run_id: str) -> list[dict[str, Any]]:
    """A history row of plain values (a resource table's, or its client's transactions: runs.py), as it is written:
    in the run's audit partition without ``actor`` and without ``field`` (None: no typed text), then its actor row
    when it named one and its note row when ``field`` held text, in that order."""
    row = {**log, 'pk': history_pk(ws, run_id)}
    sort_key = str(log['sk'])
    side: list[dict[str, Any]] = []
    actor = row.pop(ACTOR, None)
    if isinstance(actor, str) and actor:
        row[ACTOR_SK] = actor_sk(sort_key)
        side.append({'pk': run_pk(ws, run_id), 'sk': row[ACTOR_SK], ACTOR: actor})
    text = row.pop(field, None) if field else None
    if isinstance(text, str) and text:
        row[NOTE_SK] = note_sk(sort_key)
        side.append({'pk': run_pk(ws, run_id), 'sk': row[NOTE_SK], NOTE: text})
    return [row, *side]


def typed_rows(log: Mapping[str, Any], field: str | None, ws: str, run_id: str) -> list[dict[str, Any]]:
    """``plain_rows`` for a low-level item (``{'S': …}``: the board's)."""
    row = {**log, 'pk': {'S': history_pk(ws, run_id)}}
    sort_key = str(log['sk']['S'])
    side: list[dict[str, Any]] = []
    actor = row.pop(ACTOR, {}).get('S', '')
    if actor:
        row[ACTOR_SK] = {'S': actor_sk(sort_key)}
        side.append({'pk': {'S': run_pk(ws, run_id)}, 'sk': row[ACTOR_SK], ACTOR: {'S': actor}})
    text = row.pop(field, {}).get('S', '') if field else ''
    if text:
        row[NOTE_SK] = {'S': note_sk(sort_key)}
        side.append({'pk': {'S': run_pk(ws, run_id)}, 'sk': row[NOTE_SK], NOTE: {'S': text}})
    return [row, *side]


def _joined(rows: Iterable[dict[str, Any]], actors: Mapping[str, str], notes: Mapping[str, str],
            field: str) -> list[dict[str, Any]]:
    """Each low-level row with its actor's value back in ``actor`` and its note's text in ``field`` (an actor or a
    note gone reads as none; an erased or a redacted one as it is)."""
    out = []
    for row in rows:
        joined = dict(row)
        actor = actors.get(row.get(ACTOR_SK, {}).get('S', ''))
        if actor is not None:
            joined[ACTOR] = {'S': actor}
        note = notes.get(row.get(NOTE_SK, {}).get('S', ''))
        if note is not None:
            joined[field] = {'S': note}
        out.append(joined)
    return out


def _side_values(client: Any, table: str, ws: str, run_id: str, prefix: str, name: str) -> dict[str, str]:
    """The run partition's rows under ``prefix`` (its actor or note rows of one history prefix): sort key to ``name``."""
    return {str(row['sk']['S']): str(row.get(name, {}).get('S', ''))
            for row in partition_rows(client, table, run_pk(ws, run_id), prefix)}


def typed_history_rows(client: Any, table: str, ws: str, run_id: str, prefix: str,
                       field: str) -> list[dict[str, Any]]:
    """Every history row of the run whose sort key starts with ``prefix`` (``RUNLOG#``, ``TASKLOG#``), in sort-key
    order: those written before 8.00.00 in its partition, their actor and note inline, and those since in its audit
    partition, each with its actor's value in ``actor`` and its note's text in ``field`` (one Query of each partition,
    and one of its actor rows and one of its notes when any row names one)."""
    old = partition_rows(client, table, run_pk(ws, run_id), prefix)
    new = partition_rows(client, table, history_pk(ws, run_id), prefix)
    actors = (_side_values(client, table, ws, run_id, actor_sk(prefix), ACTOR)
              if any(ACTOR_SK in row for row in new) else {})
    notes = (_side_values(client, table, ws, run_id, note_sk(prefix), NOTE)
             if any(NOTE_SK in row for row in new) else {})
    return sorted([*old, *_joined(new, actors, notes, field)], key=lambda row: str(row['sk']['S']))
