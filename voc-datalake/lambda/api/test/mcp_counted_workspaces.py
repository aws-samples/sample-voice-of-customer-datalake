"""voc-workspaces for the global MCP endpoint's workspace suites (test_mcp_global_workspace_open.py, the 3h-S9 status
check; test_mcp_global_deployment_token_moved.py, the route split's slice D): a moto table whose GetItems' keys are
counted, the handler pointed at it with its warm workspace status check fresh, and a global token's row (the move into
default is read through shared/deployment_freeze.py ``FREEZE``, which lambda/conftest.py answers "not frozen")."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from typing import Any

import pytest
from moto import mock_aws

import mcp_global_handler as h
from shared import mcp_global_tokens as gt
from shared.test.moto_tables import create_pk_sk_table


def token_row(**extra: Any) -> dict:
    """A read token's row made outside any workspace; `extra` adds its workspace, its pin or anything else."""
    return {'pk': gt.GLOBAL_TOKEN_PK, 'sk': gt.token_sk('tok_0123456789abcdef'), 'token_id': 'tok_0123456789abcdef',
            'scope': gt.SCOPE_READ, 'created_by': 'sub-maker', **extra}


@contextmanager
def counted_workspaces(monkeypatch: pytest.MonkeyPatch, name: str) -> Generator[tuple[Any, list[dict]]]:
    """The table and the keys of every GetItem made of it, in order, while the handler reads it afresh."""
    with mock_aws():
        table = create_pk_sk_table(name)
        reads: list[dict] = []
        real = table.get_item

        def counted(**kwargs: Any) -> Any:
            reads.append(kwargs['Key'])
            return real(**kwargs)

        monkeypatch.setattr(table, 'get_item', counted)
        monkeypatch.setattr(h, 'get_workspaces_table', lambda: table)
        monkeypatch.setattr(h, '_workspace_status', None)
        yield table, reads
