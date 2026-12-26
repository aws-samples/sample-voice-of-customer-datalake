"""A scheduled ingestor run records itself first (3h-M1 item 5, docs/multi-workspace.md "Quiescence"): before it
fetches anything it puts its own row in voc-aggregates (``running``, a day's ``ttl``), and it moves that row to
``completed`` or ``error`` at its end. The deployment's, ``SCHEDULED_RUN#{plugin}`` / ``{started_at}#{run id}``, is how
the migration's dry run sees a run under way: a run that cannot record it is skipped (the next tick runs it). A
workspace's, ``WS#{ws}#SCHEDULED_RUN#{plugin}`` (8.00.00), is what ``GET /sources/status`` answers its admins, who
read no system log: one that cannot be written is counted and the run goes on. A manual run keeps its
``SOURCE_RUN#`` row and writes neither."""
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from _shared import base_ingestor
from _shared.test.ingestor_fixtures import ingestor_yielding, with_mock_circuit_breaker
from _shared.test.workspace_fixtures import SCHEDULED_TICK, WS
from shared import run_rows

MARKER_PK = 'SCHEDULED_RUN#test_source'
#: A workspace's scheduled run's own partition (8.00.00).
WS_MARKER_PK = f'WS#{WS}#SCHEDULED_RUN#test_source'


@pytest.fixture(autouse=True)
def _aggregates():
    with patch('_shared.base_ingestor.AGGREGATES_TABLE', 'voc-aggregates-test'):
        yield


def _scheduled(items=(), **kwargs):
    return with_mock_circuit_breaker(ingestor_yielding(items, scope=None, **kwargs))


def _marker_puts(ingestor_aws, pk: str = MARKER_PK) -> list[dict]:
    return [call.kwargs for call in ingestor_aws.table.put_item.call_args_list
            if call.kwargs['Item'].get('pk') == pk]


def _marker_updates(ingestor_aws, pk: str = MARKER_PK) -> list[dict]:
    return [call.kwargs for call in ingestor_aws.table.update_item.call_args_list
            if call.kwargs['Key'].get('pk') == pk]


def test_a_scheduled_run_records_itself_before_it_fetches(ingestor_aws):
    order: list[str] = []
    ingestor = _scheduled()
    real_fetch = ingestor.fetch_new_items
    ingestor_aws.table.put_item.side_effect = lambda **kwargs: order.append(kwargs['Item']['pk'])

    def fetch():
        order.append('fetch')
        yield from real_fetch()

    with patch.object(ingestor, 'fetch_new_items', fetch):
        ingestor.run()

    assert order.index(MARKER_PK) < order.index('fetch')
    put = _marker_puts(ingestor_aws)[0]
    item = put['Item']
    assert (item['status'], item['sk'].startswith(item['started_at'])) == ('running', True)
    assert isinstance(item['ttl'], int)
    assert item['ttl'] > 0
    assert put['ConditionExpression'] == 'attribute_not_exists(pk)'


def test_a_scheduled_run_moves_its_marker_to_completed(ingestor_aws):
    _scheduled().run()

    put = _marker_puts(ingestor_aws)[0]['Item']
    update = _marker_updates(ingestor_aws)[-1]
    assert update['Key'] == {'pk': MARKER_PK, 'sk': put['sk']}
    assert update['ExpressionAttributeValues'][':status'] == 'completed'


def test_a_scheduled_run_that_fails_moves_its_marker_to_error_with_the_type_only(ingestor_aws):
    ingestor = _scheduled()
    failing = patch.object(ingestor, 'fetch_new_items', side_effect=RuntimeError('token SECRET-9'))

    with failing, pytest.raises(RuntimeError):
        ingestor.run()

    values = _marker_updates(ingestor_aws)[-1]['ExpressionAttributeValues']
    assert (values[':status'], values[':errors']) == ('error', ['RuntimeError'])
    assert 'SECRET-9' not in repr(_marker_updates(ingestor_aws))


def test_a_scheduled_run_that_cannot_record_itself_is_skipped(ingestor_aws):
    """Fail-closed: a run the migration could not see never starts; the next tick runs it."""
    ingestor = _scheduled()
    ingestor_aws.table.put_item.side_effect = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'PutItem')
    with patch.object(ingestor, 'fetch_new_items') as fetch, patch.object(base_ingestor, 'metrics') as metrics:
        result = ingestor.run()

    assert result == {'status': 'skipped', 'reason': 'run_not_recorded'}
    fetch.assert_not_called()
    metrics.add_metric.assert_any_call(name='IngestorRunNotRecorded', unit='Count', value=1)


def test_a_skipped_run_leaves_an_audit_event_beside_its_metric(ingestor_aws):
    """A scheduled run's skip is said where its other failures are (the audit trail), not only in a metric."""
    ingestor = _scheduled()
    ingestor_aws.table.put_item.side_effect = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'PutItem')

    with patch.object(base_ingestor, 'emit_audit_event') as audit:
        ingestor.run()

    audit.assert_called_once_with('plugin.skipped', 'test_source', False, {'reason': 'run_not_recorded'})


def test_a_manual_run_writes_no_marker(ingestor_aws):
    _scheduled(execution_id='exec-1').run()

    assert _marker_puts(ingestor_aws) == []
    assert _marker_updates(ingestor_aws) == []


def test_a_workspaces_scheduled_run_records_its_own_row_and_ends_it_with_its_errors(ingestor_aws):
    """8.00.00 (G13): a workspace's admins read no system log, so its scheduled run keeps its own row,
    ``WS#{ws}#SCHEDULED_RUN#{plugin}`` (what ``GET /sources/status`` answers there), never the deployment's."""
    ingestor = with_mock_circuit_breaker(ingestor_yielding(()))
    ingestor.set_aside_errors.append('r1: set aside, SQS refused it (MessageTooLong)')

    ingestor.run()

    [put] = _marker_puts(ingestor_aws, WS_MARKER_PK)
    assert (put['Item']['status'], isinstance(put['Item']['ttl'], int)) == ('running', True)
    assert put['ConditionExpression'] == 'attribute_not_exists(pk)'
    last = _marker_updates(ingestor_aws, WS_MARKER_PK)[-1]
    assert last['Key'] == {'pk': WS_MARKER_PK, 'sk': put['Item']['sk']}
    assert last['ExpressionAttributeValues'][':status'] == 'completed'
    assert last['ExpressionAttributeValues'][':errors'] == ['r1: set aside, SQS refused it (MessageTooLong)']
    assert _marker_puts(ingestor_aws) == []


def test_a_workspaces_failed_scheduled_run_ends_its_row_with_the_type_only(ingestor_aws):
    ingestor = with_mock_circuit_breaker(ingestor_yielding(()))
    with patch.object(ingestor, 'fetch_new_items', side_effect=RuntimeError('token SECRET-9')), \
            pytest.raises(RuntimeError):
        ingestor.run()

    values = _marker_updates(ingestor_aws, WS_MARKER_PK)[-1]['ExpressionAttributeValues']
    assert (values[':status'], values[':errors']) == ('error', ['RuntimeError'])
    assert 'SECRET-9' not in repr(ingestor_aws.table.update_item.call_args_list)


def test_a_workspaces_run_whose_row_cannot_be_written_still_runs(ingestor_aws):
    """The row is what its admins read, not a gate: the run goes on, counted (the deployment's is skipped)."""
    ingestor = with_mock_circuit_breaker(ingestor_yielding(()))
    ingestor_aws.table.put_item.side_effect = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'PutItem')
    with patch.object(base_ingestor, 'metrics') as metrics:
        result = ingestor.run()

    assert result == {'status': 'success', 'items_processed': 0}
    metrics.add_metric.assert_any_call(name='ScheduledRunNotRecorded', unit='Count', value=1)
    assert _marker_updates(ingestor_aws, WS_MARKER_PK) == []


def test_a_workspaces_manual_run_writes_no_scheduled_row(ingestor_aws):
    with_mock_circuit_breaker(ingestor_yielding((), execution_id='exec-1')).run()

    assert (_marker_puts(ingestor_aws, WS_MARKER_PK), _marker_puts(ingestor_aws)) == ([], [])


def test_a_run_skipped_by_its_open_breaker_writes_no_marker(ingestor_aws):
    with_mock_circuit_breaker(ingestor_yielding((), scope=None), is_open=True).run()

    assert _marker_puts(ingestor_aws) == []


def test_a_tripped_deployment_breaker_still_fans_out_and_skips_only_the_deployments_run(ingestor_aws):
    """8.00.00 (G12): a deployment-wide trip disables no schedule rule, and the tick fans out to every workspace
    before the deployment-wide run reads its breaker (the real one, its TRIPPED row there): only that run is
    skipped."""
    tripped = MagicMock()
    tripped.get_item.return_value = {'Item': {'pk': 'CIRCUIT#test_source', 'sk': 'TRIPPED'}}
    order = MagicMock()
    with patch('_shared.circuit_breaker.AGGREGATES_TABLE', 'voc-aggregates-test'), \
            patch('_shared.circuit_breaker.get_dynamodb_resource') as breaker_dynamo, \
            patch('_shared.base_ingestor.fan_out_once') as fan_out:
        breaker_dynamo.return_value.Table.return_value = tripped
        order.attach_mock(fan_out, 'fan_out_once')
        order.attach_mock(tripped.get_item, 'breaker_read')
        result = base_ingestor.run_in_workspace(dict(SCHEDULED_TICK),
                                                lambda scope: ingestor_yielding(scope=scope).run())

    assert result == {'status': 'skipped', 'reason': 'circuit_breaker_open'}
    assert [name for name, _args, _kwargs in order.mock_calls] == ['fan_out_once', 'breaker_read']
    fan_out.assert_called_once_with('test_source', SCHEDULED_TICK)
    assert _marker_puts(ingestor_aws) == []


def test_the_marker_is_the_one_m1_reads():
    from shared.test.repo_paths import load_module_from_path, repo_root

    quiet = load_module_from_path('migration_quiet', repo_root() / 'scripts' / 'workspaces' / 'migration_quiet.py')
    assert run_rows.SCHEDULED_RUN_PREFIX == quiet.SCHEDULED_RUN_PREFIX == 'SCHEDULED_RUN#'
    assert run_rows.scheduled_run_partition(None, 'test_source') == MARKER_PK
