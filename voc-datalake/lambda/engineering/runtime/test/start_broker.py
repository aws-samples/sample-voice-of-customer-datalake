"""What the start suites share (test_engineering_agent_start.py, test_engineering_review_start.py): the broker's
function URL answering ``head`` (or refusing with a status), wired in for voc-engineering-start, the ``head`` request a
start sends, and the suite's run: a start with changes, its META read back, and that META after a refused start."""
from __future__ import annotations

import io
import json
import urllib.error
from dataclasses import dataclass
from email.message import Message
from typing import Any

import boto3
import pytest

from engineering.learning import reactions_broker
from engineering.runtime import handler
from engineering.runtime.runs import meta_key
from engineering.runtime.test.broker_stub import Answer
from engineering.runtime.test.conftest import TABLE


class HeadBroker:
    """The broker's function URL: ``head`` answered with ``found``'s result for the request's args, or a refusal
    ``status`` (with ``reason`` as its error)."""

    def __init__(self, state: str | None = 'open', status: int = 200, reason: str = '') -> None:
        self.state, self.status, self.reason = state, status, reason
        self.sent: list[dict[str, Any]] = []

    def found(self, args: dict[str, Any]) -> dict[str, Any]:
        """The ``head`` result for ``args`` (each suite's own: an issue's or a pull request's)."""
        raise NotImplementedError

    def open(self, request: Any, timeout: float) -> Any:
        del timeout
        self.sent.append(json.loads(request.data))
        if self.status != 200:
            body = io.BytesIO(json.dumps({'error': self.reason}).encode())
            raise urllib.error.HTTPError(request.full_url, self.status, 'refused', Message(), body)
        return Answer(json.dumps({'result': self.found(self.sent[-1]['args'])}).encode())


def wire_broker[B: HeadBroker](monkeypatch: pytest.MonkeyPatch, fake: B) -> B:
    """``fake`` as the broker the start reads, with the launch's hand-on a no-op."""
    monkeypatch.setattr(reactions_broker, '_OPENER', fake)
    monkeypatch.setattr(handler, '_hand_on_launch', lambda *_handed: None)
    return fake


def head_request(**more: Any) -> dict[str, Any]:
    """The ``head`` request a start of example-org/shop's ``main`` on connection ``shop`` sends, with ``more``."""
    return {'operation': 'head', 'args': {'connection': 'shop', 'repository': 'example-org/shop', 'branch': 'main',
                                          **more}}


@dataclass(frozen=True)
class StartSuite:
    """A start suite's run: ``event`` (voc-engineering-start's) starting run ``run_id``."""

    run_id: str
    event: dict[str, Any]

    def start(self, **change: Any) -> dict[str, Any]:
        """voc-engineering-start's answer to the event with ``change``."""
        return handler.start_handler({**self.event, **change}, None)

    def meta(self) -> dict[str, Any] | None:
        """The run's META, None before its start wrote it."""
        table = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
        return table.get_item(Key=meta_key(self.run_id)).get('Item')

    def refused(self, monkeypatch: pytest.MonkeyPatch, fake: HeadBroker, kind: type[Exception],
                refusal: str) -> dict[str, Any] | None:
        """The run's META after its start raised ``kind`` matching ``refusal`` with ``fake`` as the broker (None: the
        refused start wrote nothing)."""
        monkeypatch.setattr(reactions_broker, '_OPENER', fake)
        with pytest.raises(kind, match=refusal):
            self.start()
        return self.meta()
