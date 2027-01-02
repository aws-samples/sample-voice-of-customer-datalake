"""HTTP doubles for the signed-request seams (a ``post(url, body, headers, timeout) -> (status, body)``)."""
from __future__ import annotations

import json
from typing import Any


class RecordedPost:
    """A ``post`` that records each request (``sent``: url, the JSON body decoded, headers, timeout) and answers
    ``status`` with ``payload`` (bytes as they are, anything else as JSON)."""

    def __init__(self, status: int, payload: object) -> None:
        self.status, self.payload = status, payload
        self.sent: list[tuple[str, dict[str, Any], dict[str, str], float]] = []

    def _answer(self) -> tuple[int, object]:
        return self.status, self.payload

    def __call__(self, url: str, body: bytes, headers: dict[str, str], timeout: float) -> tuple[int, bytes]:
        self.sent.append((url, json.loads(body), headers, timeout))
        status, payload = self._answer()
        return status, payload if isinstance(payload, bytes) else json.dumps(payload).encode()


class RecordedPosts(RecordedPost):
    """``RecordedPost`` answering ``answers`` (status, payload) in order, one a request."""

    def __init__(self, *answers: tuple[int, object]) -> None:
        super().__init__(0, None)
        self.answers = list(answers)

    def _answer(self) -> tuple[int, object]:
        return self.answers.pop(0)
