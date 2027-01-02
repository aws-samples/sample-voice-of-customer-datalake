"""The windows' route and the Sources settings route on the platform's row (7.133.00, projects 3h-M0c).

``GET``/``PUT /settings/retention-windows`` (shared/retention_windows_routes.py) read and write ``PLATFORM#retention``
for the deployment's admins, never in a workspace and never through a delegated caller, and (8.00.00, review
retention-06 #1) a change, once the deployment has any workspace, for a live platform admin only; an absent row
answers 503 by name; a change waits for the upgrade step's strip. ``GET /settings/sources`` answers no window, ``PUT`` refuses one
in a profile and, until the strip, keeps each stored window on its profile for the older code. In the cross-workspace
suite's settings world (cross_workspace_worlds.py); made-up names only.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import boto3
import pytest
from botocore.exceptions import ClientError
from cross_workspace_worlds import ADA, ADA_MEMBER_ONLY, WORLDS, WS_A

from shared import retention_windows_routes
from shared.project_access import ACTING_SUBJECT_CLAIM, DELEGATED_SUBJECT_PREFIX
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED, STATE_WRITTEN
from shared.source_profiles import SOURCES_SETTINGS_KEY

ROUTE = '/settings/retention-windows'
WINDOW = {'id': 'webscraper', 'retention_days': 90, 'retention_legal_basis': 'Contract clause 4'}
#: An MCP token acting for the deployment's admin (shared/project_access.py: a delegated credential).
DELEGATED = {**ADA, 'sub': f'{DELEGATED_SUBJECT_PREFIX}token-1', ACTING_SUBJECT_CLAIM: ADA['sub']}
#: Ada as a platform admin too: her token's group (the live one is the Cognito double's, ``_live_platform_admin``).
PLATFORM_ADA = {**ADA, 'cognito:groups': '[admins, platform-admins, users]'}


@pytest.fixture
def world(lambda_context):
    with WORLDS['settings_handler.py'](lambda_context) as built:
        yield built


def _table() -> Any:
    return boto3.resource('dynamodb', region_name='us-east-1').Table('aggregates')


def _platform(*windows: dict[str, Any], state: str = STATE_STRIPPED) -> None:
    _table().put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': list(windows), 'state': state,
                            'written_at': '2026-11-28T12:00:00+00:00'})


def _stored(key: dict[str, str]) -> dict[str, Any]:
    return _table().get_item(Key=key, ConsistentRead=True).get('Item') or {}


def _live_platform_admin(world) -> None:
    """The Cognito double says Ada is in ``platform-admins`` now (her account enabled, her sub)."""
    world.doubles['cognito'].admin_list_groups_for_user.return_value = {
        'Groups': [{'GroupName': 'admins'}, {'GroupName': 'platform-admins'}]}


def _no_workspace() -> None:
    """The platform's listing emptied: a deployment that has made no workspace yet."""
    workspaces = boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces')
    rows = workspaces.query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': 'WORKSPACES'})
    for row in rows['Items']:
        workspaces.delete_item(Key={'pk': row['pk'], 'sk': row['sk']})


def _profile(**fields: Any) -> dict[str, Any]:
    return {'id': 'webscraper', 'label': 'Reviews', 'pii': 'allow', **fields}


def test_the_windows_are_read_from_the_platform_row(world):
    _platform(WINDOW)
    status, body = world.call('GET', ROUTE, ws=None, caller=ADA)
    assert (status, body['windows']) == (200, [WINDOW])


def test_an_absent_row_answers_503_by_name(world):
    status, body = world.call('GET', ROUTE, ws=None, caller=ADA)
    assert status == 503
    assert '7.133.00 upgrade step has not run' in body['error']


def test_a_request_that_names_a_workspace_is_refused(world):
    _platform(WINDOW)
    status, body = world.call('GET', ROUTE, ws=WS_A, caller=ADA)
    assert status == 400
    assert "the platform's" in body['error']


def test_a_caller_outside_the_deployments_admins_is_refused(world):
    _platform(WINDOW)
    status, _body = world.call('GET', ROUTE, ws=None, caller=ADA_MEMBER_ONLY)
    assert status == 403


def test_a_save_writes_the_platform_row(world):
    _platform()
    _live_platform_admin(world)
    status, body = world.call('PUT', ROUTE, ws=None, caller=PLATFORM_ADA, body={'windows': [WINDOW]})
    assert (status, body['windows']) == (200, [WINDOW])
    assert _stored(RETENTION_DEFAULTS_KEY)['windows'] == [WINDOW]


def test_a_save_keeps_the_rows_state(world):
    _platform()
    _live_platform_admin(world)
    world.call('PUT', ROUTE, ws=None, caller=PLATFORM_ADA, body={'windows': [WINDOW]})
    assert _stored(RETENTION_DEFAULTS_KEY)['state'] == STATE_STRIPPED


class TestWhoMaySaveOnceAWorkspaceExists:
    """(8.00.00, review retention-06 #1) The windows decide what voc-retention deletes in every workspace."""

    def test_a_deployment_admin_who_is_no_platform_admin_is_refused_and_writes_nothing(self, world):
        _platform()
        status, body = world.call('PUT', ROUTE, ws=None, caller=ADA, body={'windows': [WINDOW]})
        assert (status, body['error']) == (403, 'Platform admin access required')
        assert _stored(RETENTION_DEFAULTS_KEY)['windows'] == []

    def test_a_revoked_platform_admin_is_refused_by_the_live_check(self, world):
        """The token still names the group; the live membership no longer does."""
        _platform()
        status, _body = world.call('PUT', ROUTE, ws=None, caller=PLATFORM_ADA, body={'windows': [WINDOW]})
        assert status == 403
        assert _stored(RETENTION_DEFAULTS_KEY)['windows'] == []

    def test_before_any_workspace_the_deployments_admins_still_save(self, world):
        _platform()
        _no_workspace()
        status, _body = world.call('PUT', ROUTE, ws=None, caller=ADA, body={'windows': [WINDOW]})
        assert status == 200
        assert _stored(RETENTION_DEFAULTS_KEY)['windows'] == [WINDOW]

    def test_the_read_stays_the_deployments_admins(self, world):
        _platform(WINDOW)
        status, _body = world.call('GET', ROUTE, ws=None, caller=ADA)
        assert status == 200

    def test_a_failed_listing_read_refuses_the_change(self, world, monkeypatch):
        _platform()
        _live_platform_admin(world)
        broken = MagicMock(name='workspaces')
        broken.query.side_effect = ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'x'}}, 'Query')
        monkeypatch.setattr(retention_windows_routes, 'get_workspaces_table', lambda: broken)
        status, body = world.call('PUT', ROUTE, ws=None, caller=PLATFORM_ADA, body={'windows': [WINDOW]})
        assert (status, body['error']) == (500, retention_windows_routes.CHECK_FAILED)
        assert _stored(RETENTION_DEFAULTS_KEY)['windows'] == []


def test_a_save_needs_a_basis_with_each_window(world):
    _platform()
    _live_platform_admin(world)
    status, body = world.call('PUT', ROUTE, ws=None, caller=PLATFORM_ADA,
                              body={'windows': [{**WINDOW, 'retention_legal_basis': ''}]})
    assert status == 400
    assert 'retention_legal_basis is required' in body['error']


def test_a_save_before_the_strip_is_refused_and_writes_nothing(world):
    _live_platform_admin(world)
    _platform(state=STATE_WRITTEN)
    status, _body = world.call('PUT', ROUTE, ws=None, caller=PLATFORM_ADA, body={'windows': [WINDOW]})
    assert status == 503
    assert _stored(RETENTION_DEFAULTS_KEY)['windows'] == []


def test_a_save_whose_row_left_stripped_after_the_read_is_refused_and_writes_nothing(world, monkeypatch):
    """The put's own condition: the row read ``stripped`` but holds ``written`` when the put lands."""
    _live_platform_admin(world)
    _platform(state=STATE_WRITTEN)
    read = {**RETENTION_DEFAULTS_KEY, 'windows': [], 'state': STATE_STRIPPED, 'written_at': '2026-11-28T12:00:00+00:00'}
    monkeypatch.setattr(retention_windows_routes, 'read_row', lambda _table: read)
    status, _body = world.call('PUT', ROUTE, ws=None, caller=PLATFORM_ADA, body={'windows': [WINDOW]})
    assert (status, _stored(RETENTION_DEFAULTS_KEY)['windows']) == (503, [])


def test_a_save_with_the_row_absent_is_refused_and_writes_nothing(world):
    _live_platform_admin(world)
    status, _body = world.call('PUT', ROUTE, ws=None, caller=PLATFORM_ADA, body={'windows': [WINDOW]})
    assert status == 503
    assert _stored(RETENTION_DEFAULTS_KEY) == {}


def test_a_delegated_caller_cannot_save(world):
    _platform()
    status, _body = world.call('PUT', ROUTE, ws=None, caller=DELEGATED, body={'windows': [WINDOW]})
    assert status == 403


def test_a_save_in_a_workspace_is_refused(world):
    _platform()
    status, _body = world.call('PUT', ROUTE, ws=WS_A, caller=ADA, body={'windows': [WINDOW]})
    assert status == 400


def test_the_deployments_profiles_answer_no_window(world):
    _table().put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': [_profile(retention_days=90,
                                                                          retention_legal_basis='Old copy')]})
    status, body = world.call('GET', '/settings/sources', ws=None, caller=ADA)
    assert status == 200
    assert 'retention_days' not in body['sources'][0]


def test_a_deployment_profile_that_sets_a_window_is_refused(world):
    _platform()
    status, body = world.call('PUT', '/settings/sources', ws=None, caller=ADA,
                              body={'sources': [_profile(retention_days=90, retention_legal_basis='Terms')]})
    assert status == 400
    assert 'PUT /settings/retention-windows' in body['error']


def test_a_profile_save_before_the_strip_keeps_the_stored_window(world):
    _platform(WINDOW, state=STATE_WRITTEN)
    _table().put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': [_profile(retention_days=90,
                                                                          retention_legal_basis='Contract clause 4')]})
    status, _body = world.call('PUT', '/settings/sources', ws=None, caller=ADA,
                               body={'sources': [_profile(label='Trail reviews')]})
    assert status == 200
    [stored] = _stored(SOURCES_SETTINGS_KEY)['sources']
    assert (stored['label'], stored['retention_days'], stored['retention_legal_basis']) == (
        'Trail reviews', 90, 'Contract clause 4')


def test_a_profile_save_after_the_strip_writes_no_window(world):
    _platform(WINDOW)
    _table().put_item(Item={**SOURCES_SETTINGS_KEY, 'sources': [_profile(retention_days=90,
                                                                          retention_legal_basis='Contract clause 4')]})
    world.call('PUT', '/settings/sources', ws=None, caller=ADA, body={'sources': [_profile(label='Trail reviews')]})
    [stored] = _stored(SOURCES_SETTINGS_KEY)['sources']
    assert 'retention_days' not in stored


def test_a_profile_save_answers_no_window(world):
    _platform()
    _status, body = world.call('PUT', '/settings/sources', ws=None, caller=ADA, body={'sources': [_profile()]})
    assert 'retention_days' not in body['sources'][0]
