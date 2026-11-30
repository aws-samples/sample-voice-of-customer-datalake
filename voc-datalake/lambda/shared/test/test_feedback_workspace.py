"""shared/feedback.py's window read in a workspace (docs/multi-workspace.md, 3h-S8, part 2).

``query_feedback_by_date(…, workspace=)`` and the readers built on it walk that workspace's by-date and by-category
index partitions (``WS#{ws}#DATE#…``, ``WS#{ws}#CATEGORY#…``, shared/feedback_partitions.py) and its by-channel one
(shared/channel_index.py ``walk_channel``'s ``scope``); without one, the deployment's, exactly the keys read before.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from unittest.mock import patch

import moto
import pytest

from shared import feedback
from shared.feedback_partitions import date_partition, feedback_id_partition
from shared.item_filters import parse_item_filters
from shared.test.moto_tables import create_feedback_table_by_date_and_id
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


def _item(scope: WorkspaceScope | None, word: str) -> dict[str, Any]:
    day = datetime.now(UTC).strftime('%Y-%m-%d')
    prefix = f'WS#{scope.ws}#' if scope is not None else ''
    return {'pk': f'{prefix}SOURCE#web', 'sk': f'FEEDBACK#{word}', 'feedback_id': word,
            'gsi4pk': feedback_id_partition(scope, word), 'gsi1pk': date_partition(scope, day),
            'gsi1sk': f'{day}T09:00:00+00:00#{word}', 'date': day, 'source_platform': 'web', 'category': 'delivery',
            'sentiment_label': 'negative', 'original_text': word}


@pytest.fixture
def table():
    with moto.mock_aws():
        created = create_feedback_table_by_date_and_id('feedback')
        created.put_item(Item=_item(A, 'in-a'))
        created.put_item(Item=_item(None, 'in-deployment'))
        yield created


def test_a_workspaces_window_reads_its_own_feedback_only(table):
    assert [item['feedback_id'] for item in feedback.query_feedback_by_date(table, days=1, workspace=A)] == ['in-a']


def test_without_a_workspace_the_window_is_the_deployments_as_before(table):
    assert [item['feedback_id'] for item in feedback.query_feedback_by_date(table, days=1, workspace=None)] == ['in-deployment']
    assert [item['feedback_id'] for item in feedback.get_feedback_context(table, {'days': 1}, workspace=None)] == ['in-deployment']


def test_each_partition_of_a_workspaces_request_is_its_own():
    request = feedback._pool_request(object(), days=2, sources=None, categories=['delivery'], sentiments=None,
                                     date_basis='imported', category_scope=None,
                                     item_filters=parse_item_filters({}), workspace=A)
    assert request is not None
    keys = [partition.key_condition.get_expression()['values'][1] for partition in request.partitions()]
    assert keys == [f'WS#{A.ws}#CATEGORY#delivery']


def test_a_channel_read_walks_the_workspaces_channel_partition(table):
    with patch('shared.feedback_sampling.walk_channel', return_value=([], False)) as walk:
        feedback.query_feedback_by_date(table, days=1, item_filters=parse_item_filters({'channel': 'email'}),
                                        workspace=A)
    assert walk.call_args.kwargs['scope'] == A
