"""``shared/platform_workspaces.py`` ``migrating_default`` (7.496.00, voc-lead's (a) on 7.483.00's review F-1/S-1, and
its F-1 (a)): with no default (a slug guard row naming no workspace, or none at all) while M3's freeze stands, a mark
or not yet, it raises ``FaultyGuard`` (a ``MalformedMark``). The freeze stands only once M2 made default and nothing
removes or rewrites the guard (the hard delete keeps it with its id), so either is a fault: a deployment erasure
stops on it, named, instead of missing default's copies. With no default and no freeze it reads the guard and the
freeze, two reads, and reaches nothing."""
from __future__ import annotations

from collections.abc import Iterator

import pytest
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO, FaultyGuard, GuardAndMarkFaulty
from shared.platform_workspaces import DEFAULT_GUARD_KEY, migrating_default, new_workspace_id
from shared.test.moto_tables import create_pk_sk_table


@pytest.fixture(name='workspaces')
def workspaces_table() -> Iterator:
    with mock_aws():
        yield create_pk_sk_table('voc-workspaces')


def _reads(workspaces) -> tuple[object, list[dict]]:
    keys: list[dict] = []
    real = workspaces.get_item

    class Reading:
        def get_item(self, **request):
            keys.append(request['Key'])
            return real(**request)

    return Reading(), keys


def _raises_under_the_freeze_and_a_mark(workspaces) -> None:
    """M3's freeze row and a mark put, then ``migrating_default`` raises ``FaultyGuard``."""
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: new_workspace_id()})
    with pytest.raises(FaultyGuard, match='slug guard names no workspace'):
        migrating_default(workspaces)


def test_a_guard_row_with_no_workspace_id_under_the_freeze_and_a_mark_raises(workspaces):
    workspaces.put_item(Item=dict(DEFAULT_GUARD_KEY))
    _raises_under_the_freeze_and_a_mark(workspaces)


def test_a_guard_row_naming_a_bad_id_under_the_freeze_and_a_mark_raises(workspaces):
    workspaces.put_item(Item={**DEFAULT_GUARD_KEY, 'workspace_id': 'not-a-workspace'})
    _raises_under_the_freeze_and_a_mark(workspaces)


def test_a_guard_row_naming_a_number_under_the_freeze_and_a_mark_raises(workspaces):
    workspaces.put_item(Item={**DEFAULT_GUARD_KEY, 'workspace_id': 7})
    _raises_under_the_freeze_and_a_mark(workspaces)


def test_a_guard_naming_no_workspace_under_the_freeze_with_no_mark_yet_raises(workspaces):
    """The commit review on b07934dd6: M3's freeze stands only once M2 made default (still migrating before the mark),
    so a guard naming no workspace under it is a fault there too, never no default (a quiet miss of its copies)."""
    workspaces.put_item(Item={**DEFAULT_GUARD_KEY, 'workspace_id': 'not-a-workspace'})
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    with pytest.raises(FaultyGuard, match='slug guard names no workspace under the cut-over freeze'):
        migrating_default(workspaces)


def test_a_guard_naming_no_workspace_with_no_freeze_reads_the_guard_and_the_freeze_only(workspaces):
    workspaces.put_item(Item={**DEFAULT_GUARD_KEY, 'workspace_id': 'not-a-workspace'})
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: new_workspace_id()})   # writes open: not read
    table, keys = _reads(workspaces)
    assert migrating_default(table) is None
    assert keys == [dict(DEFAULT_GUARD_KEY), dict(FREEZE_KEY)]


def test_no_guard_row_at_all_under_the_freeze_and_a_mark_raises(workspaces):
    _raises_under_the_freeze_and_a_mark(workspaces)   # voc-lead's F-1 (a): a hand delete or a restore, never quiet


def test_no_guard_and_a_malformed_mark_under_the_freeze_raise_the_double_fault_naming_both(workspaces):
    """voc-lead's carry review: the double fault answers the text naming both rows, never the mark's alone."""
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    with pytest.raises(GuardAndMarkFaulty, match='slug guard names no workspace and the cut-over mark'):
        migrating_default(workspaces)


def test_no_guard_row_and_no_freeze_reads_the_guard_and_the_freeze_only(workspaces):
    table, keys = _reads(workspaces)
    assert migrating_default(table) is None   # no migration ever ran: nothing to reach
    assert keys == [dict(DEFAULT_GUARD_KEY), dict(FREEZE_KEY)]   # two reads, the freeze only now
