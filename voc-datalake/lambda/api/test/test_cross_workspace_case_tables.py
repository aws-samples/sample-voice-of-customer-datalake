"""The cross-workspace suite's five checks (test_cross_workspace_routes.py) over the two tables of cases kept beside its
``CASES``: the participants routes' (participants_cross_workspace.py, the seam off, until cross_workspace_worlds.py
``CASES`` and ``WORLDS`` merge them) and the engineering agents' routes' (engineering_cross_workspace.py, the projects
seam on; 8.00.00, W4: every workspace has its own engineering agents). Each world sets up its own seam. Naming B
answers the one 404 and changes nothing, B's ids are refused inside A exactly as unknown ones (and the deployment's
too), a request naming no workspace keeps the deployment's rows or scope (or is its administrators'), the same request
works inside A and holds nothing of B's or the deployment's, and B's ids work inside B.
test_engineering_cross_workspace.py holds the engineering cases' own checks."""
from __future__ import annotations

from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager
from typing import Any

import pytest
from cross_workspace_worlds import RouteCase, World
from engineering_cross_workspace import ENGINEERING_CASES, ENGINEERING_WORLDS, KNOWN_LEAKS
from participants_cross_workspace import PARTICIPANTS_CASES, PARTICIPANTS_WORLDS
from test_cross_workspace_routes import (
    CALLERS,
    check_b_ids_inside_b,
    check_inside_a,
    check_missing_header,
    check_other_workspace_header,
    check_other_workspace_ids,
)

#: Each table of cases and the world of each of its files, by the table's name (the first part of every test's id).
TABLES: dict[str, tuple[Mapping[tuple[str, str], RouteCase], Mapping[str, Callable[[Any], Any]]]] = {
    'participants': (PARTICIPANTS_CASES, PARTICIPANTS_WORLDS),
    'engineering': (ENGINEERING_CASES, ENGINEERING_WORLDS),
}
#: A case's key: its table's name, then its file and route.
Key = tuple[str, str, str]
_KEYS: list[Key] = [(table, *key) for table, (cases, _) in TABLES.items() for key in sorted(cases)]


def _params(keys: list[Key], leaks: Mapping[tuple[str, str], str] | None = None) -> list[Any]:
    """Each key a test's one parameter, named ``table-file-route``; with ``leaks``, an engineering case named there as a
    strict expected failure (engineering_cross_workspace.py ``KNOWN_LEAKS``)."""
    def marks(key: Key) -> list[Any]:
        leak = (leaks or {}).get(key[1:]) if key[0] == 'engineering' else None
        return [pytest.mark.xfail(strict=True, reason=leak)] if leak else []
    return [pytest.param(key, id='-'.join(key), marks=marks(key)) for key in keys]


_ROUTES = pytest.mark.parametrize('key', _params(_KEYS))
_WITH_IDS = pytest.mark.parametrize('key', _params([key for key in _KEYS if TABLES[key[0]][0][key[1:]].ids]))
#: Check 4's routes, a known leak's as a strict expected failure.
_INSIDE_A = pytest.mark.parametrize('key', _params(_KEYS, KNOWN_LEAKS))


@contextmanager
def _opened(key: Key, lambda_context: Any) -> Generator[tuple[World, RouteCase, str]]:
    """The world of the case's file, open, the case and its route."""
    table, file, route = key
    cases, worlds = TABLES[table]
    with worlds[file](lambda_context) as world:
        yield world, cases[(file, route)], route


def test_both_tables_are_run() -> None:
    assert {key[0] for key in _KEYS} == set(TABLES)


@CALLERS
@_ROUTES
def test_naming_b_gets_the_one_404_and_changes_nothing(key: Key, caller: dict, lambda_context: Any) -> None:
    with _opened(key, lambda_context) as (world, case, route):
        check_other_workspace_header(world, case, route, caller)


@CALLERS
@_WITH_IDS
def test_the_ids_of_b_are_refused_inside_a_as_unknown_ones(key: Key, caller: dict, lambda_context: Any) -> None:
    with _opened(key, lambda_context) as (world, case, route):
        check_other_workspace_ids(world, case, route, caller)


@CALLERS
@_ROUTES
def test_a_request_naming_no_workspace_keeps_the_deployments_own(key: Key, caller: dict, lambda_context: Any) -> None:
    with _opened(key, lambda_context) as (world, case, route):
        check_missing_header(world, case, route, caller)


@_INSIDE_A
def test_the_request_inside_a_works_and_holds_nothing_of_b(key: Key, lambda_context: Any) -> None:
    with _opened(key, lambda_context) as (world, case, route):
        check_inside_a(world, case, route)


@_WITH_IDS
def test_the_ids_of_b_work_inside_b(key: Key, lambda_context: Any) -> None:
    with _opened(key, lambda_context) as (world, case, route):
        check_b_ids_inside_b(world, case, route)
