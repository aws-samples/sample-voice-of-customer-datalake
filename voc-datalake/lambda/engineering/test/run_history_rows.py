"""Test support (8.00.00, stream A5): a run's history rows and their note rows as a resource table holds them
(engineering/run_history.py), for the suites that check what a run recorded."""
from __future__ import annotations

from typing import Any

from boto3.dynamodb.conditions import Key

from engineering.run_history import NOTE, NOTE_SK
from engineering.runtime.runs import run_pk


def history_rows(table: Any, run_id: str, prefix: str) -> list[dict[str, Any]]:
    """The run's history rows whose sort key starts with ``prefix``, in sort-key order (a resource table's items)."""
    return table.query(KeyConditionExpression=Key('pk').eq(run_pk(run_id)) & Key('sk').begins_with(prefix))['Items']


def note_of(table: Any, run_id: str, row: dict[str, Any]) -> str | None:
    """The text of the note row ``row`` names (``note_sk``), None when it names none or the note row is not there."""
    sk = row.get(NOTE_SK)
    if not isinstance(sk, str):
        return None
    item = table.get_item(Key={'pk': run_pk(run_id), 'sk': sk}).get('Item')
    return None if item is None else str(item[NOTE])
