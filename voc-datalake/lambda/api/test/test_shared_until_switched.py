"""Since 8.00.00 the shared stores (the participants, a board request's Promote, the automations, the brief) are split
per workspace on every deployment: a write that names a workspace is never refused for sharing the deployment's data
(the old 400s ``shared_until_switched_on`` and ``shared_in_every_workspace`` are gone), whatever the projects' switch
says. Each write goes on to its own checks; a write that names no workspace acts on the deployment's rows as before.

Projects alone keep a refusal (they are not a shared store but the deployment's until its migration): with the
projects' switch off a project create naming a workspace other than default is refused on the server (400
``projects_in_deployment``, shared/project_request_scope.py ``refuse_project_create_elsewhere``)."""
from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from engagement_fixtures import ADMIN, engagement_world, event

from shared import project_request_scope
from shared.project_request_scope import (
    PROJECTS_IN_DEPLOYMENT,
    PROJECTS_IN_DEPLOYMENT_CODE,
    PROJECTS_IN_DEPLOYMENT_MOVED,
    refuse_project_create_elsewhere,
)
from shared.test import freeze_fixtures
from shared.workspace import WorkspaceContext, membership_of
from shared.ws_repo import scope_of

freeze = freeze_fixtures.freeze

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: The codes of the sharing refusal before 8.00.00: no answer may carry one any more.
SHARING_CODES = frozenset({'shared_until_switched_on', 'shared_in_every_workspace'})


def _resolved(slug: str | None):
    """``request_workspace`` as it answers a request naming a workspace of ``slug`` (None: naming none)."""
    return patch.object(project_request_scope, 'request_workspace',
                        return_value=None if slug is None else SimpleNamespace(slug=slug, ws=WS))


def _not_refused_for_sharing(answer: object) -> bool:
    return not (isinstance(answer, dict) and answer.get('code') in SHARING_CODES)


def test_the_sharing_refusal_and_its_rule_are_gone():
    for name in ('SHARED_STORES_SPLIT', 'shared_refused', 'is_moved_default', 'SHARED_UNTIL_SWITCHED',
                 'SHARED_IN_EVERY_WORKSPACE', 'SHARED_UNTIL_SWITCHED_CODE', 'SHARED_IN_EVERY_WORKSPACE_CODE',
                 'refuse_deployment_write_in_workspace'):
        assert not hasattr(project_request_scope, name), name


def _engagement(lambda_context, method: str, path: str, body: object, slug: str | None) -> tuple[int, object]:
    import engagement_handler
    request = event(method, path, claims=ADMIN, body=body)
    if slug is not None:
        request['headers']['X-Workspace-Id'] = WS
    with _resolved(slug):
        response = engagement_handler.lambda_handler(request, lambda_context)
    return response['statusCode'], json.loads(response['body']) if response.get('body') else None


#: The writes the sharing refusal once stopped, by case id: (method, path, body).
ENGAGEMENT_WRITES: dict[str, tuple[str, str, dict]] = {
    'new-list': ('POST', '/participants/lists', {'name': 'Beta testers'}),
    'promote': ('POST', '/feature-requests/fr_0123456789abcdef/promote', {'project_id': 'p1'}),
    'list-members': ('POST', '/participants/lists/lst_0123456789abcdef/members', {'emails': ['pat@example.com']}),
    'new-person': ('POST', '/participants/people', {'email': 'pat@example.com'}),
    'project-participants': ('POST', '/participants/projects/p1', {'emails': ['pat@example.com']}),
}


@pytest.mark.parametrize('switch', [False, True], ids=['switch-off', 'switch-on'])
@pytest.mark.parametrize('slug', ['acme', 'default'])
@pytest.mark.parametrize('case', list(ENGAGEMENT_WRITES))
def test_no_engagement_write_naming_a_workspace_is_refused_for_sharing(lambda_context, case, slug, switch):
    # Whatever each route answers on its own (its role checks, a missing list), never the sharing refusal.
    with engagement_world(), patch.object(project_request_scope, 'RESOLVE', switch):
        _, answer = _engagement(lambda_context, *ENGAGEMENT_WRITES[case], slug)
    assert _not_refused_for_sharing(answer), answer


#: Each participants write's own answer outside a workspace with nothing seeded: the deployment's rows, as before.
OUTSIDE: dict[str, int] = {'new-list': 201, 'list-members': 404, 'new-person': 201, 'project-participants': 404}


@pytest.mark.parametrize('case', list(OUTSIDE))
def test_a_participants_write_naming_no_workspace_acts_on_the_deployments_rows(lambda_context, case):
    with engagement_world():
        status, answer = _engagement(lambda_context, *ENGAGEMENT_WRITES[case], None)
    assert status == OUTSIDE[case], answer


def _create_project(api_gateway_event, lambda_context, slug: str | None) -> tuple[int, dict]:
    import projects_handler
    request = api_gateway_event(method='POST', path='/projects', body={'name': 'Mine'},
                                claims={'sub': 'owner-sub', 'cognito:username': 'olivia'})
    if slug is not None:
        request['headers']['X-Workspace-Id'] = WS
    with _resolved(slug), patch.object(projects_handler, 'create_project', return_value={'project': {}}) as create:
        response = projects_handler.lambda_handler(request, lambda_context)
    return response['statusCode'], {'body': json.loads(response['body']), 'created': create.call_count}


def test_with_the_projects_switch_on_a_projects_create_in_a_workspace_goes_on(api_gateway_event, lambda_context):
    acme = WorkspaceContext(ws=WS, role='editor', name='Acme', slug='acme', platform_admin=False)
    in_acme = project_request_scope.ProjectScope(workspace=scope_of(acme), membership=membership_of(acme),
                                                 context=acme)
    with patch.object(project_request_scope, 'RESOLVE', True), \
            patch.object(project_request_scope, 'project_scope', return_value=in_acme):
        status, seen = _create_project(api_gateway_event, lambda_context, 'acme')
    assert _not_refused_for_sharing(seen['body']), seen
    assert (status, seen['created']) == (200, 1)


@pytest.mark.parametrize('slug', ['default', None], ids=['default', 'no-workspace'])
def test_with_the_switch_off_a_projects_create_from_default_or_outside_goes_on(api_gateway_event, lambda_context,
                                                                              freeze, slug):
    freeze(False)
    status, seen = _create_project(api_gateway_event, lambda_context, slug)
    assert (status, seen['created']) == (200, 1)


def test_with_the_switch_off_a_projects_create_from_another_workspace_is_refused_on_the_server(
        api_gateway_event, lambda_context, freeze):
    """It would land in the deployment's rows (tenets 3 and 4: never only in the web app); nothing is created."""
    freeze(False)
    status, seen = _create_project(api_gateway_event, lambda_context, 'acme')
    assert (status, seen['body']['error'], seen['body']['code'], seen['created']) == (
        400, PROJECTS_IN_DEPLOYMENT, PROJECTS_IN_DEPLOYMENT_CODE, 0)
    assert _not_refused_for_sharing(seen['body'])


class TestTheProjectsRefusal:
    """``refuse_project_create_elsewhere`` itself: projects only, with the switch off only."""

    def test_with_the_switch_on_nothing_is_resolved_or_refused(self):
        with patch.object(project_request_scope, 'RESOLVE', True), _resolved('acme') as resolver:
            assert refuse_project_create_elsewhere({'headers': {'X-Workspace-Id': WS}}) is None
        resolver.assert_not_called()

    def test_naming_no_workspace_goes_on(self, freeze):
        reads = freeze(False)
        with _resolved(None):
            assert refuse_project_create_elsewhere({'headers': {}}) is None
        assert reads.count == 0

    def test_another_workspace_is_refused_without_reading_the_move(self, freeze):
        reads = freeze(False, mark=WS)
        with _resolved('acme'), pytest.raises(project_request_scope.ValidationError) as refused:
            refuse_project_create_elsewhere({'headers': {'X-Workspace-Id': WS}})
        assert (str(refused.value), refused.value.code) == (PROJECTS_IN_DEPLOYMENT, PROJECTS_IN_DEPLOYMENT_CODE)
        assert reads.count == 0

    def test_default_goes_on_before_the_move(self, freeze):
        freeze(False)
        with _resolved('default'):
            assert refuse_project_create_elsewhere({'headers': {'X-Workspace-Id': WS}}) is None

    def test_default_is_refused_once_moved_with_the_switch_still_off(self, freeze):
        freeze(False, mark=WS)
        with _resolved('default'), pytest.raises(project_request_scope.ValidationError) as refused:
            refuse_project_create_elsewhere({'headers': {'X-Workspace-Id': WS}})
        assert (str(refused.value), refused.value.code) == (PROJECTS_IN_DEPLOYMENT_MOVED, PROJECTS_IN_DEPLOYMENT_CODE)

    def test_default_answers_the_retryable_503_when_the_move_cannot_be_told(self, freeze):
        from botocore.exceptions import ClientError

        from shared.deployment_freeze import DeploymentMoving
        freeze(False, mark=ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem'))
        with _resolved('default'), pytest.raises(DeploymentMoving):
            refuse_project_create_elsewhere({'headers': {'X-Workspace-Id': WS}})
