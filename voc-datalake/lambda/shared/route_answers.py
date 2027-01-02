"""A route's own JSON answer, its query text and its engineering store call (``store_call``), the same way in every
Agents API router (agents_handler.py and the ``agents_engineering_*_routes`` modules it includes). Lives in ``shared/``
because ``shared/`` ships with every API bundle."""
from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from typing import Any

from aws_lambda_powertools.event_handler import Response, content_types
from botocore.exceptions import BotoCoreError, ClientError

from shared.exceptions import ServiceUnavailableError
from shared.logging import logger


def json_response(status: int, body: Mapping[str, Any] | list[Any]) -> Response:
    """``body`` as the route's JSON answer, with ``status``."""
    return Response(status_code=status, content_type=content_types.APPLICATION_JSON, body=json.dumps(body))


def query_text(event: Any, name: str) -> str | None:
    """The request's ``name`` query parameter, None when it is absent."""
    value = (event.query_string_parameters or {}).get(name)
    return value if isinstance(value, str) else None


def store_call[T](call: Callable[[], T], refusals: Mapping[type[Exception], Callable[[Any], Exception]], *, log: str,
                  failed: str) -> T:
    """``call()`` of an engineering store, each refusal of a type ``refusals`` names answered with what it maps it to
    (the first type that matches, in order), and a failed AWS call logged (``log``) and answered 503 (``failed``)."""
    try:
        return call()
    except tuple(refusals) as refused:
        answer = next(answer for kind, answer in refusals.items() if isinstance(refused, kind))
        raise answer(refused) from None
    except (ClientError, BotoCoreError) as exc:
        logger.exception(log)
        raise ServiceUnavailableError(failed) from exc
