"""``shared/migration_mark.py`` ``deployment_branch_closed`` (the route split's slice C1, 7.581.00): why a scheduled job
leaves the deployment's branch: ``'frozen'`` while M3's freeze row stands (the mark not read), else ``'moved'`` while
any mark row is there (a malformed one too), else None; each read strongly consistent and uncached; a failed read
raises. And the skip's reason and words (``branch_skip``, ``branch_closed_because``)."""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import (
    MARK_KEY,
    MIGRATED_TO,
    branch_closed_because,
    branch_skip,
    deployment_branch_closed,
)
from shared.test.moto_tables import create_pk_sk_table

DEFAULT_WS = 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'
THROTTLED = ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow'}}, 'GetItem')
FREEZE_READ = {'Key': FREEZE_KEY, 'ConsistentRead': True, 'ProjectionExpression': 'pk, sk'}
MARK_READ = {'Key': MARK_KEY, 'ConsistentRead': True, 'ProjectionExpression': '#a0, #a1, #a2',
             'ExpressionAttributeNames': {'#a0': 'pk', '#a1': 'sk', '#a2': MIGRATED_TO}}


@pytest.fixture(name='workspaces')
def workspaces_table() -> Iterator:
    with mock_aws():
        yield create_pk_sk_table('voc-workspaces')


def _reads(table: MagicMock) -> list[dict]:
    return [call.kwargs for call in table.get_item.call_args_list]


def test_with_no_freeze_and_no_mark_the_branch_is_open_both_read_strongly_consistent():
    table = MagicMock()
    table.get_item.return_value = {}
    assert deployment_branch_closed(table) is None
    assert _reads(table) == [FREEZE_READ, MARK_READ]


def test_while_frozen_the_branch_is_closed_as_frozen_and_the_mark_is_not_read():
    table = MagicMock()
    table.get_item.return_value = {'Item': dict(FREEZE_KEY)}
    assert deployment_branch_closed(table) == 'frozen'
    assert _reads(table) == [FREEZE_READ]


def test_a_mark_with_no_freeze_closes_the_branch_as_moved(workspaces):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT_WS})
    assert deployment_branch_closed(workspaces) == 'moved'


@pytest.mark.parametrize('named', ['not-a-workspace', None, 7], ids=['no-workspace-id', 'none', 'a-number'])
def test_a_malformed_mark_closes_the_branch_as_moved_too(workspaces, named):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: named} if named is not None else dict(MARK_KEY))
    assert deployment_branch_closed(workspaces) == 'moved'  # only an absent row opens it: never fails open


def test_a_mark_under_the_freeze_is_frozen(workspaces):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT_WS})
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    assert deployment_branch_closed(workspaces) == 'frozen'


def test_the_mark_lifted_opens_the_branch_again_nothing_is_cached(workspaces):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: DEFAULT_WS})
    assert deployment_branch_closed(workspaces) == 'moved'
    workspaces.delete_item(Key=dict(MARK_KEY))
    assert deployment_branch_closed(workspaces) is None


def test_a_freeze_read_that_fails_raises_and_reads_no_mark():
    table = MagicMock()
    table.get_item.side_effect = THROTTLED
    with pytest.raises(ClientError):
        deployment_branch_closed(table)
    assert _reads(table) == [FREEZE_READ]


def test_a_mark_read_that_fails_raises_never_read_as_open():
    table = MagicMock()
    table.get_item.side_effect = [{}, THROTTLED]
    with pytest.raises(ClientError):
        deployment_branch_closed(table)
    assert _reads(table) == [FREEZE_READ, MARK_READ]


def test_the_freeze_is_read_by_the_reader_given():
    table, read = MagicMock(), MagicMock(return_value=True)
    assert deployment_branch_closed(table, read_freeze=read) == 'frozen'
    read.assert_called_once_with(table)
    table.get_item.assert_not_called()


@pytest.mark.parametrize(('closed', 'skip', 'because'), [
    ('moved', 'deployment_moved', 'the deployment moved into default'),
    ('frozen', 'deployment_frozen', "the migration's freeze is set"),
    (True, 'deployment_frozen', "the migration's freeze is set"),
], ids=['moved', 'frozen', 'a-stand-ins-true'])
def test_a_skips_reason_and_words_name_the_move_or_else_the_freeze(closed, skip, because):
    assert (branch_skip(closed), branch_closed_because(closed)) == (skip, because)
