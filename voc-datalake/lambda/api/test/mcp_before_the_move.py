"""The global MCP endpoint as its suites were written for it: before the move into default (the route split, slice
D: a token made outside any workspace reads the cut-over's mark, api/mcp_global_handler.py ``_deployment_moved``).
Imported by a suite (``from mcp_before_the_move import before_the_move  # noqa: F401``), its autouse fixture answers
"not moved" without reading the mark, whatever the suite's clock; the move's own tests
(test_mcp_global_deployment_token_moved.py, test_mcp_global_workspace_open.py) set theirs. A module of its own, not
api/test/conftest.py, so only the suites that import it are touched."""
from __future__ import annotations

import pytest

import mcp_global_handler


@pytest.fixture(autouse=True)
def before_the_move(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mcp_global_handler, '_deployment_moved', lambda _now=None: False)
