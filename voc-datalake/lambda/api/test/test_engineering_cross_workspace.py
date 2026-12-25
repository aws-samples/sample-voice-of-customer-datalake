"""The cross-workspace suite's five checks (test_cross_workspace_routes.py) with the projects seam on over the
engineering agents' routes' cases (engineering_cross_workspace.py; 8.00.00, W4: every workspace has its own
engineering agents): naming B answers the one 404 and changes nothing, B's ids are refused inside A exactly as unknown
ones (and the deployment's too), a request naming no workspace keeps the deployment's own scope (its admins'), the
same request works inside A and holds nothing of B's or the deployment's, and B's ids work inside B."""
from __future__ import annotations

from typing import Any

import pytest
import test_cross_workspace_routes as suite
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY
from engineering_cross_workspace import ENGINEERING_CASES, ENGINEERING_WORLDS, KNOWN_LEAKS

_ROUTES = sorted(ENGINEERING_CASES)
_WITH_IDS = sorted(key for key, case in ENGINEERING_CASES.items() if case.ids)
_CALLERS = pytest.mark.parametrize('caller', [ADA, ADA_MEMBER_ONLY], ids=['deployment-admin', 'member'])


def test_every_case_names_every_id_its_request_carries() -> None:
    assert {route: problems for (_, route), case in ENGINEERING_CASES.items()
            if (problems := suite.case_problems(route, case))} == {}


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _ROUTES)
def test_naming_b_gets_the_one_404_and_changes_nothing(file: str, route: str, caller: dict,
                                                       lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        suite.check_other_workspace_header(world, ENGINEERING_CASES[(file, route)], route, caller)


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _WITH_IDS)
def test_the_ids_of_b_are_refused_inside_a_as_unknown_ones(file: str, route: str, caller: dict,
                                                           lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        suite.check_other_workspace_ids(world, ENGINEERING_CASES[(file, route)], route, caller)


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _ROUTES)
def test_a_request_naming_no_workspace_keeps_the_deployments_scope(file: str, route: str, caller: dict,
                                                                   lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        suite.check_missing_header(world, ENGINEERING_CASES[(file, route)], route, caller)


#: Check 4's routes, a known leak's (engineering_cross_workspace.py ``KNOWN_LEAKS``) as a strict expected failure.
_INSIDE_A = [pytest.param(*key, marks=pytest.mark.xfail(strict=True, reason=KNOWN_LEAKS[key]))
             if key in KNOWN_LEAKS else key for key in _ROUTES]


def test_every_known_leak_names_a_case() -> None:
    assert set(KNOWN_LEAKS) <= set(ENGINEERING_CASES)


@pytest.mark.parametrize(('file', 'route'), _INSIDE_A)
def test_the_request_inside_a_works_and_holds_nothing_of_b(file: str, route: str, lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        suite.check_inside_a(world, ENGINEERING_CASES[(file, route)], route)


@pytest.mark.parametrize(('file', 'route'), _WITH_IDS)
def test_the_ids_of_b_work_inside_b(file: str, route: str, lambda_context: Any) -> None:
    with ENGINEERING_WORLDS[file](lambda_context) as world:
        suite.check_b_ids_inside_b(world, ENGINEERING_CASES[(file, route)], route)
