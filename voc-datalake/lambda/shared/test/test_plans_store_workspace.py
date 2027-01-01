"""shared/plans_store.py, W6 (7.617.00): a plan approved in a workspace is listed in that workspace's agents registry,
in its create's transaction, and ``in_workspace`` is the one check its export and hard delete make (moto)."""
from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key

from shared import plans_store as ps
from shared.exceptions import ServiceError
from shared.test.agents_fixtures import agents_env
from shared.test.plan_fixture_plans import fixture_plan

NOW = datetime(2026, 12, 19, 15, 0, tzinfo=UTC)
APPROVER = ps.Approver(sub='user-sub', username='bob')
ACME = 'ws_01JCACME0000000000000000A1'
JUNIPER = 'ws_01JCJNPR0000000000000000J1'
REGISTRY = f'WS#{ACME}#AGENT_REGISTRY'


@pytest.fixture
def table():
    with agents_env() as env:
        yield env.agents


def _create(table, workspace: str | None) -> dict:
    return ps.create_plan(table, fixture_plan(), approver=APPROVER, conversation_id=None, now=NOW,
                          approval_workspace=workspace)


def _registry(table, pk: str = REGISTRY) -> list[dict]:
    return table.query(KeyConditionExpression=Key('pk').eq(pk), ConsistentRead=True)['Items']


def _all_rows(table) -> list[dict]:
    return table.scan()['Items']


def test_a_plan_approved_in_a_workspace_is_listed_in_its_registry(table):
    meta = _create(table, ACME)
    assert _registry(table) == [{'pk': REGISTRY, 'sk': f'PLAN#{meta["plan_id"]}', 'plan_id': meta['plan_id'],
                                 'created_at': meta['created_at']}]


def test_a_plan_approved_outside_a_workspace_is_listed_in_the_deployments_registry_only(table):
    """(8.00.00, review retention-04 residual) so the deployment's erasure by email reaches it, whoever approved it."""
    meta = _create(table, None)
    assert [row for row in _all_rows(table) if 'AGENT_REGISTRY' in row['pk']] == []
    assert _registry(table, ps.DEPLOYMENT_REGISTRY_PK) == [{
        **ps.deployment_registry_key(meta['plan_id']), 'plan_id': meta['plan_id'], 'created_at': meta['created_at']}]


def test_a_plan_approved_in_a_workspace_is_not_in_the_deployments_registry(table):
    _create(table, ACME)
    assert _registry(table, ps.DEPLOYMENT_REGISTRY_PK) == []


def test_a_failed_registry_put_fails_the_approval_and_writes_nothing(table):
    # (8.00.00) a plan id of the real shape: a workspace's plan key is built from it (ws_repo.py ``plan_pk``)
    table.put_item(Item={'pk': REGISTRY, 'sk': 'PLAN#pl_00000000a4e1', 'plan_id': 'pl_00000000a4e1'})
    before = _all_rows(table)
    with patch.object(ps, 'new_plan_id', return_value='pl_00000000a4e1'), pytest.raises(ServiceError):
        _create(table, ACME)
    assert _all_rows(table) == before


@pytest.mark.parametrize(('meta', 'ws', 'held'), [
    ({'workspace_id': ACME}, ACME, True),
    ({'workspace_id': JUNIPER}, ACME, False),
    ({}, ACME, False),
    (None, ACME, False),
    ({'workspace_id': ''}, '', False),
])
def test_only_a_meta_naming_this_workspace_is_this_workspaces_plan(meta, ws, held):
    assert ps.in_workspace(meta, ws) is held


@pytest.mark.parametrize('plan_id', ['', 'pl_0123', 'PLAN#pl_0123456789ab', 'ag_0123456789ab', None, 7])
def test_a_malformed_plan_id_is_never_read(table, plan_id):
    with patch.object(ps, 'get_meta') as read:
        assert ps.workspace_plan(table, ACME, plan_id) is None
    read.assert_not_called()


def test_a_well_formed_plan_id_is_read_and_held_to_its_workspace(table):
    plan_id = _create(table, ACME)['plan_id']
    assert (ps.workspace_plan(table, ACME, plan_id) or {}).get('plan_id') == plan_id
    assert ps.workspace_plan(table, JUNIPER, plan_id) is None
