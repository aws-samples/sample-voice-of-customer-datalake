"""The github_issues webhook's check that a GitHub App is a workspace's own (8.00.00, handler.py
``workspace_owns_app``): its App row in the workspace's connections partition of voc-agents, read with the projection
the webhook role may read (the row's key and ``removed``), kept a minute, and failing closed (no table named, a failed
read: not the workspace's)."""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from github_issues.webhook import handler

WS = "ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"
APP_ID = "4242"
TABLE = "voc-agents"


class FakeAgents:
    """voc-agents' GetItem over ``rows`` (key tuple -> row); ``fail`` raises a throttle instead."""

    def __init__(self, rows: dict[tuple[str, str], dict]):
        self.rows = rows
        self.reads: list[dict[str, Any]] = []
        self.fail = False

    def get_item(self, **request: Any) -> dict:
        self.reads.append(request)
        if self.fail:
            raise ClientError({"Error": {"Code": "ProvisionedThroughputExceededException"}}, "GetItem")
        key = request["Key"]
        row = self.rows.get((key["pk"], key["sk"]))
        return {} if row is None else {"Item": {"pk": key["pk"], **row}}


@pytest.fixture
def agents(monkeypatch):
    monkeypatch.setenv(handler.APP_OWNERS_TABLE_ENV, TABLE)
    fake = FakeAgents({(f"CONNECTIONS#{WS}", f"GITHUB_APP#{APP_ID}"): {}})
    resource = MagicMock()
    resource.Table.side_effect = lambda name: fake if name == TABLE else None
    with patch.object(handler, "get_dynamodb_resource", return_value=resource), \
            patch.dict(handler._APP_OWNERS, clear=True):
        yield fake


def test_the_workspaces_own_app_is_its_own_read_with_the_roles_projection(agents):
    assert handler.workspace_owns_app(WS, APP_ID) is True
    assert agents.reads == [{
        "Key": {"pk": f"CONNECTIONS#{WS}", "sk": f"GITHUB_APP#{APP_ID}"}, "ConsistentRead": True,
        "ProjectionExpression": "pk, #removed", "ExpressionAttributeNames": {"#removed": "removed"},
    }]


@pytest.mark.usefixtures("agents")
@pytest.mark.parametrize(("ws", "app_id"), [
    ("ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9", APP_ID),  # another workspace's App (A's id typed into B's config)
    (WS, "9999"),  # an App the workspace never made
])
def test_an_app_without_its_row_in_the_workspace_is_not_its_own(ws, app_id):
    assert handler.workspace_owns_app(ws, app_id) is False


def test_a_removed_app_is_not_its_own(agents):
    agents.rows[(f"CONNECTIONS#{WS}", f"GITHUB_APP#{APP_ID}")] = {"removed": True}
    assert handler.workspace_owns_app(WS, APP_ID) is False


def test_without_the_table_named_no_app_is_a_workspaces_and_nothing_is_read(agents, monkeypatch):
    monkeypatch.delenv(handler.APP_OWNERS_TABLE_ENV)
    assert handler.workspace_owns_app(WS, APP_ID) is False
    assert agents.reads == []


def test_a_failed_read_is_not_its_own_and_is_not_kept(agents):
    agents.fail = True
    assert handler.workspace_owns_app(WS, APP_ID) is False
    agents.fail = False
    assert handler.workspace_owns_app(WS, APP_ID) is True
    assert len(agents.reads) == 2


def test_an_answer_is_kept_for_a_while(agents):
    for _ in range(3):
        assert handler.workspace_owns_app(WS, APP_ID) is True
        assert handler.workspace_owns_app(WS, "9999") is False
    assert len(agents.reads) == 2


@pytest.mark.usefixtures("agents")
def test_a_full_cache_starts_again_empty(monkeypatch):
    monkeypatch.setattr(handler, "MAX_APP_OWNERS", 2)
    for app_id in ("1", "2", "3"):
        handler.workspace_owns_app(WS, app_id)
    assert list(handler._APP_OWNERS) == [(WS, "3")]


def test_the_rows_keys_are_the_engineering_connectors_own():
    """LOCKSTEP: the webhook reads the row the Agents API writes (engineering/connectors/github_apps.py)."""
    from engineering.connectors import app_tokens, github_apps
    from engineering.connectors.connections import partition
    from shared.engineering_scope import use_scope

    with use_scope(WS):
        assert partition() == f"{handler.CONNECTIONS_PARTITION_PREFIX}{WS}"
    assert github_apps.APP_ROW_PREFIX == handler.APP_ROW_PREFIX
    assert app_tokens.APP_OWNERS_TABLE_ENV == handler.APP_OWNERS_TABLE_ENV
