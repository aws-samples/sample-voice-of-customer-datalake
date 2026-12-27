"""voc-engineering-proposals (8.00.00, G155): the engineering runtime's writer of the learning loop's rows.

Invoked synchronously, by name, by voc-engineering-runtime alone (its role holds the one invoke; nothing else is
granted one): ``{"op", "ws", ..., "engineering_scope"?}`` in, ``{"ok": true, ...}`` or a store's refusal out
(proposals/writer.py). It runs in the scope the event names (shared/engineering_scope.py ``scope_of_event``) and
writes only in that scope's partitions.
"""
from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

from engineering.proposals.writer import answer
from shared.aws import get_dynamodb_client
from shared.engineering_scope import scope_of_event, use_scope
from shared.invocation_cost import measure_invocation_cost
from shared.logging import logger


@measure_invocation_cost
def lambda_handler(event: Mapping[str, Any], context: object) -> dict[str, Any]:
    """One learning write (``proposals/wire.py`` ``OPS``), answered; a failure that is no refusal raises."""
    with use_scope(scope_of_event(event)):
        result = answer(event, get_dynamodb_client(), os.environ['ENGINEERING_TABLE'])
    error = result.get('error')
    logger.info('engineering proposals', extra={
        'op': str(event.get('op'))[:40], 'ok': result.get('ok') is True,
        'refused': error.get('type') if isinstance(error, Mapping) else None})
    return result
