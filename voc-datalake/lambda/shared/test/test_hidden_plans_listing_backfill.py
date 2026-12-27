"""scripts/workspaces/hidden_plans_listing_backfill.py (8.00.00, G69): a plan hidden before 8.00.00 (no listing key)
put on its approver's hidden listing, so an erasure of the approver finds it; dry by default, idempotent, a plan with
no approver left, a listed one and every other row untouched (moto)."""
from __future__ import annotations

from datetime import UTC, datetime

import pytest

from shared import plans_store as ps
from shared.test.agents_fixtures import agents_env
from shared.test.migrate_scripts import loaded_script
from shared.test.plan_fixture_plans import fixture_plan
from shared.test.repo_paths import repo_root

NOW = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)


@pytest.fixture(scope='module')
def command():
    yield from loaded_script('hidden_plans_listing_backfill',
                             repo_root() / 'scripts' / 'workspaces' / 'hidden_plans_listing_backfill.py',
                             ('script_paths',))


@pytest.fixture
def table():
    with agents_env() as env:
        yield env.agents


def _hidden_before_8_01(table, sub: str) -> str:
    """A finished plan hidden as a release before 8.00.00 left it: ``hidden_at``, no listing key."""
    plan_id = str(ps.create_plan(table, fixture_plan(), approver=ps.Approver(sub=sub, username=sub),
                                 conversation_id=None, now=NOW)['plan_id'])
    ps.cancel_plan(table, plan_id, now=NOW)
    table.update_item(Key=ps.plan_key(plan_id), UpdateExpression='SET hidden_at = :at, hidden_by = :by '
                      'REMOVE gsi1pk, gsi1sk', ExpressionAttributeValues={':at': ps.iso(NOW), ':by': sub})
    return plan_id


def _meta(table, plan_id: str) -> dict:
    return table.get_item(Key=ps.plan_key(plan_id))['Item']


def test_a_dry_run_counts_and_writes_nothing(command, table):
    plan_id = _hidden_before_8_01(table, 'sub-ana')
    report = command.run(table, apply=False)
    assert (report.hidden, report.listed, 'gsi1pk' in _meta(table, plan_id)) == (1, 1, False)


def test_an_apply_lists_each_hidden_plan_under_its_approver_and_a_rerun_writes_nothing(command, table):
    plan_id = _hidden_before_8_01(table, 'sub-ana')
    live = str(ps.create_plan(table, fixture_plan(), approver=ps.Approver(sub='sub-bo', username='bo'),
                              conversation_id=None, now=NOW)['plan_id'])
    before = _meta(table, live)

    report = command.run(table, apply=True)

    meta = _meta(table, plan_id)
    assert (report.listed, meta['gsi1pk'], meta['gsi1sk']) == (
        1, f'{ps.HIDDEN_INDEX_PREFIX}sub-ana', f"{meta['created_at']}#{plan_id}")
    assert ps.list_plans(table, 'sub-ana', limit=10) == []
    assert _meta(table, live) == before
    assert command.run(table, apply=True).hidden == 0


def test_a_hidden_plan_whose_approver_was_erased_is_left(command, table):
    plan_id = _hidden_before_8_01(table, 'sub-ana')
    table.update_item(Key=ps.plan_key(plan_id), UpdateExpression='REMOVE approver_sub, approver_username')
    report = command.run(table, apply=True)
    assert (report.left, report.listed, 'gsi1pk' in _meta(table, plan_id)) == (1, 0, False)
