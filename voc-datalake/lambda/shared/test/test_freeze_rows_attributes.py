"""The rows M3-2's agents API reads through one merged statement hold nothing of the resolver's names (M3-2, 7.551.00;
lib/utils/workspace-resolution-grants.ts ``grantWorkspaceMembershipWithFreezeRead``).

That statement lets the agents role read ``WORKSPACE_RESOLVER_ATTRIBUTES``, ``migrated_to`` and ``workspace_id`` on the
freeze row, the cut-over's mark and the ``default`` slug's guard alike, so what keeps it to what the code reads is what
each row holds: their writers (scripts/workspaces/migrate_cutover.py ``freeze_row_for`` and the freeze row's two
updates, the hold's and step 7's start, ``set_freeze_attributes``; migrate_mark.py ``mark_row_for``;
shared/platform_workspaces.py's guard) put no attribute named ``role``, ``status``, ``name`` or ``slug`` on any of
them, the freeze row no ``migrated_to`` or ``workspace_id``, the mark no ``workspace_id``, and the guard no
``migrated_to``.
"""
from __future__ import annotations

import re
from datetime import UTC, datetime

import pytest
from moto import mock_aws

from shared.platform_workspaces import DEFAULT_GUARD_KEY, create_default
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
DEFAULT = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
KEYS = {'pk', 'sk'}


def _resolver_attributes() -> set[str]:
    """``WORKSPACE_RESOLVER_ATTRIBUTES`` as the grants file declares it."""
    source = (repo_root() / 'lib' / 'utils' / 'workspace-resolution-grants.ts').read_text(encoding='utf-8')
    declared = re.search(r'^(?:export )?const WORKSPACE_RESOLVER_ATTRIBUTES = \[([^\]]*)\] as const;$', source,
                         re.MULTILINE)
    assert declared is not None
    return set(re.findall(r"'(\w+)'", declared.group(1)))


@pytest.fixture(scope='module', name='cutover')
def cutover_script():
    yield from loaded_script('migrate_cutover', repo_root() / 'scripts' / 'workspaces' / 'migrate_cutover.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover'))


def test_the_freeze_row_and_the_mark_are_voc_workspaces_only_migration_partitions():
    """The agents API's merged statement reads ``MIGRATION#*`` of voc-workspaces (for its policy's size): the freeze
    row's and the mark's partitions are the only ones there (scripts/workspaces/migration_families.py places every form
    the code writes, test_migration_families_sweep.py holds it), so the pattern reaches no other row."""
    import sys

    from shared.test.repo_paths import load_module_from_path

    loaded = 'migration_families' in sys.modules
    families = load_module_from_path('migration_families',
                                     repo_root() / 'scripts' / 'workspaces' / 'migration_families.py')
    try:
        found = {form.key for form in families.FORMS
                 if form.table == 'voc-workspaces' and str(form.key).startswith('MIGRATION#')}
    finally:
        if not loaded:
            sys.modules.pop('migration_families', None)
    assert found == {'MIGRATION#freeze', 'MIGRATION#mark'}


def test_the_resolver_attributes_are_read_from_the_grants_file():
    assert _resolver_attributes() == {'pk', 'sk', 'role', 'status', 'name', 'slug'}


def test_the_freeze_row_holds_none_of_the_merged_statements_names_but_its_keys(cutover):
    row = cutover.freeze_row_for('migration-m3-run1', NOW, release='7.551.0', operator='op')
    held = set(row) - KEYS
    assert held & (_resolver_attributes() | {'migrated_to', 'workspace_id'}) == set()


class _Aws:
    """``store_for``'s ``aws``: moto's DynamoDB resource (no other client is reached by the freeze row's writers)."""

    @staticmethod
    def resource(_name: str):
        import boto3

        return boto3.resource('dynamodb', region_name='us-east-1')


def test_every_writer_of_the_freeze_row_leaves_none_of_the_merged_statements_names_on_it(cutover):
    """Every write of the freeze row on this release's base, through the cut-over's own wired store: its put
    (``freeze_row_for``) and its two updates (``set_freeze_attributes``), the hold's end and start (``record_hold``,
    7.533.00) and step 7's start (``mark_opening_begun``). The row as they leave it holds none of the resolver's
    names, no ``migrated_to`` and no ``workspace_id``."""
    holder = 'migration-m3-run1'
    with mock_aws():
        workspaces = create_pk_sk_table('voc-workspaces')
        create_pk_sk_table('voc-aggregates')
        deployment = cutover.m1.Deployment(resources=[], tables={'workspaces': 'voc-workspaces'},
                                           family_tables={'voc-aggregates': 'voc-aggregates'})
        store = cutover.store_for(_Aws(), deployment, now=lambda: NOW)
        assert store.put_freeze(cutover.freeze_row_for(holder, NOW, release='7.551.0', operator='op'))
        assert store.record_hold(holder, NOW.replace(hour=13).isoformat(), NOW.isoformat())
        assert store.mark_opening_begun(holder, NOW.isoformat())
        row = workspaces.get_item(Key={'pk': 'MIGRATION#freeze', 'sk': 'freeze'}).get('Item')
    assert row is not None
    held = set(row) - KEYS
    assert {cutover.HOLD_UNTIL, cutover.HELD_AT, cutover.OPENING_BEGUN_AT} <= held   # each writer reached the row
    assert held & (_resolver_attributes() | {'migrated_to', 'workspace_id'}) == set()


def test_the_mark_holds_none_of_the_resolvers_names_and_no_workspace_id(cutover):
    row = cutover.mark_writer.mark_row_for(DEFAULT, 'migration-m3-run1', NOW, release='7.551.0', operator='op',
                                           summary={'families': 3})
    held = set(row) - KEYS
    assert held & (_resolver_attributes() | {'workspace_id'}) == set()
    assert 'migrated_to' in held


def test_the_guard_holds_none_of_the_resolvers_names_and_no_migrated_to():
    with mock_aws():
        table = create_pk_sk_table('voc-workspaces')
        create_default(table, '2026-12-01T00:00:00+00:00')
        row = table.get_item(Key=dict(DEFAULT_GUARD_KEY)).get('Item') or {}
    held = set(row) - KEYS
    assert held & (_resolver_attributes() | {'migrated_to'}) == set()
    assert 'workspace_id' in held
