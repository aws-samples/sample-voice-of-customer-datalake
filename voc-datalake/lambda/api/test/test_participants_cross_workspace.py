"""The seam-off cross-workspace suite's five checks (test_cross_workspace_routes.py) over the participants routes'
cases (participants_cross_workspace.py), until cross_workspace_worlds.py ``CASES`` and ``WORLDS`` merge them: naming B
answers the one 404 and changes nothing, B's ids are refused inside A exactly as unknown ones, a request naming no
workspace keeps the deployment's rows (or is its administrators'), the same request works inside A and holds nothing
of B, and B's ids work inside B."""
from __future__ import annotations

from typing import Any

import pytest
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY
from participants_cross_workspace import PARTICIPANTS_CASES, PARTICIPANTS_WORLDS
from test_cross_workspace_routes import (
    check_b_ids_inside_b,
    check_inside_a,
    check_missing_header,
    check_other_workspace_header,
    check_other_workspace_ids,
)

_ROUTES = sorted(PARTICIPANTS_CASES)
_WITH_IDS = sorted(key for key, case in PARTICIPANTS_CASES.items() if case.ids)
_CALLERS = pytest.mark.parametrize('caller', [ADA, ADA_MEMBER_ONLY], ids=['deployment-admin', 'member'])


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _ROUTES)
def test_naming_b_gets_the_one_404_and_changes_nothing(file: str, route: str, caller: dict,
                                                       lambda_context: Any) -> None:
    with PARTICIPANTS_WORLDS[file](lambda_context) as world:
        check_other_workspace_header(world, PARTICIPANTS_CASES[(file, route)], route, caller)


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _WITH_IDS)
def test_the_ids_of_b_are_refused_inside_a_as_unknown_ones(file: str, route: str, caller: dict,
                                                           lambda_context: Any) -> None:
    with PARTICIPANTS_WORLDS[file](lambda_context) as world:
        check_other_workspace_ids(world, PARTICIPANTS_CASES[(file, route)], route, caller)


@_CALLERS
@pytest.mark.parametrize(('file', 'route'), _ROUTES)
def test_a_request_naming_no_workspace_reaches_no_workspace(file: str, route: str, caller: dict,
                                                            lambda_context: Any) -> None:
    with PARTICIPANTS_WORLDS[file](lambda_context) as world:
        check_missing_header(world, PARTICIPANTS_CASES[(file, route)], route, caller)


@pytest.mark.parametrize(('file', 'route'), _ROUTES)
def test_the_request_inside_a_works_and_holds_nothing_of_b(file: str, route: str, lambda_context: Any) -> None:
    with PARTICIPANTS_WORLDS[file](lambda_context) as world:
        check_inside_a(world, PARTICIPANTS_CASES[(file, route)], route)


@pytest.mark.parametrize(('file', 'route'), _WITH_IDS)
def test_the_ids_of_b_work_inside_b(file: str, route: str, lambda_context: Any) -> None:
    with PARTICIPANTS_WORLDS[file](lambda_context) as world:
        check_b_ids_inside_b(world, PARTICIPANTS_CASES[(file, route)], route)
