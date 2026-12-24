"""scripts/workspaces/plans_registry_backfill.py (W6b, 7.617.00): the plans approved in a workspace before 7.617.00
listed in its agents registry, dry by default, idempotent, the mark written at the end of a full ``--apply`` (moto)."""
from __future__ import annotations

import itertools
import json
from datetime import UTC, datetime

import pytest
from boto3.dynamodb.conditions import Key

from shared import plans_store as ps
from shared.test.agents_fixtures import agents_env
from shared.test.migrate_scripts import loaded_script
from shared.test.plan_fixture_plans import fixture_plan
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope, agent_registry_pk

NOW = datetime(2026, 12, 19, 16, 0, tzinfo=UTC)
ACME = 'ws_01JCACME0000000000000000A1'
JUNIPER = 'ws_01JCJNPR0000000000000000J1'
_APPROVERS = itertools.count()


@pytest.fixture(scope='module')
def command():
    yield from loaded_script('plans_registry_backfill',
                             repo_root() / 'scripts' / 'workspaces' / 'plans_registry_backfill.py', ('script_paths',))


@pytest.fixture
def table():
    with agents_env() as env:
        yield env.agents


def _legacy_plan(table, workspace: str | None) -> str:
    """A plan as a release before 7.617.00 left it: its rows, no registry row."""
    sub = f'sub-{next(_APPROVERS)}'
    meta = ps.create_plan(table, fixture_plan(), approver=ps.Approver(sub=sub, username=sub),
                          conversation_id=None, now=NOW, approval_workspace=workspace)
    if workspace is not None:
        table.delete_item(Key={'pk': agent_registry_pk(WorkspaceScope(workspace)), 'sk': f'PLAN#{meta["plan_id"]}'})
    return meta['plan_id']


def _registry(table, ws: str) -> list[str]:
    rows = table.query(KeyConditionExpression=Key('pk').eq(agent_registry_pk(WorkspaceScope(ws))))['Items']
    return sorted(str(row['sk']) for row in rows)


def _dump(table) -> list[str]:
    return sorted(json.dumps(row, sort_keys=True, default=str) for row in table.scan()['Items'])


def test_the_dry_run_counts_and_writes_nothing(command, table):
    for ws in (ACME, ACME, JUNIPER, None):
        _legacy_plan(table, ws)
    before = _dump(table)
    report = command.run(table, apply=False, now=NOW)
    assert (report.plans, report.in_workspaces, report.listed, report.marked) == (4, 3, 0, False)
    assert _dump(table) == before


def test_apply_lists_each_workspaces_plans_in_its_own_registry_only_then_marks(command, table):
    ours = sorted(_legacy_plan(table, ACME) for _ in range(2))
    theirs = _legacy_plan(table, JUNIPER)
    _legacy_plan(table, None)
    assert not ps.backfill_done(table)
    report = command.run(table, apply=True, now=NOW)
    assert (report.listed, report.already, report.marked) == (3, 0, True)
    assert _registry(table, ACME) == [f'PLAN#{one}' for one in ours]
    assert _registry(table, JUNIPER) == [f'PLAN#{theirs}']
    assert ps.backfill_done(table)


def test_a_second_apply_writes_nothing(command, table):
    _legacy_plan(table, ACME)
    ps.create_plan(table, fixture_plan(), approver=ps.Approver(sub='sub-vic', username='vic'), conversation_id=None,
                   now=NOW, approval_workspace=ACME)   # (approved since 7.617.00: listed by its create)
    assert command.run(table, apply=True, now=NOW).marked is True
    before = _dump(table)
    report = command.run(table, apply=True, now=datetime(2026, 12, 20, 9, 0, tzinfo=UTC))
    assert (report.listed, report.already, report.marked) == (0, 2, False)
    assert _dump(table) == before


def test_a_registry_row_already_there_with_other_attributes_stays_byte_for_byte(command, table):
    plan_id = _legacy_plan(table, ACME)
    row = {'pk': agent_registry_pk(WorkspaceScope(ACME)), 'sk': f'PLAN#{plan_id}', 'plan_id': plan_id,
           'created_at': '2026-12-01T00:00:00+00:00', 'later_field': 'kept'}
    table.put_item(Item=row)
    report = command.run(table, apply=True, now=NOW)
    assert (report.listed, report.already) == (0, 1)
    assert table.get_item(Key={'pk': row['pk'], 'sk': row['sk']})['Item'] == row


class _NoDeleteNoUpdate:
    """The table, refusing every call but a Scan and a create-only put."""

    def __init__(self, table) -> None:
        self._table = table
        self.puts: list[str] = []

    def scan(self, **kwargs):
        return self._table.scan(**kwargs)

    def put_item(self, **kwargs):
        assert kwargs.get('ConditionExpression') == 'attribute_not_exists(pk)', kwargs
        self.puts.append(str(kwargs['Item']['sk']))
        return self._table.put_item(**kwargs)

    def __getattr__(self, name):
        raise AssertionError(f'the backfill called {name}')


def test_the_script_makes_no_delete_or_update_call_and_every_put_is_create_only(command, table):
    plan_id = _legacy_plan(table, ACME)
    guarded = _NoDeleteNoUpdate(table)
    command.run(guarded, apply=True, now=NOW)
    command.run(guarded, apply=True, now=NOW)
    assert guarded.puts == [f'PLAN#{plan_id}', 'MARK', f'PLAN#{plan_id}', 'MARK']


def test_a_malformed_workspace_id_is_left_and_counted(command, table):
    plan_id = _legacy_plan(table, None)
    table.update_item(Key=ps.plan_key(plan_id), UpdateExpression='SET workspace_id = :w',
                      ExpressionAttributeValues={':w': 'not-a-workspace'})
    report = command.run(table, apply=True, now=NOW)
    assert (report.malformed, report.listed) == (1, 0)
