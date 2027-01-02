"""System errors read by a workspace's admins (8.00.00, shared/system_logs.py ``SearchRequest.workspace``, D8).

The three readers: a workspace's admin sees the lines tagged with their workspace, whole (redacted as every line); the
deployment's admins (no workspace) see the deployment's lines and every workspace's line is dropped and counted, as
before; nobody sees another workspace's lines (a line tagged with A that names B is dropped from A's view too)."""
from __future__ import annotations

import pytest

from shared.system_log_scope import names_only
from shared.system_logs import SearchRequest, search
from shared.test.system_logs_fake import PATTERN, FakeLogs, group, row

NOW = 1_800_000_000.0
WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


@pytest.fixture(autouse=True)
def _pattern(monkeypatch):
    monkeypatch.setenv('SYSTEM_LOG_GROUP_PATTERN', PATTERN)


def _fake() -> FakeLogs:
    return FakeLogs([group('projects-api')], rows=[
        row('projects-api', '2026-10-27 09:00:00.000', level='ERROR', message='deployment avatar failed',
            workspace_id='DEPLOYMENT'),
        row('projects-api', '2026-10-27 09:01:00.000', level='ERROR',
            message=f'alder avatar failed for WS#{WS_A}#PROJECT#p1 (ops@example.com)', workspace_id=WS_A),
        row('projects-api', '2026-10-27 09:02:00.000', level='ERROR', message='bramble avatar failed',
            workspace_id=WS_B),
        row('projects-api', '2026-10-27 09:03:00.000', level='ERROR', message=f'alder copy read {WS_B}',
            workspace_id=WS_A),
        row('projects-api', '2026-10-27 09:04:00.000', level='ERROR', message='untagged failure'),
    ])


def _run(workspace: str | None) -> dict:
    return search(_fake(), SearchRequest(1, 'error', (), workspace=workspace), now=NOW, budget=0.0)


def _messages(body: dict) -> list[str]:
    return [g['message'] for g in body['groups']]


def test_a_workspace_admin_sees_their_own_lines_whole_and_redacted():
    body = _run(WS_A)
    assert body['status'] == 'complete'
    assert len(body['groups']) == 1
    only = body['groups'][0]
    assert only['message'].startswith('alder avatar failed')
    assert only['withheld'] is False
    assert 'ops@example.com' not in str(body)
    # The line tagged with A that names B is withheld and counted; B's, the deployment's and the untagged are not A's.
    assert body['withheld_workspace_lines'] == 1
    assert 'bramble' not in str(body)
    assert 'deployment avatar' not in str(body)
    assert 'untagged' not in str(body)


def test_the_other_workspace_sees_only_its_own():
    body = _run(WS_B)
    assert [m.split()[0] for m in _messages(body)] == ['bramble']
    assert 'alder' not in str(body)
    assert body['withheld_workspace_lines'] == 0


def test_the_deployment_admins_see_no_workspace_line_as_before():
    body = _run(None)
    shown = str(body)
    assert [word for word in ('alder', 'bramble', WS_A, WS_B) if word in shown] == []
    assert body['withheld_workspace_lines'] == 3
    assert any(m.startswith('deployment avatar failed') for m in _messages(body))


@pytest.mark.parametrize(('text', 'only_a'), [
    ('nothing named', True),
    (f'{WS_A} and WS#{WS_A}#X', True),
    (f'{WS_A} and {WS_B}', False),
    (f'WS#{WS_B}#PROJECT', False),
    ('a bare WS# key', False),
    (f'GSI_WS#{WS_A}', True),
])
def test_names_only(text, only_a):
    assert names_only(text, WS_A) is only_a
