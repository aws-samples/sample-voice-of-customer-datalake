"""A run's META marked waiting at a person, for the tests of what the approval step drafts."""
from __future__ import annotations

from typing import Any


def mark_waiting(client: Any, table: str, run_id: str, reason: str = 'flow:approval') -> None:
    """The run's META waiting at a person: ``reason`` its decision point."""
    client.update_item(
        TableName=table, Key={'pk': {'S': f'WS#default#RUN#{run_id}'}, 'sk': {'S': 'META'}},
        UpdateExpression='SET #status = :human, needs_human = :reason', ExpressionAttributeNames={'#status': 'status'},
        ExpressionAttributeValues={':human': {'S': 'needs_human'}, ':reason': {'S': reason}})
