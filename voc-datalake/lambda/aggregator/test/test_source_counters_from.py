"""The aggregator records, once per scope, from which day the per-source category counters are whole (8.00.00).

``METRIC#daily_source_category_sentiment#…`` starts with the release that added it, so a day before has no such rows.
The first INSERT a scope's counters take writes ``METRIC#meta`` / ``source_counters_from`` (``WS#{ws}#METRIC#meta`` in a
workspace) to the next day, create-only (shared/source_counters_from.py); the agents heartbeat's threshold over
``scope.sources`` reads it to say when its count is partial. These tests pin the request, the benign refusal, the
container memo per scope, that a real failure propagates, and that an INSERT writes it before its counters.
"""
from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from aggregator.test.aggregator_fixtures import conditional_check_failure
from shared.ws_repo import WorkspaceScope

pytestmark = pytest.mark.real_source_counters_from

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


def _tomorrow() -> str:
    return (datetime.now(UTC).date() + timedelta(days=1)).isoformat()


@patch('aggregator.handler.aggregates_table')
def test_the_first_insert_records_the_next_day_create_only(mock_table):
    from aggregator.handler import mark_source_counters_from

    mark_source_counters_from()

    kwargs = mock_table.update_item.call_args.kwargs
    assert kwargs['Key'] == {'pk': 'METRIC#meta', 'sk': 'source_counters_from'}
    assert kwargs['ConditionExpression'] == 'attribute_not_exists(#date)'
    assert kwargs['ExpressionAttributeNames'] == {'#date': 'date'}
    assert kwargs['ExpressionAttributeValues'][':date'] == _tomorrow()


@patch('aggregator.handler.aggregates_table')
def test_a_refusal_is_benign_and_remembered(mock_table):
    from aggregator.handler import mark_source_counters_from

    mock_table.update_item.side_effect = conditional_check_failure()
    mark_source_counters_from()   # does not raise
    mark_source_counters_from()
    assert mock_table.update_item.call_count == 1


@patch('aggregator.handler.aggregates_table')
def test_a_landed_write_is_remembered(mock_table):
    from aggregator.handler import mark_source_counters_from

    mark_source_counters_from()
    mark_source_counters_from()
    assert mock_table.update_item.call_count == 1


@patch('aggregator.handler.aggregates_table')
def test_each_workspace_records_its_own_row(mock_table):
    from aggregator.handler import in_scope, mark_source_counters_from

    mark_source_counters_from()
    with in_scope(WorkspaceScope(WS)):
        mark_source_counters_from()
        mark_source_counters_from()
    keys = [call.kwargs['Key'] for call in mock_table.update_item.call_args_list]
    assert keys == [{'pk': 'METRIC#meta', 'sk': 'source_counters_from'},
                    {'pk': f'WS#{WS}#METRIC#meta', 'sk': 'source_counters_from'}]


@patch('aggregator.handler.aggregates_table')
def test_any_other_failure_propagates_and_is_tried_again(mock_table):
    from aggregator.handler import mark_source_counters_from

    mock_table.update_item.side_effect = ClientError(
        {'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow'}}, 'UpdateItem')
    with pytest.raises(ClientError):
        mark_source_counters_from()
    mock_table.update_item.side_effect = None
    mark_source_counters_from()
    assert mock_table.update_item.call_count == 2


@patch('aggregator.handler.process_new_feedback', MagicMock(return_value=True))
@patch('aggregator.handler.lower_earliest_date', MagicMock())
@patch('aggregator.handler.mark_source_counters_from')
def test_an_insert_records_it_before_the_counters(mock_mark, sample_feedback_item):
    from aws_lambda_powertools.utilities.data_classes.dynamo_db_stream_event import DynamoDBRecord

    from aggregator.handler import record_handler

    record = DynamoDBRecord({
        'eventID': 'evt-1',
        'eventName': 'INSERT',
        'dynamodb': {'NewImage': {
            'pk': {'S': sample_feedback_item['pk']},
            'sk': {'S': sample_feedback_item['sk']},
            'date': {'S': sample_feedback_item['date']},
        }},
    })
    record_handler(record)

    mock_mark.assert_called_once_with()
