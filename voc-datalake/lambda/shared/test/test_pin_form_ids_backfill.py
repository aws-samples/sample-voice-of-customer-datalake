"""scripts/workspaces/pin_form_ids_backfill.py (8.00.00, G77): every pin form holding pins before 8.00.00 is listed in
its own scope's pin form registry, so an erasure, an export and a workspace's delete reach its pins after its form
row and prototype are gone; dry by default, idempotent, the pins never written (moto)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Final

import boto3
import pytest
from moto import mock_aws

from shared import prototype_pins as pp
from shared.test.migrate_scripts import loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root
from shared.ws_repo import WorkspaceScope

WS: Final = 'ws_01JZ0000000000000000000000'
FORM: Final = 'pf_' + 'a' * 16
OTHER_FORM: Final = 'pf_' + 'b' * 16


@pytest.fixture(scope='module')
def command():
    yield from loaded_script('pin_form_ids_backfill',
                             repo_root() / 'scripts' / 'workspaces' / 'pin_form_ids_backfill.py', ('script_paths',))


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('test-aggregates', boto3.resource('dynamodb', region_name='us-east-1'))


def _pin(table: Any, form: str, n: int, scope: WorkspaceScope | None) -> dict[str, Any]:
    item = {**pp.pin_key(form, f'pin_2026110109000000000{n}a1b2c3', workspace=scope), 'form_id': form, 'replies': []}
    table.put_item(Item=item)
    return item


def _listed(table: Any, scope: WorkspaceScope | None) -> list[str]:
    page = table.query(KeyConditionExpression='pk = :pk',
                       ExpressionAttributeValues={':pk': pp.pin_form_ids_pk(workspace=scope)})
    return sorted(str(item['sk']) for item in page['Items'])


def test_a_dry_run_counts_each_form_once_and_writes_nothing(command, table):
    _pin(table, FORM, 1, None)
    _pin(table, FORM, 2, None)
    report = command.run(table, apply=False)
    assert (report.forms, report.listed, _listed(table, None)) == (1, 1, [])


def test_an_apply_lists_each_form_in_its_own_scope_and_a_rerun_writes_nothing(command, table):
    scope = WorkspaceScope(WS)
    pins = [_pin(table, FORM, 1, None), _pin(table, OTHER_FORM, 2, scope), _pin(table, FORM, 3, scope)]
    table.put_item(Item={'pk': 'PINS#hand_made', 'sk': 'PIN#x'})

    report = command.run(table, apply=True)

    assert (report.forms, report.listed, report.left) == (3, 3, 1)
    assert (_listed(table, None), _listed(table, scope)) == ([FORM], [FORM, OTHER_FORM])
    assert [table.get_item(Key={'pk': pin['pk'], 'sk': pin['sk']})['Item'] for pin in pins] == pins
    again = command.run(table, apply=True)
    assert (again.listed, again.present) == (0, 3)
