"""What a job's DynamoDB calls ask for, read from botocore's own parameters before each call (its
``provide-client-params`` event): the retention and export suites hold their Scans and Queries to it."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any


def record_params(client: Any, operation: str, tables: set[str],
                  pick: Callable[[dict[str, Any]], str]) -> tuple[list[str], Callable[[], None]]:
    """From now on, ``pick`` of each ``operation`` (``'Scan'``, ``'Query'``) ``client`` sends to one of ``tables``:
    the list it fills, and the call that stops the recording."""
    seen: list[str] = []
    event = f'provide-client-params.dynamodb.{operation}'

    def record(params: dict[str, Any], **_kwargs: Any) -> None:
        if params.get('TableName') in tables:
            seen.append(pick(params))

    client.meta.events.register(event, record)
    return seen, lambda: client.meta.events.unregister(event, record)


def table_name(params: dict[str, Any]) -> str:
    """The table a call names."""
    return str(params['TableName'])


def queried_partition(params: dict[str, Any]) -> str:
    """The partition a Query names in its ``:p`` value."""
    return str(params['ExpressionAttributeValues'][':p'])
