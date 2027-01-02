"""What a job's DynamoDB calls ask for, read from botocore's own parameters before each call (its
``provide-client-params`` event): the retention and export suites hold their Scans and Queries to it."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any


def record_params[T](client: Any, operation: str, tables: set[str] | None,
                     pick: Callable[[dict[str, Any]], T]) -> tuple[list[T], Callable[[], None]]:
    """From now on, ``pick`` of each ``operation`` (``'Scan'``, ``'Query'``, ``'UpdateItem'``) ``client`` sends to one
    of ``tables`` (None: to any table): the list it fills, and the call that stops the recording."""
    seen: list[T] = []
    event = f'provide-client-params.dynamodb.{operation}'

    def record(params: dict[str, Any], **_kwargs: Any) -> None:
        if tables is None or params.get('TableName') in tables:
            seen.append(pick(params))

    client.meta.events.register(event, record)
    return seen, lambda: client.meta.events.unregister(event, record)


def table_name(params: dict[str, Any]) -> str:
    """The table a call names."""
    return str(params['TableName'])


def updated_names(params: dict[str, Any]) -> tuple[str, set[str]]:
    """An UpdateItem's partition, and every attribute it names (its key's included)."""
    return str(params['Key']['pk']), {'pk', 'sk', *(params.get('ExpressionAttributeNames') or {}).values()}


def queried_partition(params: dict[str, Any]) -> str:
    """The partition a Query names in its ``:p`` value."""
    return str(params['ExpressionAttributeValues'][':p'])
