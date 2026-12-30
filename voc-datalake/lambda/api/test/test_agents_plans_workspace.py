"""/agents/plans* per workspace (8.00.00, api/agents_handler.py ``_plan_scope``, shared/plans_store.py ``in_scope``).

A plan is listed, read, cancelled, hidden and its paused step decided only in the scope it was approved in: the
workspace its approval named (``X-Workspace-Id``), or the deployment's. Naming another workspace, or none, finds no
plan (404, nothing changed); a workspace's admin administers its plans, the deployment's ``admins`` group grants
nothing there. A request naming no workspace keeps the deployment's plans as before."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from agents_handler_fixtures import ADMIN, USER, api, call
from test_agents_plans_routes import SEEN, _pause

from shared import agents_store, request_workspace
from shared import plans_store as ps
from shared.test.plan_fixture_plans import fixture_plan
from shared.workspace import MembershipCache

WS_A = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_B = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
IN_A, IN_B = {'X-Workspace-Id': WS_A}, {'X-Workspace-Id': WS_B}
#: A's admin, in no deployment group.
WENDY = {'sub': 'sub-wendy', 'cognito:username': 'wendy'}


@pytest.fixture
def env():
    with api() as made, patch.object(request_workspace, '_MEMBERSHIPS', MembershipCache()):
        made.add_member(WS_A, USER['sub'], role='editor')
        made.add_member(WS_B, USER['sub'], role='editor')
        made.add_member(WS_A, WENDY['sub'], role='admin')
        made.add_member(WS_A, ADMIN['sub'], role='viewer')
        yield made


def _approved(lambda_context: Any, headers: dict | None = None) -> str:
    status, body = call(lambda_context, 'POST', '/agents/plans', claims=USER, body={'plan': fixture_plan()},
                        headers=headers or {})
    assert status == 202, body
    return body['plan_id']


def _listed(lambda_context: Any, headers: dict | None = None, claims: dict = USER) -> list[str]:
    status, body = call(lambda_context, 'GET', '/agents/plans', claims=claims, headers=headers or {})
    assert status == 200, body
    return [row['plan_id'] for row in body['plans']]


def _get(lambda_context: Any, plan_id: str, headers: dict | None = None, claims: dict = USER) -> int:
    return call(lambda_context, 'GET', f'/agents/plans/{plan_id}', claims=claims, headers=headers or {})[0]


@pytest.mark.usefixtures('env')
def test_a_plan_approved_in_a_workspace_is_listed_and_read_only_there(lambda_context):
    in_a = _approved(lambda_context, IN_A)
    deployment = _approved(lambda_context)
    assert _listed(lambda_context, IN_A) == [in_a]
    assert _listed(lambda_context, IN_B) == []
    assert _listed(lambda_context) == [deployment]
    assert (_get(lambda_context, in_a, IN_A), _get(lambda_context, in_a, IN_B), _get(lambda_context, in_a)) == (
        200, 404, 404)
    assert (_get(lambda_context, deployment), _get(lambda_context, deployment, IN_A)) == (200, 404)


@pytest.mark.parametrize(('method', 'tail'), [('POST', '/cancel'), ('DELETE', '')], ids=['cancel', 'hide'])
@pytest.mark.parametrize('headers', [IN_B, {}], ids=['another-workspace', 'no-workspace'])
def test_another_scope_cannot_cancel_or_hide_the_plan(env, lambda_context, method, tail, headers):
    plan_id = _approved(lambda_context, IN_A)
    before = ps.get_meta(env.agents, plan_id)
    assert call(lambda_context, method, f'/agents/plans/{plan_id}{tail}', claims=USER, headers=headers)[0] == 404
    assert ps.get_meta(env.agents, plan_id) == before


@pytest.mark.usefixtures('env')
def test_the_approver_cancels_it_in_its_workspace(lambda_context):
    plan_id = _approved(lambda_context, IN_A)
    status, body = call(lambda_context, 'POST', f'/agents/plans/{plan_id}/cancel', claims=USER, headers=IN_A)
    assert (status, body['plan']['status']) == (200, ps.PLAN_CANCELLED)


def test_its_paused_step_is_decided_only_in_its_workspace(env, lambda_context):
    plan_id = _approved(lambda_context, IN_A)
    _pause(env, plan_id)
    path = f'/agents/plans/{plan_id}/steps/s1/approve'
    for elsewhere in (IN_B, {}):
        assert call(lambda_context, 'POST', path, claims=USER, headers=elsewhere, body={'fingerprint': SEEN})[0] == 404
    assert (ps.get_step(env.agents, plan_id, 's1') or {}).get('status') == ps.STEP_NEEDS_APPROVAL
    status, _body = call(lambda_context, 'POST', path, claims=USER, headers=IN_A, body={'fingerprint': SEEN})
    assert status == 200


@pytest.mark.usefixtures('env')
def test_the_workspaces_admin_reads_and_cancels_a_members_plan_the_deployments_admins_do_not(lambda_context):
    """Wendy (A's admin, no deployment group) administers A's plans; Alice (the deployment's admins group, A's viewer)
    finds no plan of another person in A, nor A's plan without the header."""
    plan_id = _approved(lambda_context, IN_A)
    assert (_get(lambda_context, plan_id, IN_A, ADMIN), _get(lambda_context, plan_id, {}, ADMIN)) == (404, 404)
    assert _get(lambda_context, plan_id, IN_A, WENDY) == 200
    assert call(lambda_context, 'POST', f'/agents/plans/{plan_id}/cancel', claims=WENDY, headers=IN_A)[0] == 200


@pytest.mark.usefixtures('env')
def test_a_non_member_naming_the_workspace_gets_the_one_404(lambda_context):
    plan_id = _approved(lambda_context, IN_A)
    other = {'sub': 'sub-nobody', 'cognito:username': 'nobody'}
    status, body = call(lambda_context, 'GET', '/agents/plans', claims=other, headers=IN_A)
    assert (status, body['error']) == (404, 'Workspace not found')
    assert _get(lambda_context, plan_id, IN_A, other) == 404


def test_the_listing_reads_past_other_scopes_plans_to_its_own(env):
    """The caller index holds a person's plans of every scope: B's newer plans never crowd out A's."""
    now = agents_store.utc_now()
    approver = ps.Approver(sub=USER['sub'], username='bob')
    mine = ps.create_plan(env.agents, fixture_plan(), approver=approver, conversation_id=None, now=now,
                          approval_workspace=WS_A)['plan_id']
    for _ in range(ps.MAX_LIST_LIMIT + 5):  # newer, and none of A's
        meta = ps.create_plan(env.agents, fixture_plan(), approver=approver, conversation_id=None, now=now,
                              approval_workspace=WS_B)
        ps.cancel_plan(env.agents, meta['plan_id'], now=now)  # frees its slot
    assert ps.list_plans(env.agents, USER['sub'], limit=5, approval_workspace=WS_A) == [
        ps.get_meta(env.agents, mine)]


def test_in_scope_tells_a_plans_scope():
    assert ps.in_scope({'workspace_id': WS_A}, WS_A) is True
    assert ps.in_scope({'workspace_id': WS_A}, WS_B) is False
    assert ps.in_scope({'workspace_id': WS_A}, None) is False
    assert ps.in_scope({}, None) is True
    assert ps.in_scope({}, WS_A) is False
    assert ps.in_scope(None, None) is False


def test_a_workspace_admin_demoted_a_moment_ago_cancels_no_members_plan(env, lambda_context):
    """(the PR #606 review) A plan's write reads the role from the table: Wendy's admin role, cached by her read a
    moment ago, no longer lets her cancel Bob's plan once she is a viewer."""
    plan_id = _approved(lambda_context, IN_A)
    assert _get(lambda_context, plan_id, IN_A, WENDY) == 200  # her role is now in the warm membership cache
    env.add_member(WS_A, WENDY['sub'], role='viewer')
    assert call(lambda_context, 'POST', f'/agents/plans/{plan_id}/cancel', claims=WENDY, headers=IN_A)[0] == 404
