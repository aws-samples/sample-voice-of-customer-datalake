"""The deployment writes refused from a workspace other than default before the flip (the owner's item A, the second
commit): a project's create, a feature request's Promote, a new list, adding people (a list's members, a new person)
and linking participants to a project. Each would land in the deployment's shared rows (shared/project_request_scope.py
``RESOLVE`` off), so from such a workspace each answers one 400 that says why, before anything is read or written. In
default, outside a workspace, or after the flip, each goes on as before. The create agent's refusal is the web app's
(its calls carry no workspace header until 3g3-ui-agents)."""
from __future__ import annotations

import copy
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from engagement_fixtures import ADMIN, engagement_world, event

from shared import project_request_scope
from shared.exceptions import ValidationError
from shared.project_request_scope import (
    SHARED_UNTIL_SWITCHED,
    SHARED_UNTIL_SWITCHED_CODE,
    refuse_deployment_write_in_workspace,
)

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
REFUSED = (400, {'success': False, 'error': SHARED_UNTIL_SWITCHED, 'code': SHARED_UNTIL_SWITCHED_CODE})


def _resolved(slug: str | None):
    """``request_workspace`` as it answers a request naming a workspace of ``slug`` (None: naming none)."""
    return patch.object(project_request_scope, 'request_workspace',
                        return_value=None if slug is None else SimpleNamespace(slug=slug, ws=WS))


class TestTheRefusal:
    def test_a_workspace_other_than_default_is_refused_before_the_flip(self):
        with _resolved('acme'), pytest.raises(ValidationError) as raised:
            refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': WS}})
        assert (str(raised.value), raised.value.code) == (SHARED_UNTIL_SWITCHED, SHARED_UNTIL_SWITCHED_CODE)

    @pytest.mark.parametrize('slug', ['default', None], ids=['default', 'no-workspace'])
    def test_default_and_no_workspace_go_on(self, slug):
        with _resolved(slug):
            assert refuse_deployment_write_in_workspace({'headers': {}}) is None

    @pytest.mark.parametrize('slug', ['default', None], ids=['default', 'no-workspace'])
    def test_letting_a_write_go_on_changes_nothing_in_the_request(self, slug):
        # It only refuses: the event the route goes on with is the one it was given (no scope put anywhere).
        request = {'headers': {'X-Workspace-Id': WS}, 'requestContext': {'authorizer': {'claims': {'sub': 's'}}}}
        before = copy.deepcopy(request)
        with _resolved(slug):
            refuse_deployment_write_in_workspace(request)
        assert request == before

    def test_after_the_flip_nothing_is_refused_or_resolved(self):
        with patch.object(project_request_scope, 'RESOLVE', True), _resolved('acme') as resolve:
            assert refuse_deployment_write_in_workspace({'headers': {'X-Workspace-Id': WS}}) is None
        resolve.assert_not_called()

    def test_the_message_says_why_and_where_to_go(self):
        assert SHARED_UNTIL_SWITCHED.startswith(
            'Projects, people and agents are shared across the deployment until workspaces are switched on: do this')
        assert SHARED_UNTIL_SWITCHED.endswith('.')


def _engagement(lambda_context, method: str, path: str, body: object, slug: str | None) -> tuple[int, object]:
    import engagement_handler
    request = event(method, path, claims=ADMIN, body=body)
    if slug is not None:
        request['headers']['X-Workspace-Id'] = WS
    with _resolved(slug):
        response = engagement_handler.lambda_handler(request, lambda_context)
    return response['statusCode'], json.loads(response['body']) if response.get('body') else None


ENGAGEMENT_WRITES = [
    ('POST', '/participants/lists', {'name': 'Beta testers'}),
    ('POST', '/feature-requests/fr_0123456789abcdef/promote', {'project_id': 'p1'}),
    ('POST', '/participants/lists/lst_0123456789abcdef/members', {'emails': ['pat@example.com']}),
    ('POST', '/participants/people', {'email': 'pat@example.com'}),
    ('POST', '/participants/projects/p1', {'emails': ['pat@example.com']}),
]


@pytest.mark.parametrize(('method', 'path', 'body'), ENGAGEMENT_WRITES,
                         ids=['new-list', 'promote', 'list-members', 'new-person', 'project-participants'])
def test_each_engagement_write_is_refused_from_a_workspace_other_than_default(lambda_context, method, path, body):
    with engagement_world() as world:
        before = world.participants.scan()['Items']
        assert _engagement(lambda_context, method, path, body, 'acme') == REFUSED
        # Nothing written.
        assert world.participants.scan()['Items'] == before


#: Each write's own answer from default with nothing seeded: it went on past the refusal to its own checks.
GOES_ON = {'new-list': 201, 'promote': 404, 'list-members': 404, 'new-person': 201, 'project-participants': 404}


@pytest.mark.parametrize(('case', 'method', 'path', 'body'),
                         [(case, *write) for case, write in zip(GOES_ON, ENGAGEMENT_WRITES, strict=True)],
                         ids=list(GOES_ON))
def test_each_engagement_write_from_default_goes_on_to_its_own_checks(lambda_context, case, method, path, body):
    with engagement_world():
        status, answer = _engagement(lambda_context, method, path, body, 'default')
    assert not (isinstance(answer, dict) and answer.get('code') == SHARED_UNTIL_SWITCHED_CODE), answer
    assert status == GOES_ON[case], answer


def _create_project(api_gateway_event, lambda_context, slug: str | None) -> tuple[int, dict]:
    import projects_handler
    request = api_gateway_event(method='POST', path='/projects', body={'name': 'Mine'},
                                claims={'sub': 'owner-sub', 'cognito:username': 'olivia'})
    if slug is not None:
        request['headers']['X-Workspace-Id'] = WS
    with _resolved(slug), patch.object(projects_handler, 'create_project', return_value={'project': {}}) as create:
        response = projects_handler.lambda_handler(request, lambda_context)
    return response['statusCode'], {'body': json.loads(response['body']), 'created': create.call_count}


def test_a_projects_create_is_refused_from_a_workspace_other_than_default(api_gateway_event, lambda_context):
    status, seen = _create_project(api_gateway_event, lambda_context, 'acme')
    assert ((status, seen['body']), seen['created']) == (REFUSED, 0)


@pytest.mark.parametrize('slug', ['default', None], ids=['default', 'no-workspace'])
def test_a_projects_create_from_default_or_outside_goes_on(api_gateway_event, lambda_context, slug):
    status, seen = _create_project(api_gateway_event, lambda_context, slug)
    assert (status, seen['created']) == (200, 1)
