"""Each scope's pass of a scheduled fan-out is attributed to that scope (8.00.00, G8; TENETS.md D8).

The memory scanner and memory retention, the brief dispatch, the agent heartbeat and the trial expiry run on a
schedule, as the deployment, over every workspace. Each pass over one workspace's rows runs inside
``usage_meter.attributed(<its id>)`` (the deployment's own pass inside ``attributed(None)``, DEPLOYMENT), so every line
the shared logger writes there carries that workspace's ``workspace_id`` (shared/usage_meter.py, the filter
shared/system_log_scope.py ``tag_record`` reads) and the deployment's System logs hold it back. Each test records the
attribution a collaborator of the pass saw, which is the tag its lines get; and after the pass the attribution is what
it was before (UNATTRIBUTED, as a scheduled invocation starts). The plugin tick's fan-out has its own case beside the
ingestor's tests (plugins/_shared/test/test_tick_and_webhook_attribution.py); the call sites are pinned in
test_usage_meter.py ``ATTRIBUTING_FUNCTIONS``.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock

import pytest

from agents.heartbeat import handler as heartbeat
from briefing import dispatch as brief_dispatch
from jobs.trial_expiry import handler as trial_expiry
from memory.retention import handler as retention
from memory.scanner import handler as scanner
from shared import usage_meter
from shared.usage_meter import DEPLOYMENT, UNATTRIBUTED, current_attribution
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS = 'ws_7ZZZZZZZZZZZZZZZZZZZZZZZZZ'
NOW = datetime(2026, 12, 26, 9, 0, tzinfo=UTC)


def _scope(ws: str) -> WorkspaceScope:
    return scope_from_message({WORKSPACE_FIELD: ws})


def _id_of(workspace: WorkspaceScope | None) -> str | None:
    """The id a collaborator was called for (None: the deployment's rows)."""
    return None if workspace is None else workspace.ws


@pytest.fixture(autouse=True)
def fresh_invocation() -> Iterator[None]:
    """Each test starts as a scheduled invocation does: nothing attributed."""
    usage_meter.reset()
    yield
    usage_meter.reset()


def _context() -> MagicMock:
    context = MagicMock()
    context.get_remaining_time_in_millis.return_value = 600_000
    return context


# ── Memory scanner ──────────────────────────────────────────────────────────

def _session(ws: str | None, session_id: str) -> dict[str, Any]:
    session: dict[str, Any] = {'owner_sub': 'sub-1', 'session_id': session_id, 'message_count': 3,
                               'updated_at': '2026-12-26T08:00:00+00:00'}
    return session if ws is None else {**session, 'workspace': _scope(ws)}


def test_the_scanner_reads_each_scope_s_cursors_inside_that_scope(monkeypatch):
    seen: list[tuple[str | None, str]] = []

    def get_cursors(_table: object, _ids: list[str], *, workspace: WorkspaceScope | None) -> dict:
        seen.append((_id_of(workspace), current_attribution()))
        return {}

    monkeypatch.setattr(scanner.store, 'get_cursors', get_cursors)
    scanner._cursors(object(), [_session(None, 's0'), _session(WS, 's1'), _session(OTHER_WS, 's2')])
    assert seen == [(None, DEPLOYMENT), (WS, WS), (OTHER_WS, OTHER_WS)]
    assert current_attribution() == UNATTRIBUTED


def test_the_scanner_reads_a_workspace_s_status_inside_it_and_its_failure_line_too(monkeypatch):
    seen: list[str] = []

    def is_active(_table: object, ws: str) -> bool:
        seen.append(current_attribution())
        if ws == OTHER_WS:
            raise RuntimeError('throttled')
        return True

    monkeypatch.setattr(scanner, 'is_active', is_active)
    warned: list[str] = []
    monkeypatch.setattr(scanner.logger, 'warning', lambda *_args, **_kwargs: warned.append(current_attribution()))
    assert (scanner._active(object(), WS), scanner._active(object(), OTHER_WS)) == (True, False)
    assert (seen, warned) == ([WS, OTHER_WS], [OTHER_WS])
    assert current_attribution() == UNATTRIBUTED


def test_the_scanner_saves_each_session_s_cursor_inside_its_scope(monkeypatch):
    sessions = [_session(None, 's0'), _session(WS, 's1')]
    saved: list[tuple[str, str | None, str]] = []

    def save_cursor(_table: object, session_id: str, _fields: dict, *, now: datetime,
                    workspace: WorkspaceScope | None) -> None:
        assert now == NOW
        saved.append((session_id, _id_of(workspace), current_attribution()))

    monkeypatch.setattr(scanner, 'get_conversations_table', object)
    monkeypatch.setattr(scanner.store, 'get_memory_table', object)
    monkeypatch.setattr(scanner, 'MEMORY_QUEUE_URL', 'https://sqs.example/queue')
    monkeypatch.setattr(scanner, 'idle_sessions', lambda *_args: sessions)
    monkeypatch.setattr(scanner, '_unless_frozen', lambda found: (found, None))
    monkeypatch.setattr(scanner, '_in_active_workspaces', lambda found: found)
    monkeypatch.setattr(scanner, '_cursors', lambda *_args: {})
    monkeypatch.setattr(scanner.store, 'session_message', lambda *_args, **_kwargs: {})
    monkeypatch.setattr(scanner, '_send_batch', lambda messages: set(range(len(messages))))
    monkeypatch.setattr(scanner.store, 'save_cursor', save_cursor)
    assert scanner.scan_and_enqueue(NOW, lambda: 600_000) == {'scanned': 2, 'enqueued': 2}
    assert saved == [('s0', None, DEPLOYMENT), ('s1', WS, WS)]
    assert current_attribution() == UNATTRIBUTED


# ── Memory retention ────────────────────────────────────────────────────────

def test_retention_sweeps_each_scope_inside_it(monkeypatch):
    seen: list[tuple[str | None, str]] = []

    def query_status(*_args: object, workspace: WorkspaceScope | None, **_kwargs: object) -> Iterator[dict]:
        seen.append((_id_of(workspace), current_attribution()))
        return iter(())

    monkeypatch.setattr(retention.store, 'query_status', query_status)
    archived = {'expired': 0, 'decayed': 0}
    for workspace in (None, _scope(WS)):
        assert retention._sweep_one(object(), NOW, lambda: 600_000, workspace, archived) == (0, False)
    calls = len(retention.policy.SCOPES) * len(retention.SWEPT_STATUSES)
    assert seen == [(None, DEPLOYMENT)] * calls + [(WS, WS)] * calls
    assert current_attribution() == UNATTRIBUTED


def test_retention_s_budget_line_inside_a_workspace_is_that_workspace_s(monkeypatch):
    monkeypatch.setattr(retention.store, 'query_status', lambda *_args, **_kwargs: iter([{'pk': 'x'}]))
    warned: list[str] = []
    monkeypatch.setattr(retention.logger, 'warning', lambda *_args, **_kwargs: warned.append(current_attribution()))
    archived = {'expired': 0, 'decayed': 0}
    assert retention._sweep_one(object(), NOW, lambda: 0, _scope(WS), archived) == (0, True)
    assert warned == [WS]
    assert current_attribution() == UNATTRIBUTED


# ── Brief dispatch ──────────────────────────────────────────────────────────

def test_the_brief_dispatch_passes_each_scope_inside_it(monkeypatch):
    seen: list[str] = []

    def subscribers(_table: object, _workspace: WorkspaceScope | None) -> Iterator[dict]:
        seen.append(current_attribution())
        return iter(())

    monkeypatch.setattr(brief_dispatch, 'subscribers', subscribers)
    for workspace in (None, _scope(WS)):
        assert brief_dispatch.dispatch(object(), MagicMock(), 'https://sqs.example/queue', NOW,
                                       workspace=workspace) == {'subscribers': 0, 'queued': 0}
    assert seen == [DEPLOYMENT, WS]
    assert current_attribution() == UNATTRIBUTED


# ── Agent heartbeat ─────────────────────────────────────────────────────────

def test_the_heartbeat_passes_each_scope_inside_it(monkeypatch):
    seen: list[str] = []

    def tick_in_scope(*_args: object, **_kwargs: object) -> heartbeat.ScopePass:
        seen.append(current_attribution())
        return heartbeat.ScopePass(0)

    monkeypatch.setattr(heartbeat, '_tick_in_scope', tick_in_scope)
    for workspace in (None, _scope(WS)):
        heartbeat._tick_scope(object(), _context(), NOW, workspace, {}, moved=False)
    assert seen == [DEPLOYMENT, WS]
    assert current_attribution() == UNATTRIBUTED


def test_the_heartbeat_s_registry_walk_reads_each_workspace_inside_it(monkeypatch):
    seen: list[tuple[str, str]] = []

    def is_live_workspace(ws: str, _error: str) -> bool:
        seen.append((ws, current_attribution()))
        return False

    monkeypatch.setattr(heartbeat.agents_on, 'listed', lambda _table: ([(WS, ''), (OTHER_WS, '')], None))
    monkeypatch.setattr(heartbeat, 'is_live_workspace', is_live_workspace)
    outcomes: dict[str, int] = {}
    heartbeat._walk_registry(object(), _context(), NOW, outcomes, walked=None)
    assert seen == [(WS, WS), (OTHER_WS, OTHER_WS)]
    assert outcomes == {'workspaces_not_active': 2}
    assert current_attribution() == UNATTRIBUTED


# ── Trial expiry ────────────────────────────────────────────────────────────

def test_each_trial_is_paused_inside_its_workspace_and_its_failure_line_too(monkeypatch):
    paused: list[tuple[str, str]] = []
    failed: list[str] = []

    def pause(_tables: object, ws: str, _now: datetime) -> dict[str, str]:
        paused.append((ws, current_attribution()))
        if ws == OTHER_WS:
            raise RuntimeError('a write lost a race')
        return {'outcome': 'paused'}

    monkeypatch.setattr(trial_expiry, 'due_trials', lambda _table, _now: [WS, OTHER_WS])
    monkeypatch.setattr(trial_expiry, 'pause', pause)
    monkeypatch.setattr(trial_expiry.logger, 'exception',
                        lambda *_args, **_kwargs: failed.append(current_attribution()))
    result = trial_expiry.handle_event({'action': trial_expiry.EXPIRY_ACTION}, MagicMock(), NOW)
    assert result == {'outcome': trial_expiry.SWEPT, 'paused': 1, trial_expiry.PAUSE_FAILED: 1}
    assert (paused, failed) == ([(WS, WS), (OTHER_WS, OTHER_WS)], [OTHER_WS])
    assert current_attribution() == UNATTRIBUTED
