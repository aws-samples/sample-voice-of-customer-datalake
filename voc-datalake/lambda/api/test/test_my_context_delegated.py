"""Whose objectives ``GET /settings/my-context`` reads for a delegated caller (8.00.00; docs/company-context.md).

``company_get_context`` with ``my_objectives`` reads this route as a global MCP credential. Its claims are the
credential's (``mcp:<token_id>``) with the minter's sub in ``voc:acting_subject``, which shared/mcp_delegate.py
``synthetic_claims`` takes from the stored token row and never from the request. So the read is the minter's own
objectives: never the row keyed by the credential, never another person's. An agent (``agent:``) reads none, and no
delegated caller writes a person's objectives.
"""
from unittest.mock import patch

import pytest
from handler_events_fixtures import call_route
from moto import mock_aws

import settings_handler
from settings_handler import OBJECTIVES_SELF_ONLY, lambda_handler
from shared.test.moto_tables import create_pk_sk_table

ALICE = {'sub': 'alice-sub', 'cognito:username': 'alice', 'cognito:groups': 'users'}
BOB = {'sub': 'bob-sub', 'cognito:username': 'bob', 'cognito:groups': 'users'}
# The claims shared/mcp_delegate.py synthetic_claims builds for a token alice minted.
ALICES_TOKEN = {'sub': 'mcp:tok_alice', 'cognito:groups': '', 'email': 'mcp:tok_alice',
                'voc:acting_subject': 'alice-sub'}
NO_MINTER = {'sub': 'mcp:tok_old', 'cognito:groups': '', 'email': 'mcp:tok_old'}
AN_AGENT = {'sub': 'agent:agt_1', 'cognito:groups': '', 'voc:acting_subject': 'alice-sub'}
EMPTY = {'objectives': [], 'updated_at': None}


@pytest.fixture
def table():
    with mock_aws():
        table = create_pk_sk_table('test-aggregates')
        with patch.object(settings_handler, 'aggregates_table', table):
            yield table


def _call(api_gateway_event, lambda_context, method, claims, body=None):
    return call_route(lambda_handler, api_gateway_event, lambda_context,
                      method=method, path='/settings/my-context', body=body, claims=claims)


def _save(api_gateway_event, lambda_context, claims, title):
    response, _ = _call(api_gateway_event, lambda_context, 'PUT', claims, {'objectives': [{'title': title}]})
    assert response['statusCode'] == 200


def _titles(body) -> list[str]:
    return [objective['title'] for objective in body['objectives']]


@pytest.mark.usefixtures('table')
class TestAnMcpCredentialReadsItsMintersOwnObjectives:
    def test_it_reads_the_minters_objectives_and_no_one_elses(self, api_gateway_event, lambda_context):
        _save(api_gateway_event, lambda_context, ALICE, 'Alice grows retention')
        _save(api_gateway_event, lambda_context, BOB, 'Bob ships the seat map')
        response, body = _call(api_gateway_event, lambda_context, 'GET', ALICES_TOKEN)
        assert response['statusCode'] == 200
        assert _titles(body) == ['Alice grows retention']

    def test_a_credential_with_no_minter_reads_nothing(self, api_gateway_event, lambda_context, table):
        _save(api_gateway_event, lambda_context, ALICE, 'Alice grows retention')
        with patch.object(table, 'get_item', wraps=table.get_item) as read:
            response, body = _call(api_gateway_event, lambda_context, 'GET', NO_MINTER)
        assert (response['statusCode'], body) == (200, EMPTY)
        assert not [c for c in read.call_args_list if 'USERCTX' in str(c)]

    def test_an_agent_reads_nothing_even_acting_for_a_person(self, api_gateway_event, lambda_context):
        _save(api_gateway_event, lambda_context, ALICE, 'Alice grows retention')
        response, body = _call(api_gateway_event, lambda_context, 'GET', AN_AGENT)
        assert (response['statusCode'], body) == (200, EMPTY)

    def test_a_person_still_reads_their_own(self, api_gateway_event, lambda_context):
        _save(api_gateway_event, lambda_context, BOB, 'Bob ships the seat map')
        _, body = _call(api_gateway_event, lambda_context, 'GET', BOB)
        assert _titles(body) == ['Bob ships the seat map']


@pytest.mark.usefixtures('table')
class TestNoDelegatedCallerWritesAPersonsObjectives:
    @pytest.mark.parametrize('claims', [ALICES_TOKEN, NO_MINTER, AN_AGENT])
    def test_the_write_is_refused_and_nothing_changes(self, api_gateway_event, lambda_context, claims):
        _save(api_gateway_event, lambda_context, ALICE, 'Alice grows retention')
        response, body = _call(api_gateway_event, lambda_context, 'PUT', claims, {'objectives': [{'title': 'Agent'}]})
        assert response['statusCode'] == 403
        assert body['error'] == OBJECTIVES_SELF_ONLY
        _, mine = _call(api_gateway_event, lambda_context, 'GET', ALICE)
        assert _titles(mine) == ['Alice grows retention']
