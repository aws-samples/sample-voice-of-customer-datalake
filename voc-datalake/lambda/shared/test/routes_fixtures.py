"""Fixtures and helpers for the tests of M3-4's routes (scripts/workspaces/migration_routes.py), against moto DynamoDB:
the module loaded by path, voc-projects (holding the test module's ``ROWS``), voc-participants (its
``PARTICIPANT_ROWS``, none when it has none) and voc-workspaces, the routes' store over them. A test module imports the fixtures by name."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from types import ModuleType
from typing import Any

import pytest

from shared.test.migrate_scripts import loaded_script, rows_by_key
from shared.test.repo_paths import repo_root

ROUTES_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_routes.py'
#: Default's id, another workspace's, and the migration's data key, in every routes test.
DEFAULT_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
MIGRATION_KEY = b'k' * 32
PROJECTS = 'voc-projects'
WORKSPACES = 'voc-workspaces'
AGGREGATES = 'voc-aggregates'
PARTICIPANTS = 'voc-participants'
AGENTS = 'voc-agents'   # (8.00.00) the plans' route
#: The routes' and the undo's family tables, by their logical names (the moto tables are named alike).
FAMILY_TABLES = {PROJECTS: PROJECTS, AGGREGATES: AGGREGATES, PARTICIPANTS: PARTICIPANTS, AGENTS: AGENTS}


@pytest.fixture(scope='module')
def routes() -> Iterator[ModuleType]:
    """migration_routes.py, loaded for one test module (and what it brings, unloaded after)."""
    yield from loaded_script('migration_routes', ROUTES_SCRIPT,
                             ('migration_routes', 'migration_copy', 'migration_people', 'migration_quiet'))


@pytest.fixture
def tables(request: pytest.FixtureRequest) -> Iterator[tuple[Any, Any]]:
    """Inside moto: voc-projects holding the requesting test module's ``ROWS``, voc-aggregates its
    ``AGGREGATE_ROWS`` (none when it has none; the ``aggregates`` fixture), voc-participants its
    ``PARTICIPANT_ROWS``, voc-agents its ``AGENT_ROWS``, and an empty voc-workspaces."""
    from moto import mock_aws

    from shared.test.moto_tables import create_pk_sk_table

    with mock_aws():
        projects, workspaces = create_pk_sk_table(PROJECTS), create_pk_sk_table(WORKSPACES)
        aggregates, participants = create_pk_sk_table(AGGREGATES), create_pk_sk_table(PARTICIPANTS)
        for row in request.module.ROWS:
            projects.put_item(Item=dict(row))
        for row in getattr(request.module, 'AGGREGATE_ROWS', ()):
            aggregates.put_item(Item=dict(row))
        for row in getattr(request.module, 'PARTICIPANT_ROWS', ()):
            participants.put_item(Item=dict(row))
        agents = create_pk_sk_table(AGENTS)
        for row in getattr(request.module, 'AGENT_ROWS', ()):
            agents.put_item(Item=dict(row))
        yield projects, workspaces


@pytest.fixture
def aggregates(tables: tuple[Any, Any]) -> Any:
    """voc-aggregates, inside the ``tables`` fixture's moto (its region, its context)."""
    import boto3

    projects, _workspaces = tables
    return boto3.resource('dynamodb', region_name=projects.meta.client.meta.region_name).Table(AGGREGATES)


@pytest.fixture
def store(routes: ModuleType, tables: tuple[Any, Any]) -> Any:
    return routes_store(routes, tables)


def routes_store(routes: ModuleType, tables: tuple[Any, Any], page_rows: int = 100) -> Any:
    """The routes' store over the moto tables, ``page_rows`` rows a page."""
    import boto3

    projects, workspaces = tables
    return routes.dynamodb_store(boto3.resource('dynamodb', region_name='us-east-1'),
                                 {**FAMILY_TABLES, PROJECTS: projects.name}, workspaces.name,
                                 page_rows=page_rows)


def serving_records(workspaces: Any, route: str) -> dict[str, dict[str, Any]]:
    """``route``'s serving records in default's control partition, by sort key."""
    return {sk: row for (pk, sk), row in rows_by_key(workspaces).items()
            if pk == f'WS#{DEFAULT_WS}' and sk.startswith(f'MIGRATION#serving#{route}#')}


def assert_stops_on_a_lost_lock(routes: ModuleType, run: Callable[..., dict[str, Any]], store: Any,
                                tables: tuple[Any, Any]) -> None:
    """``lost_lock_run``: the route stops, ``lock_lost``, with both tables exactly as they were."""
    report, unchanged = lost_lock_run(routes, run, store, tables)
    if (report.get('status'), report.get('reason'), unchanged) != ('stopped', 'lock_lost', True):
        raise AssertionError(f'not stopped on the lost lock before any write: {report}, unchanged={unchanged}')


def lost_lock_run(routes: ModuleType, run: Callable[..., dict[str, Any]], store: Any,
                  tables: tuple[Any, Any]) -> tuple[dict[str, Any], bool]:
    """``run`` (a route) applied with a guard that says the lock is lost: its report, and whether both tables hold
    exactly what they held before."""
    projects, workspaces = tables
    before = rows_by_key(projects), rows_by_key(workspaces)

    def lost() -> None:
        raise routes.RouteStopped('lock_lost')

    report = run(store, DEFAULT_WS, MIGRATION_KEY, apply=True, guard=lost)
    return report, (rows_by_key(projects), rows_by_key(workspaces)) == before
