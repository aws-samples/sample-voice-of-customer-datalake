"""The write audit (shared/write_audit.py, D4, G136): one row per accepted write, in the request's workspace or the
deployment's table, never failing the write; moto-backed tables behind a Powertools resolver like every handler's."""
from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest
from aws_lambda_powertools.event_handler import APIGatewayRestResolver, Response
from aws_lambda_powertools.utilities.typing import LambdaContext
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import usage_meter, write_audit
from shared.test.moto_tables import create_pk_sk_table

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
ENV = {'PROJECTS_TABLE': 'projects', 'WORKSPACES_TABLE': 'workspaces', 'APP_VERSION': '8.0.0'}
PERSON = {'sub': 'u-1', 'email': 'a@example.com'}
READ = 'POST /projects/<project_id>/preview'


@pytest.fixture
def tables(monkeypatch):
    """voc-projects and voc-workspaces in moto, reached by their variables as the module reaches them."""
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    usage_meter.reset()
    with mock_aws():
        made = {name: create_pk_sk_table(name) for name in ('projects', 'workspaces')}
        monkeypatch.setattr(write_audit, '_table', lambda env: made[ENV[env]])
        yield made
    usage_meter.reset()


def _app(*, in_workspace: bool = False, admin_of=None) -> APIGatewayRestResolver:
    app = APIGatewayRestResolver()

    def resolve_scope() -> None:
        # What a route's workspace resolution does (shared/workspace.py resolve_workspace, request_workspace).
        usage_meter.attribute(WS if in_workspace else None)

    @app.put('/projects/<project_id>')
    def put_project(project_id: str):
        resolve_scope()
        return {'project_id': project_id, 'name': 'Secret plans'}

    @app.post('/projects/<project_id>/jobs')
    def start_job(project_id: str):
        resolve_scope()
        # As shared/assist_jobs.py ``accepted`` answers: the body already JSON text.
        return Response(status_code=202, content_type='application/json',
                        body=json.dumps({'success': bool(project_id), 'job_id': 'job_1', 'status': 'pending'}))

    @app.post('/review/<share_id>/comments')
    def review_comment(share_id: str):
        return {'ok': bool(share_id)}

    @app.put('/users/<username>')
    def put_user(username: str):
        return {'ok': bool(username)}

    @app.post('/projects/<project_id>/preview')
    def preview(project_id: str):
        return {'matched': len(project_id)}

    @app.get('/projects/<project_id>')
    def get_project(project_id: str):
        return {'project_id': project_id}

    @app.delete('/projects/<project_id>')
    def refused(project_id: str):
        return Response(status_code=409, content_type='application/json', body={'error': project_id})

    app.use(middlewares=[write_audit.middleware(tables={'/': 'PROJECTS_TABLE'}, reads=frozenset({READ}),
                                                admin_of=admin_of)])
    return app


def _call(app: APIGatewayRestResolver, method: str, path: str, claims: dict | None = PERSON,
          body: dict | None = None) -> dict:
    """``method path`` through ``app`` as ``claims``' caller (None: anonymous, as a public route's)."""
    authorizer = {} if claims is None else {'authorizer': {'claims': claims}}
    return app.resolve({'httpMethod': method, 'path': path, 'resource': path, 'headers': {}, 'multiValueHeaders': {},
                        'requestContext': authorizer, 'isBase64Encoded': False,
                        'body': json.dumps(body) if body else None}, LambdaContext())


def _rows(table: Any) -> list[dict[str, Any]]:
    return table.scan()['Items']


def test_a_deployment_write_is_one_row_a_day_in_its_table_with_actor_version_and_ids_only(tables):
    answer = _call(_app(), 'PUT', '/projects/p1', body={'name': 'Secret plans'})

    assert answer['statusCode'] == 200
    [row] = _rows(tables['projects'])
    assert row['pk'] == f"AUDIT#write#{row['at'][:10]}"
    assert row['sk'].startswith(row['at'])
    assert {key: row[key] for key in ('kind', 'operation', 'target', 'actor', 'version', 'status', 'scope')} == {
        'kind': 'write', 'operation': 'PUT /projects/<project_id>', 'target': {'project_id': 'p1'},
        'actor': {'sub': 'u-1', 'kind': 'user'}, 'version': '8.0.0', 'status': 200, 'scope': 'deployment'}
    assert 'Secret' not in json.dumps(row, default=str)
    assert 'a@example.com' not in json.dumps(row, default=str)
    assert _rows(tables['workspaces']) == []


def test_a_workspace_write_goes_to_the_workspaces_own_audit_and_never_to_the_deployments(tables):
    _call(_app(in_workspace=True), 'PUT', '/projects/p1')

    [row] = _rows(tables['workspaces'])
    assert (row['pk'], row['scope'], row['kind']) == (f'AUDIT#WS#{WS}', WS, 'write')
    assert _rows(tables['projects']) == []


def test_a_started_job_is_named_and_a_plan_step_names_its_plan(tables):
    claims = {'sub': 'u-3', 'voc:principal': 'plan:pl_0123456789ab'}
    assert _call(_app(), 'POST', '/projects/p1/jobs', claims=claims)['statusCode'] == 202

    [row] = _rows(tables['projects'])
    assert row['target'] == {'project_id': 'p1', 'job_id': 'job_1'}
    assert row['actor'] == {'sub': 'u-3', 'kind': 'plan', 'plan_id': 'pl_0123456789ab'}
    assert row['status'] == 202


@pytest.mark.parametrize(('method', 'path', 'claims'), [
    ('GET', '/projects/p1', PERSON),        # a read
    ('POST', '/projects/p1/preview', PERSON),  # one of the handler's read POSTs
    ('DELETE', '/projects/p1', PERSON),     # refused (409): nothing was written
    ('PUT', '/projects/p1', None),          # anonymous: names no one
])
def test_no_row_for_a_read_a_refusal_or_an_anonymous_call(tables, method, path, claims):
    _call(_app(), method, path, claims=claims)
    assert _rows(tables['projects']) == []
    assert _rows(tables['workspaces']) == []


def test_a_capability_in_the_path_is_never_kept(tables):
    _call(_app(), 'POST', '/review/sh_secretlink/comments')

    [row] = _rows(tables['projects'])
    assert row['target'] == {}
    assert 'sh_secretlink' not in json.dumps(row, default=str)
    assert row['scope'] == 'unattributed'


def test_a_route_argument_that_may_be_an_email_is_never_kept(tables):
    """(8.00.00, G139) A user pool username can be the person's address: the row keeps the operation alone."""
    _call(_app(), 'PUT', '/users/ana@example.com')

    [row] = _rows(tables['projects'])
    assert (row['operation'], row['target']) == ('PUT /users/<username>', {})
    assert 'ana@example.com' not in json.dumps(row, default=str)


def test_the_handler_decides_who_is_an_admin_when_it_takes_another_pools_tokens(tables):
    claims = {'sub': 'b-1', 'cognito:groups': '[admins]'}
    _call(_app(admin_of=lambda _event: False), 'PUT', '/projects/p1', claims=claims)
    _call(_app(), 'PUT', '/projects/p2', claims=claims)

    kinds = sorted((row['target']['project_id'], row['actor']['kind']) for row in _rows(tables['projects']))
    assert kinds == [('p1', 'user'), ('p2', 'admin')]


@pytest.mark.usefixtures('tables')
def test_a_row_that_cannot_be_written_never_fails_the_write_and_is_counted(monkeypatch):
    refusing = MagicMock()
    refusing.put_item.side_effect = ClientError({'Error': {'Code': 'AccessDeniedException', 'Message': 'x'}}, 'PutItem')
    monkeypatch.setattr(write_audit, '_table', lambda _env: refusing)
    counted = MagicMock()
    monkeypatch.setattr(write_audit.metrics, 'add_metric', counted)

    answer = _call(_app(), 'PUT', '/projects/p1')

    assert answer['statusCode'] == 200
    counted.assert_called_once_with(name='WriteAuditFailures', unit='Count', value=1)


def test_a_route_no_table_prefix_covers_is_counted_not_raised(monkeypatch):
    counted = MagicMock()
    monkeypatch.setattr(write_audit.metrics, 'add_metric', counted)
    usage_meter.reset()
    write_audit.record_write(operation='PUT /elsewhere', path='/elsewhere', route_args={}, body=None,
                             actor={'sub': 'u-1', 'kind': 'user'}, status=200, tables={'/projects': 'PROJECTS_TABLE'})
    counted.assert_called_once_with(name='WriteAuditFailures', unit='Count', value=1)


def test_the_longest_prefix_names_the_table():
    tables = {'/': 'A', '/feature-requests': 'B'}
    assert write_audit._table_env(tables, '/feature-requests/<request_id>') == 'B'
    assert write_audit._table_env(tables, '/feature-requests') == 'B'
    assert write_audit._table_env(tables, '/feature-requestsx') == 'A'
    assert write_audit._table_env(tables, '/participants') == 'A'


def test_a_row_without_a_release_says_unknown(monkeypatch):
    monkeypatch.delenv('APP_VERSION', raising=False)
    row = write_audit.write_row(operation='PUT /x', target={}, actor={'sub': 'u', 'kind': 'user'}, status=200,
                                scope='deployment', at='2026-12-27T10:00:00+00:00', version=write_audit._version())
    assert (row['version'], row['pk']) == ('unknown', 'AUDIT#write#2026-12-27')
