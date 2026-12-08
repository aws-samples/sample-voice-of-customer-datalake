"""``shared/migration_mark.py`` ``mark_names`` and ``platform_workspaces.migrating_default`` on a malformed mark (M3-4
part 2): under the freeze, a mark row naming no workspace id raises (``MalformedMark``), never read as no mark, which
would let a deployment erasure miss default's copies while ``deployment_moved`` (any row) still lets it run. Once the
freeze is gone the mark is not read there (``DeploymentMoved`` refuses such an erasure first)."""
from __future__ import annotations

from collections.abc import Iterator

import pytest
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO, MalformedMark, mark_names, marked_workspace
from shared.platform_workspaces import create_default, migrating_default
from shared.test.moto_tables import create_pk_sk_table

AT = '2026-12-08T05:00:00+00:00'


@pytest.fixture(name='workspaces')
def workspaces_table() -> Iterator:
    with mock_aws():
        yield create_pk_sk_table('voc-workspaces')


def _activated_default(workspaces) -> str:
    ws = create_default(workspaces, AT)
    workspaces.update_item(Key={'pk': f'WS#{ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                           ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'active'})
    return ws


def test_under_the_freeze_a_mark_naming_no_workspace_id_raises(workspaces):
    _activated_default(workspaces)
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    with pytest.raises(MalformedMark):
        migrating_default(workspaces)


def test_under_the_freeze_a_mark_with_no_name_at_all_raises(workspaces):
    _activated_default(workspaces)
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    workspaces.put_item(Item=dict(MARK_KEY))
    with pytest.raises(MalformedMark):
        migrating_default(workspaces)


def test_once_the_freeze_is_gone_a_malformed_mark_reaches_nothing(workspaces):
    _activated_default(workspaces)
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    assert migrating_default(workspaces) is None


def test_mark_names_reads_no_row_as_no_mark_and_a_good_one_as_its_workspace(workspaces):
    assert mark_names(workspaces) is None
    ws = _activated_default(workspaces)
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: ws})
    assert mark_names(workspaces) == ws


def test_the_lenient_reader_still_reads_a_malformed_mark_as_naming_no_workspace(workspaces):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})
    assert marked_workspace(workspaces) is None   # the webhook's reader: it refuses through deployment_moved instead
