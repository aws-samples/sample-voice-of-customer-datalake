"""The board pool's PreSignUp trigger and a review link kept in a workspace (docs/multi-workspace.md, the project plan,
3e, 7.37.00; 3h-S5).

A link made in a workspace is that workspace's own row, and its ``DOCSHARE#{id}`` row only routes to it
(``workspace_id``). The trigger reads the ``DOCSHARE#`` row as before and resolves the workspace from it; for a routing
row it reads the workspace's status in voc-workspaces first (``WS#{ws}`` / ``META``, projected to its keys and
``status``), and only while that says ``active`` the link from the workspace's own row, kept only when it is that id's.
A workspace being deleted, or gone, admits nobody and nothing of it is read. A routing row naming anything but a
workspace id admits nobody either, and a routing row is never itself read as a link. A deployment's link sends the one
GetItem it always sent, and no status read.

Since 8.00.00 (G78) every row of a link is keyed by its stored id, the id's hash (``STORED``): the trigger reads the
hashed key first, and the raw one only when it holds no row (a link made before 8.00.00, ``LEGACY``'s cases).
"""
from __future__ import annotations

import logging
import time
from typing import Any

import pytest
from moto import mock_aws

from auth import board_triggers
from shared.participants_settings import SETTINGS_KEY
from shared.review_share_audience import share_key, share_key_id, workspace_link_key, workspace_meta_key
from shared.test.moto_tables import create_pk_sk_table

SHARE_ID = 'shr_' + 'a' * 32
#: The link's stored id (8.00.00): every row of it is keyed by this, never by ``SHARE_ID``.
STORED = share_key_id(SHARE_ID)
WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
REVIEWER = 'reviewer@elsewhere.example'
ANYONE = {'mode': 'anyone', 'domains': [], 'emails': []}
STATUS_READ = {'Key': workspace_meta_key(WS_A), 'ConsistentRead': True, 'ProjectionExpression': '#pk, #sk, #status',
               'ExpressionAttributeNames': {'#pk': 'pk', '#sk': 'sk', '#status': 'status'}}


@pytest.fixture
def projects(monkeypatch):
    """voc-projects, voc-participants (whose settings admit only the company domain) and voc-workspaces (A active, B
    being deleted), in one moto context."""
    monkeypatch.setenv('PARTICIPANTS_TABLE', 'participants')
    monkeypatch.setenv('PROJECTS_TABLE', 'projects')
    monkeypatch.setenv('WORKSPACES_TABLE', 'workspaces')
    with mock_aws():
        create_pk_sk_table('participants').put_item(Item={**SETTINGS_KEY, 'company_domains': ['example.com']})
        workspaces = create_pk_sk_table('workspaces')
        for workspace_id, status in ((WS_A, 'active'), (WS_B, 'deleting')):
            workspaces.put_item(Item={**workspace_meta_key(workspace_id), 'status': status, 'name': workspace_id})
        table = create_pk_sk_table('projects')
        for name in ('_table', '_projects', '_workspaces'):
            monkeypatch.setattr(board_triggers, name, None)
        yield table
    for name in ('_table', '_projects', '_workspaces'):
        monkeypatch.setattr(board_triggers, name, None)


def _recording(table: Any, calls: list[dict[str, Any]]) -> type:
    """A table stand-in that records every GetItem in ``calls`` and its table's name in ``SEQUENCE`` (each still
    answered by ``table``)."""

    class Recording:
        def get_item(self, **request: Any) -> dict:
            calls.append(request)
            SEQUENCE.append(table.name)
            return table.get_item(**request)

    return Recording


#: The tables the trigger read, in the order it read them, across voc-projects and voc-workspaces (``sequence``).
SEQUENCE: list[str] = []


@pytest.fixture
def sequence() -> list[str]:
    SEQUENCE.clear()
    return SEQUENCE


@pytest.fixture
def reads(projects, sequence, monkeypatch) -> list[dict[str, Any]]:  # noqa: ARG001 - the sequence starts empty
    """Every GetItem the trigger sends to voc-projects, in order."""
    calls: list[dict[str, Any]] = []
    monkeypatch.setattr(board_triggers, 'get_projects_table', _recording(projects, calls))
    return calls


@pytest.fixture
def status_reads(projects, sequence, monkeypatch) -> list[dict[str, Any]]:  # noqa: ARG001 - in projects' moto
    """Every GetItem the trigger sends to voc-workspaces, in order."""
    calls: list[dict[str, Any]] = []
    workspaces = board_triggers.get_workspaces_table()
    monkeypatch.setattr(board_triggers, 'get_workspaces_table', _recording(workspaces, calls))
    return calls


def _link(**extra: Any) -> dict[str, Any]:
    return {'share_id': STORED, 'revoked': False, 'expires_at_epoch': int(time.time()) + 3600, 'audience': ANYONE,
            **extra}


def _route(projects: Any, workspace_id: object) -> None:
    projects.put_item(Item={**share_key(STORED), 'workspace_id': workspace_id, 'routed_at': 'x'})


def _admitted(email: str = REVIEWER, share_id: str = SHARE_ID) -> bool:
    event = {'triggerSource': 'PreSignUp_SignUp', 'response': {},
             'request': {'userAttributes': {'email': email}, 'clientMetadata': {'share_id': share_id}}}
    try:
        board_triggers.pre_sign_up_handler(event, None)
    except board_triggers.SignUpRefusedError:
        return False
    return True


def test_a_link_kept_in_an_active_workspace_admits_its_audience(projects, reads, status_reads, sequence):
    """The status first, then the link from the workspace's own row: the route, the status, the link."""
    _route(projects, WS_A)
    projects.put_item(Item={**workspace_link_key(STORED, WS_A), **_link()})
    assert _admitted()
    assert reads == [{'Key': share_key(STORED), 'ConsistentRead': True},
                     {'Key': workspace_link_key(STORED, WS_A), 'ConsistentRead': True}]
    assert status_reads == [STATUS_READ]
    assert sequence == ['projects', 'workspaces', 'projects']


def test_a_workspace_link_admits_only_its_own_audience(projects):
    _route(projects, WS_A)
    projects.put_item(Item={**workspace_link_key(STORED, WS_A),
                            **_link(audience={'mode': 'list', 'domains': ['partner.example'], 'emails': []})})
    assert (_admitted('someone@partner.example'), _admitted()) == (True, False)


@pytest.mark.parametrize('workspace_id', [WS_B, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'], ids=['deleting', 'gone'])
def test_a_link_of_a_workspace_not_active_admits_nobody_and_is_never_read(projects, reads, caplog, workspace_id):
    """B is being deleted; the other id names no workspace: refused after the status read, the link never read."""
    _route(projects, workspace_id)
    projects.put_item(Item={**workspace_link_key(STORED, workspace_id), **_link()})
    with caplog.at_level(logging.INFO):
        assert not _admitted()
    assert reads == [{'Key': share_key(STORED), 'ConsistentRead': True}]
    assert "the review link's workspace is not active" in caplog.text


def test_without_the_workspaces_table_a_workspace_link_admits_nobody(projects, reads, monkeypatch):
    monkeypatch.delenv('WORKSPACES_TABLE')
    _route(projects, WS_A)
    projects.put_item(Item={**workspace_link_key(STORED, WS_A), **_link()})
    assert not _admitted()
    assert len(reads) == 1


@pytest.mark.parametrize('link', [None, {'share_id': share_key_id('shr_' + 'c' * 32)}, {'workspace_id': WS_A}],
                         ids=['missing', 'another-links', 'a-routing-shape'])
def test_a_routing_row_whose_workspace_holds_no_such_link_admits_nobody(projects, link):
    _route(projects, WS_A)
    if link is not None:
        projects.put_item(Item={**workspace_link_key(STORED, WS_A), **_link(), **link})
    assert not _admitted()


@pytest.mark.parametrize('workspace_id', ['ws_bad', '', 'WS#' + WS_A, f'{WS_A}#x', 7, None])
def test_a_routing_row_naming_no_workspace_id_admits_nobody(projects, workspace_id):
    """Malformed: refused, and never read as the deployment's link (the row carries an audience of its own here)."""
    projects.put_item(Item={**share_key(STORED), 'workspace_id': workspace_id, **_link()})
    assert not _admitted()


def test_a_routing_row_is_never_itself_admitted_as_a_link(projects):
    projects.put_item(Item={**share_key(STORED), 'workspace_id': WS_A, **_link()})
    assert not _admitted()


def test_a_deployments_link_sends_the_one_get_it_always_sent(projects, reads, status_reads):
    projects.put_item(Item={**share_key(STORED), **_link()})
    assert _admitted()
    assert reads == [{'Key': share_key(STORED), 'ConsistentRead': True}]
    assert status_reads == []


# ── G78 (8.00.00): the id is hashed before any read; a link made before keeps working ───────────────────────────


def test_a_new_link_is_found_by_the_hash_of_the_id_alone(projects, reads):
    """Nothing is keyed by the id itself: the row at the raw key is absent, and the hashed key is the one read."""
    projects.put_item(Item={**share_key(STORED), **_link()})
    assert 'Item' not in projects.get_item(Key=share_key(SHARE_ID))
    assert _admitted()
    assert reads == [{'Key': share_key(STORED), 'ConsistentRead': True}]


def test_a_legacy_deployment_link_keyed_by_its_raw_id_still_admits(projects, reads):
    """A link made before 8.00.00 (the legacy window): the hashed key is read first, then the raw one."""
    projects.put_item(Item={**share_key(SHARE_ID), **_link(share_id=SHARE_ID)})
    assert _admitted()
    assert reads == [{'Key': share_key(STORED), 'ConsistentRead': True},
                     {'Key': share_key(SHARE_ID), 'ConsistentRead': True}]


def test_a_legacy_workspace_link_is_routed_and_read_by_its_raw_id(projects, reads, status_reads):
    projects.put_item(Item={**share_key(SHARE_ID), 'workspace_id': WS_A, 'routed_at': 'x'})
    projects.put_item(Item={**workspace_link_key(SHARE_ID, WS_A), **_link(share_id=SHARE_ID)})
    assert _admitted()
    assert reads == [{'Key': share_key(STORED), 'ConsistentRead': True},
                     {'Key': share_key(SHARE_ID), 'ConsistentRead': True},
                     {'Key': workspace_link_key(SHARE_ID, WS_A), 'ConsistentRead': True}]
    assert status_reads == [STATUS_READ]


def test_a_legacy_routes_workspace_row_holding_another_id_admits_nobody(projects):
    """The routed row must be the link of the id it was found under (the constant-time ``routed_share`` check)."""
    projects.put_item(Item={**share_key(SHARE_ID), 'workspace_id': WS_A, 'routed_at': 'x'})
    projects.put_item(Item={**workspace_link_key(SHARE_ID, WS_A), **_link(share_id=STORED)})
    assert not _admitted()


def test_the_stored_hash_presented_as_an_id_reads_and_admits_nothing(projects, reads):
    """A hash read from the table is no credential: only an ``shr_`` id is looked up."""
    projects.put_item(Item={**share_key(STORED), **_link()})
    assert not _admitted(share_id=STORED)
    assert reads == []
