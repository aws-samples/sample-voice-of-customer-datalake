"""voc-workspace-export (W6b, 7.617.00, jobs/workspace_export/plans.py): the plans approved in a workspace in its export.

The entity walks the workspace's agents registry's plan rows (``PLAN#{id}``), reads each plan's ``META`` and takes it
only while it names this workspace (shared/plans_store.py ``workspace_plan``, the hard delete's check too), then its
``META``, steps and journal, each with only the fields its kind lists: an allow-list, held here to every field the
plan's writers set (``LEFT_OUT`` the decided rest)."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

from jobs.workspace_export import plans
from jobs.workspace_export.refusals import PLANS_BACKFILL_PENDING
from jobs.workspace_export.test.conftest import OTHER, WS, World, queue, seed
from jobs.workspace_export.test.test_handler import _jsonl, _unzip
from jobs.workspace_export.test.test_handler import _row as export_row
from jobs.workspace_export.test.test_handler import _run as run_export
from jobs.workspace_export.test.test_memory import _run
from shared import plans_store as ps
from shared.test.layout_marks import remove_layout_mark
from shared.test.plan_fixture_plans import fixture_plan, legacy_workspace_plan
from shared.ws_repo import WorkspaceScope, agent_registry_pk

NOW = datetime(2026, 12, 19, 15, 0, tzinfo=UTC)
APPROVER = ps.Approver(sub='sub-ada', username='ada')
#: The assistant conversation a plan is approved from: the approver's own.
CONVERSATION = 'c_0123456789abcdef0123'


def _approve(world: World, workspace: str | None) -> str:
    # Approved by an e2e request with its page's context, so its META holds every field a create writes (``test_run``
    # and, since 8.00.00, ``env`` among them).
    return ps.create_plan(world.agents, fixture_plan(), approver=APPROVER, conversation_id=CONVERSATION,
                          now=NOW, approval_workspace=workspace, test_run='e2e-20261226T090000Z',
                          env={'days': 90, 'response_language': 'es', 'date_basis': 'review'})['plan_id']


def _walk_every_writer(world: World, plan: ps.PlanRef, seen=lambda: None) -> None:
    """The plan through the writers that set its fields, ``seen()`` after each (so a field a later write removes is
    still collected): started, a step run and finished with a methodology block, a step paused on a write, approved,
    failed with its retry offered, the journal, the model calls, the plan finished, then hidden."""
    table, plan_id = world.agents, plan
    pending = json.dumps({'tool': 'create_project', 'args': {'name': 'x'}, 'fingerprint': 'a' * 64, 'reason': 'r'})
    writes = (
        lambda: ps.update_meta(table, plan_id, ps.Change({'status': ps.PLAN_RUNNING, 'started_at': NOW.isoformat()},
                                                         (ps.PLAN_APPROVED,)), now=NOW),
        lambda: ps.update_step(table, plan_id, 's1', ps.Change(
            {'status': ps.STEP_RUNNING, 'started_at': NOW.isoformat()}, (ps.STEP_PENDING,)), now=NOW),
        lambda: ps.update_step(table, plan_id, 's1', ps.Change(
            {'status': ps.STEP_DONE, 'finished_at': NOW.isoformat(), 'outputs': {'id': 'proj_1'},
             'fingerprint': 'f' * 64, 'methodology': {'skipped': []}}, (ps.STEP_RUNNING,)), now=NOW),
        lambda: ps.update_step(table, plan_id, 's2', ps.Change(
            {'status': ps.STEP_NEEDS_APPROVAL, 'pending_json': pending, 'pending_fingerprint': 'a' * 64,
             'pending_since': NOW.isoformat()}, (ps.STEP_PENDING,)), now=NOW),
        lambda: ps.approve_step(table, plan_id, 's2', fingerprint='a' * 64, now=NOW),
        lambda: ps.update_step(table, plan_id, 's2', ps.Change(
            {'status': ps.STEP_FAILED, 'error': 'it failed', 'retry_offered': True},
            (ps.STEP_PENDING, ps.STEP_RUNNING)), now=NOW),
        lambda: ps.append_event(table, plan_id, 'step_done', 'done', now=NOW, step_id='s1',
                                methodology_block={'step': 'research', 'skipped': []}),
        lambda: ps.update_meta(table, plan_id, ps.Change({}, ps.ACTIVE_PLAN_STATUSES, add={'model_calls': 3}), now=NOW),
        lambda: ps.finish_plan(table, plan_id, ps.PLAN_COMPLETED_WITH_ERRORS, now=NOW, summary='one step failed'),
        lambda: ps.hide_plan(table, plan_id, hidden_by='sub-ada', now=NOW),
    )
    seen()
    for write in writes:
        write()
        seen()


def _rows(world: World) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    _run(world)
    files = _unzip(world)
    return _jsonl(files, 'plans'), json.loads(files['manifest.json'])


def _kind(row: dict[str, Any]) -> str:
    return str(row['sk']).split('#')[0]


def test_the_workspaces_plans_are_exported_with_their_steps_and_journal_and_the_listed_fields_only(world):
    seed(world)
    ours = _approve(world, WS)
    _walk_every_writer(world, ps.PlanAt(ours, WS))
    theirs, deployments = _approve(world, OTHER), _approve(world, None)
    rows, manifest = _rows(world)
    assert {row['plan_id'] for row in rows} == {ours}
    assert {theirs, deployments}.isdisjoint(row['plan_id'] for row in rows)
    by_kind: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        by_kind.setdefault(_kind(row), []).append(row)
    [meta] = by_kind['META']
    assert (meta['status'], meta['approver_sub'], meta['workspace_id']) == (ps.PLAN_COMPLETED_WITH_ERRORS, 'sub-ada', WS)
    assert ps.stored_plan(meta) == fixture_plan()
    # 8.00.00 review (workspace-02): the conversation it was approved from is the approver's own, never exported
    assert 'conversation_id' not in meta
    assert CONVERSATION not in json.dumps(rows, default=str)
    assert [step['step_id'] for step in by_kind['STEP']] == ['s1', 's2']
    assert by_kind['STEP'][1]['approved_pending_json']
    assert len(by_kind['EVT']) == 1
    for kind, fields in (('META', plans.META_FIELDS), ('STEP', plans.STEP_FIELDS), ('EVT', plans.EVENT_FIELDS)):
        for row in by_kind[kind]:
            assert set(row) <= set(fields), kind
    assert manifest['plans']['not_this_workspaces'] == 0


def test_every_field_the_plans_writers_set_is_exported_or_left_out_by_a_decision(world):
    """An allow-list: a field a writer adds to a META, a step or a journal row fails here until it is listed in
    plans.py, exported or ``LEFT_OUT``; a listed field no writer sets fails too."""
    plan_id = _approve(world, WS)
    plan = ps.PlanAt(plan_id, WS)
    written: dict[str, set[str]] = {'META': set(), 'STEP': set(), 'EVT': set()}

    def seen() -> None:
        for row in world.agents.scan()['Items']:
            if row['pk'] == plan.pk:
                written[_kind(row)].update(row)

    _walk_every_writer(world, plan, seen)
    listed = {'META': set(plans.META_FIELDS), 'STEP': set(plans.STEP_FIELDS), 'EVT': set(plans.EVENT_FIELDS)}
    for kind, fields in written.items():
        assert fields - listed[kind] == set(plans.LEFT_OUT[kind]), kind
        assert listed[kind] - fields == set(), kind
    assert {'approver_username', 'conversation_id', 'gsi1pk', 'gsi1sk', 'holds_slot', 'test_run'} <= plans.LEFT_OUT['META']


def test_a_registry_row_naming_another_workspaces_plan_or_none_leaves_that_plan_unread(world):
    seed(world)
    theirs, deployments = _approve(world, OTHER), _approve(world, None)
    for plan_id in (theirs, deployments):
        world.agents.put_item(Item={'pk': agent_registry_pk(WorkspaceScope(WS)), 'sk': f'PLAN#{plan_id}'})
    read: list[str] = []
    real = ps.get_steps

    def steps_read(table, plan_id):
        read.append(plan_id)
        return real(table, plan_id)

    with patch.object(ps, 'get_steps', steps_read):
        rows, manifest = _rows(world)
    assert rows == []
    assert read == []
    assert manifest['plans']['not_this_workspaces'] == 2


def test_until_the_backfill_has_run_the_export_refuses_by_name(world):
    """(8.00.00, G113) Without the plans backfill's mark the export stops, with the sentence that says what to do,
    instead of leaving out a plan approved before 7.617.00 that no registry lists yet."""
    seed(world)
    remove_layout_mark(world.agents, ps.BACKFILL_MARK)
    _approve(world, WS)
    results = run_export(world, queue(world))
    assert results[-1]['status'] == 'failed'
    assert export_row(world)['error'] == PLANS_BACKFILL_PENDING


def test_once_the_backfill_has_run_the_manifest_reports_nothing_pending(world):
    seed(world)   # the conftest's world holds both layout marks (shared/test/layout_marks.py)
    _approve(world, WS)
    _rows_after, manifest = _rows(world)
    assert manifest['plans']['backfill_pending'] is False
    assert 'backfill_note' not in manifest['plans']


def test_both_locations_of_the_workspaces_plans_are_exported(world):
    """(8.00.00, review cdk-08 #2) A plan keyed in the workspace's layer and one it approved before 8.00.00, at
    ``PLAN#{id}`` with its META naming it: both exported with their steps, each from where its rows are."""
    seed(world)
    new = _approve(world, WS)
    old = legacy_workspace_plan(world.agents, WS, approver=APPROVER, now=NOW)
    rows, manifest = _rows(world)
    assert {(row['plan_id'], row['pk']) for row in rows if _kind(row) == 'META'} == {
        (new, f'WS#{WS}#PLAN#{new}'), (old, f'PLAN#{old}')}
    assert {row['plan_id'] for row in rows if _kind(row) == 'STEP'} == {new, old}
    assert manifest['plans']['not_this_workspaces'] == 0
