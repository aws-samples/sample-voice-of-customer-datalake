"""The workspace delete's ``plans`` entry (W6, 7.617.00): the plans the workspace's agents registry lists go with it,
every row, an active one cancelled first and its approver's slot given back; another workspace's plans, the
deployment's, and a plan a registry row names but whose META names another workspace or none are kept whole and
unread (moto)."""
from __future__ import annotations

import dataclasses
import json
from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

import pytest

from jobs.workspace_delete import handler, sweeps
from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_workspace,
)
from shared import plans_store as ps
from shared.test.layout_marks import remove_layout_mark
from shared.test.off_the_role import as_the_test
from shared.test.plan_fixture_plans import active_slots, fixture_plan, legacy_workspace_plan
from shared.ws_repo import WorkspaceScope, agent_registry_pk

NOW = datetime(2026, 12, 19, 15, 0, tzinfo=UTC)
SCOPE = WorkspaceScope(WS)


def _plan(world, sub: str, workspace: str | None, *, finished: bool = False) -> str:
    """A plan of approver ``sub`` approved in ``workspace`` (None: the deployment), with two journal rows."""
    meta = ps.create_plan(world.agents, fixture_plan(), approver=ps.Approver(sub=sub, username=sub),
                          conversation_id=None, now=NOW, approval_workspace=workspace)
    plan_id, plan = meta['plan_id'], ps.at_of(meta)
    for kind in ('plan_started', 'step_started'):
        ps.append_event(world.agents, plan, kind, kind, now=NOW)
    if finished:
        assert ps.finish_plan(world.agents, plan, ps.PLAN_COMPLETED, now=NOW, summary='done') is not None
    return plan_id


def _rows_of(world, plan_id: str) -> list[dict[str, Any]]:
    """Every row of the plan, at both of its possible keys."""
    return [row for pk in {f'PLAN#{plan_id}', *(f'WS#{ws}#PLAN#{plan_id}' for ws in (WS, OTHER))}
            for row in world.agents.query(KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': pk},
                                          ConsistentRead=True)['Items']]


def _dump(rows: list[dict[str, Any]]) -> list[str]:
    return sorted(json.dumps(row, sort_keys=True, default=str) for row in rows)


def _world(world):
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    return request_job(world)


def test_a_workspaces_plans_go_with_every_row_and_an_active_ones_slot_is_given_back(world):
    event = _world(world)
    running = _plan(world, 'sub-ada', WS)
    done = _plan(world, 'sub-ada', WS, finished=True)
    assert active_slots(world.agents, 'sub-ada') == 1
    theirs = _plan(world, 'sub-vic', OTHER)
    deployments = _plan(world, 'sub-vic', None)
    kept = {plan_id: _dump(_rows_of(world, plan_id)) for plan_id in (theirs, deployments)}

    assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    assert (_rows_of(world, running), _rows_of(world, done)) == ([], [])
    assert active_slots(world.agents, 'sub-ada') == 0
    assert {plan_id: _dump(_rows_of(world, plan_id)) for plan_id in kept} == kept
    assert active_slots(world.agents, 'sub-vic') == 2
    assert world.agents.query(KeyConditionExpression='pk = :p', ExpressionAttributeValues={
        ':p': agent_registry_pk(SCOPE)})['Items'] == []
    assert world.agents.query(KeyConditionExpression='pk = :p', ExpressionAttributeValues={
        ':p': agent_registry_pk(WorkspaceScope(OTHER))})['Items'] != []


def test_a_registry_row_naming_another_workspaces_plan_or_one_naming_none_leaves_that_plan_whole_and_unread(world):
    event = _world(world)
    theirs = _plan(world, 'sub-vic', OTHER)
    deployments = _plan(world, 'sub-vic', None, finished=True)
    for plan_id in (theirs, deployments):
        world.agents.put_item(Item={'pk': agent_registry_pk(SCOPE), 'sk': f'PLAN#{plan_id}', 'plan_id': plan_id})
    kept = {plan_id: _dump(_rows_of(world, plan_id)) for plan_id in (theirs, deployments)}
    read: list[str] = []
    real_get = ps.get_steps

    def steps_read(table, plan_id):
        read.append(plan_id)
        return real_get(table, plan_id)

    with patch.object(ps, 'get_steps', steps_read):
        assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    assert {plan_id: _dump(_rows_of(world, plan_id)) for plan_id in kept} == kept
    assert read == []   # (neither cancelled nor its steps read)
    assert active_slots(world.agents, 'sub-vic') == 1


def test_a_conductors_step_write_after_the_cancel_is_refused_and_nothing_is_left(world):
    event = _world(world)
    plan_id = _plan(world, 'sub-ada', WS)
    real_cancel = ps.cancel_plan
    refused: list[object] = []

    def cancel_then_the_conductor_writes(table, cancelled, *, now):
        meta = real_cancel(table, cancelled, now=now)
        # The conductor, still running, starts the plan and finishes a step: both refused by their status conditions
        # (the conductor's writes, so not judged as the delete worker's role).
        refused.append(as_the_test(lambda: ps.update_meta(
            table, cancelled, ps.Change({'status': ps.PLAN_RUNNING}, (ps.PLAN_APPROVED,)), now=now)))
        refused.append(as_the_test(lambda: ps.finish_step(
            table, cancelled, 's1', ps.STEP_DONE, now=now, when=(ps.STEP_PENDING, ps.STEP_RUNNING))))
        as_the_test(lambda: ps.append_event(table, cancelled, 'step_done', 'late', now=now))
        return meta

    with patch.object(ps, 'cancel_plan', cancel_then_the_conductor_writes):
        assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    assert refused == [None, None]
    assert _rows_of(world, plan_id) == []
    assert active_slots(world.agents, 'sub-ada') == 0


def test_a_plan_row_written_after_its_sweep_is_found_by_the_verify_pass_and_deleted(world):
    event = _world(world)
    plan_id = _plan(world, 'sub-ada', WS, finished=True)
    partition = ps.PlanAt(plan_id, WS).pk
    real = handler.DeleteRun._verify
    late: list[bool] = []

    def verify_after_a_late_row(run):
        if not late:
            assert as_the_test(lambda: _rows_of(world, plan_id)) == []
            # The conductor's late journal row (not judged as the delete worker's role).
            as_the_test(lambda: world.agents.put_item(
                Item={'pk': partition, 'sk': 'EVT#00000009', 'plan_id': plan_id}))
            late.append(True)
        return real(run)

    with patch.object(handler.DeleteRun, '_verify', verify_after_a_late_row):
        assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    assert late == [True]
    assert _rows_of(world, plan_id) == []


def _job(world) -> dict[str, Any]:
    return world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']


def test_meta_goes_after_every_step_and_journal_row_of_its_plan_across_pages(world):
    """With pages of 2 rows, a plan of 2 steps and 5 journal rows spans several pages: every one of its STEP# and EVT#
    deletes comes before its META's. A journal row written between two of those pages (its counter needs META, which
    is still there) is swept by the same walk; once META is gone a journal write is refused, writing nothing."""
    event = _world(world)
    plan_id = _plan(world, 'sub-ada', WS, finished=True)
    plan = ps.PlanAt(plan_id, WS)
    for n in range(3):
        ps.append_event(world.agents, plan, 'step_started', f'more {n}', now=NOW)
    deleted: list[str] = []
    real = next(sweep for sweep in handler.SWEEPS if sweep.name == 'plans')

    def recording(ctx, batch):
        first = not deleted
        done = real.delete(ctx, batch)
        deleted.extend(str(row['sk']) for row in batch.rows if row.get('_plan_part') == 'plan')
        if first and deleted:
            # The conductor's journal write between two pages (not judged as the delete worker's role).
            as_the_test(lambda: ps.append_event(world.agents, plan, 'step_started', 'between pages', now=NOW))
        return done

    swapped = tuple(dataclasses.replace(sweep, delete=recording) if sweep is real else sweep for sweep in handler.SWEEPS)
    with patch.object(sweeps, 'PAGE', 2), patch.object(handler, 'SWEEPS', swapped):
        assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    meta_at = deleted.index('META')
    assert all(sk.startswith(('STEP#', 'EVT#')) for sk in deleted[:meta_at])
    assert 'META' not in deleted[meta_at + 1:]
    assert sum(sk.startswith('EVT#') for sk in deleted[:meta_at]) == 6   # (5 + the one written between pages)
    assert _rows_of(world, plan_id) == []
    ps.append_event(world.agents, plan, 'step_started', 'after META', now=NOW)
    assert _rows_of(world, plan_id) == []


def test_the_delete_refuses_by_name_until_the_plans_backfill_has_run(world):
    """(8.00.00, G113) Without the plans backfill's mark the delete stops at the plans sweep, by name and resumable,
    and deletes none of the plan's rows (a plan approved before 7.617.00 may be in no registry yet)."""
    event = _world(world)
    plan_id = _plan(world, 'sub-ada', WS, finished=True)
    remove_layout_mark(world.agents, ps.BACKFILL_MARK)
    assert run_to_the_end(world, event)[-1] == {'status': 'failed', 'workspace_id': WS}
    assert _job(world)['error'] == 'The delete failed in plans (PlansBackfillPending)'
    assert _rows_of(world, plan_id) != []


def test_once_the_backfill_has_run_the_delete_reports_nothing_pending(world):
    event = _world(world)   # the conftest's world holds both layout marks (shared/test/layout_marks.py)
    plan_id = _plan(world, 'sub-ada', WS, finished=True)
    assert run_to_the_end(world, event)[-1]['status'] == 'completed'
    assert 'plans_backfill_pending' not in _job(world)['counts']
    assert _rows_of(world, plan_id) == []


def test_a_plan_the_workspace_approved_before_8_00_goes_too_and_another_workspaces_stays(world):
    """(8.00.00, review cdk-08 #2, D5) Both of a workspace plan's locations: one in its layer, and one approved there
    before 8.00.00 at ``PLAN#{id}`` (its META naming it, in its registry) are deleted with every row; another
    workspace's plan at either key stays whole."""
    event = _world(world)
    new = _plan(world, 'sub-ada', WS, finished=True)
    old = legacy_workspace_plan(world.agents, WS, approver=ps.Approver(sub='sub-ada', username='sub-ada'), now=NOW)
    assert ps.finish_plan(world.agents, old, ps.PLAN_COMPLETED, now=NOW, summary='done') is not None
    theirs = _plan(world, 'sub-vic', OTHER, finished=True)
    kept = _dump(_rows_of(world, theirs))
    assert {row['pk'] for row in _rows_of(world, new)} == {f'WS#{WS}#PLAN#{new}'}
    assert {row['pk'] for row in _rows_of(world, old)} == {f'PLAN#{old}'}

    assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    assert (_rows_of(world, new), _rows_of(world, old)) == ([], [])
    assert _dump(_rows_of(world, theirs)) == kept


def test_a_listed_partition_outside_the_plans_is_refused():
    with pytest.raises(sweeps.OutOfScopeError):
        sweeps._plan_partition(SCOPE, f'WS#{OTHER}#PLAN#pl_0123456789ab')
    assert sweeps._plan_partition(SCOPE, 'pl_0123456789ab') == 'PLAN#pl_0123456789ab'
    assert sweeps._plan_partition(SCOPE, f'WS#{WS}#PLAN#pl_0123456789ab') == f'WS#{WS}#PLAN#pl_0123456789ab'


def test_the_delete_refuses_by_name_until_the_counters_backfill_has_run(world):
    """(8.00.00, G113) Without the counters backfill's mark the counters sweep stops before it lists a counter (a
    row written before 7.616.00 may carry no ``ws_counter`` yet), by name and resumable."""
    event = _world(world)
    remove_layout_mark(world.agents, ps.COUNTERS_BACKFILL_MARK)
    assert run_to_the_end(world, event)[-1] == {'status': 'failed', 'workspace_id': WS}
    assert _job(world)['error'] == 'The delete failed in counters (CountersBackfillPending)'


def test_a_born_deployment_needs_no_counters_mark(world):
    """A deployment born on workspaces (custom_resources/born_mark.py: the plans' mark with ``born``) has no counter
    row written before 7.616.00: its delete runs without the counters' mark."""
    event = _world(world)
    remove_layout_mark(world.agents, ps.COUNTERS_BACKFILL_MARK)
    world.agents.put_item(Item={**ps.BACKFILL_MARK, 'at': NOW.isoformat(), 'by': 'deployment', ps.BORN_FIELD: True})
    assert run_to_the_end(world, event)[-1]['status'] == 'completed'
