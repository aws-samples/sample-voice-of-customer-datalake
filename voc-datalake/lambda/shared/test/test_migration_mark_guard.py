"""``shared/platform_workspaces.py`` ``migrating_default`` (7.483.00, 7.476.00 round 1's S-2): under the freeze a mark
naming another workspace than the slug guard's default raises (``MalformedMark``), never reaching nothing. M3 marks
the guard's default only (scripts/workspaces/migrate_cutover.py ``mark_held``), so such a mark is a fault: a deployment
erasure stops on it rather than miss default's copies. A guard row that names no workspace is
test_migration_mark_guard_row.py's (7.496.00)."""
from __future__ import annotations

from collections.abc import Iterator

import pytest
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO, MalformedMark
from shared.platform_workspaces import create_default, migrating_default, new_workspace_id
from shared.test.moto_tables import create_pk_sk_table

AT = '2026-12-08T13:00:00+00:00'


@pytest.fixture(name='workspaces')
def workspaces_table() -> Iterator:
    with mock_aws():
        yield create_pk_sk_table('voc-workspaces')


def _set_status(workspaces, ws: str, status: str) -> None:
    workspaces.update_item(Key={'pk': f'WS#{ws}', 'sk': 'META'}, UpdateExpression='SET #s = :s',
                           ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':s': status})


def _frozen_with_a_mark(workspaces, named: str) -> None:
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: named})


def test_a_mark_naming_another_workspace_than_defaults_raises_whatever_its_status(workspaces):
    ws = create_default(workspaces, AT)
    _set_status(workspaces, ws, 'deleting')   # whatever default's status past migrating
    _frozen_with_a_mark(workspaces, new_workspace_id())
    with pytest.raises(MalformedMark, match='no default the slug guard holds'):
        migrating_default(workspaces)


def test_under_the_freeze_with_no_mark_an_active_default_is_not_reached(workspaces):
    ws = create_default(workspaces, AT)
    _set_status(workspaces, ws, 'active')
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    assert migrating_default(workspaces) is None


def test_without_the_freeze_a_mark_naming_another_workspace_is_not_read(workspaces):
    ws = create_default(workspaces, AT)
    _set_status(workspaces, ws, 'active')
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: new_workspace_id()})
    assert migrating_default(workspaces) is None   # writes open: DeploymentMoved refuses such an erasure first


def test_under_the_freeze_the_guards_own_mark_reaches_default_whatever_its_status(workspaces):
    ws = create_default(workspaces, AT)
    _set_status(workspaces, ws, 'deleting')
    _frozen_with_a_mark(workspaces, ws)
    assert migrating_default(workspaces) == ws   # the mark, not the status, says its rows are still copies
