"""Administration -> AI models' model check routes (7.618.00 S1; shared/model_check.py).

* ``GET /settings/model/check``: the stored check in words, admin only; a stale one (none yet, another release's, one
  of other models than those offered now, 24 h old, or an hour old holding a transient read) starts a new one, its
  reader the starter;
* ``POST /settings/model/check``: an admin's Check again, 202 started, 409 under way, 503 not started, each ask an
  ``AUDIT#model_check`` row (who, when, the release, the outcome), a start's written before the hand-over;
* the worker twin's ``model_check`` event runs the check.
"""
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError
from handler_events_fixtures import call_route
from test_settings_handler_mutation import aggregates_mock

import settings_handler
from settings_handler import lambda_handler
from shared import model_check

table = pytest.fixture(aggregates_mock, name='table')
USER_CLAIMS = {'sub': 'user-1', 'email': 'user@example.com', 'cognito:groups': ''}


@pytest.fixture
def route(api_gateway_event, lambda_context):
    def _call(method, path, claims=None):
        kwargs = {} if claims is None else {'claims': claims}
        return call_route(lambda_handler, api_gateway_event, lambda_context, method=method, path=path, **kwargs)
    return _call


@pytest.mark.parametrize('method', ['GET', 'POST'])
def test_only_an_admin_reads_or_starts_the_check(route, table, method):
    with patch.object(model_check, 'start', return_value=model_check.STARTED) as start, \
            patch.object(model_check, 'start_if_stale', return_value=(None, None)) as stale:
        response, _ = route(method, '/settings/model/check', claims=USER_CLAIMS)
    assert response['statusCode'] == 403
    start.assert_not_called()
    stale.assert_not_called()
    table.put_item.assert_not_called()


@pytest.mark.parametrize(('outcome', 'status', 'reason'), [
    (model_check.STARTED, 202, None),
    (model_check.UNDER_WAY, 409, 'A model check is under way: look again in a minute.'),
    (model_check.NOT_STARTED, 503, 'The model check could not be started: try again in a minute.'),
], ids=['started', 'under-way', 'not-started'])
def test_check_again_answers_its_outcome_and_audits_the_ask(route, table, outcome, status, reason, monkeypatch):
    monkeypatch.setenv('APP_VERSION', '7.618.0')

    def start_and_record(_table, **kwargs):
        kwargs.get('record', lambda _outcome: None)(outcome)
        return outcome

    with patch.object(model_check, 'start', side_effect=start_and_record) as start:
        response, body = route('POST', '/settings/model/check')
    assert (response['statusCode'], body) == (status, {'status': outcome, **({'reason': reason} if reason else {})})
    assert start.call_args.kwargs['trigger'] == model_check.ADMIN
    assert table.put_item.call_count == 1
    audit = table.put_item.call_args.kwargs
    assert audit['ConditionExpression'] == 'attribute_not_exists(pk)'
    row = audit['Item']
    assert (row['pk'], row['kind'], row['outcome'], row['actor']['kind'], row.get('release')) == (
        'AUDIT#model_check', 'model_check.start', outcome, 'admin', '7.618.0')
    # (8.01.00, G86) the audit row names the admin; the check, its event and its logs only the kind
    assert (bool(row['actor']['sub']), start.call_args.kwargs['by']) == (True, model_check.BY_ADMIN)


@pytest.mark.usefixtures('table')
def test_check_again_hands_the_check_to_the_worker_twin(route, monkeypatch):
    monkeypatch.setenv('ASSIST_WORKER_FUNCTION', 'voc-settings-assist')
    with patch.object(settings_handler, 'invoke_lambda_async') as invoke:  # (the table's claim answers: taken)
        response, _ = route('POST', '/settings/model/check')
    assert response['statusCode'] == 202
    name, payload = invoke.call_args.args
    assert (name, payload['action'], payload['trigger']) == ('voc-settings-assist', model_check.CHECK_ACTION, 'admin')


@pytest.mark.parametrize(('started', 'under_way'), [(model_check.STARTED, True), (model_check.UNDER_WAY, True),
                                                    (model_check.NOT_STARTED, False), (None, False)])
@pytest.mark.usefixtures('table')
def test_the_read_answers_the_stored_check_and_says_a_check_it_started_or_met_is_under_way(route, started, under_way):
    stored = model_check.Check(checked_at=1, release='7.617.0', models={}, under_way=False)
    with patch.object(model_check, 'start_if_stale', return_value=(stored, started)) as stale:
        response, body = route('GET', '/settings/model/check')
    assert response['statusCode'] == 200
    assert body == {'checked_at': 1, 'release': '7.617.0', 'under_way': under_way, 'expired': True,
                    'quotas_read': None, 'models': []}
    assert stale.call_args.kwargs['offered_ids'] == frozenset(m for m, _ in model_check.offered_now())
    assert stale.call_args.kwargs['by'] == model_check.BY_ADMIN  # (the reader's kind, never their id: G86)


@pytest.mark.usefixtures('table')
def test_a_fresh_check_is_read_as_stored(route):
    entry = model_check.Entry(family='claude', status='no_quota', read='no_quota')
    stored = model_check.Check(checked_at=5, release='7.618.0', models={'m': entry}, under_way=False)
    with patch.object(model_check, 'start_if_stale', return_value=(stored, None)):
        _, body = route('GET', '/settings/model/check')
    assert body['under_way'] is False
    assert body['models'] == [{'model_id': 'm', 'family': 'claude', 'passes': False, 'status': 'no_quota',
                               'why': model_check.WHYS['no_quota'], 'carried': False, 'last_failure': None}]


def test_the_worker_twin_runs_the_check(table, lambda_context):
    with patch.object(model_check, 'run_check_event', return_value={'models': 1, 'passed': 1}) as run:
        try:
            answer = lambda_handler(EVENT, lambda_context)
        except KeyError:  # (an event the handler does not dispatch falls to the API resolver, which needs a request)
            answer = None
    assert answer == {'models': 1, 'passed': 1}
    assert run.call_args.args == (EVENT, table)


#: The worker's event as model_check.start sends it (its claim's time and the starter's release).
EVENT = {'action': model_check.CHECK_ACTION, 'by': 'u', 'trigger': 'age', 'release': '7.619.0',
         'claimed_at': 1_800_000_000}


@pytest.mark.parametrize('failure', [ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'm'}}, 'PutItem'),
                                     EndpointConnectionError(endpoint_url='https://dynamodb.example')],
                         ids=['client-error', 'botocore-error'])
def test_an_audit_that_fails_starts_no_check(route, table, monkeypatch, failure):
    monkeypatch.setenv('ASSIST_WORKER_FUNCTION', 'voc-settings-assist')
    table.put_item.side_effect = failure
    with patch.object(settings_handler, 'invoke_lambda_async') as invoke:
        try:
            response, body = route('POST', '/settings/model/check')
        except (ClientError, EndpointConnectionError):  # (escaped: API Gateway's bare 502)
            response, body = {'statusCode': 502}, None
    assert (response['statusCode'], body) == (503, {
        'status': model_check.NOT_STARTED, 'reason': 'The model check could not be started: try again in a minute.'})
    invoke.assert_not_called()
    claim, give_back = (call.kwargs['UpdateExpression'] for call in table.update_item.call_args_list)
    assert (claim, give_back) == ('SET refresh_requested_at = :now', 'REMOVE refresh_requested_at')


@pytest.mark.usefixtures('table')
def test_the_read_lists_the_models_in_the_offered_order(route):
    entry = model_check.Entry(family='claude', status='available', read='available')
    stored = model_check.Check(checked_at=1, release='7.618.0', models={'a': entry, 'b': entry}, under_way=False)
    with patch.object(model_check, 'start_if_stale', return_value=(stored, None)), \
            patch.object(model_check, 'offered_now', return_value=[('b', 'claude'), ('a', 'claude')]):
        _, body = route('GET', '/settings/model/check')
    assert [m['model_id'] for m in body['models']] == ['b', 'a']  # (the offered order: neither the row's nor by id)
