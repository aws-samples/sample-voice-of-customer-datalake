"""The AI model picks inside and outside a workspace (8.00.00, shared/model_picks.py; docs/multi-workspace.md,
"Per-workspace configuration": ``model`` is a workspace's, over the deployment's default).

In the cross-workspace suite's settings world: with ``X-Workspace-Id`` GET and PUT /settings/model read and write the
workspace's own ``WS#{ws}#SETTINGS#model`` row, any member reads, only the workspace's admins pick (the deployment's
``admins`` group grants nothing there); a surface on Automatic in a workspace runs the deployment's default, never the
deployment's per-surface picks; without the header the deployment's row and its ``admins``, as before. The model
check stays the deployment's admins' (the AWS account's, no workspace's).
"""
from __future__ import annotations

import boto3
import pytest
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY, BEA, WORLDS, WS_A, WS_B

from shared.model_config import surface_allowlist, surface_default

#: A's viewer, also in the deployment's `admins` group: the group grants nothing inside A.
VIC_ADMINS = {'sub': 'sub-vic', 'cognito:username': 'vic', 'cognito:groups': '[admins, users]'}
SURFACE = 'chat'
#: Three models of the surface's allowlist, none its built-in default (so Automatic never reads as one of them).
FIRST, SECOND, THIRD = sorted(set(surface_allowlist(SURFACE)) - {surface_default(SURFACE)})[:3]


@pytest.fixture
def world(lambda_context):
    with WORLDS['settings_handler.py'](lambda_context) as built:
        _table().put_item(Item={'pk': 'SETTINGS#model', 'sk': 'config', 'surfaces': {SURFACE: FIRST}})
        _table().put_item(Item={'pk': f'WS#{WS_B}#SETTINGS#model', 'sk': 'config', 'surfaces': {SURFACE: THIRD}})
        yield built


def _table():
    return boto3.resource('dynamodb', region_name='us-east-1').Table('aggregates')


def _row(ws: str | None) -> dict:
    pk = 'SETTINGS#model' if ws is None else f'WS#{ws}#SETTINGS#model'
    return _table().get_item(Key={'pk': pk, 'sk': 'config'}, ConsistentRead=True).get('Item') or {}


def _selected(body: dict) -> str | None:
    return next(row['selected'] for row in body['surfaces'] if row['key'] == SURFACE)


def _default_id(body: dict) -> str:
    return next(row['default_id'] for row in body['surfaces'] if row['key'] == SURFACE)


def test_the_workspaces_admin_picks_its_own_model_and_no_other_row_changes(world):
    deployment, other = _row(None), _row(WS_B)

    status, body = world.call('PUT', '/settings/model', ws=WS_A, caller=ADA_MEMBER_ONLY,
                              body={'surface': SURFACE, 'model_id': SECOND})

    assert status == 200, body
    assert _row(WS_A)['surfaces'] == {SURFACE: SECOND}
    assert _row(None) == deployment
    assert _row(WS_B) == other


def test_inside_a_workspace_every_member_reads_its_own_picks_never_the_deployments(world):
    world.call('PUT', '/settings/model', ws=WS_A, caller=ADA_MEMBER_ONLY, body={'surface': SURFACE, 'model_id': SECOND})

    for caller in (ADA_MEMBER_ONLY, VIC_ADMINS):
        status, body = world.call('GET', '/settings/model', ws=WS_A, caller=caller)
        assert status == 200, body
        assert _selected(body) == SECOND


def test_a_workspace_that_picked_nothing_runs_automatic_not_the_deployments_surface_pick(world):
    _, body = world.call('GET', '/settings/model', ws=WS_A, caller=ADA_MEMBER_ONLY)

    assert _selected(body) is None
    assert _default_id(body) != FIRST  # (the deployment's chat pick is the deployment's own)


def test_below_a_workspaces_picks_the_deployments_pick_for_all_surfaces_applies(world):
    _table().put_item(Item={'pk': 'SETTINGS#model', 'sk': 'config', 'model_id': SECOND})

    _, body = world.call('GET', '/settings/model', ws=WS_A, caller=ADA_MEMBER_ONLY)

    assert body['deployment_default'] == SECOND
    assert body['model_id'] is None  # (the workspace's own pick for all surfaces: none)


@pytest.mark.parametrize('caller', [VIC_ADMINS, {**VIC_ADMINS, 'cognito:groups': 'users'}])
def test_a_workspace_viewer_cannot_pick_even_in_the_deployments_admins_group(world, caller):
    status, _ = world.call('PUT', '/settings/model', ws=WS_A, caller=caller, body={'surface': SURFACE, 'model_id': SECOND})

    assert status == 403
    assert _row(WS_A) == {}


def test_a_member_of_another_workspace_gets_the_one_404(world):
    status, _ = world.call('PUT', '/settings/model', ws=WS_A, caller=BEA, body={'surface': SURFACE, 'model_id': SECOND})

    assert status == 404
    assert _row(WS_A) == {}


def test_without_the_header_the_deployments_picks_for_its_admins_as_before(world):
    _, before = world.call('GET', '/settings/model', ws=None, caller=ADA)
    status, _ = world.call('PUT', '/settings/model', ws=None, caller=ADA, body={'surface': SURFACE, 'model_id': SECOND})
    refused, _ = world.call('PUT', '/settings/model', ws=None, caller=ADA_MEMBER_ONLY,
                            body={'surface': SURFACE, 'model_id': THIRD})

    assert _selected(before) == FIRST
    assert (status, refused) == (200, 403)
    assert _row(None)['surfaces'] == {SURFACE: SECOND}
    assert _row(WS_A) == {}


def test_the_workspaces_admin_tests_a_model_and_its_viewer_is_refused(world):
    allowed, body = world.call('POST', '/settings/model/test', ws=WS_A, caller=ADA_MEMBER_ONLY, body={'model_id': SECOND})
    refused, _ = world.call('POST', '/settings/model/test', ws=WS_A, caller=VIC_ADMINS, body={'model_id': SECOND})

    assert (allowed, refused) == (200, 403), body


def test_the_model_check_stays_the_deployments_admins(world):
    status, _ = world.call('POST', '/settings/model/check', ws=WS_A, caller=ADA_MEMBER_ONLY)

    assert status == 403
