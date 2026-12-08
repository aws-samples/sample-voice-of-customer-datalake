"""``shared/migration_mark.py`` ``deployment_moved`` (7.461.00): a mark row is there (any, a malformed one too: the guard
never fails open) and M3's freeze row is gone; the freeze row is read only when a mark exists; a failed read raises."""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.migration_freeze import FREEZE_KEY
from shared.migration_mark import MARK_KEY, MIGRATED_TO, deployment_moved
from shared.test.moto_tables import create_pk_sk_table


@pytest.fixture(name='workspaces')
def workspaces_table() -> Iterator:
    with mock_aws():
        yield create_pk_sk_table('voc-workspaces')


def test_no_mark_is_not_moved_and_reads_no_freeze_row():
    table = MagicMock()
    table.get_item.return_value = {}
    assert deployment_moved(table) is False
    assert [call.kwargs['Key'] for call in table.get_item.call_args_list] == [MARK_KEY]


def test_a_mark_under_the_freeze_is_not_yet_moved(workspaces):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'})
    workspaces.put_item(Item={**FREEZE_KEY, 'holder': 'migration-m3-run1'})
    assert deployment_moved(workspaces) is False


def test_a_mark_with_the_freeze_lifted_is_moved(workspaces):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: 'ws_01M9ARCS2EFQAKPB5HH2WG2Q6T'})
    assert deployment_moved(workspaces) is True


def test_a_malformed_mark_with_the_freeze_lifted_is_moved_too(workspaces):
    workspaces.put_item(Item={**MARK_KEY, MIGRATED_TO: 'not-a-workspace'})   # never read as no mark: fails closed
    assert deployment_moved(workspaces) is True


def test_a_failed_read_of_the_freeze_row_raises_never_read_as_not_moved():
    table = MagicMock()
    table.get_item.side_effect = [{'Item': {**MARK_KEY}},
                                  ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow'}}, 'GetItem')]
    with pytest.raises(ClientError):
        deployment_moved(table)
