"""The DynamoDB requests an erasure's walk sends, as they go on the wire (botocore's ``before-call`` event): what the
suites hold against the IAM grants of lib/stacks/retention-worker.ts and retention-people-fields.ts."""
from __future__ import annotations

import json
from collections.abc import Callable, Generator, Iterable
from contextlib import contextmanager
from typing import Any


@contextmanager
def each_request(clients: Iterable[Any], handle: Callable[[str, dict[str, Any]], None]) -> Generator[None]:
    """``handle(operation, its wire request body)`` of every DynamoDB request any of ``clients`` sends meanwhile."""
    def record(model: Any, params: dict[str, Any], **_kwargs: Any) -> None:
        handle(model.name, json.loads(params.get('body') or b'{}'))

    all_events = [client.meta.events for client in clients]
    for events in all_events:
        events.register('before-call.dynamodb', record)
    try:
        yield
    finally:
        for events in all_events:
            events.unregister('before-call.dynamodb', record)


@contextmanager
def wire_requests(client: Any, keep: Callable[[str, dict[str, Any]], bool]) -> Generator[list[tuple[str, dict[str, Any]]]]:
    """Every DynamoDB request ``client`` sends meanwhile that ``keep(operation, body)`` takes, as ``(operation, its
    wire request body)``."""
    sent: list[tuple[str, dict[str, Any]]] = []

    def collect(operation: str, body: dict[str, Any]) -> None:
        if keep(operation, body):
            sent.append((operation, body))

    with each_request([client], collect):
        yield sent
