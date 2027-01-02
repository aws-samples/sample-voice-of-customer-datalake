"""A failed plan step pauses for one retry the approver decides on (docs/assistant-plan-mode.md, "Failure, cancel and
delete"): the error is reported in the journal and the summary, an approved retry runs the step again and the plan
goes on, a declined retry or a second failure ends the step with its error."""
from __future__ import annotations

import json

import pytest

from agents.test.plan_fixtures import (
    PlanEnv,
    conduct,
    drive,
    later,
    plan_env,
    plan_of,
    think_step,
    two_independent_chains,
    write_step,
)
from shared import agents_store
from shared import plans_store as ps
from shared.plan_canonical import FINGERPRINT_RE, canonical_write_fingerprint

FAILED = {'status': 'failed', 'error': 'Project name taken'}
_chains = two_independent_chains


@pytest.fixture
def env():
    with plan_env() as environment:
        yield environment


def _journal(env: PlanEnv, plan_id: str) -> list[dict]:
    rows = env.agents.query(KeyConditionExpression='pk = :pk AND begins_with(sk, :evt)',
                            ExpressionAttributeValues={':pk': f'PLAN#{plan_id}', ':evt': 'EVT#'})['Items']
    return sorted(rows, key=lambda row: row['sk'])


def _offered(env: PlanEnv) -> str:
    """A plan whose s1 failed once: it waits, s1 paused on its retry."""
    env.plan_step.results['s1'] = dict(FAILED)
    plan_id = env.create(_chains())
    assert drive(env, plan_id) == {'kind': 'wait', 'wait_seconds': 30}
    return plan_id


def _approve(env: PlanEnv, plan_id: str, step_id: str = 's1') -> dict | None:
    fingerprint = ps.step_view(env.steps(plan_id)[step_id])['pending']['fingerprint']
    return ps.approve_step(env.agents, plan_id, step_id, fingerprint=fingerprint, now=agents_store.utc_now())


# -- the first failure pauses, it never skips -----------------------------------------------------------

def test_a_failed_step_pauses_for_a_retry_and_its_dependents_wait(env: PlanEnv):
    plan_id = _offered(env)
    assert env.statuses(plan_id) == {'s1': ps.STEP_NEEDS_APPROVAL, 's2': ps.STEP_PENDING, 's3': ps.STEP_DONE}
    assert env.meta(plan_id)['status'] == ps.PLAN_RUNNING


def test_the_retry_offer_shows_the_step_and_its_arguments_and_the_error(env: PlanEnv):
    plan_id = _offered(env)
    view = ps.step_view(env.steps(plan_id)['s1'])
    pending = view['pending']
    assert {key: pending[key] for key in ('retry', 'tool', 'args', 'reason')} == {
        'retry': True, 'tool': 'create_project', 'args': {'name': 'A'}, 'reason': 'Project name taken'}
    assert FINGERPRINT_RE.fullmatch(pending['fingerprint'])
    assert view['error'] == 'Project name taken'


def _paused_on_a_write(env: PlanEnv) -> str:
    """A one-step plan whose s1 paused on a write that differs from the plan (no failure)."""
    args = {'name': 'Renamed'}
    env.plan_step.results['s1'] = {'status': 'needs_approval', 'pending': {
        'tool': 'create_project', 'args': args, 'reason': 'The name differs.',
        'fingerprint': canonical_write_fingerprint('create_project', args)}}
    plan_id = env.create(plan_of(write_step('s1', 'create_project', {'name': 'A'})))
    drive(env, plan_id)
    return plan_id


def _ended_with_s1_failed(env: PlanEnv, plan_id: str) -> None:
    # (.get: a plan still waiting on a retry is a wait directive with no status, so it fails here, at the assertion)
    assert drive(env, plan_id).get('status') == ps.PLAN_COMPLETED_WITH_ERRORS
    assert env.statuses(plan_id) == {'s1': ps.STEP_FAILED, 's2': ps.STEP_SKIPPED, 's3': ps.STEP_DONE}


def test_a_paused_write_is_not_a_retry(env: PlanEnv):
    plan_id = _paused_on_a_write(env)
    assert ps.step_view(env.steps(plan_id)['s1'])['pending']['retry'] is False


def test_the_retry_fingerprint_is_not_the_write_fingerprint(env: PlanEnv):
    """A card for the write itself can never approve the retry, nor the other way round."""
    plan_id = _offered(env)
    pending = ps.step_view(env.steps(plan_id)['s1'])['pending']
    assert pending['fingerprint'] != canonical_write_fingerprint('create_project', {'name': 'A'})
    with pytest.raises(ps.StepChanged):
        ps.approve_step(env.agents, plan_id, 's1', fingerprint=canonical_write_fingerprint('create_project', {'name': 'A'}),
                        now=agents_store.utc_now())


def test_a_think_step_that_fails_offers_a_retry_of_its_brief(env: PlanEnv):
    env.plan_step.results['s1'] = {'status': 'failed', 'error': 'The model is busy.'}
    plan_id = env.create(plan_of(think_step('s1')))
    drive(env, plan_id)
    pending = ps.step_view(env.steps(plan_id)['s1'])['pending']
    assert (pending['retry'], pending['tool'], pending['args']) == (
        True, 'think', {'brief': 'Read-only. Summarise the main problems.'})


def test_a_state_machine_error_offers_a_retry(env: PlanEnv):
    plan_id = env.create(plan_of(write_step('s1', 'create_project', {'name': 'A'})))
    conduct({'action': 'plan_decide', 'plan_id': plan_id})
    conduct({'action': 'plan_prepare', 'plan_id': plan_id, 'step_id': 's1'})
    conduct({'action': 'plan_record', 'plan_id': plan_id, 'step_id': 's1',
             'error': {'Error': 'Lambda.Unknown', 'Cause': 'secret review text'}})
    row = env.steps(plan_id)['s1']
    assert row['status'] == ps.STEP_NEEDS_APPROVAL
    assert row['error'] == ('The step stopped on an internal error (Lambda.Unknown). It may have written before it '
                            'stopped: check before you retry it.')
    assert 'secret' not in row['pending_json']


@pytest.mark.parametrize(('result', 'error'), [
    ({'status': 'maybe'}, 'The step returned an unexpected result.'),
    ({'status': 'done', 'outputs': {}}, 'The analysis step finished without a result, so nothing was stored.'),
])
def test_a_result_the_conductor_refuses_fails_at_once(env: PlanEnv, result: dict, error: str):
    env.plan_step.results['s1'] = result
    plan_id = env.create(plan_of(think_step('s1')))
    assert drive(env, plan_id)['status'] == ps.PLAN_COMPLETED_WITH_ERRORS
    assert (env.statuses(plan_id)['s1'], env.steps(plan_id)['s1']['error']) == (ps.STEP_FAILED, error)


# -- an approved retry runs the step again and the plan goes on ------------------------------------------

def test_an_approved_retry_runs_the_step_again_and_resumes_the_steps_after_it(env: PlanEnv):
    plan_id = _offered(env)
    env.plan_step.results.pop('s1')
    assert _approve(env, plan_id) is not None
    assert drive(env, plan_id)['status'] == ps.PLAN_COMPLETED
    assert env.statuses(plan_id) == {'s1': ps.STEP_DONE, 's2': ps.STEP_DONE, 's3': ps.STEP_DONE}
    assert [event['step']['id'] for event in env.plan_step.events].count('s1') == 2
    assert 'error' not in env.steps(plan_id)['s1']


def test_a_retry_after_an_approved_paused_write_runs_that_approved_write_again(env: PlanEnv):
    args = {'name': 'Renamed'}
    fingerprint = canonical_write_fingerprint('create_project', args)
    env.plan_step.results['s1'] = {'status': 'needs_approval', 'pending': {
        'tool': 'create_project', 'args': args, 'reason': 'The name differs.', 'fingerprint': fingerprint}}
    plan_id = env.create(plan_of(write_step('s1', 'create_project', {'name': 'A'})))
    drive(env, plan_id)
    ps.approve_step(env.agents, plan_id, 's1', fingerprint=fingerprint, now=agents_store.utc_now())
    env.plan_step.results['s1'] = dict(FAILED)
    drive(env, plan_id)
    assert ps.step_view(env.steps(plan_id)['s1'])['pending']['args'] == args
    env.plan_step.results.pop('s1')
    _approve(env, plan_id)
    assert drive(env, plan_id)['status'] == ps.PLAN_COMPLETED
    assert env.plan_step.event_for('s1')['approved_pending']['fingerprint'] == fingerprint


def test_an_approved_retry_of_the_write_the_step_tried_runs_exactly_that_write(env: PlanEnv):
    """The card shows the write voc-plan-step built (its free field written); Retry runs that write, not a new fill."""
    args = {'name': 'A', 'description': 'Written by the step'}
    tried = {'tool': 'create_project', 'args': args, 'fingerprint': canonical_write_fingerprint('create_project', args)}
    env.plan_step.results['s1'] = {'status': 'failed', 'error': 'The request timed out.', 'tried': tried}
    plan_id = env.create(_chains())
    drive(env, plan_id)
    pending = ps.step_view(env.steps(plan_id)['s1'])['pending']
    assert (pending['args'], pending['pinned']) == (args, True)
    env.plan_step.results.pop('s1')
    _approve(env, plan_id)
    assert drive(env, plan_id)['status'] == ps.PLAN_COMPLETED
    assert env.plan_step.event_for('s1')['approved_pending'] == tried


def test_a_failure_voc_plan_step_calls_final_fails_at_once(env: PlanEnv):
    env.plan_step.results['s1'] = {'status': 'failed', 'error': 'An earlier step did not record s0.id.', 'final': True}
    plan_id = env.create(_chains())
    _ended_with_s1_failed(env, plan_id)


# -- one retry: a second failure or a refusal ends the step with its error ----------------------------------

def test_the_store_offers_a_step_its_retry_once_whatever_its_status(env: PlanEnv):
    """The update's own condition (``absent=('retry_offered',)``) refuses a second offer, with no help from the
    conductor's check: a step offered its retry once is never offered another."""
    plan_id = _offered(env)
    offer = ps.RetryOffer(tool='create_project', args={'name': 'A'})
    again = ps.offer_retry(env.agents, plan_id, 's1', offer=offer, error='Project name taken again',
                           now=agents_store.utc_now(), when=(ps.STEP_NEEDS_APPROVAL, ps.STEP_RUNNING, ps.STEP_FAILED))
    assert again is None
    assert env.steps(plan_id)['s1']['error'] == 'Project name taken'


def test_a_second_failure_fails_the_step_and_skips_its_dependents(env: PlanEnv):
    plan_id = _offered(env)
    env.plan_step.results['s1'] = {'status': 'failed', 'error': 'Project name still taken'}
    _approve(env, plan_id)
    _ended_with_s1_failed(env, plan_id)
    assert env.steps(plan_id)['s1']['error'] == 'Project name still taken'
    assert 's1 (Run create_project) failed: Project name still taken' in env.meta(plan_id)['summary']


def test_a_declined_retry_fails_the_step_with_its_error(env: PlanEnv):
    plan_id = _offered(env)
    assert ps.decline_step(env.agents, plan_id, 's1', now=agents_store.utc_now()) is not None
    assert drive(env, plan_id)['status'] == ps.PLAN_COMPLETED_WITH_ERRORS
    error = 'Project name taken The retry was declined.'
    assert env.steps(plan_id)['s1']['error'] == error
    assert env.steps(plan_id)['s2']['error'] == 'Skipped: step s1 did not complete.'
    assert f's1 (Run create_project) failed: {error}' in env.meta(plan_id)['summary']


def test_a_retry_nobody_approves_fails_after_30_minutes_with_its_error(env: PlanEnv):
    plan_id = _offered(env)
    with later(31):
        assert drive(env, plan_id)['status'] == ps.PLAN_COMPLETED_WITH_ERRORS
    assert env.steps(plan_id)['s1']['error'] == 'No one approved the retry within 30 minutes: Project name taken'


def test_a_declined_paused_write_keeps_its_own_error(env: PlanEnv):
    plan_id = _paused_on_a_write(env)
    ps.decline_step(env.agents, plan_id, 's1', now=agents_store.utc_now())
    assert env.steps(plan_id)['s1']['error'] == ps.DECLINED_ERROR


# -- the error is reported, without secrets ---------------------------------------------------------------

def test_the_journal_carries_the_error_not_the_title(env: PlanEnv):
    plan_id = _offered(env)
    offered = [row for row in _journal(env, plan_id) if row['kind'] == 'step_retry_offered']
    assert [(row['step_id'], row['summary']) for row in offered] == [('s1', 'Project name taken')]
    env.plan_step.results['s1'] = {'status': 'failed', 'error': 'Project name still taken'}
    _approve(env, plan_id)
    drive(env, plan_id)
    failed = [row for row in _journal(env, plan_id) if row['kind'] == 'step_failed']
    assert [(row['step_id'], row['summary']) for row in failed] == [('s1', 'Project name still taken')]


def test_the_error_is_redacted_and_trimmed_everywhere_it_is_shown(env: PlanEnv):
    secret = 'AKIA' + 'Q' * 16
    env.plan_step.results['s1'] = {'status': 'failed',
                                   'error': f'  Mail ops@example.org with key {secret}. {"x" * 900}  '}
    plan_id = env.create(_chains())
    drive(env, plan_id)
    row = env.steps(plan_id)['s1']
    shown = [row['error'], json.loads(row['pending_json'])['reason'],
             *(event['summary'] for event in _journal(env, plan_id) if event['kind'] == 'step_retry_offered')]
    for text in shown:
        assert 'ops@example.org' not in text
        assert secret not in text
        assert text.startswith('Mail [redacted]')
        assert len(text) <= ps.MAX_ERROR_CHARS
