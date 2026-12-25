"""``shared/migration_mark.py`` and the erasure's reach into default past the mark (7.460.00, M3-4 part 1:
docs/multi-workspace.md, addition 1, "extends it to the time after the mark"): ``platform_workspaces.migrating_default``
still answers default once M3's mark names it, though default is ``active`` from then on."""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MARK_READ_ATTRIBUTES, MIGRATED_TO, MalformedMark, marked_workspace
from shared.platform_workspaces import create_default, migrating_default, new_workspace_id
from shared.test.moto_tables import create_pk_sk_table

AT = '2026-12-08T05:00:00+00:00'


@pytest.fixture(name='workspaces')
def workspaces_table() -> Iterator:
    with mock_aws():
        yield create_pk_sk_table('voc-workspaces')


def _activate(workspaces, ws: str) -> None:
    workspaces.update_item(Key={'pk': f'WS#{ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                           ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'active'})


def _mark(workspaces, ws: object) -> None:
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: ws, 'release': '7.460.0'})


def _freeze(workspaces) -> None:
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})


def test_after_the_mark_an_erasure_still_reaches_the_active_default(workspaces):
    ws = create_default(workspaces, AT)
    _freeze(workspaces)
    _mark(workspaces, ws)
    _activate(workspaces, ws)
    assert migrating_default(workspaces) == ws   # the mark names it: its rows are still the deployment's copies


def test_once_writes_open_the_freeze_lifted_the_reach_ends(workspaces):
    ws = create_default(workspaces, AT)
    _mark(workspaces, ws)
    _activate(workspaces, ws)
    # no freeze row: writes are open, default holds its own data too, which a deployment erasure must never reach
    assert migrating_default(workspaces) is None


def test_without_a_mark_the_active_default_is_a_workspace_of_its_own(workspaces):
    ws = create_default(workspaces, AT)
    _activate(workspaces, ws)
    assert migrating_default(workspaces) is None


def test_a_mark_naming_another_workspace_raises_under_the_freeze(workspaces):
    ws = create_default(workspaces, AT)
    _freeze(workspaces)
    _mark(workspaces, new_workspace_id())
    _activate(workspaces, ws)
    with pytest.raises(MalformedMark, match='no default the slug guard holds'):
        migrating_default(workspaces)   # 7.483.00: never reaches nothing, so no erasure misses default's copies


def test_no_mark_names_no_workspace(workspaces):
    assert marked_workspace(workspaces) is None


@pytest.mark.parametrize('named', ['not-a-workspace', 7])
def test_a_mark_naming_no_workspace_id_is_no_mark(workspaces, named):
    _mark(workspaces, named)
    assert marked_workspace(workspaces) is None


def test_the_mark_is_read_strongly_consistent_projected_to_what_the_grant_allows():
    """LOCKSTEP with lib/stacks/retention-worker.ts: the worker's GetItem of the mark holds it to these attributes."""
    ws = new_workspace_id()
    table = MagicMock()
    table.get_item.return_value = {'Item': {**MARK_KEY, MIGRATED_TO: ws}}
    assert marked_workspace(table) == ws
    sent = table.get_item.call_args.kwargs
    assert (sent['Key'], sent['ConsistentRead']) == (MARK_KEY, True)
    assert sorted(sent['ExpressionAttributeNames'].values()) == sorted(MARK_READ_ATTRIBUTES)


def test_a_failed_read_of_the_mark_raises_never_read_as_no_mark():
    table = MagicMock()
    table.get_item.side_effect = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'GetItem')
    with pytest.raises(ClientError):
        marked_workspace(table)


def test_while_default_is_migrating_the_mark_is_never_read(workspaces):
    ws = create_default(workspaces, AT)
    reads: list[dict] = []
    real = workspaces.get_item

    class Counting:
        def get_item(self, **kwargs):
            reads.append(kwargs['Key'])
            return real(**kwargs)

    assert migrating_default(Counting()) == ws
    assert MARK_KEY not in reads   # two reads, as before the mark existed
