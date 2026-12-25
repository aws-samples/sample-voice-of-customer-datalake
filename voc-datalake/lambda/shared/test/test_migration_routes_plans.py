"""``scripts/workspaces/migration_routes.py``, step 5's route ``plans`` (8.00.00), against moto DynamoDB.

An assistant plan's rows (voc-agents ``PLAN#{id}``) are keyed alike in every scope; since 8.00.00 a plan is listed
and read only in the scope it was approved in (its ``META``'s ``workspace_id``, shared/plans_store.py).
So after the mark each plan's ``META`` naming no workspace is listed in default's agents registry
(``WS#{d}#AGENT_REGISTRY`` / ``PLAN#{id}``) and then stamped ``workspace_id`` = default: its approver finds it in
default, and default's export and hard delete reach it. A workspace's own plan is left; a step's row is never written.
The module is loaded by path."""
from __future__ import annotations

from typing import Any

import boto3
import pytest

from shared.plans_store import in_workspace
from shared.test.migrate_scripts import rows_by_key
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    AGENTS,
    OTHER_WS,
    routes,
    serving_records,
    store,
    tables,
)
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import MIGRATION_KEY as KEY
from shared.ws_repo import WorkspaceScope, agent_registry_pk

ROWS: list[dict[str, Any]] = []   # voc-projects: none
CREATED = '2026-12-01T09:00:00+00:00'
AGENT_ROWS = [
    {'pk': 'PLAN#pl1', 'sk': 'META', 'approver_sub': 'sub-ada', 'status': 'completed', 'created_at': CREATED,
     'title': 'Weekly Example Air digest'},
    {'pk': 'PLAN#pl1', 'sk': 'STEP#s1', 'status': 'completed', 'tool': 'search_feedback'},
    {'pk': 'PLAN#pl2', 'sk': 'META', 'approver_sub': 'sub-ed', 'status': 'completed', 'workspace_id': OTHER_WS},
    {'pk': 'AGENT#ag_0123456789ab', 'sk': 'META', 'name': 'not a plan'},
]


def _agents(tables: tuple[Any, Any]) -> Any:
    projects, _workspaces = tables
    return boto3.resource('dynamodb', region_name=projects.meta.client.meta.region_name).Table(AGENTS)


def _registry_key() -> tuple[str, str]:
    return agent_registry_pk(WorkspaceScope(WS)), 'PLAN#pl1'


def test_the_route_stamps_and_lists_only_the_deployments_plan(routes, tables, store):
    report = routes.route_plans(store, WS, KEY, apply=True)
    assert (report['status'], report['read'], report['routed'], report['elsewhere']) == ('ready', 2, 1, 1)
    rows = rows_by_key(_agents(tables))
    meta = rows[('PLAN#pl1', 'META')]
    assert in_workspace(meta, WS)   # default's plan now (the scope its listing and reads keep it to, 8.00.00)
    assert rows[_registry_key()] == {'pk': _registry_key()[0], 'sk': 'PLAN#pl1', 'plan_id': 'pl1',
                                     'created_at': CREATED}
    assert 'workspace_id' not in rows[('PLAN#pl1', 'STEP#s1')]   # a step names no scope: untouched
    assert rows[('PLAN#pl2', 'META')]['workspace_id'] == OTHER_WS   # another workspace's plan: left
    assert serving_records(tables[1], 'plans')   # recorded for M4's undo


def test_a_rerun_routes_nothing_twice(routes, tables, store):
    routes.route_plans(store, WS, KEY, apply=True)
    after = rows_by_key(_agents(tables))
    again = routes.route_plans(store, WS, KEY, apply=True)
    assert (again['routed'], again['already']) == (0, 1)
    assert rows_by_key(_agents(tables)) == after


def test_a_dry_run_counts_and_writes_nothing(routes, tables, store):
    before = rows_by_key(_agents(tables))
    report = routes.route_plans(store, WS, KEY, apply=False)
    assert (report['status'], report['routed']) == ('ready', 1)
    assert rows_by_key(_agents(tables)) == before
    assert not serving_records(tables[1], 'plans')


@pytest.mark.parametrize('pk', ['PLAN#', 'PLAN#a#b'])
def test_a_plan_partition_naming_no_id_stops_the_route_named(routes, tables, store, pk):
    _agents(tables).put_item(Item={'pk': pk, 'sk': 'META', 'status': 'completed'})
    report = routes.route_plans(store, WS, KEY, apply=True)
    assert (report['status'], report['reason']) == ('stopped', 'plan_malformed')
