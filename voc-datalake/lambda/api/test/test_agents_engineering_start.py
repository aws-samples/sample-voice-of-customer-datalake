"""The Agents API's start of an engineering run (``POST /agents/engineering/runs``).

An administrator acting for themselves starts a saved engineering flow: the API checks every field, reads the flow's
budget from the stored workflow (never from the request), mints the run's id and invokes the start function
(voc-engineering-start, which runs ``start_run`` and nothing else) with the person as the actor. The runtime's
refusals are 409 with their words; a start function that fails or cannot be reached is 503.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any

import pytest
from agents_handler_fixtures import ADMIN, USER
from agents_handler_fixtures import api as _api
from agents_handler_fixtures import call as _call
from botocore.exceptions import (
    ClientError,
    ConnectionClosedError,
    ConnectTimeoutError,
    EndpointConnectionError,
    ReadTimeoutError,
)
from test_agents_engineering_agents import START_FUNCTION, Start, wire_start

import agents_handler
from engineering.flow.test.fixtures import STORED_7_47
from engineering.runtime.test.unpriced import unprice
from engineering.test.run_fixture import LambdaClient
from shared import engineering_agent_runs as eng_runs
from shared.exceptions import ConflictError
from shared.test.test_workflow_engineering import bug_fix

PATH = '/agents/engineering/runs'
COMMIT = '0123456789abcdef0123456789abcdef01234567'
ULID = re.compile(r'[0-9A-HJKMNP-TV-Z]{26}\Z')
#: An MCP credential an administrator minted: delegated, so never an administrator here.
DELEGATED_ADMIN = {'sub': 'mcp:tok_1', 'cognito:username': 'alice', 'voc:acting_subject': 'admin-sub',
                   'cognito:groups': 'admins'}


@pytest.fixture
def start(monkeypatch: pytest.MonkeyPatch, lambda_context: Any) -> Iterator[tuple[Start, str]]:
    """The module on, the start function named, three stored connections (one GitLab's), and a saved engineering flow
    with a $49.99 monthly budget."""
    client = wire_start(monkeypatch)
    with _api() as env:
        for connection, repository, host in (('conn-1', 'example-org/shop', 'github'),
                                             ('acme-shop', 'example-org/acme-shop', 'github'),
                                             ('lab-shop', 'example-org/payments/shop', 'gitlab')):
            env.agents.put_item(Item={'pk': 'CONNECTIONS#default', 'sk': f'CONNECTION#{connection}',
                                      'connection_id': connection, 'host': host, 'repository': repository,
                                      'default_branch': 'main', 'credential_set': True, 'version': 1})
        definition = {**bug_fix(), 'budget': {'monthly_usd': 49.99}}
        status, body = _call(lambda_context, 'POST', '/workflows', body={'definition': definition})
        assert status == 201, body
        yield client, body['workflow']['workflow_id']


def _body(workflow_id: str, **change: Any) -> dict[str, Any]:
    return {'workflow_id': workflow_id, 'connection': 'conn-1', 'commit': COMMIT, 'language': 'python',
            'goal': 'Fix the paging bugs', **change}


def _sent(client: LambdaClient) -> dict[str, Any]:
    (request,) = client.requests
    assert (request['FunctionName'], request['InvocationType']) == (START_FUNCTION, 'RequestResponse')
    return json.loads(request['Payload'])


def test_an_admin_starts_a_saved_flow_with_its_stored_budget_as_themselves(lambda_context: Any,
                                                                            start: tuple[Start, str]) -> None:
    client, workflow_id = start
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id, commit=COMMIT.upper(),
                                                                  goal='  Fix the\n paging   bugs '))
    # 202: the run is written; its coordinator's launch is under way (the start function hands it on).
    assert status == 202, body
    sent = _sent(client)
    assert ULID.fullmatch(sent['run_id'])
    # The deployment's caps when it sets none (50 USD, 10 million tokens); the repo and the default branch are the
    # stored connection's.
    # The flow as stored now goes with the start, which copies it into the run's own record: the run follows that.
    stored = json.loads(sent.pop('flow_definition'))
    assert (stored['schema'], [node['id'] for node in stored['nodes']], stored['budget']) == (
        'voc-workflow/2', [node['id'] for node in bug_fix()['nodes']], {'monthly_usd': 49.99})
    assert sent == {'action': 'start_run', 'run_id': sent['run_id'], 'max_tasks': eng_runs.RUN_TASK_CAP,
                    'flow': workflow_id, 'flow_revision': 1, 'budget_usd': 49.99, 'connection': 'conn-1',
                    'commit': COMMIT, 'language': 'python', 'goal': 'Fix the paging bugs', 'actor': 'admin-sub',
                    'repo': 'example-org/shop', 'default_branch': 'main', 'max_cost_usd': 50.0, 'max_tokens': 10_000_000}
    assert body == {'run': {'run_id': sent['run_id'], 'status': 'active', 'workflow_id': workflow_id,
                            'started_by': 'admin-sub', 'expansion': []}}


def test_a_run_starts_from_the_flows_current_revision(lambda_context: Any, start: tuple[Start, str]) -> None:
    client, workflow_id = start
    edited = {**bug_fix(), 'name': 'Bug hunt, edited'}
    status, body = _call(lambda_context, 'PUT', f'/workflows/{workflow_id}',
                         body={'definition': edited, 'expected_revision': 1})
    assert status == 200, body
    assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id))[0] == 202
    sent = _sent(client)
    assert (sent['flow_revision'], json.loads(sent['flow_definition'])['name']) == (2, 'Bug hunt, edited')


@pytest.mark.parametrize(('env', 'caps'), [
    ({'ENGINEERING_RUN_CAP_USD': '12.5', 'ENGINEERING_RUN_TOKEN_CAP': '2000000'}, (12.5, 2_000_000)),
    # A cap that is not a positive number is the deployment's fault: the default holds, never no cap.
    ({'ENGINEERING_RUN_CAP_USD': '-1', 'ENGINEERING_RUN_TOKEN_CAP': '1.5'}, (50.0, 10_000_000)),
    ({'ENGINEERING_RUN_CAP_USD': 'nan', 'ENGINEERING_RUN_TOKEN_CAP': '0'}, (50.0, 10_000_000)),
    ({'ENGINEERING_RUN_CAP_USD': 'inf', 'ENGINEERING_RUN_TOKEN_CAP': 'lots'}, (50.0, 10_000_000)),
])
def test_every_run_gets_the_deployments_caps(lambda_context: Any, start: tuple[Start, str],
                                             monkeypatch: pytest.MonkeyPatch, env: dict[str, str],
                                             caps: tuple[float, int]) -> None:
    client, workflow_id = start
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id))[0] == 202
    sent = _sent(client)
    assert (sent['max_cost_usd'], sent['max_tokens']) == caps


def test_each_start_mints_its_own_run_and_a_flow_without_a_budget_sends_none(lambda_context: Any,
                                                                              start: tuple[Start, str]) -> None:
    client, _ = start
    status, body = _call(lambda_context, 'POST', '/workflows', body={'definition': bug_fix()})
    assert status == 201
    unbudgeted = body['workflow']['workflow_id']
    for _ in range(2):
        assert _call(lambda_context, 'POST', PATH, body=_body(unbudgeted))[0] == 202
    first, second = (json.loads(request['Payload']) for request in client.requests)
    assert (first['run_id'] != second['run_id'], 'budget_usd' in first) == (True, False)


def test_a_goal_shaped_like_a_credential_is_redacted_before_it_is_sent(lambda_context: Any,
                                                                       start: tuple[Start, str]) -> None:
    client, workflow_id = start
    token = 'ghp_' + 'x' * 36
    assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id, goal=f'Use {token} to fix it'))[0] == 202
    assert _sent(client)['goal'] == 'Use <redacted> to fix it'


@pytest.mark.parametrize('change', [
    {'budget_usd': 1_000_000},             # the budget is the stored flow's, never the request's
    {'max_tasks': 10_000},
    {'actor': 'someone-else'},
    {'commit': COMMIT[:39]},
    {'commit': COMMIT + 'a' * 24},         # a 64-character object id: not a 40-character commit
    {'commit': 'g' * 40},
    {'language': 'cobol'},
    {'connection': 'conn/1'},
    {'connection': 'c' * 64},
    {'connection': ''},
    {'goal': '   '},
    {'goal': 'x' * 501},
    {'goal': 7},
    {'language': None},
    {'issue': 0},                          # the issue the run starts from: a whole number from 1 (7.09.00)
    {'issue': '12'},
    {'issue': True},
    {'issue': 1.5},
    {'issue': 2_147_483_648},
], ids=lambda change: next(iter(change)))
def test_a_field_off_its_rule_is_400_and_nothing_is_started(lambda_context: Any, start: tuple[Start, str],
                                                            change: dict[str, Any]) -> None:
    client, workflow_id = start
    status, _ = _call(lambda_context, 'POST', PATH, body=_body(workflow_id, **change))
    assert (status, client.requests) == (400, [])


@pytest.mark.parametrize('connection', ['conn-2', 'Conn-1'], ids=['not stored', 'not a connection id'])
def test_a_connection_that_is_not_stored_is_400_and_nothing_is_started(lambda_context: Any, start: tuple[Start, str],
                                                                       connection: str) -> None:
    client, workflow_id = start
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id, connection=connection))
    assert (status, client.requests) == (400, [])
    assert 'connection' in body['error']


@pytest.mark.parametrize(('connection', 'host'), [('conn-1', 'github'), ('lab-shop', 'gitlab')])
def test_a_run_started_from_an_issue_sends_it_with_the_connections_host(lambda_context: Any, start: tuple[Start, str],
                                                                        connection: str, host: str) -> None:
    client, workflow_id = start
    status, _ = _call(lambda_context, 'POST', PATH, body=_body(workflow_id, connection=connection, issue=12))
    sent = _sent(client)
    # (recorded as given by the start, on the stored connection's host: the API reads nothing of the host)
    assert (status, sent['issue'], sent['host']) == (202, 12, host)


def test_a_run_started_from_no_issue_sends_neither_an_issue_nor_a_host(lambda_context: Any,
                                                                      start: tuple[Start, str]) -> None:
    client, workflow_id = start
    assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id))[0] == 202
    assert {'issue', 'host'} & set(_sent(client)) == set()


@pytest.mark.parametrize('model', ['opus', 'auto', 'global.anthropic.claude-haiku-5-5'])
def test_a_run_may_name_one_model_for_every_role(lambda_context: Any, start: tuple[Start, str], model: str) -> None:
    # (7.58.00: the start's model_choice, which the run's META records, its launches apply and a Resume keeps)
    client, workflow_id = start
    assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id, model=model))[0] == 202
    assert _sent(client)['model_choice'] == model


def test_a_run_naming_no_model_sends_none(lambda_context: Any, start: tuple[Start, str]) -> None:
    client, workflow_id = start
    assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id, model=None))[0] == 202
    assert 'model_choice' not in _sent(client)


@pytest.mark.parametrize(('model', 'said'), [
    ('claude sonnet', 'a model is auto, opus, sonnet, haiku, fable, sol, terra or luna'),
    ('https://example.com/model', 'a model is auto, opus, sonnet, haiku, fable, sol, terra or luna'),
    ('global.anthropic.claude-opus-5', "global.anthropic.claude-opus-5 isn't enabled in this deployment"),
])
def test_a_model_off_its_shape_or_not_enabled_is_400_and_nothing_is_started(
        lambda_context: Any, start: tuple[Start, str], model: str, said: str, monkeypatch: pytest.MonkeyPatch) -> None:
    unprice(monkeypatch)   # (Opus 5 granted, its price taken out: every granted model is priced since 8.00.00)
    client, workflow_id = start
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id, model=model))
    assert (status, said in body['error'], client.requests) == (400, True, [])


def test_a_kiro_id_starts_where_every_role_runs_on_kiro(lambda_context: Any, start: tuple[Start, str],
                                                        monkeypatch: pytest.MonkeyPatch) -> None:
    client, workflow_id = start
    monkeypatch.setenv('ENGINEERING_HARNESS', 'kiro')
    assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id, model='claude-sonnet-4.5'))[0] == 202
    assert _sent(client)['model_choice'] == 'claude-sonnet-4.5'


def test_a_missing_field_is_400(lambda_context: Any, start: tuple[Start, str]) -> None:
    client, workflow_id = start
    body = _body(workflow_id)
    del body['goal']
    assert (_call(lambda_context, 'POST', PATH, body=body)[0], client.requests) == (400, [])


@pytest.mark.parametrize('workflow_id', ['wf_default', 'wf_000000000000', 'not an id'])
def test_only_a_saved_engineering_flow_starts(lambda_context: Any, start: tuple[Start, str], workflow_id: str) -> None:
    client, _ = start
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id))
    assert (status, client.requests) == (400, [])
    if workflow_id == 'wf_default':   # (an agents workflow, which agents run)
        assert 'engineering flow' in body['error']


@pytest.mark.parametrize('claims', [USER, DELEGATED_ADMIN], ids=['plain user', 'MCP credential of an admin'])
def test_only_an_admin_acting_for_themselves_starts_a_run(lambda_context: Any, start: tuple[Start, str],
                                                          claims: dict[str, str]) -> None:
    client, workflow_id = start
    assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id), claims=claims)[0] == 403
    assert client.requests == []


def test_the_knowledge_refresh_cards_start_runs_the_understand_flow_as_the_approving_admin_only(
        lambda_context: Any, start: tuple[Start, str]) -> None:
    """The assistant's knowledge refresh card (frontend/src/assistant/approvals/knowledgeExecutors.ts) sends exactly
    this on an administrator's Approve, in their own session: the saved Understand flow, the card's commit and
    language, and its goal (knowledge-refresh-rules.ts refreshGoal). Only that administrator starts it; anyone else,
    and an administrator's delegated credential, is refused before anything is sent."""
    from shared import engineering_templates

    client, _ = start
    (understand,) = [t for t in engineering_templates.list_templates() if t['template_id'] == 'understand-repository']
    status, body = _call(lambda_context, 'POST', '/workflows', body={'definition': understand['definition']})
    assert status == 201, body
    flow = body['workflow']['workflow_id']
    request = _body(flow, connection='acme-shop', language='rust',
                    goal='Refresh the knowledge pack of repository connection acme-shop')
    for claims in (USER, DELEGATED_ADMIN):
        assert _call(lambda_context, 'POST', PATH, body=request, claims=claims)[0] == 403
    assert client.requests == []
    status, body = _call(lambda_context, 'POST', PATH, body=request)
    assert status == 202, body
    sent = _sent(client)
    assert (sent['flow'], sent['connection'], sent['actor'], body['run']['started_by']) == (
        flow, 'acme-shop', 'admin-sub', 'admin-sub')
    assert sent['goal'] == 'Refresh the knowledge pack of repository connection acme-shop'


@pytest.mark.parametrize('missing', ['ENGINEERING_AGENTS', 'ENGINEERING_TABLE'])
def test_the_start_is_404_while_the_module_is_off(lambda_context: Any, start: tuple[Start, str],
                                                  monkeypatch: pytest.MonkeyPatch, missing: str) -> None:
    client, workflow_id = start
    monkeypatch.delenv(missing)
    for claims in (ADMIN, USER):   # (the 404 comes first: a non-admin learns nothing either)
        assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id), claims=claims)[0] == 404
    assert client.requests == []


def test_a_deployment_that_names_no_start_function_is_503(lambda_context: Any, start: tuple[Start, str],
                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    _, workflow_id = start
    monkeypatch.delenv('ENGINEERING_START_FUNCTION')
    assert _call(lambda_context, 'POST', PATH, body=_body(workflow_id))[0] == 503


@pytest.mark.parametrize(('error_type', 'message', 'answered'), [
    # Refusals a person acts on: 409.
    ('RuntimeRefused', "no rust image in this deployment: start the run in one of ['python']", 409),
    ('RuntimeRefused', ('the flow wf_1 has spent its monthly budget for 2026-11 ($50.00 of $49.99): raise its budget, '
                        'or turn the hard cap off, to start a run of it'), 409),
    # Known to have written nothing: 503, start it again.
    ('StartReadFailed', "the hard cap's setting could not be read: start the run again", 503),
    ('StartNotWritten', 'the run could not be started: start it again', 503),
])
def test_the_runtimes_refusals_are_409_and_faults_that_wrote_nothing_503_in_its_own_words(
        lambda_context: Any, start: tuple[Start, str], error_type: str, message: str, answered: int) -> None:
    client, workflow_id = start
    client.payload, client.function_error = {'errorType': error_type, 'errorMessage': message}, 'Unhandled'
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id))
    assert (status, body['error'], 'run_id' in body) == (answered, message, False)


class _FailsNamingTheRun(LambdaClient):
    """The start function failing with ``error_type``, its message naming the run it was asked for (``{run}``)."""

    def __init__(self, error_type: str, message: str) -> None:
        super().__init__({}, 'Unhandled')
        self.error_type, self.message = error_type, message

    def invoke(self, **request: Any) -> dict[str, Any]:
        run_id = json.loads(request['Payload'])['run_id']
        self.payload = {'errorType': self.error_type, 'errorMessage': self.message.format(run=run_id)}
        return super().invoke(**request)


def _may_have_started(body: dict[str, Any], run_id: str) -> bool:
    """A 503 that names the run, beside its message and in it, and never says to start it again."""
    return body.get('run_id') == run_id and run_id in body['error'] and 'start it again' not in body['error'] \
        and 'start the run again' not in body['error']


@pytest.mark.parametrize(('error_type', 'message'), [
    # Written, then failed (a failure after the write, a launch under way included): its words, naming the run.
    ('StartFailed', ('run {run} was started, but its coordinator could not be launched: open its run monitor and '
                     'resume it')),
    # Failed, and whether it was written could not be read back.
    ('StartUncertain', 'run {run} may have been started: open the run monitor before you start another'),
    # A failure of the function's own kind (a timeout, a crash) says nothing of the write.
    ('Sandbox.Timedout', ''),
    ('ClientError', 'table down'),
])
def test_a_start_that_wrote_or_may_have_written_its_run_is_503_naming_it(
        lambda_context: Any, start: tuple[Start, str], monkeypatch: pytest.MonkeyPatch, error_type: str,
        message: str) -> None:
    _, workflow_id = start
    failing = _FailsNamingTheRun(error_type, message)
    monkeypatch.setattr(agents_handler, '_start_client', lambda: failing)
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id))
    assert (status, _may_have_started(body, _sent(failing)['run_id'])) == (503, True)


class _Unreachable:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def invoke(self, **_request: Any) -> dict[str, Any]:
        raise self.error


@pytest.mark.parametrize('error', [
    ClientError({'Error': {'Code': 'TooManyRequestsException', 'Message': 'slow down'}}, 'Invoke'),
    EndpointConnectionError(endpoint_url='https://lambda.example'),
    ConnectTimeoutError(endpoint_url='https://lambda.example'),
], ids=['refused by the service', 'never connected', 'connect timeout'])
def test_a_start_function_never_reached_is_503_start_it_again(lambda_context: Any, start: tuple[Start, str],
                                                               monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    _, workflow_id = start
    monkeypatch.setattr(agents_handler, '_start_client', lambda: _Unreachable(error))
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id))
    assert (status, 'start the run again' in body['error'], 'run_id' in body) == (503, True, False)


class _Dropped(_Unreachable):
    """A call that reached the function and then lost its answer: the request's run id is kept for the test."""

    def __init__(self, error: Exception) -> None:
        super().__init__(error)
        self.run_id = ''

    def invoke(self, **request: Any) -> dict[str, Any]:
        self.run_id = json.loads(request['Payload'])['run_id']
        raise self.error


@pytest.mark.parametrize('error', [
    ReadTimeoutError(endpoint_url='https://lambda.example'),
    ConnectionClosedError(endpoint_url='https://lambda.example'),
], ids=['read timeout', 'dropped connection'])
def test_a_start_whose_answer_is_lost_is_503_naming_the_run(lambda_context: Any, start: tuple[Start, str],
                                                            monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    _, workflow_id = start
    dropped = _Dropped(error)
    monkeypatch.setattr(agents_handler, '_start_client', lambda: dropped)
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id))
    assert (status, _may_have_started(body, dropped.run_id)) == (503, True)


class _Unreadable:
    """An invoke that went through, whose answer cannot be read (``read`` fails) or is not a JSON object."""

    def __init__(self, payload: bytes | None, function_error: str = '') -> None:
        self.payload, self.function_error, self.run_id = payload, function_error, ''

    def read(self) -> bytes:
        if self.payload is None:
            raise ReadTimeoutError(endpoint_url='https://lambda.example')
        return self.payload

    def invoke(self, **request: Any) -> dict[str, Any]:
        self.run_id = json.loads(request['Payload'])['run_id']
        answer: dict[str, Any] = {'StatusCode': 200, 'Payload': self}
        if self.function_error:
            answer['FunctionError'] = self.function_error
        return answer


@pytest.mark.parametrize(('payload', 'function_error'), [
    (None, ''), (b'<html>not json</html>', ''), (b'[1, 2]', ''), (b'"active"', ''), (b'not json', 'Unhandled'),
], ids=['read fails', 'not json', 'a list', 'a string', 'a failure whose answer is not json'])
def test_an_answer_that_cannot_be_read_is_503_naming_the_run(lambda_context: Any, start: tuple[Start, str],
                                                             monkeypatch: pytest.MonkeyPatch, payload: bytes | None,
                                                             function_error: str) -> None:
    _, workflow_id = start
    unreadable = _Unreadable(payload, function_error)
    monkeypatch.setattr(agents_handler, '_start_client', lambda: unreadable)
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id))
    assert (status, _may_have_started(body, unreadable.run_id)) == (503, True)


def test_an_answer_for_another_run_is_503_naming_the_run(lambda_context: Any, start: tuple[Start, str],
                                                         monkeypatch: pytest.MonkeyPatch) -> None:
    _, workflow_id = start
    other = LambdaClient({'run_id': 'X', 'status': 'active'})
    monkeypatch.setattr(agents_handler, '_start_client', lambda: other)
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id))
    run_id = json.loads(other.requests[0]['Payload'])['run_id']
    assert (status, _may_have_started(body, run_id)) == (503, True)


def test_the_start_client_waits_under_api_gateways_limit_and_never_retries() -> None:
    config = agents_handler._start_client().meta.config
    assert (config.read_timeout, config.retries['total_max_attempts']) == (
        eng_runs.START_READ_TIMEOUT_SECONDS, 1)
    assert eng_runs.START_READ_TIMEOUT_SECONDS < 29


# --- (8.00.00) a review run: a flow that reviews a pull request names it in place of the commit -------------------

#: A flow that reviews a pull request: its inputs take a pull_request_ref (the PR review flow's own).
REVIEW_INPUTS = {'pull_request': {'type': eng_runs.PULL_REQUEST_INPUT, 'required': True}}


def review_flow(lambda_context: Any, **definition: Any) -> str:
    """A saved flow that reviews a pull request (``REVIEW_INPUTS``; ``definition`` adds to bug_fix's); its id."""
    body = {'definition': {**bug_fix(), **definition, 'inputs': REVIEW_INPUTS}}
    status, answer = _call(lambda_context, 'POST', '/workflows', body=body)
    assert status == 201, answer
    return str(answer['workflow']['workflow_id'])


def _review_body(workflow_id: str, **change: Any) -> dict[str, Any]:
    body = _body(workflow_id, pull_request=7, **change)
    del body['commit']
    return body


@pytest.mark.parametrize(('connection', 'host'), [('conn-1', 'github'), ('lab-shop', 'gitlab')])
def test_a_review_run_sends_its_pull_request_and_the_connections_host_and_no_commit(
        lambda_context: Any, start: tuple[Start, str], connection: str, host: str) -> None:
    client, _ = start
    workflow_id = review_flow(lambda_context)
    status, body = _call(lambda_context, 'POST', PATH, body=_review_body(workflow_id, connection=connection))
    assert status == 202, body
    sent = _sent(client)
    # (the start function reads it through the broker, open or refused, and runs on its head: the commit is its)
    assert (sent['pull_request'], sent['host'], sent['commit'], 'issue' in sent) == (7, host, '', False)


@pytest.mark.parametrize('change', [
    {'pull_request': 0}, {'pull_request': '7'}, {'pull_request': True}, {'pull_request': 1.5},
    {'pull_request': None}, {'pull_request': 2_147_483_648},
    {'commit': COMMIT},                    # a review runs on its pull request's head: no commit beside it
    {'issue': 12},                         # a review starts from its pull request alone
], ids=['zero', 'text', 'bool', 'fraction', 'null', 'too large', 'with a commit', 'with an issue'])
def test_a_review_runs_pull_request_off_its_rule_is_400_and_nothing_is_started(
        lambda_context: Any, start: tuple[Start, str], change: dict[str, Any]) -> None:
    client, _ = start
    workflow_id = review_flow(lambda_context)
    status, _ = _call(lambda_context, 'POST', PATH, body={**_review_body(workflow_id), **change})
    assert (status, client.requests) == (400, [])


def test_a_flow_that_reviews_a_pull_request_needs_one_and_another_flow_takes_none(
        lambda_context: Any, start: tuple[Start, str]) -> None:
    client, commit_flow = start
    pr_flow = review_flow(lambda_context)
    status, body = _call(lambda_context, 'POST', PATH, body=_body(pr_flow))
    assert (status, 'this flow reviews a pull request' in body['error'], client.requests) == (400, True, [])
    status, body = _call(lambda_context, 'POST', PATH, body=_review_body(commit_flow))
    assert (status, 'pull_request is for a flow that reviews' in body['error'], client.requests) == (400, True, [])


def test_a_pull_request_the_start_finds_closed_or_missing_is_409_in_its_words(lambda_context: Any,
                                                                             start: tuple[Start, str]) -> None:
    client, _ = start
    workflow_id = review_flow(lambda_context)
    message = 'pull request #7 of example-org/shop is merged: only an open one is reviewed'
    client.payload, client.function_error = {'errorType': 'RuntimeRefused', 'errorMessage': message}, 'Unhandled'
    status, body = _call(lambda_context, 'POST', PATH, body=_review_body(workflow_id))
    assert (status, body['error']) == (409, message)


@pytest.mark.parametrize('caller', [USER, DELEGATED_ADMIN], ids=['a user', 'a delegated admin'])
def test_only_an_admin_acting_for_themselves_starts_a_review(lambda_context: Any, start: tuple[Start, str],
                                                             caller: dict[str, str]) -> None:
    client, _ = start
    workflow_id = review_flow(lambda_context)
    status, _ = _call(lambda_context, 'POST', PATH, body=_review_body(workflow_id), claims=caller)
    assert (status, client.requests) == (403, [])


def test_an_engineering_agent_never_starts_a_flow_that_reviews_a_pull_request() -> None:
    flow = eng_runs.StoredFlow(50.0, '{}', 1, reviews=True)
    plan = eng_runs.StartPlan(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0GH', workflow_id='wf_0123456789ab', flow=flow,
                              connection_id='conn-1', connection={'repository': 'example-org/shop'},
                              language='python', goal='Review it', actor='admin-sub')
    with pytest.raises(ConflictError, match='starts from Start a run'):
        eng_runs.start_request(plan)
    assert eng_runs.reviews_pull_request({'inputs': REVIEW_INPUTS})
    assert not eng_runs.reviews_pull_request({'inputs': {'issue': {'type': 'issue_ref'}}})
    assert not eng_runs.reviews_pull_request({})


def test_a_pr_review_flow_saved_before_its_input_starts_on_a_pull_request_never_on_a_commit(
        lambda_context: Any, start: tuple[Start, str]) -> None:
    # (8.00.00, shared/review_flows.py's rule pr_pages_review: the PR review flow as 7.47.00 saved it declares no
    # input; its map by pr_pages for the PR reviewer makes it a review flow, started on its pull request's head)
    client, _ = start
    definition = STORED_7_47['stored-pr-review']
    assert 'inputs' not in definition
    status, body = _call(lambda_context, 'POST', '/workflows', body={'definition': definition})
    assert status == 201, body
    workflow_id = str(body['workflow']['workflow_id'])
    status, body = _call(lambda_context, 'POST', PATH, body=_body(workflow_id))
    assert (status, 'this flow reviews a pull request' in body['error'], client.requests) == (400, True, [])
    status, body = _call(lambda_context, 'POST', PATH, body=_review_body(workflow_id))
    assert status == 202, body
    sent = _sent(client)
    assert (sent['pull_request'], sent['host'], sent['commit']) == (7, 'github', '')
    # (its stored flow reads as a review flow, so an engineering agent's start refuses it: start_request)
    assert eng_runs.stored_flow({'definition': json.dumps(definition), 'revision': 1}).reviews
