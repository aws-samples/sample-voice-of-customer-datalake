"""The engineering agents' routes' cases (engineering_cross_workspace.py; 8.00.00, W4: every workspace has its own
engineering agents) with the projects seam on: each case names every id its request carries and is a route the
seam-off suite still lists as pending, every known leak names a case, and a run's actions handed to the start function
carry the run's scope. The cross-workspace suite's five checks (test_cross_workspace_routes.py) run over these cases in
test_cross_workspace_case_tables.py: naming B answers the one 404 and changes nothing, B's ids are refused inside A
exactly as unknown ones (and the deployment's too), a request naming no workspace keeps the deployment's own scope (its
admins'), the same request works inside A and holds nothing of B's or the deployment's, and B's ids work inside B."""
from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import pytest
import test_cross_workspace_routes as suite
from cross_workspace_switch_on_tables import CASES_TO_WRITE
from cross_workspace_switch_on_worlds import PLACES
from cross_workspace_worlds import ADA, WS_A
from engineering_case_support import HANDLER
from engineering_cross_workspace import ENGINEERING_CASES, ENGINEERING_WORLDS, KNOWN_LEAKS
from engineering_github_world import APP_TOKENS_FUNCTION, app_repository

import agents_handler
from shared.engineering_scope import SCOPE_FIELD


def test_every_case_names_every_id_its_request_carries() -> None:
    assert {route: problems for (_, route), case in ENGINEERING_CASES.items()
            if (problems := suite.case_problems(route, case))} == {}


def test_a_written_case_is_no_longer_to_write_and_still_a_pending_route() -> None:
    """A route leaves ``CASES_TO_WRITE`` in the change that writes its case here; every case is a route the seam-off
    suite still lists as pending (the switch-on suite's)."""
    assert set(ENGINEERING_CASES) & set(CASES_TO_WRITE) == set()
    assert set(ENGINEERING_CASES) <= set(suite.pending())


def test_every_known_leak_names_a_case() -> None:
    assert set(KNOWN_LEAKS) <= set(ENGINEERING_CASES)


#: The actions voc-engineering-start carries out (a signal, a Stop, a reactions read, a restart): the run's scope goes
#: with the request (shared/engineering_scope.py ``scoped_request``), so the start function acts in A's.
_HANDED_TO_START = sorted(key for key in ENGINEERING_CASES if key[1].split()[1].rsplit('/', 1)[-1] in {
    'signals', 'stop', 'reactions', 'restart'})


def test_the_start_functions_actions_are_four() -> None:
    assert len(_HANDED_TO_START) == 4


@pytest.mark.parametrize(('file', 'route'), _HANDED_TO_START)
def test_an_action_inside_a_hands_its_run_to_the_start_function_in_a_s_scope(file: str, route: str,
                                                                             lambda_context: Any) -> None:
    case = ENGINEERING_CASES[(file, route)]
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        status, body = suite._send(world, case, route, ws=WS_A, ids=case.ids['A'], caller=ADA)
        assert status == case.ok_status, body
        payload = json.loads(world.doubles['start'].invoke.call_args.kwargs['Payload'])
    assert (payload['run_id'], payload[SCOPE_FIELD]) == (case.ids['A']['run_id'], WS_A)


@pytest.mark.parametrize(('file', 'route'), _HANDED_TO_START)
def test_an_action_naming_no_workspace_hands_its_run_on_in_the_deployments_scope(file: str, route: str,
                                                                                 lambda_context: Any) -> None:
    case = ENGINEERING_CASES[(file, route)]
    assert case.deployment_ids is not None
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        status, body = suite._send(world, case, route, ws=None, ids=case.deployment_ids, caller=ADA)
        assert status == case.ok_status, body
        payload = json.loads(world.doubles['start'].invoke.call_args.kwargs['Payload'])
    assert payload['run_id'] == case.deployment_ids['run_id']
    assert SCOPE_FIELD not in payload  # (the deployment's own scope: the start function's as before)


_CHECK = (HANDLER, 'POST /agents/engineering/github-apps/<app_id>/check')


def _label_requests(world: Any) -> list[dict[str, Any]]:
    """What the token function was asked to label (its ``ensure_label`` invokes' payloads)."""
    payloads = [json.loads(call.kwargs['Payload']) for call in world.doubles['start'].invoke.call_args_list
                if call.kwargs.get('FunctionName') == APP_TOKENS_FUNCTION]
    return [payload for payload in payloads if payload.get('action') == 'ensure_label']


def test_a_label_inside_a_is_ensured_with_a_s_app_in_a_s_scope(lambda_context: Any) -> None:
    """D8: the GitHub Issues follow (engineering/connectors/issues_sync.py) ensures each repository's ``voc-agent`` label
    through the token function on worker threads; each request carries the request's engineering scope, so the
    function reads A's App key from A's own parameters (a thread that lost the scope sent none, and the function looked
    for A's App among the deployment's keys: the label failed)."""
    case = ENGINEERING_CASES[_CHECK]
    with ENGINEERING_WORLDS[_CHECK[0]](lambda_context) as world:
        status, body = suite._send(world, case, _CHECK[1], ws=WS_A, ids=case.ids['A'], caller=ADA)
        asked = _label_requests(world)
    assert (status, body['issues']['labels']) == (200, [{'repository': app_repository(PLACES['A']), 'state': 'created'}])
    assert [(payload['app_id'], payload.get(SCOPE_FIELD)) for payload in asked] == [(case.ids['A']['app_id'], WS_A)]


_ASK = (HANDLER, 'POST /agents/engineering/requests')


@pytest.mark.parametrize('ws', [WS_A, None], ids=['inside A', 'naming no workspace'])
def test_a_run_request_from_an_administrator_signed_in_is_the_routes_named_400(ws: str | None,
                                                                             lambda_context: Any) -> None:
    """The run request is the MCP tool's alone (its case is sent as the global MCP server sends it): an administrator
    signed in, in A or the deployment, gets its 400 by name and nothing changes (they start the Run now themselves)."""
    case = replace(ENGINEERING_CASES[_ASK], delegated_op='')
    ids = case.ids['A'] if ws else (case.deployment_ids or {})
    with ENGINEERING_WORLDS[_ASK[0]](lambda_context) as world:
        answer = suite._refused(world, case, _ASK[1], ws=ws, ids=ids, caller=ADA)
    assert answer == (400, {'success': False, 'error': agents_handler.RUN_REQUEST_OVER_MCP_ONLY})
