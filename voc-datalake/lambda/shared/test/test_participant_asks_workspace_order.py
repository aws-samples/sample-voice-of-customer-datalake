"""The order of a workspace ask's writes (7.454.00, the final review's finding): its partition is listed in the
workspace's index before any of its rows, so an ask whose batch fails part way leaves nothing the hard delete cannot
reach. Against moto (voc-participants with its gsi1)."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared import participants_asks
from shared.indexes import PARTICIPANTS_LISTING_INDEX
from shared.participants_asks import create_ask
from shared.participants_keys import participants_index_pk
from shared.test.moto_tables import create_table_with_gsi1
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
ASK_ID = 'ask_0123456789abcdef'
PEOPLE = ['per_0000000000000001', 'per_0000000000000002']


class _BatchFails(RuntimeError):
    pass


@pytest.fixture
def table(monkeypatch: pytest.MonkeyPatch) -> Iterator[Any]:
    with mock_aws():
        monkeypatch.setattr(participants_asks, 'new_id', lambda _prefix: ASK_ID)
        yield create_table_with_gsi1(boto3.resource('dynamodb', region_name='us-east-1'), 'test-participants',
                                     PARTICIPANTS_LISTING_INDEX)


def test_a_workspace_asks_index_row_is_written_before_its_rows(table, monkeypatch):
    real = participants_asks.ws_table

    def failing(workspace: WorkspaceScope, raw: Any) -> Any:
        # The rows' writer fails as soon as it is opened: whatever was written before it is what stays.
        listed = {(str(r['pk']), str(r['sk'])) for r in raw.scan()['Items']}
        assert listed == {(participants_index_pk(workspace=A), f'ASK#{ASK_ID}')}
        real(workspace, raw)   # the layer still builds its view (a wrong scope would raise here)
        raise _BatchFails

    monkeypatch.setattr(participants_asks, 'ws_table', failing)
    with pytest.raises(_BatchFails):
        create_ask(table, {'subject': 'How did it go?'}, PEOPLE, 'sub-ada', workspace=A)

    # The index row alone is left, naming the ask's partition: the hard delete's owner list reaches it; no META.
    assert {(str(r['pk']), str(r['sk'])) for r in table.scan()['Items']} == {
        (participants_index_pk(workspace=A), f'ASK#{ASK_ID}')}
