"""scripts/workspaces/flag_editors_backfill.py (8.00.00, G69): a flag row an admin saved before 8.00.00 (``updated_by``,
no editor row) gets its editor row, so an erasure of the admin finds it; dry by default, idempotent, the flag rows
never written, a self-edit and every other row left (moto)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared.test.migrate_scripts import loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

ADMIN = 'sub-admin'


@pytest.fixture(scope='module')
def command():
    yield from loaded_script('flag_editors_backfill',
                             repo_root() / 'scripts' / 'workspaces' / 'flag_editors_backfill.py', ('script_paths',))


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        yield create_pk_sk_table('test-aggregates', boto3.resource('dynamodb', region_name='us-east-1'))


def _saved_before_8_01(table: Any, sub: str, sk: str, editor: str) -> dict[str, Any]:
    """A flag row as a release before 8.00.00 saved it: ``updated_by``, no editor row."""
    row = {'pk': f'USERFLAGS#{sub}', 'sk': sk, 'memory_reviewer': True, 'updated_at': '2026-11-01T00:00:00+00:00',
           'updated_by': editor}
    table.put_item(Item=row)
    return row


def _editor_rows(table: Any, editor: str) -> list[str]:
    page = table.query(KeyConditionExpression='pk = :pk AND begins_with(sk, :sk)',
                       ExpressionAttributeValues={':pk': f'USERFLAGS#{editor}', ':sk': 'EDITED#'})
    return sorted(str(item['sk']) for item in page['Items'])


def test_a_dry_run_counts_and_writes_nothing(command, table):
    _saved_before_8_01(table, 'sub-ada', 'config', ADMIN)
    report = command.run(table, apply=False)
    assert (report.stamped, report.listed, _editor_rows(table, ADMIN)) == (1, 1, [])


def test_an_apply_lists_each_editor_and_a_rerun_writes_nothing(command, table):
    config = _saved_before_8_01(table, 'sub-ada', 'config', ADMIN)
    mode = _saved_before_8_01(table, 'sub-ada', 'ai_mode', ADMIN)
    other = {'pk': 'USERFLAGS#sub-ada', 'sk': 'unrelated', 'updated_by': ADMIN}
    table.put_item(Item=other)

    report = command.run(table, apply=True)

    assert (report.listed, _editor_rows(table, ADMIN)) == (2, ['EDITED#sub-ada#ai_mode', 'EDITED#sub-ada#config'])
    assert [table.get_item(Key={'pk': row['pk'], 'sk': row['sk']})['Item'] for row in (config, mode, other)] == [
        config, mode, other]
    again = command.run(table, apply=True)
    assert (again.listed, again.present) == (0, 2)


def test_a_self_edit_is_left(command, table):
    _saved_before_8_01(table, 'sub-ada', 'config', 'sub-ada')
    report = command.run(table, apply=True)
    assert (report.left, report.listed, _editor_rows(table, 'sub-ada')) == (1, 0, [])
