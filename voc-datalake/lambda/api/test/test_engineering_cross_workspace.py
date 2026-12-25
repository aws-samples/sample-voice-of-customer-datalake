"""The cross-workspace suite's five checks (test_cross_workspace_routes.py) with the projects seam on over the
engineering agents' routes' cases (engineering_cross_workspace.py; 8.00.00, W4: every workspace has its own
engineering agents): naming B answers the one 404 and changes nothing, B's ids are refused inside A exactly as unknown
ones (and the deployment's too), a request naming no workspace keeps the deployment's own scope (its admins'), the
same request works inside A and holds nothing of B's or the deployment's, and B's ids work inside B."""
from __future__ import annotations

import json
from typing import Any

import pytest
import test_cross_workspace_routes as suite
from cross_workspace_switch_on_tables import CASES_TO_WRITE
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY, WS_A
from engineering_cross_workspace import ENGINEERING_CASES, ENGINEERING_WORLDS, KNOWN_LEAKS
from test_cross_workspace_routes import (
    check_b_ids_inside_b,
    check_inside_a,
    check_missing_header,
    check_other_workspace_header,
    check_other_workspace_ids,
)

from shared.engineering_scope import SCOPE_FIELD

_ROUTES = sorted(ENGINEERING_CASES)
_WITH_IDS = sorted(key for key, case in ENGINEERING_CASES.items() if case.ids)
_CALLERS = pytest.mark.parametrize('caller', [ADA, ADA_MEMBER_ONLY], ids=['deployment-admin', 'member'])


def test_every_case_names_every_id_its_request_carries() -> None:
    assert {route: problems for (_, route), case in ENGINEERING_CASES.items()
            if (problems := suite.case_problems(route, case))} == {}


def test_a_written_case_is_no_longer_to_write_and_still_a_pending_route() -> None:
    """A route leaves ``CASES_TO_WRITE`` in the change that writes its case here; every case is a route the seam-off
    suite still lists as pending (the switch-on suite's)."""
    assert set(ENGINEERING_CASES) & set(CASES_TO_WRITE) == set()
    assert set(ENGINEERING_CASES) <= set(suite.pending())


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _ROUTES)
def test_naming_b_gets_the_one_404_and_changes_nothing(file: str, route: str, caller: dict,
                                                       lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        check_other_workspace_header(world, ENGINEERING_CASES[(file, route)], route, caller)


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _WITH_IDS)
def test_the_ids_of_b_are_refused_inside_a_as_unknown_ones(file: str, route: str, caller: dict,
                                                           lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        check_other_workspace_ids(world, ENGINEERING_CASES[(file, route)], route, caller)


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _ROUTES)
def test_a_request_naming_no_workspace_keeps_the_deployments_scope(file: str, route: str, caller: dict,
                                                                   lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        check_missing_header(world, ENGINEERING_CASES[(file, route)], route, caller)


#: Check 4's routes, a known leak's (engineering_cross_workspace.py ``KNOWN_LEAKS``) as a strict expected failure.
_INSIDE_A = [pytest.param(*key, marks=pytest.mark.xfail(strict=True, reason=KNOWN_LEAKS[key]))
             if key in KNOWN_LEAKS else key for key in _ROUTES]


def test_every_known_leak_names_a_case() -> None:
    assert set(KNOWN_LEAKS) <= set(ENGINEERING_CASES)


@pytest.mark.parametrize(('file', 'route'), _INSIDE_A)
def test_the_request_inside_a_works_and_holds_nothing_of_b(file: str, route: str, lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        check_inside_a(world, ENGINEERING_CASES[(file, route)], route)


@pytest.mark.parametrize(('file', 'route'), _WITH_IDS)
def test_the_ids_of_b_work_inside_b(file: str, route: str, lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        check_b_ids_inside_b(world, ENGINEERING_CASES[(file, route)], route)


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
