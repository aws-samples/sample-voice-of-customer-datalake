"""The cross-step rule of an ``agent_run`` wait (shared/plan_schema.py, mirrored by stream/src/assistant/plan/wait-rules.ts).

A wait on an agent run waits for a run the plan itself started: its ``run_id`` is the ``run_id`` of a ``run_agent``
step it runs after, and its ``agent_id`` is the agent that step runs. A literal run id, or a run id from another
tool's output, could be any run the approver never saw started; another agent's id would poll a row that never
exists. Both are refused at validation, before the plan is approved.
"""
import copy
import json
from pathlib import Path

from shared.plan_schema import validate_plan

PLANS = Path(__file__).parent / 'fixtures' / 'plans'
ALL_PACKS = ['core', 'insights', 'project', 'forms', 'prioritization', 'scrapers', 'settings', 'memory', 'agents',
             'company']


def _fixture(name: str) -> dict:
    return json.loads((PLANS / f'{name}.json').read_text(encoding='utf-8'))['plan']


def _errors(plan: dict) -> list[dict]:
    return validate_plan(plan, is_admin=True, packs_allowed=ALL_PACKS)[1]


def test_a_wait_on_the_run_its_run_agent_step_started_is_valid():
    plan, errors = validate_plan(_fixture('valid-agent-run-wait'), is_admin=True, packs_allowed=ALL_PACKS)
    assert errors == []
    assert plan is not None
    assert plan['steps'][1]['wait'] == {'for': 'agent_run', 'agent_id': 'ag_triage', 'run_id': '{{s1.run_id}}',
                                        'timeout_minutes': 30}


def test_the_wait_must_name_the_agent_its_run_step_runs():
    assert _errors(_fixture('invalid-agent-run-wait-other-agent')) == [{
        'step': 's2', 'field': 'wait.agent_id',
        'message': 'an agent_run wait must name the agent step s1 runs (ag_triage)'}]


def test_the_run_id_must_be_a_run_agent_steps_output():
    expected = [{'step': 's2', 'field': 'wait.run_id',
                 'message': 'an agent_run wait must wait for the run_id of a run_agent step this one runs after'}]
    assert _errors(_fixture('invalid-agent-run-wait-literal-run')) == expected
    assert _errors(_fixture('invalid-agent-run-wait-not-a-run')) == expected


def test_an_agent_created_by_the_plan_is_named_by_the_same_reference():
    plan = _fixture('valid-agent-run-wait')
    create = {'id': 's0', 'pack': 'agents', 'kind': 'write', 'title': 'Create the triage agent',
              'write': {'tool': 'create_agent', 'args': {'name': 'Triage', 'scope': 'project'}}, 'produces': ['agent_id']}
    run, wait = copy.deepcopy(plan['steps'])
    run['after'] = ['s0']
    run['write']['args']['agent_id'] = '{{s0.agent_id}}'
    wait['wait']['agent_id'] = '{{s0.agent_id}}'
    assert _errors({**plan, 'steps': [create, run, wait]}) == []
    wait['wait']['agent_id'] = 'ag_triage'
    assert [error['field'] for error in _errors({**plan, 'steps': [create, run, wait]})] == ['wait.agent_id']


def test_a_run_step_naming_no_agent_is_reported_the_same_way_as_in_typescript():
    """The message is the mirror's exact text (wait-rules.test.ts pins the same): an absent agent prints as nothing."""
    plan = _fixture('valid-agent-run-wait')
    del plan['steps'][0]['write']['args']['agent_id']
    assert _errors(plan) == [{'step': 's2', 'field': 'wait.agent_id',
                              'message': 'an agent_run wait must name the agent step s1 runs ()'}]
