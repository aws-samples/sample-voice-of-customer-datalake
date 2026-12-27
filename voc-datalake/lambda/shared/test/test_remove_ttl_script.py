"""Tests for `scripts/retention/remove_ttl.py`, the keep-everything migration.

Lives under `lambda/` so the default `testpaths` (lambda, plugins) runs it; the
script itself is loaded by path because `scripts/` is not a package.
"""
import sys
from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from shared.test.repo_paths import load_module_from_path, repo_root

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'remove_ttl.py'


@pytest.fixture(scope='module')
def remove_ttl():
    module = load_module_from_path('remove_ttl', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


def _table(*pages: list[dict]) -> MagicMock:
    """A mock table whose Scan returns `pages` in order, with cursors between them."""
    table = MagicMock()
    responses = []
    for index, items in enumerate(pages):
        response: dict[str, Any] = {'Items': items}
        if index < len(pages) - 1:
            response['LastEvaluatedKey'] = {'pk': f'page-{index}'}
        responses.append(response)
    table.scan.side_effect = responses
    return table


def _conditional_failure() -> ClientError:
    return ClientError({'Error': {'Code': 'ConditionalCheckFailedException', 'Message': 'x'}}, 'UpdateItem')


FEEDBACK_PAGES = (
    [
        {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#1', 'ttl': 1, 'date': '2025-06-01'},
        {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#2', 'date': '2025-03-15'},
    ],
    [{'pk': 'SOURCE#web', 'sk': 'FEEDBACK#3', 'ttl': 2, 'date': '2025-09-30'}],
)
METRIC_ROWS = ([{'pk': 'METRIC#daily_total', 'sk': '2025-06-01'}],)


def test_a_workspace_item_never_lowers_the_deployments_earliest_date(remove_ttl):
    """Workspace items (`WS#…`, docs/multi-workspace.md) are left alone, as the aggregator leaves them out."""
    workspace = {'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SOURCE#web', 'sk': 'FEEDBACK#9', 'ttl': 3,
                 'date': '2020-01-01'}
    feedback, aggregates = _table([*FEEDBACK_PAGES[0], workspace], *FEEDBACK_PAGES[1:]), _table(*METRIC_ROWS)

    report = remove_ttl.run(feedback, aggregates, apply=True)

    assert report.earliest_date == '2025-03-15'
    assert (report.feedback_scanned, report.workspace_items, report.feedback_with_ttl) == (4, 1, 2)
    assert all(call.kwargs['Key']['sk'] != 'FEEDBACK#9' for call in feedback.update_item.call_args_list)


def test_the_dry_run_writes_nothing(remove_ttl):
    feedback, aggregates = _table(*FEEDBACK_PAGES), _table(*METRIC_ROWS)

    report = remove_ttl.run(feedback, aggregates, apply=False)

    assert (report.feedback_scanned, report.feedback_with_ttl, report.aggregate_rows_with_ttl) == (3, 2, 1)
    assert report.earliest_date == '2025-03-15'
    feedback.update_item.assert_not_called()
    aggregates.update_item.assert_not_called()


def test_apply_removes_ttl_conditionally_and_lowers_the_watermark(remove_ttl):
    feedback, aggregates = _table(*FEEDBACK_PAGES), _table(*METRIC_ROWS)

    report = remove_ttl.run(feedback, aggregates, apply=True)

    assert report.feedback_updated == 2
    assert [c.kwargs['Key']['sk'] for c in feedback.update_item.call_args_list] == ['FEEDBACK#1', 'FEEDBACK#3']
    for call in feedback.update_item.call_args_list + aggregates.update_item.call_args_list[:1]:
        assert call.kwargs['UpdateExpression'] == 'REMOVE #ttl'
        assert call.kwargs['ConditionExpression'] == 'attribute_exists(pk)'
    watermark = aggregates.update_item.call_args_list[-1].kwargs
    assert watermark['Key'] == {'pk': 'METRIC#meta', 'sk': 'earliest_date'}
    assert watermark['ExpressionAttributeValues'][':date'] == '2025-03-15'
    assert report.watermark_written is True


def test_only_metric_and_import_history_rows_are_selected_and_the_watermark_is_excluded(remove_ttl):
    aggregates = _table([])
    remove_ttl.migrate_aggregates(aggregates, remove_ttl.Report(), apply=False)

    kwargs = aggregates.scan.call_args.kwargs
    assert 'begins_with(pk, :metric)' in kwargs['FilterExpression']
    assert 'pk = :imports OR begins_with(pk, :import_detail)' in kwargs['FilterExpression']
    assert kwargs['ExpressionAttributeValues'] == {':metric': 'METRIC#', ':meta': 'METRIC#meta',
                                                   ':imports': 'IMPORT_RUN', ':import_detail': 'IMPORT_RUN#'}


def test_the_import_history_written_before_5_76_stops_expiring(remove_ttl):
    """G142 (8.00.00): an import run's summary and detail rows of an older release kept a 90-day ``ttl``, the last
    expiring around 2027-01-31; red before: the Scan selected METRIC# rows only."""
    aggregates = _table([{'pk': 'METRIC#daily_total', 'sk': '2025-06-01'},
                         {'pk': 'IMPORT_RUN', 'sk': '2026-10-01T00:00:00Z#run_1'},
                         {'pk': 'IMPORT_RUN#run_1', 'sk': 'RUN'}])

    report = remove_ttl.run(_table([]), aggregates, apply=True)

    assert (report.aggregate_rows_with_ttl, report.aggregate_rows_updated) == (1, 1)
    assert (report.import_rows_with_ttl, report.import_rows_updated) == (2, 2)
    removed = [call.kwargs['Key'] for call in aggregates.update_item.call_args_list
               if call.kwargs.get('UpdateExpression') == 'REMOVE #ttl']
    assert removed == [{'pk': 'METRIC#daily_total', 'sk': '2025-06-01'},
                       {'pk': 'IMPORT_RUN', 'sk': '2026-10-01T00:00:00Z#run_1'},
                       {'pk': 'IMPORT_RUN#run_1', 'sk': 'RUN'}]


def test_the_mcp_token_audit_written_before_5_76_stops_expiring(remove_ttl):
    """The jobs table's MCPAUDIT# rows lose their ``ttl``; every other row there (jobs, OAuth relays) keeps its own."""
    jobs = _table([{'pk': 'MCPAUDIT#tok_1', 'sk': '2026-10-01T00:00:00Z#a'}])

    dry = remove_ttl.run(_table([]), _table([]), apply=False, jobs_table=jobs)
    assert (dry.audit_rows_with_ttl, dry.audit_rows_updated) == (1, 0)
    jobs.update_item.assert_not_called()

    jobs = _table([{'pk': 'MCPAUDIT#tok_1', 'sk': '2026-10-01T00:00:00Z#a'}])
    report = remove_ttl.run(_table([]), _table([]), apply=True, jobs_table=jobs)

    assert (report.audit_rows_with_ttl, report.audit_rows_updated) == (1, 1)
    kwargs = jobs.scan.call_args.kwargs
    assert kwargs['FilterExpression'] == 'begins_with(pk, :audit) AND attribute_exists(#ttl)'
    assert kwargs['ExpressionAttributeValues'] == {':audit': 'MCPAUDIT#'}
    assert jobs.update_item.call_args.kwargs['Key'] == {'pk': 'MCPAUDIT#tok_1', 'sk': '2026-10-01T00:00:00Z#a'}
    jobs.delete_item.assert_not_called()


def test_nothing_is_ever_deleted(remove_ttl):
    feedback, aggregates = _table(*FEEDBACK_PAGES), _table(*METRIC_ROWS)
    remove_ttl.run(feedback, aggregates, apply=True)

    for table in (feedback, aggregates):
        table.delete_item.assert_not_called()
        table.put_item.assert_not_called()
    assert 'delete_item' not in _SCRIPT.read_text(encoding='utf-8')


def test_a_row_that_vanished_meanwhile_is_skipped(remove_ttl):
    feedback, aggregates = _table(*FEEDBACK_PAGES), _table([])
    feedback.update_item.side_effect = [_conditional_failure(), {}]

    report = remove_ttl.run(feedback, aggregates, apply=True)

    assert report.feedback_updated == 1


def test_an_older_stored_watermark_is_left_alone(remove_ttl):
    feedback, aggregates = _table(*FEEDBACK_PAGES), _table([])
    aggregates.update_item.side_effect = _conditional_failure()

    report = remove_ttl.run(feedback, aggregates, apply=True)

    assert report.watermark_written is False


def test_any_other_failure_stops_the_run(remove_ttl):
    feedback = _table(*FEEDBACK_PAGES)
    feedback.update_item.side_effect = ClientError(
        {'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'UpdateItem')

    with pytest.raises(ClientError):
        remove_ttl.run(feedback, _table([]), apply=True)
