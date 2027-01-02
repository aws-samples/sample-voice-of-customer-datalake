"""Workspace delete records (shared/delete_audit.py)."""
from unittest.mock import MagicMock, patch

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError
from moto import mock_aws

from shared.delete_audit import (
    DELETE_NOT_RECORDED,
    DeleteNotRecorded,
    actor_from_event,
    delete_target,
    record_before_delete,
    record_delete_first,
    record_delete_once,
)
from shared.exceptions import ServiceUnavailableError
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope


def _event(**claims: object) -> dict:
    return {'requestContext': {'authorizer': {'claims': claims}}}


class TestActorFromEvent:
    @pytest.mark.parametrize(('claims', 'expected'), [
        ({'sub': 'u-1', 'email': 'a@example.com'}, {'sub': 'u-1', 'kind': 'user'}),
        ({'sub': 'u-2', 'cognito:groups': '[admins, users]'}, {'sub': 'u-2', 'kind': 'admin'}),
        ({'sub': 'agent:ag_1', 'cognito:groups': 'admins'}, {'sub': 'agent:ag_1', 'kind': 'agent'}),
        ({'sub': 'mcp:tok_1', 'voc:acting_subject': 'u-1'}, {'sub': 'mcp:tok_1', 'kind': 'mcp'}),
        ({'sub': 'u-3', 'voc:principal': 'plan:pl_1', 'cognito:groups': 'admins'}, {'sub': 'u-3', 'kind': 'plan'}),
        # D4: the plan that made the write is named beside its approver (a well-formed plan id only).
        ({'sub': 'u-3', 'voc:principal': 'plan:pl_0123456789ab'},
         {'sub': 'u-3', 'kind': 'plan', 'plan_id': 'pl_0123456789ab'}),
        ({}, {'sub': 'system', 'kind': 'system'}),
        ({'sub': '  '}, {'sub': 'system', 'kind': 'system'}),
    ])
    def test_the_actor_kind_follows_the_subject(self, claims, expected):
        assert actor_from_event(_event(**claims)) == expected

    def test_a_malformed_event_is_the_system(self):
        assert actor_from_event({'requestContext': 'x'}) == {'sub': 'system', 'kind': 'system'}

    def test_never_an_email(self):
        assert 'a@example.com' not in str(actor_from_event(_event(sub='u-1', email='a@example.com')))

    def test_the_route_can_decide_admin_itself(self):
        board_token = _event(sub='b-1', **{'cognito:groups': 'admins'})
        assert actor_from_event(board_token, admin=False) == {'sub': 'b-1', 'kind': 'user'}
        assert actor_from_event(_event(sub='u-1'), admin=True) == {'sub': 'u-1', 'kind': 'admin'}
        assert actor_from_event(_event(sub='agent:a'), admin=True)['kind'] == 'agent'


def _table_refusing_writes() -> MagicMock:
    """A table whose every `put_item` is refused with AccessDenied."""
    table = MagicMock()
    table.put_item.side_effect = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'x'}}, 'PutItem')
    return table


class TestRecordDeleteOnce:
    """A delete that may be retried until it finishes (a feedback form's): one row with a deterministic key, which
    says what else the delete removes (its counts, by name, as the first attempt counted them)."""

    def test_writes_its_row_once_and_a_retry_writes_nothing_new(self):
        with mock_aws():
            table = create_pk_sk_table('aggregates')
            first = record_delete_once(table, kind='feedback_form', record_id='f1', target={'form_id': 'f1'},
                                       actor={'sub': 'u-1', 'kind': 'user'})
            again = record_delete_once(table, kind='feedback_form', record_id='f1', target={'form_id': 'f1'},
                                       actor={'sub': 'u-2', 'kind': 'admin'})
            rows = table.scan()['Items']
        assert (first, again) == (True, False)
        assert [(row['sk'], row['actor']) for row in rows] == [('feedback_form#f1', {'sub': 'u-1', 'kind': 'user'})]

    def test_any_other_failure_raises_so_the_delete_does_not_go_ahead(self):
        table = _table_refusing_writes()
        with pytest.raises(ClientError, match='AccessDenied'):
            record_delete_once(table, kind='feedback_form', record_id='f1', target={'form_id': 'f1'}, actor=None)

    def test_it_carries_what_else_the_delete_removes_and_the_first_attempts_count_stays(self):
        with mock_aws():
            table = create_pk_sk_table('aggregates')
            written = [record_delete_once(table, kind='feedback_form', record_id='f1', target={'form_id': 'f1'},
                                          actor=None, counts={'test_responses_deleted': remaining})
                       for remaining in (3, 1)]
            [row] = table.scan()['Items']
        assert written == [True, False]
        assert row['test_responses_deleted'] == 3

    @pytest.mark.parametrize('name', ['kind', 'count', 'actor', 'deleted_at'])
    def test_a_count_never_takes_one_of_the_rows_own_fields(self, name):
        table = MagicMock()
        with pytest.raises(ValueError, match='own fields'):
            record_delete_once(table, kind='feedback_form', record_id='f1', target={'form_id': 'f1'}, actor=None,
                               counts={name: 1})
        table.put_item.assert_not_called()


class TestRecordDeleteFirst:
    """A delete recorded before it runs that may happen again later (a deployment form's test responses): a row each
    time, with its count, and a failure raises so the delete does not go ahead."""

    def test_each_call_writes_a_new_row_with_its_count(self):
        with mock_aws():
            table = create_pk_sk_table('aggregates')
            for count in (2, 1):
                record_delete_first(table, kind='feedback_form_test_responses', target={'form_id': 'f1'},
                                    actor={'sub': 'u-1', 'kind': 'user'}, count=count)
            rows = table.scan()['Items']
        # Two rows, one per delete (their order within one second is the uuid's, so it is not compared).
        assert sorted((str(row['kind']), str(row['count'])) for row in rows) == [
            ('feedback_form_test_responses', '1'), ('feedback_form_test_responses', '2')]
        assert all(row['target'] == {'form_id': 'f1'} for row in rows)
        assert all(str(row['sk']).startswith(f"{row['deleted_at']}#") and 'ttl' not in row for row in rows)

    def test_a_failure_raises(self):
        table = _table_refusing_writes()
        with pytest.raises(ClientError, match='AccessDenied'):
            record_delete_first(table, kind='k', target={'id': 'x'}, actor=None, count=1)


class TestRecordBeforeDelete:
    """What a route calls before it deletes (8.00.00, G115): its record written first, or the 503 and nothing more."""

    def test_without_a_record_id_writes_a_new_row_each_time_without_ttl(self):
        table = MagicMock()
        for _ in range(2):
            record_before_delete(table, kind='feature_request_support', actor={'sub': 'u-1', 'kind': 'user'},
                                 target={'request_id': 'r1', 'support_id': 's1', 'empty': ''}, reason='removed')
        items = [entry.kwargs['Item'] for entry in table.put_item.call_args_list]
        assert len({item['sk'] for item in items}) == 2
        item = items[0]
        assert table.put_item.call_args.kwargs['ConditionExpression'] == 'attribute_not_exists(pk)'
        assert (item['pk'], item['kind'], item['target'], item['actor'], item['reason']) == (
            'AUDIT#delete', 'feature_request_support', {'request_id': 'r1', 'support_id': 's1'},
            {'sub': 'u-1', 'kind': 'user'}, 'removed')
        assert item['sk'].startswith(item['deleted_at'] + '#')
        assert 'ttl' not in item
        assert 'count' not in item

    def test_with_a_record_id_writes_one_row_however_often_the_delete_is_retried(self):
        with mock_aws():
            table = create_pk_sk_table('projects')
            for _ in range(2):
                record_before_delete(table, kind='document', record_id='p1#d1', actor=None,
                                     target={'project_id': 'p1', 'document_id': 'd1'})
            rows = table.scan()['Items']
        assert [(row['sk'], row['actor']) for row in rows] == [('document#p1#d1', {'sub': 'system', 'kind': 'system'})]

    def test_long_values_are_cut(self):
        table = MagicMock()
        record_before_delete(table, kind='k', target={'id': 'x' * 900}, actor=None, reason='r' * 900)
        item = table.put_item.call_args.kwargs['Item']
        assert (len(item['target']['id']), len(item['reason'])) == (300, 300)

    @pytest.mark.parametrize('record_id', [None, 'p1#x'])
    @pytest.mark.parametrize('error', [
        ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'no'}}, 'PutItem'),
        ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow'}}, 'PutItem'),
        EndpointConnectionError(endpoint_url='https://dynamodb.us-east-1.amazonaws.com'),
    ])
    def test_a_record_that_cannot_be_written_is_the_503_logged_by_its_kind_and_counted(self, record_id, error):
        table = MagicMock()
        table.put_item.side_effect = error
        with patch('shared.delete_audit.logger') as log, patch('shared.delete_audit.metrics') as metrics, \
                pytest.raises(DeleteNotRecorded) as refused:
            record_before_delete(table, kind='persona', record_id=record_id, target={'id': 'x'}, actor=None)
        assert (refused.value.status_code, refused.value.message, refused.value.code) == (
            503, DELETE_NOT_RECORDED, 'delete_not_recorded')
        assert refused.value.__cause__ is error
        log.warning.assert_called_once_with('A delete was refused: its record could not be written',
                                            extra={'kind': 'persona', 'error_type': type(error).__name__})
        metrics.add_metric.assert_called_once_with(name='DeleteRecordFailures', unit='Count', value=1)

    def test_the_refusal_is_the_apis_503_with_its_code(self):
        assert issubclass(DeleteNotRecorded, ServiceUnavailableError)


def test_a_workspaces_delete_target_names_its_workspace_and_the_deployments_names_none():
    ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
    assert delete_target(WorkspaceScope(ws), project_id='p1', document_id='d1') == {
        'project_id': 'p1', 'document_id': 'd1', 'workspace': ws}
    assert delete_target(None, project_id='p1', persona_id='a1') == {'project_id': 'p1', 'persona_id': 'a1'}
