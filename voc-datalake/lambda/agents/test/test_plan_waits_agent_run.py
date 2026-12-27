"""A plan's ``agent_run`` wait (agents/plan_waits.py): it polls the run its ``run_agent`` step started.

The run's row is ``AGENT#{agent_id}`` / ``RUN#{run_id}`` in voc-agents (shared/agents_store.py), the deployment's, or
``WS#{ws}#AGENT#…`` for a plan approved in a workspace (8.00.00: its agents run there, W1), never another workspace's
or the deployment's row of the same ids. ``completed`` ends it,
``failed`` and ``cancelled`` fail it; ``needs_human`` (the run stopped for a person's answer) keeps it pending, bounded
by its timeout, and a timed-out agent-run wait names the run.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from unittest.mock import patch

import pytest

from agents import plan_waits
from agents.conductor import plan_decide, plan_state
from agents.conductor.plan_state import PlanState
from agents.plan_waits import WaitResult, poll
from agents.test.plan_fixtures import PlanEnv, drive, later, plan_env, plan_of, write_step
from shared import agent_runs_scope, agents_store
from shared import plans_store as ps
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope

WAIT = {'for': 'agent_run', 'agent_id': 'ag_triage', 'run_id': '{{s1.run_id}}', 'timeout_minutes': 30}
RESOLVED = {'s1.run_id': 'ar_9'}


@pytest.fixture
def env() -> Iterator[PlanEnv]:
    with plan_env() as environment:
        yield environment


def _run_row(env: PlanEnv, status: str, *, run_id: str = 'ar_9', agent_id: str = 'ag_triage') -> None:
    env.agents.put_item(Item={'pk': f'AGENT#{agent_id}', 'sk': f'RUN#{run_id}', 'status': status})


def test_a_completed_run_ends_the_wait(env: PlanEnv):
    _run_row(env, 'completed')
    assert poll(WAIT, RESOLVED, workspace=None) == WaitResult('done', {'status': 'completed'})


@pytest.mark.parametrize('status', ['failed', 'cancelled'])
def test_a_failed_or_cancelled_run_fails_the_wait(env: PlanEnv, status: str):
    _run_row(env, status)
    assert poll(WAIT, RESOLVED, workspace=None) == WaitResult('failed', error='The agent run failed or was cancelled.')


@pytest.mark.parametrize('status', ['queued', 'running', 'needs_human'])
def test_a_run_still_going_or_waiting_for_a_person_keeps_the_wait_pending(env: PlanEnv, status: str):
    _run_row(env, status)
    assert poll(WAIT, RESOLVED, workspace=None) == WaitResult('pending')


def test_a_run_a_person_stopped_fails_the_wait(env: PlanEnv):
    """Answering a paused run with "stop" closes it as completed, with no further work (shared/agent_run_resume.py
    close_run): the plan must not go on as if the agent had finished its work."""
    env.agents.put_item(Item={'pk': 'AGENT#ag_triage', 'sk': 'RUN#ar_9', 'status': 'completed',
                              'decision': {'decision': 'stop', 'by': 'sub-ada'}})
    assert poll(WAIT, RESOLVED, workspace=None) == WaitResult('failed', error='A person stopped the agent run.')


def test_another_agents_run_of_the_same_id_is_not_read(env: PlanEnv):
    """The named agent's run has completed while another agent's run of the same id has failed: each read gives its own
    answer, so only the named agent's row ends the wait done (the other partition's would fail it, a key that finds no
    row would leave it pending)."""
    _run_row(env, 'completed')
    _run_row(env, 'failed', agent_id='ag_other')
    assert poll(WAIT, RESOLVED, workspace=None) == WaitResult('done', {'status': 'completed'})


def test_a_timed_out_agent_run_wait_names_the_run():
    assert plan_waits.timeout_error(WAIT, RESOLVED) == 'The agent run ar_9 did not finish within 30 minutes.'
    assert plan_waits.timeout_error({**WAIT, 'timeout_minutes': None}, RESOLVED) == (
        'The agent run ar_9 did not finish within 60 minutes.')
    assert plan_waits.timeout_error({'for': 'project_job', 'project_id': 'p', 'job_id': 'j'}, {}) == 'The wait timed out.'
    assert plan_waits.timeout_error(WAIT, {}) == 'The agent run did not finish within 30 minutes.'
    assert plan_waits.timeout_error(WAIT, {'s1.run_id': ''}) == 'The agent run did not finish within 30 minutes.'


def test_the_agent_run_kind_is_read_in_the_plans_workspace():
    assert 'agent_run' in plan_waits.WORKSPACE_KINDS
    assert 'agent_run' not in plan_waits.SEAM_KINDS


WS_A, WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
AGENT, RUN = 'ag_0123456789ab', 'ar_0123456789abcd'


def _workspace_wait_state(ws: str = WS_A) -> PlanState:
    return PlanState(meta={'plan_id': 'pl_000000000001', WORKSPACE_FIELD: ws},
                     rows={'s1': {'status': ps.STEP_DONE, 'outputs': {'run_id': RUN}},
                           's2': {'status': ps.STEP_WAITING, 'started_at': '2026-03-02T09:00:00+00:00'}},
                     definitions={'s1': {'kind': 'write'}, 's2': {'kind': 'wait', 'wait': {**WAIT, 'agent_id': AGENT}}},
                     order=['s1', 's2'], now=datetime(2026, 3, 2, 9, 1, tzinfo=UTC))


def _ws_run(env: PlanEnv, ws: str, status: str) -> None:
    env.agents.put_item(Item={**agents_store.run_key(AGENT, RUN, workspace=WorkspaceScope(ws)), 'status': status})


@pytest.mark.parametrize('setting', [agent_runs_scope.DEPLOYMENT_SCOPE, WS_B], ids=['no-engineering-scope', 'other'])
def test_a_workspace_plan_waits_on_its_agents_run_in_its_own_workspace(env: PlanEnv, setting: str):
    """8.00.00: a plan approved in workspace A polls its agent's run in A's keys, whatever the engineering scope is:
    its run completed in A while the deployment's and workspace B's rows of the same ids say failed."""
    _ws_run(env, WS_A, 'completed')
    _ws_run(env, WS_B, 'failed')
    _run_row(env, 'failed', run_id=RUN, agent_id=AGENT)
    with patch.object(agent_runs_scope, 'ENGINEERING_SCOPE', setting), \
            patch.object(ps, 'finish_step', return_value={'status': ps.STEP_DONE}) as finished, \
            patch.object(plan_decide, '_fail') as failed:
        assert plan_decide._poll_wait(_workspace_wait_state(), 's2') is True
    failed.assert_not_called()
    assert (finished.call_args.args[3], finished.call_args.kwargs['outputs']) == (ps.STEP_DONE, {'status': 'completed'})


def test_a_workspace_plan_never_reads_another_workspaces_run(env: PlanEnv):
    """Only workspace B holds the run: the plan approved in A keeps waiting (a missing row is pending), never B's."""
    _ws_run(env, WS_B, 'completed')
    _run_row(env, 'completed', run_id=RUN, agent_id=AGENT)
    with patch.object(ps, 'finish_step') as finished, patch.object(plan_decide, '_fail') as failed:
        plan_decide._poll_wait(_workspace_wait_state(), 's2')
    finished.assert_not_called()
    failed.assert_not_called()


def test_a_plan_naming_a_malformed_workspace_fails_the_wait_without_a_read():
    with patch.object(plan_waits, 'poll') as polled, patch.object(plan_decide, '_fail', return_value=True) as failed:
        assert plan_decide._poll_wait(_workspace_wait_state('not-a-workspace'), 's2') is True
    polled.assert_not_called()
    assert failed.call_args.args[1:3] == ('s2', 'The plan names no workspace it may wait in.')


def _agent_plan() -> dict:
    return plan_of(
        write_step('s1', 'run_agent', {'agent_id': 'ag_triage'}, pack='agents', produces=['run_id']),
        {'id': 's2', 'pack': 'agents', 'kind': 'wait', 'after': ['s1'], 'title': 'Wait for the triage run',
         'wait': {**WAIT, 'timeout_minutes': 5}},
    )


def test_a_plan_waits_for_its_agent_run_then_finishes(env: PlanEnv):
    env.cognito.groups = ['admins', 'users']
    plan_id = env.create(_agent_plan())
    assert drive(env, plan_id) == {'kind': 'wait', 'wait_seconds': 30}
    assert env.statuses(plan_id) == {'s1': ps.STEP_DONE, 's2': ps.STEP_WAITING}
    _run_row(env, 'completed', run_id='s1-run_id')
    assert drive(env, plan_id)['status'] == ps.PLAN_COMPLETED
    assert env.steps(plan_id)['s2']['outputs'] == {'status': 'completed'}


def test_a_run_waiting_for_a_person_times_the_wait_out_naming_the_run(env: PlanEnv):
    env.cognito.groups = ['admins', 'users']
    plan_id = env.create(_agent_plan())
    drive(env, plan_id)
    _run_row(env, 'needs_human', run_id='s1-run_id')
    assert drive(env, plan_id) == {'kind': 'wait', 'wait_seconds': 30}
    with later(6):
        finished = drive(env, plan_id)
    assert finished['status'] == ps.PLAN_COMPLETED_WITH_ERRORS
    assert env.steps(plan_id)['s2']['error'] == 'The agent run s1-run_id did not finish within 5 minutes.'


def _runs(tool: str, count: int) -> PlanState:
    """``count`` done write steps of ``tool``, each with a ``run_id`` output."""
    ids = [f's{i}' for i in range(1, count + 1)]
    return PlanState(meta={'plan_id': 'pl_000000000001'}, now=datetime(2026, 3, 2, tzinfo=UTC), order=ids,
                     rows={i: {'status': ps.STEP_DONE, 'outputs': {'run_id': f'ar_{i}'}} for i in ids},
                     definitions={i: {'kind': 'write', 'pack': 'agents',
                                      'write': {'tool': tool, 'args': {'agent_id': 'ag_triage'}}} for i in ids})


def test_each_agent_run_a_plan_started_counts_toward_its_jobs_cap():
    """run_agent is a job tool, but its output is a run_id, which the cap did not count: a plan could start any
    number of agent runs."""
    state = _runs('run_agent', 7)
    assert state.jobs_started() == 7
    assert plan_state.cap_problem(state, {'kind': 'write', 'pack': 'agents', 'write': {'tool': 'run_agent', 'args': {}}}) == (
        'The plan has started its 7 background jobs.')


def test_a_run_id_another_write_answers_is_not_a_job():
    assert _runs('cancel_agent_run', 6).jobs_started() == 0


def test_a_run_agent_step_counts_whatever_outputs_it_declared():
    """The cap counts the run a done run_agent step started, even when its produces left out run_id (its outputs
    keep only the declared names, write-step.ts declaredOutputs); a run_agent step not done counts nothing."""
    state = _runs('run_agent', 3)
    state.rows['s1']['outputs'] = {'agent_id': 'ag_triage'}
    state.rows['s2']['outputs'] = {}
    state.rows['s3'] = {'status': ps.STEP_FAILED, 'outputs': {}}
    assert state.jobs_started() == 2
