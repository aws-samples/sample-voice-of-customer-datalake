"""Test support (8.00.00, stream A5): a run's history rows and their note rows as a resource table holds them
(engineering/run_history.py), for the suites that check what a run recorded."""
from __future__ import annotations

from typing import Any

from boto3.dynamodb.conditions import Key

from engineering.connectors.identity import current_ws
from engineering.run_history import NOTE, NOTE_SK, history_pk
from engineering.runtime.runs import run_pk


def history_key(run_id: str) -> str:
    """The run's audit partition in the current scope, where its history rows are written since 8.00.00."""
    return history_pk(current_ws(), run_id)


def history_rows(table: Any, run_id: str, prefix: str) -> list[dict[str, Any]]:
    """The run's history rows whose sort key starts with ``prefix``, in sort-key order (a resource table's items), in
    its audit partition, where they are written since 8.00.00."""
    return table.query(KeyConditionExpression=Key('pk').eq(history_key(run_id))
                       & Key('sk').begins_with(prefix))['Items']


def note_of(table: Any, run_id: str, row: dict[str, Any]) -> str | None:
    """The text of the note row ``row`` names (``note_sk``), None when it names none or the note row is not there."""
    sk = row.get(NOTE_SK)
    if not isinstance(sk, str):
        return None
    item = table.get_item(Key={'pk': run_pk(run_id), 'sk': sk}).get('Item')
    return None if item is None else str(item[NOTE])


def as_before_8_00(table: Any, run_id: str) -> None:
    """The run's history rows moved back where a run wrote them before 8.00.00: into its own partition, each note inline
    again (``note`` on a ``RUNLOG#`` row, ``reason`` on a ``TASKLOG#`` one) and its note row gone; the erasure's walks
    still meet such rows on the runs of the time."""
    history = table.query(KeyConditionExpression=Key('pk').eq(history_key(run_id)))['Items']
    for row in history:
        old = {name: value for name, value in row.items() if name != NOTE_SK} | {'pk': run_pk(run_id)}
        text = note_of(table, run_id, row)
        if text is not None:
            old['note' if str(row['sk']).startswith('RUNLOG#') else 'reason'] = text
            table.delete_item(Key={'pk': run_pk(run_id), 'sk': row[NOTE_SK]})
        table.put_item(Item=old)
        table.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})
