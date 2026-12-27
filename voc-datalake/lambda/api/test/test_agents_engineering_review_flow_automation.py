"""(8.00.00) An engineering automation is never left on a flow that reviews a pull request (api/agents_handler.py
``_refuse_review_flow``): only an administrator starts one, with Start a run and the pull request's number, so a save
that picks such a flow or turns the automation on is 400 and an Enable is 409, each with the code
``review_flow_needs_a_person`` and nothing written; one saved on it before stays editable while it is off. Its fixtures
are test_agents_engineering_agents.py's (the engineering module on, a set-up connection)."""
from typing import Any

from agents_handler_fixtures import call as _call
from test_agents_engineering_agents import _seeded, _set_up, env  # noqa: F401 (env: its autouse fixture)

from shared import agents_store as store
from shared import engineering_agent_runs as eng_runs
from shared.test.test_workflow_engineering import bug_fix

CODE = 'review_flow_needs_a_person'
ENGINEERING = {'connection': 'shop', 'language': 'python', 'feedback_type': 'bug'}


def _review_flow(lambda_context: Any) -> str:
    definition = {**bug_fix(), 'budget': {'monthly_usd': 50},
                  'inputs': {'pull_request': {'type': eng_runs.PULL_REQUEST_INPUT, 'required': True}}}
    status, body = _call(lambda_context, 'POST', '/workflows', body={'definition': definition})
    assert status == 201, body
    return str(body['workflow']['workflow_id'])


def _refused(answer: tuple[int, dict], status: int) -> None:
    code, body = answer
    assert (code, body.get('code')) == (status, CODE), body
    assert body['error'] == eng_runs.REVIEW_FLOW_AUTOMATION
    assert 'only an administrator starts it, with Start a run' in body['error']


def test_a_new_automation_on_a_review_flow_is_refused_and_not_created(lambda_context: Any) -> None:
    flow = _review_flow(lambda_context)
    before = len(_seeded(lambda_context))
    _refused(_call(lambda_context, 'POST', '/agents', body={
        'name': 'Reviewer', 'scope': {'all': True, 'categories': [], 'subcategories': []}, 'workflow_id': flow,
        'engineering': ENGINEERING}), 400)
    assert len(_seeded(lambda_context)) == before


def test_an_automation_moved_onto_a_review_flow_is_refused_and_keeps_its_flow(lambda_context: Any) -> None:
    bug = _seeded(lambda_context)['Bug fixer']
    flow = _review_flow(lambda_context)
    _refused(_call(lambda_context, 'PUT', f"/agents/{bug['agent_id']}", body={'workflow_id': flow}), 400)
    assert _seeded(lambda_context)['Bug fixer']['workflow_id'] == bug['workflow_id']


def test_one_saved_on_a_review_flow_before_stays_editable_off_and_is_never_turned_on(lambda_context: Any) -> None:
    bug = _seeded(lambda_context)['Bug fixer']
    flow = _review_flow(lambda_context)
    store.set_agent_attributes(store.get_agents_table(), bug['agent_id'], {'workflow_id': flow}, workspace=None)
    # (its set-up while off is a save that neither picks the flow nor turns it on: kept, so it can be fixed)
    assert _set_up(lambda_context, bug)[0] == 200
    _refused(_call(lambda_context, 'POST', f"/agents/{bug['agent_id']}/enable"), 409)
    _refused(_call(lambda_context, 'PUT', f"/agents/{bug['agent_id']}", body={'enabled': True}), 400)
    assert _seeded(lambda_context)['Bug fixer']['enabled'] is False
    # (pointed at another flow, it is enabled as before)
    status, body = _call(lambda_context, 'PUT', f"/agents/{bug['agent_id']}", body={'workflow_id': bug['workflow_id']})
    assert status == 200, body
    assert _call(lambda_context, 'POST', f"/agents/{bug['agent_id']}/enable")[0] == 200


def test_the_refusals_and_the_heartbeats_skip_share_one_code_the_web_app_reads() -> None:
    # (frontend/src/pages/Agents/Automations/reviewFlowRefusal.ts REVIEW_FLOW_CODE)
    assert (eng_runs.REVIEW_FLOW_CODE, eng_runs.REVIEW_FLOW_SKIP) == (CODE, 'review_flow')
