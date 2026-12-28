"""The IAM guard (shared/test/strict_iam.py): attribution, action expansion, the manifest."""
from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from botocore.exceptions import ClientError

from shared.test import strict_iam

#: The roles of the manifest that hold a delete, each pinned to its partitions by its own CDK suite: the brief
#: worker's citation index rows (briefing-worker.test.ts; 8.00.00 W7b) and the agents API's permanent delete of a
#: workspace's archived agent or workflow (8.00.00 G118; one workspace id's partitions, lib/stacks/api-agents-delete.ts,
#: memory-agents-stack.test.ts PINNED_DELETES, lib/customer-data-deletes.test.ts).
PINNED_DELETERS = frozenset({'BriefingWorkerBriefingRole', 'AgentsLambdaRole'})


def test_the_manifest_names_existing_entry_modules_and_known_tables() -> None:
    manifest = strict_iam.manifest()
    for role, spec in manifest['roles'].items():
        assert (strict_iam.LAMBDA_ROOT / spec['entry']).is_file(), role
        assert set(spec['grants']) <= set(manifest['tables']), role
        # No delete but the pinned deleters' (a brief row is never deleted; an agent's rows only once archived).
        deletes = 'dynamodb:DeleteItem' in {a for actions in spec['grants'].values() for a in actions}
        assert deletes == (role in PINNED_DELETERS), role


@pytest.mark.parametrize(('operation', 'params', 'expected'), [
    ('Query', {'TableName': 'm'}, [('m', 'dynamodb:Query')]),
    ('BatchGetItem', {'RequestItems': {'m': {}, 'a': {}}}, [('m', 'dynamodb:BatchGetItem'), ('a', 'dynamodb:BatchGetItem')]),
    ('TransactWriteItems', {'TransactItems': [
        {'Put': {'TableName': 'g'}}, {'Update': {'TableName': 'g'}}, {'ConditionCheck': {'TableName': 'g'}},
    ]}, [('g', 'dynamodb:PutItem'), ('g', 'dynamodb:UpdateItem'), ('g', 'dynamodb:ConditionCheckItem')]),
])
def test_required_actions(operation: str, params: dict, expected: list) -> None:
    assert list(strict_iam.required_actions(operation, params)) == expected


def test_a_missing_action_answers_access_denied(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('MEMORY_TABLE', 'test-memory')
    with pytest.raises(ClientError) as raised:
        strict_iam.check_call('MemoryWorkersMemoryScannerRole', 'Query', {'TableName': 'test-memory'})
    error = raised.value.response.get('Error', {})
    assert error.get('Code') == 'AccessDeniedException'
    assert 'dynamodb:Query' in error.get('Message', '')
    strict_iam.check_call('MemoryWorkersMemoryScannerRole', 'BatchGetItem', {'RequestItems': {'test-memory': {}}})


def test_tables_the_manifest_does_not_name_are_not_judged(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('MEMORY_TABLE', raising=False)
    assert strict_iam.logical_table('unrelated') is None
    # Not judged: even an action no role holds passes through to moto untouched.
    strict_iam.check_call('MemoryWorkersMemoryScannerRole', 'DeleteItem', {'TableName': 'unrelated'})
    monkeypatch.setenv('MEMORY_TABLE', 'unrelated')
    assert strict_iam.logical_table('unrelated') == 'Memory'



def test_a_frame_outside_every_entry_module_is_not_judged() -> None:
    assert strict_iam.entry_role(sys._getframe()) is None
    assert strict_iam.generated_roles(sys._getframe()) == ()


# ── the derived manifest (lib/stacks/lambda-dynamodb-grants.json, every Python Lambda role) ────────────────────────

THIS_FILE = Path(__file__).resolve()
#: A derived manifest naming this test file as two roles' entry (two handlers), each with its own grants.
DERIVED = {'roles': {
    'VocApiStack/OrdersRoleA1B2C3D4': {
        'entries': [{'file': THIS_FILE.relative_to(strict_iam.CDK_ROOT).as_posix(), 'handler': '_as_orders'}],
        'tables': {'ORDERS_TABLE': ['VocCoreStack/OrdersTable0A1B2C3D']},
        'grants': {'VocCoreStack/OrdersTable0A1B2C3D': ['dynamodb:GetItem', 'dynamodb:Query']},
        'any_table': [],
    },
    'VocApiStack/ReportsRoleE5F6A7B8': {
        'entries': [{'file': THIS_FILE.relative_to(strict_iam.CDK_ROOT).as_posix(), 'handler': '_as_reports'}],
        'tables': {'ORDERS_TABLE': ['VocCoreStack/OrdersTable0A1B2C3D']},
        'grants': {'VocCoreStack/OrdersTable0A1B2C3D': ['dynamodb:Scan']},
        'any_table': ['dynamodb:Describe*'],
    },
}}


@pytest.fixture
def derived(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setattr(strict_iam, 'generated', lambda: DERIVED)
    monkeypatch.setenv('ORDERS_TABLE', 'test-orders')
    strict_iam._generated_by_entry.cache_clear()
    yield
    strict_iam._generated_by_entry.cache_clear()


def _as_orders() -> tuple[str, ...]:
    return strict_iam.generated_roles(sys._getframe())


def _as_reports() -> tuple[str, ...]:
    return strict_iam.generated_roles(sys._getframe())


def _neither() -> tuple[str, ...]:
    return strict_iam.generated_roles(sys._getframe())


@pytest.mark.usefixtures('derived')
def test_a_shared_entry_file_is_judged_as_the_role_whose_handler_is_on_the_stack() -> None:
    assert _as_orders() == ('VocApiStack/OrdersRoleA1B2C3D4',)
    assert _as_reports() == ('VocApiStack/ReportsRoleE5F6A7B8',)
    assert _neither() == ('VocApiStack/OrdersRoleA1B2C3D4', 'VocApiStack/ReportsRoleE5F6A7B8')


@pytest.mark.usefixtures('derived')
def test_a_derived_role_is_refused_an_action_it_does_not_hold_on_a_table_its_env_names() -> None:
    orders = ('VocApiStack/OrdersRoleA1B2C3D4',)
    strict_iam.check_generated(orders, 'Query', {'TableName': 'test-orders'})
    with pytest.raises(ClientError) as raised:
        strict_iam.check_generated(orders, 'Scan', {'TableName': 'test-orders'})
    error = raised.value.response.get('Error', {})
    assert (error.get('Code'), 'dynamodb:Scan' in error.get('Message', '')) == ('AccessDeniedException', True)
    # A pattern granted on every table (`any_table`), and any of several roles allowing it, is enough.
    strict_iam.check_generated(('VocApiStack/ReportsRoleE5F6A7B8',), 'DescribeTable', {'TableName': 'test-orders'})
    strict_iam.check_generated(('VocApiStack/OrdersRoleA1B2C3D4', 'VocApiStack/ReportsRoleE5F6A7B8'), 'Scan',
                               {'TableName': 'test-orders'})
    # A table no env var of the role names is not judged.
    strict_iam.check_generated(orders, 'DeleteItem', {'TableName': 'unrelated'})


def test_the_derived_manifest_names_existing_entries_and_only_its_own_tables() -> None:
    for role, spec in strict_iam.generated()['roles'].items():
        assert all((strict_iam.CDK_ROOT / entry['file']).is_file() for entry in spec['entries']), role
        assert {rid for ids in spec['tables'].values() for rid in ids} == set(spec['grants']), role
