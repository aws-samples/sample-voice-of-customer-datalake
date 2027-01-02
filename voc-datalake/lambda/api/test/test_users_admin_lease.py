"""Two administrator changes at once cannot both pass the last-admin check (8.00.00, G157; shared/leases.py).

A demotion, a disable, a delete and a platform-admin revoke hold the administrators' lease around their checks and
their change: while another change holds it they answer 409 and change nothing. Before 8.00.00 two such requests (say
two administrators each demoting the other, the only two) both read two administrators, both passed, and left none."""
from unittest.mock import patch

import pytest
from handler_events_fixtures import call_route
from users_table_fixtures import cognito_users, users_aggregates_table

import users_handler
from shared import leases

CALLER = {'sub': 'sub-root', 'cognito:username': 'root', 'cognito:groups': 'admins'}
PLATFORM_CALLER = {'sub': 'sub-root', 'cognito:username': 'root', 'cognito:groups': '[admins, platform-admins]'}
SUBS = {'root': 'sub-root', 'alice': 'sub-alice'}
TWO = [{'Username': 'root', 'Enabled': True}, {'Username': 'alice', 'Enabled': True}]


@pytest.fixture(autouse=True)
def table():
    """voc-aggregates (moto): the routes' audit and flag rows, and with ``real_leases`` the lease's row."""
    with users_aggregates_table() as created:
        yield created


def _cognito(groups: list[str]):
    cognito = cognito_users(SUBS)
    cognito.admin_list_groups_for_user.return_value = {'Groups': [{'GroupName': group} for group in groups]}
    cognito.list_users_in_group.return_value = {'Users': TWO}
    return cognito


def _call(api_gateway_event, lambda_context, cognito, method, path, body=None, claims=None):
    with patch.object(users_handler, 'cognito', cognito), \
            patch.object(users_handler, 'is_live_platform_admin', return_value=True):
        response, answer = call_route(users_handler.lambda_handler, api_gateway_event, lambda_context,
                                      method=method, path=path, body=body, claims=claims or CALLER)
    return response['statusCode'], answer


CHANGES = [
    ('PUT', '/users/alice/group', {'group': 'users'}, ['admins'], 'admin_remove_user_from_group'),
    ('PUT', '/users/alice/disable', None, ['admins'], 'admin_disable_user'),
    ('DELETE', '/users/alice', None, ['admins'], 'admin_delete_user'),
    ('PUT', '/users/alice/platform-admin', {'platform_admin': False}, ['admins', 'platform-admins'],
     'admin_remove_user_from_group'),
]


@pytest.mark.parametrize(('method', 'path', 'body', 'groups', 'write'), CHANGES,
                         ids=['demote', 'disable', 'delete', 'revoke'])
def test_a_change_while_another_holds_the_lease_answers_409_and_changes_nothing(
        api_gateway_event, lambda_context, held_leases, method, path, body, groups, write):
    held_leases[users_handler.ADMIN_CHANGE_LEASE] = 'another-request'
    cognito = _cognito(groups)
    status, answer = _call(api_gateway_event, lambda_context, cognito, method, path, body, PLATFORM_CALLER)
    assert (status, answer['error']) == (409, users_handler.ADMIN_CHANGE_BUSY)
    getattr(cognito, write).assert_not_called()
    cognito.list_users_in_group.assert_not_called()   # (the check waits for the lease too)
    assert held_leases == {users_handler.ADMIN_CHANGE_LEASE: 'another-request'}   # (never another's to release)


@pytest.mark.parametrize(('method', 'path', 'body', 'groups', 'write'), CHANGES,
                         ids=['demote', 'disable', 'delete', 'revoke'])
def test_a_change_gives_the_lease_back_when_it_ends(api_gateway_event, lambda_context, held_leases, method, path,
                                                    body, groups, write):
    cognito = _cognito(groups)
    status, _ = _call(api_gateway_event, lambda_context, cognito, method, path, body, PLATFORM_CALLER)
    assert status == 200
    getattr(cognito, write).assert_called()
    assert held_leases == {}


def test_a_refused_change_gives_the_lease_back_too(api_gateway_event, lambda_context, held_leases):
    cognito = _cognito(['admins'])
    cognito.list_users_in_group.return_value = {'Users': [{'Username': 'alice', 'Enabled': True}]}
    status, _ = _call(api_gateway_event, lambda_context, cognito, 'PUT', '/users/alice/disable')
    assert status == 409   # (the last enabled administrator)
    assert held_leases == {}


@pytest.mark.parametrize(('method', 'path', 'body'), [
    ('PUT', '/users/alice/group', {'group': 'admins'}), ('PUT', '/users/alice/enable', None)])
def test_a_change_that_takes_no_one_out_of_service_holds_no_lease(api_gateway_event, lambda_context, held_leases,
                                                                   method, path, body):
    held_leases[users_handler.ADMIN_CHANGE_LEASE] = 'another-request'
    status, _ = _call(api_gateway_event, lambda_context, _cognito(['admins']), method, path, body)
    assert status == 200


@pytest.mark.usefixtures('real_leases')
def test_the_lease_is_a_row_of_voc_aggregates_taken_and_released(api_gateway_event, lambda_context, table):
    status, _ = _call(api_gateway_event, lambda_context, _cognito(['admins']), 'PUT', '/users/alice/disable')
    assert status == 200
    row = table.get_item(Key=leases.lease_key(users_handler.ADMIN_CHANGE_LEASE))['Item']
    assert (row['holder'], row['expires_epoch']) == ('', 0)
    # Held by another request: the next change is refused.
    leases.take(table, users_handler.ADMIN_CHANGE_LEASE, busy='busy')
    status, answer = _call(api_gateway_event, lambda_context, _cognito(['admins']), 'PUT', '/users/alice/disable')
    assert (status, answer['error']) == (409, users_handler.ADMIN_CHANGE_BUSY)
