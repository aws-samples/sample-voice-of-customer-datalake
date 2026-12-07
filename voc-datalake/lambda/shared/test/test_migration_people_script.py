"""``scripts/workspaces/migration_people.py``: the migration's dry run, M1b-3 (docs/multi-workspace.md "The members",
the row families' "Review links", "Feedback forms", "MCP tokens and grants" and "The deployment's webhook address",
and "The public intake during the freeze"). Who becomes default's member, the accounts in neither group owning rows,
the tokens and grants, the links and forms needing a route, the webhook senders and the freeze against each public
sender: counts only, in bounded readings, and a reading not made never passes.

Each rule that keeps a refusal from becoming a pass has a test that fails when the rule breaks; each constant copied
from the code is held to it. DynamoDB through moto, Cognito and CloudWatch through stubs.
"""
from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from moto import mock_aws

from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root

_FOLDER = repo_root() / 'scripts' / 'workspaces'
NOW = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
LATER = NOW + timedelta(days=10)
WS = 'ws_01HZY5W2X3C4V5B6N7M8K9J0H1'
SHARE = 'shr_' + '0123456789abcdef' * 2


@pytest.fixture
def people() -> Iterator[Any]:
    path, loaded = list(sys.path), {name for name in ('migration_people', 'migration_quiet') if name in sys.modules}
    sys.path.insert(0, str(_FOLDER))  # migration_quiet, beside it, as migrate_default.py puts it on the path
    module = load_module_from_path('migration_people', _FOLDER / 'migration_people.py')
    try:
        yield module
    finally:
        for name in {'migration_people', 'migration_quiet'} - loaded:
            sys.modules.pop(name, None)
        sys.path[:] = path


def _user(sub: str | None, *, enabled: object = True) -> dict[str, Any]:
    attributes = [] if sub is None else [{'Name': 'email', 'Value': 'someone@example.com'}, {'Name': 'sub', 'Value': sub}]
    return {'Username': f'name-of-{sub}', 'Attributes': attributes, 'Enabled': enabled}


def _pool(people, admins=(), users=(), accounts=None):
    return people.People({'admins': frozenset(admins), 'users': frozenset(users)},
                         dict.fromkeys({*admins, *users}, True) if accounts is None else accounts)


# ── The members: the roles and the verdict ───────────────────────────────────

def test_admins_are_admins_users_editors_and_an_account_in_both_an_admin(people):
    pool = _pool(people, admins=['a', 'both'], users=['u', 'both'])
    assert people.member_roles(pool) == {'a': 'admin', 'both': 'admin', 'u': 'editor'}
    assert people.GROUP_ROLES == (('admins', 'admin'), ('users', 'editor'))


def test_platform_admins_and_e2e_grant_nothing_by_themselves(people):
    pool = people.People({'admins': frozenset(), 'users': frozenset(), 'platform-admins': frozenset({'p'}),
                          'e2e': frozenset({'e'})}, {'p': True, 'e': True})
    assert people.member_roles(pool) == {}
    assert people.outside(pool) == ['e', 'p']


def test_the_accounts_in_neither_group_are_every_account_less_both_groups(people):
    pool = _pool(people, admins=['a'], users=['u'], accounts={'a': True, 'u': True, 'x': True, 'w': False})
    assert people.outside(pool) == ['w', 'x']


def _counts(people, pool, owning=None):
    return people.members_counts(pool, owning or {})


def test_ready_with_an_enabled_admin_and_no_outsider_owning_rows(people):
    pool = _pool(people, admins=['a'], users=['u'], accounts={'a': True, 'u': False, 'x': True})
    counts = _counts(people, pool, {'x': False})
    assert counts == {'admin': 1, 'editor': 1, 'disabled': 1, 'enabled_admin': 1, 'neither_group': 1,
                      'neither_group_owning_rows': 0}
    assert people.members_verdict(counts) == (True, ("1 admins and 1 editors to be default's members (1 disabled), 1 "
                                                     'accounts in neither group (0 owning deployment rows)'))


@pytest.mark.parametrize(('admins', 'accounts'), [
    ([], {'u': True}),  # no admin at all
    (['a'], {'a': False, 'u': True}),  # the only admin disabled: nobody to administer default
    (['a'], {'u': True}),  # an admin the accounts' listing did not show: never counted enabled
], ids=['none', 'disabled', 'not-listed'])
def test_no_enabled_admin_to_be_refuses(people, admins, accounts):
    passed, detail = people.members_verdict(_counts(people, _pool(people, admins=admins, users=['u'],
                                                                  accounts=accounts)))
    assert passed is False
    assert detail.endswith("no enabled account would be default's admin")


def test_an_editor_is_never_the_admin_to_be(people):
    counts = _counts(people, _pool(people, users=['u']))
    assert (counts['enabled_admin'], people.members_verdict(counts)[0]) == (0, False)


@pytest.mark.parametrize('owning', [{'x': True}, {}], ids=['owns', 'not-asked'])
def test_an_outsider_owning_rows_or_not_asked_about_refuses(people, owning):
    pool = _pool(people, admins=['a'], accounts={'a': True, 'x': True})
    passed, detail = people.members_verdict(_counts(people, pool, owning))
    assert passed is False
    assert '1 accounts in neither group own deployment rows' in detail
    assert 'M2 refuses until the operator resolves each' in detail


def test_the_members_detail_never_names_a_sub(people):
    pool = _pool(people, admins=['sub-admin-1'], accounts={'sub-admin-1': False, 'sub-out-2': True})
    passed, detail = people.members_verdict(_counts(people, pool, {'sub-out-2': True}))
    assert passed is False
    assert 'sub-' not in detail


@pytest.mark.parametrize(('subjects', 'named'), [
    ({'stranger'}, True), ({'a'}, False), ({'a', 'stranger'}, True), ({'mcp:tok_1', 'agent:a1'}, False),
    (set(), False)])
def test_a_project_is_named_when_a_person_it_names_will_not_be_a_member(people, subjects, named):
    assert people.projects_naming_others([('p1', frozenset(subjects))], {'a'}) == (['p1'] if named else [])


def test_the_projects_naming_others_are_sorted_by_id(people):
    projects = [('p2', frozenset({'x'})), ('p1', frozenset({'y'})), ('p3', frozenset({'a'}))]
    assert people.projects_naming_others(projects, ['a']) == ['p1', 'p2']


# ── The members: the pool's reader ───────────────────────────────────────────

def _paged(pages: list[list[dict[str, Any]]], token: str) -> MagicMock:
    """A Cognito listing answering ``pages`` in turn, each but the last with ``token``."""
    return MagicMock(side_effect=[{'Users': users, **({token: f't{index}'} if index < len(pages) - 1 else {})}
                                  for index, users in enumerate(pages)])


def _cognito(groups: dict[str, list[list[dict[str, Any]]]], accounts: list[list[dict[str, Any]]]) -> Any:
    cognito = MagicMock()
    listings = {group: _paged(pages, 'NextToken') for group, pages in groups.items()}
    cognito.list_users_in_group.side_effect = lambda **call: listings[call['GroupName']](**call)
    cognito.list_users = _paged(accounts, 'PaginationToken')
    return cognito, listings


@pytest.mark.parametrize('value', ['', None])
def test_an_account_whose_sub_has_no_value_is_a_reading_not_made(people, value):
    user = {'Username': 'u', 'Attributes': [{'Name': 'sub', 'Value': value}], 'Enabled': True}
    cognito, _ = _cognito({'admins': [[]], 'users': [[]]}, [[user]])
    with pytest.raises(people.NotRead):
        people.pool_people(cognito, 'p', 1)


def test_a_cognito_listing_past_its_cap_names_only_itself(people):
    """The refusal names the listing (a group, the accounts) and the cap: never the pool, a user or a token."""
    endless = MagicMock(return_value={'Users': [_user('a')], 'NextToken': 'tok-secret'})
    with pytest.raises(people.quiet.CapReached) as refused:
        list(people._cognito_pages(endless, {'UserPoolId': 'pool-secret', 'GroupName': 'admins'}, 'NextToken', 2,
                                   'the admins group'))
    assert str(refused.value) == 'more than 2 pages of the admins group'


def test_the_pool_is_read_over_every_page_of_each_group_and_of_the_accounts(people):
    cognito, listings = _cognito({'admins': [[_user('a1')], [_user('a2')]], 'users': [[_user('u1')]]},
                                 [[_user('a1'), _user('a2')], [_user('u1', enabled=False), _user('x')]])
    pool = people.pool_people(cognito, 'pool-1', 5)
    assert dict(pool.groups) == {'admins': frozenset({'a1', 'a2'}), 'users': frozenset({'u1'})}
    assert dict(pool.accounts) == {'a1': True, 'a2': True, 'u1': False, 'x': True}
    first, second = (call.kwargs for call in listings['admins'].call_args_list)
    assert first == {'UserPoolId': 'pool-1', 'GroupName': 'admins', 'Limit': 60}
    assert second == {**first, 'NextToken': 't0'}
    pages = [call.kwargs for call in cognito.list_users.call_args_list]
    assert pages == [{'UserPoolId': 'pool-1', 'Limit': 60, 'AttributesToGet': ['sub']},
                     {'UserPoolId': 'pool-1', 'Limit': 60, 'AttributesToGet': ['sub'], 'PaginationToken': 't0'}]
    assert sorted(call.kwargs['GroupName'] for call in cognito.list_users_in_group.call_args_list) == [
        'admins', 'admins', 'users']  # only the two groups that make a member


def test_an_empty_page_token_ends_the_listing(people):
    listing = MagicMock(return_value={'Users': [_user('a')], 'NextToken': ''})
    assert [_sub_of(user) for user in people._cognito_pages(listing, {}, 'NextToken', 3, 'the admins group')] == ['a']
    assert listing.call_count == 1


def _sub_of(user):
    return next(attribute['Value'] for attribute in user['Attributes'] if attribute['Name'] == 'sub')


def test_every_user_of_a_full_page_is_kept(people):
    """Cognito's pages hold up to 60: none of a full page is dropped, nor of the page after it."""
    admins = [_user(f'a{index}') for index in range(60)]
    accounts = [_user(f'x{index}') for index in range(60)]
    cognito, _ = _cognito({'admins': [admins, [_user('a60')]], 'users': [[]]}, [accounts, [_user('x60')]])
    pool = people.pool_people(cognito, 'p', 2)
    assert pool.groups['admins'] == frozenset(f'a{index}' for index in range(61))
    assert set(pool.accounts) == {f'x{index}' for index in range(61)}


def test_a_member_the_accounts_listing_did_not_name_counts_as_disabled(people):
    pool = people.People({'admins': frozenset({'a'}), 'users': frozenset({'u'})}, {'a': True})
    counts = people.members_counts(pool, {})
    assert (counts['disabled'], counts['enabled_admin']) == (1, 1)


def test_a_pool_read_in_exactly_its_cap_is_whole_and_one_page_more_refuses(people):
    groups = {'admins': [[_user('a')]], 'users': [[_user('u')]]}
    cognito, _ = _cognito(groups, [[_user('a')], [_user('u')]])
    assert set(people.pool_people(cognito, 'p', 2).accounts) == {'a', 'u'}
    cognito, _ = _cognito(groups, [[_user('a')], [_user('u')], [_user('x')]])
    with pytest.raises(people.quiet.CapReached, match='more than 2 pages of the accounts'):
        people.pool_people(cognito, 'p', 2)
    cognito, _ = _cognito({'admins': [[_user('a')], [_user('b')]], 'users': [[]]}, [[]])
    with pytest.raises(people.quiet.CapReached, match='more than 1 pages of the admins group'):
        people.pool_people(cognito, 'p', 1)


@pytest.mark.parametrize('enabled', [None, 'true', 1])
def test_an_account_whose_enabled_is_not_true_is_disabled(people, enabled):
    cognito, _ = _cognito({'admins': [[]], 'users': [[]]}, [[_user('a', enabled=enabled)]])
    assert people.pool_people(cognito, 'p', 1).accounts == {'a': False}


def test_an_account_with_no_sub_is_a_reading_not_made(people):
    cognito, _ = _cognito({'admins': [[]], 'users': [[]]}, [[_user(None)]])
    with pytest.raises(people.NotRead) as refused:
        people.pool_people(cognito, 'p', 1)
    assert str(refused.value) == 'an account with no sub attribute'  # never the account's record, nor its name
    cognito, _ = _cognito({'admins': [[_user(None)]], 'users': [[]]}, [[]])
    with pytest.raises(people.NotRead):
        people.pool_people(cognito, 'p', 1)


def test_the_pool_keeps_the_sub_never_the_username_or_an_address(people):
    cognito, _ = _cognito({'admins': [[_user('a')]], 'users': [[]]}, [[_user('a')]])
    pool = people.pool_people(cognito, 'p', 1)
    assert 'name-of-' not in repr(pool)
    assert 'example.com' not in repr(pool)


# ── The members: whose rows ──────────────────────────────────────────────────

@pytest.fixture
def tables():
    with mock_aws():
        yield {name: create_pk_sk_table(f'voc-{name}')
               for name in ('conversations', 'aggregates', 'projects', 'memory')}


def _owns(people, tables, sub='s1'):
    return people.owns_rows(tables['conversations'], tables['aggregates'], tables['memory'], sub)


@pytest.mark.parametrize(('table', 'item', 'owns'), [
    ('conversations', {'pk': 'USER#s1', 'sk': 'CONV#c1'}, True),
    ('conversations', {'pk': 'USER#s1', 'sk': 'anything'}, True),  # any row of the partition
    ('memory', {'pk': 'MEM#user#s1', 'sk': 'MEM#m1'}, True),  # a personal memory outlives its conversation
    ('aggregates', {'pk': 'USERCTX#s1', 'sk': 'config'}, True),
    ('aggregates', {'pk': 'USERCTX#s1', 'sk': 'onboarding'}, False),  # the preferences stay the person's
    ('conversations', {'pk': f'WS#{WS}#USER#s1', 'sk': 'CONV#c1'}, False),  # a workspace's, not the deployment's
    ('memory', {'pk': f'WS#{WS}#MEM#user#s1', 'sk': 'MEM#m1'}, False),
    ('aggregates', {'pk': f'WS#{WS}#USERCTX#s1', 'sk': 'config'}, False),
    ('conversations', {'pk': 'USER#s10', 'sk': 'CONV#c1'}, False),  # another sub that only starts the same
    ('memory', {'pk': 'MEM#user#s10', 'sk': 'MEM#m1'}, False),
    ('memory', {'pk': 'MEM#company', 'sk': 'MEM#m1'}, False),  # the company's memories are nobody's own
    ('aggregates', {'pk': 'USERCTX#s10', 'sk': 'config'}, False),
])
def test_an_account_owns_rows_through_its_conversations_memories_or_objectives(people, tables, table, item, owns):
    tables[table].put_item(Item=item)
    assert _owns(people, tables) is owns


def test_an_account_owning_nothing_owns_no_rows(people, tables):
    assert _owns(people, tables) is False


@pytest.mark.parametrize('first', ['conversations', 'memory'])
def test_each_partition_is_asked_one_counted_item(people, first):
    tables = {name: MagicMock() for name in ('conversations', 'aggregates', 'memory')}
    tables['conversations'].query.return_value = {'Count': int(first == 'conversations')}
    tables['memory'].query.return_value = {'Count': 1}
    assert _owns(people, tables) is True
    asked = tables[first].query.call_args.kwargs
    assert (asked['Limit'], asked['Select']) == (1, 'COUNT')
    tables['aggregates'].get_item.assert_not_called()
    if first == 'conversations':
        tables['memory'].query.assert_not_called()


@pytest.mark.parametrize('silent', ['conversations', 'memory'])
def test_a_counting_query_with_no_count_is_a_reading_not_made(people, silent):
    tables = {name: MagicMock() for name in ('conversations', 'aggregates', 'memory')}
    tables['conversations'].query.return_value = {'Count': 0}
    tables['memory'].query.return_value = {'Count': 0}
    tables[silent].query.return_value = {}
    with pytest.raises(people.NotRead, match='a counting Query answered no Count'):
        _owns(people, tables)


def test_the_objectives_are_asked_their_key_alone(people):
    """Never the row itself (a person's own objectives): only whether it exists."""
    tables = {name: MagicMock() for name in ('conversations', 'aggregates', 'memory')}
    for name in ('conversations', 'memory'):
        tables[name].query.return_value = {'Count': 0}
    tables['aggregates'].get_item.return_value = {'Item': {'pk': 'USERCTX#s1'}}
    assert _owns(people, tables) is True
    asked = tables['aggregates'].get_item.call_args.kwargs
    assert asked == {'Key': {'pk': 'USERCTX#s1', 'sk': 'config'}, 'ProjectionExpression': '#p',
                     'ExpressionAttributeNames': {'#p': 'pk'}}
    tables['aggregates'].get_item.return_value = {}
    assert _owns(people, tables) is False


# ── The members: each project's people ───────────────────────────────────────

def test_each_registered_projects_owner_and_members_are_read(people, tables):
    import boto3

    projects = tables['projects']
    for project, item in (('p1', {'owner_sub': 'o1', 'members': {'m1': {'role': 'viewer'}, 'm2': {'role': 'editor'},
                                                                  'm3': {'role': 'owner'}, 'm4': 'bad'}}),
                          ('p2', {}), ('p3', {'owner_sub': ''})):
        projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': project})
        projects.put_item(Item={'pk': f'PROJECT#{project}', 'sk': 'META', 'name': 'secret name', **item})
    projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': 'p_gone'})  # listed, its META gone: nothing to name
    projects.put_item(Item={'pk': 'PROJECT#p9', 'sk': 'META', 'owner_sub': 'o9'})  # not registered: not read
    found = sorted(people.project_people(boto3.resource('dynamodb', region_name='us-east-1'), projects, 5))
    assert found == [('p1', frozenset({'o1', 'm1', 'm2'})), ('p2', frozenset()), ('p3', frozenset())]


def test_more_than_a_hundred_projects_are_read_in_batches_of_a_hundred(people, tables):
    import boto3

    projects = tables['projects']
    for index in range(150):
        projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': f'p{index:03}'})
        projects.put_item(Item={'pk': f'PROJECT#p{index:03}', 'sk': 'META', 'owner_sub': f'o{index}'})
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    assert len(people.project_people(dynamodb, projects, 5)) == 150


def test_a_key_dynamodb_left_unprocessed_is_a_reading_not_made(people):
    projects, dynamodb = MagicMock(), MagicMock()
    projects.name = 'voc-projects'
    projects.query.return_value = {'Items': [{'sk': 'p1'}]}
    dynamodb.batch_get_item.return_value = {'Responses': {'voc-projects': []},
                                            'UnprocessedKeys': {'voc-projects': {'Keys': [{}]}}}
    with pytest.raises(people.NotRead, match='unprocessed'):
        people.project_people(dynamodb, projects, 2)
    projects.query.return_value = {'Items': [{'sk': SHARE}]}
    with pytest.raises(people.NotRead):
        people.link_rows(dynamodb, projects, 2)


def test_the_projects_registry_past_its_cap_refuses(people):
    projects = MagicMock()
    projects.query.return_value = {'Items': [{'sk': 'p1'}], 'LastEvaluatedKey': {'pk': 'x'}}
    with pytest.raises(people.quiet.CapReached, match='more than 3 pages of the project registry'):
        people.project_people(MagicMock(), projects, 3)


# ── The tokens and grants ────────────────────────────────────────────────────

def _token(**fields: Any) -> dict[str, Any]:
    return {'created_by': 'a', 'expires_at': LATER.isoformat(), 'secret_hash': True, **fields}


def test_a_deployment_token_is_counted_live_pinned_or_not_and_by_its_owner(people):
    rows = [_token(), _token(project_id='p1'), _token(created_by='stranger'), _token(created_by=None)]
    assert people.token_counts(rows, {'a'}, NOW)['tokens'] == {
        'live': 4, 'pinned': 1, 'unpinned': 3, 'owner_not_member': 2, 'not_live': 0}


@pytest.mark.parametrize('row', [
    _token(revoked_at='2026-12-01T00:00:00+00:00'), _token(expires_at=NOW.isoformat()),
    _token(expires_at=(NOW - timedelta(seconds=1)).isoformat()), _token(expires_at=None), _token(expires_at='soon')],
    ids=['revoked', 'expires-now', 'expired', 'no-expiry', 'unreadable-expiry'])
def test_a_token_not_live_is_counted_apart_and_never_by_its_owner(people, row):
    counts = people.token_counts([{**row, 'created_by': 'stranger'}], {'a'}, NOW)['tokens']
    assert counts == {'live': 0, 'pinned': 0, 'unpinned': 0, 'owner_not_member': 0, 'not_live': 1}


@pytest.mark.parametrize('workspace', [WS, '', '  ', 'x'])
def test_a_workspaces_token_is_never_the_deployments(people, workspace):
    """Any stored ``workspace`` (a blank one included: ``token_workspace`` sends it as unusable) is not the
    deployment's; only an absent or NULL one is."""
    counts = people.token_counts([_token(workspace=workspace)], {'a'}, NOW)
    assert counts['tokens']['live'] + counts['tokens']['not_live'] == 0
    assert people.token_counts([_token(workspace=None)], {'a'}, NOW)['tokens']['live'] == 1


@pytest.mark.parametrize(('row', 'kind'), [
    (_token(kind='oauth_grant', secret_hash=False), 'grants'),
    (_token(kind='oauth_grant'), 'tokens'),  # a hash: never a grant (shared/mcp_oauth_grants.py is_grant)
    (_token(secret_hash=False), 'tokens'), (_token(kind='other', secret_hash=False), 'tokens')])
def test_a_grant_is_a_row_of_kind_oauth_grant_with_no_secret_hash(people, row, kind):
    counts = people.token_counts([row], {'a'}, NOW)
    assert counts[kind]['live'] == 1
    assert counts['grants' if kind == 'tokens' else 'tokens']['live'] == 0


def test_a_malformed_pin_counts_pinned_never_unpinned(people):
    """shared/mcp_global_tokens.py ``pinned_project``: a damaged pin narrows to an impossible project."""
    assert people.token_counts([_token(project_id='not a path id/..')], set(), NOW)['tokens']['pinned'] == 1
    assert people.token_counts([_token(project_id='')], set(), NOW)['tokens']['unpinned'] == 1


def test_the_tokens_detail_is_counts_only(people):
    detail = people.tokens_detail(people.token_counts([_token(created_by='sub-x', project_id='p1')], set(), NOW))
    assert detail.startswith('tokens: 1 live (1 pinned, 0 not), 1 of their owners not to be members')
    assert 'sub-x' not in detail
    assert 'p1' not in detail


def test_the_tokens_are_read_from_their_partition_never_their_hash_or_name(people, tables):
    projects = tables['projects']
    rows = [
        {'pk': 'MCPGTOKEN', 'sk': 'TOKEN#tok_1', 'created_by': 'a', 'secret_hash': 'the-hash', 'name': 'Laptop',
         'token_id': 'tok_1', 'expires_at': LATER.isoformat(), 'project_id': 'p1'},
        {'pk': 'MCPGTOKEN', 'sk': 'TOKEN#oag_1', 'created_by': 'b', 'kind': 'oauth_grant',
         'expires_at': LATER.isoformat(), 'workspace': WS},
        {'pk': 'MCPGTOKEN', 'sk': 'CREATOR#a#TOKEN#tok_1', 'created_by': 'a'},  # the creator index: not a token
        {'pk': 'MCPGTOKEN', 'sk': 'MIGRATION#creator-index'},
        {'pk': 'MCPTOKEN', 'sk': 'TOKEN#old', 'created_by': 'a', 'secret_hash': 'x'},  # the retired partition
    ]
    for item in rows:
        projects.put_item(Item=item)
    found = sorted(people.token_rows(projects, 5), key=lambda row: row['created_by'])
    assert found == [{'created_by': 'a', 'expires_at': LATER.isoformat(), 'project_id': 'p1', 'secret_hash': True},
                     {'created_by': 'b', 'expires_at': LATER.isoformat(), 'kind': 'oauth_grant', 'workspace': WS,
                      'secret_hash': False}]
    counts = people.token_counts(found, {'a', 'b'}, NOW)
    assert (counts['tokens']['live'], counts['grants']['live']) == (1, 0)  # the grant is a workspace's


def test_the_tokens_pages_add_up_and_each_row_carries_its_querys_hash_flag(people):
    projects = MagicMock()
    projects.query.side_effect = [{'Items': [{'created_by': 'a'}], 'LastEvaluatedKey': {'k': 1}},
                                  {'Items': [{'created_by': 'b'}]}, {'Items': [{'created_by': 'c'}]}]
    assert people.token_rows(projects, 2) == [{'created_by': 'a', 'secret_hash': True},
                                              {'created_by': 'b', 'secret_hash': True},
                                              {'created_by': 'c', 'secret_hash': False}]
    hashed, rest = (call.kwargs['FilterExpression'] for call in projects.query.call_args_list[::2])
    assert (hashed, rest) == ('attribute_exists(#h)', 'attribute_not_exists(#h)')
    for call in projects.query.call_args_list:  # each Query reads exactly the token attributes, never the hash
        names = call.kwargs['ExpressionAttributeNames']
        read = [names[alias.strip()] for alias in call.kwargs['ProjectionExpression'].split(',')]
        assert read == list(people.TOKEN_ATTRIBUTES)
        assert 'secret_hash' not in read


def test_each_token_query_past_its_cap_refuses(people):
    projects = MagicMock()
    projects.query.side_effect = [{'Items': [], 'LastEvaluatedKey': {'k': 1}}] * 2 + [{'Items': []}] + [
        {'Items': [], 'LastEvaluatedKey': {'k': 1}}] * 3
    with pytest.raises(people.quiet.CapReached, match='more than 3 pages of the tokens'):
        people.token_rows(projects, 3)  # the hashed rows' three pages end; the rest's do not
    assert len(projects.query.call_args_list) == 6
    assert projects.query.call_args_list[1].kwargs['ExclusiveStartKey'] == {'k': 1}
    assert 'ExclusiveStartKey' not in projects.query.call_args_list[3].kwargs  # the second Query starts afresh


def test_the_token_attributes_are_the_predicates_own(people):
    from shared import mcp_global_tokens as gt

    assert gt.token_sk('tok_1').startswith(people.TOKEN_SK_PREFIX)
    assert people.TOKEN_SK_PREFIX == 'TOKEN#'  # the separator too: never a later TOKEN… kind
    assert gt.WORKSPACE_ATTRIBUTE in people.TOKEN_ATTRIBUTES
    assert gt.STATUS_ACTIVE == 'active'
    assert {'secret_hash', 'name', 'token_id'} & set(people.TOKEN_ATTRIBUTES) == set()


# ── The review links ─────────────────────────────────────────────────────────

@pytest.mark.parametrize(('row', 'live'), [
    ({'expires_at_epoch': int(LATER.timestamp())}, True),
    ({'expires_at_epoch': int(NOW.timestamp())}, False),  # expiring now: no longer active
    ({'expires_at_epoch': int(NOW.timestamp()) + 1}, True),  # a second left: still active
    ({'expires_at_epoch': int(LATER.timestamp()), 'revoked': True}, False),
    ({'expires_at_epoch': int(LATER.timestamp()), 'revoked': 'true'}, True),  # only True revokes (is_active)
    ({}, False),
    ({'expires_at_epoch': int(LATER.timestamp()), 'workspace_id': WS}, False),  # a workspace's routing row
    ({'expires_at_epoch': int(LATER.timestamp()), 'workspace_id': 'default'}, False),  # damaged: refused, not ours
])
def test_a_link_is_counted_only_when_the_deployments_own_and_live(people, row, live):
    assert people.live_links([{'pk': f'DOCSHARE#{SHARE}', **row}], NOW) == int(live)


def test_the_links_are_read_through_the_registry_its_marker_and_any_other_key_left_out(people, tables):
    import boto3

    projects = tables['projects']
    other = 'shr_' + 'f' * 32
    for item in [{'pk': 'DOCSHARE_IDS', 'sk': SHARE}, {'pk': 'DOCSHARE_IDS', 'sk': 'MIGRATION#review-registries'},
                 {'pk': 'DOCSHARE_IDS', 'sk': 'shr_short'}, {'pk': 'DOCSHARE_IDS', 'sk': other},
                 {'pk': f'DOCSHARE#{SHARE}', 'sk': 'META', 'expires_at_epoch': int(LATER.timestamp()),
                  'share_id': SHARE, 'audience': {'mode': 'list', 'emails': ['someone@example.com']}},
                 {'pk': f'DOCSHARE#{other}', 'sk': 'META', 'workspace_id': WS},
                 {'pk': 'DOCSHARE#shr_short', 'sk': 'META', 'expires_at_epoch': int(LATER.timestamp())}]:
        projects.put_item(Item=item)
    rows = people.link_rows(boto3.resource('dynamodb', region_name='us-east-1'), projects, 5)
    assert sorted(rows, key=lambda row: row['pk']) == [
        {'pk': f'DOCSHARE#{SHARE}', 'expires_at_epoch': int(LATER.timestamp())},
        {'pk': f'DOCSHARE#{other}', 'workspace_id': WS}]
    assert people.live_links(rows, NOW) == 1


def test_a_revoked_token_and_a_revoked_link_read_from_their_rows_are_not_live(people, tables):
    """The readers project what makes a row not live: a token's revoked_at, a link's revoked."""
    import boto3

    projects = tables['projects']
    projects.put_item(Item={'pk': 'MCPGTOKEN', 'sk': 'TOKEN#tok_r', 'created_by': 'a', 'secret_hash': 'h',
                            'expires_at': LATER.isoformat(), 'revoked_at': NOW.isoformat()})
    tokens = people.token_counts(people.token_rows(projects, 5), {'a'}, NOW)
    assert tokens['tokens']['live'] == 0
    projects.put_item(Item={'pk': 'DOCSHARE_IDS', 'sk': SHARE})
    projects.put_item(Item={'pk': f'DOCSHARE#{SHARE}', 'sk': 'META', 'expires_at_epoch': int(LATER.timestamp()),
                            'revoked': True})
    links = people.link_rows(boto3.resource('dynamodb', region_name='us-east-1'), projects, 5)
    assert people.live_links(links, NOW) == 0


def test_a_key_left_unprocessed_is_refused_without_naming_it(people):
    """A review link's key holds its secret id: the refusal names no key, whichever batch it was in."""
    dynamodb = MagicMock()
    secret = f'DOCSHARE#{SHARE}'
    dynamodb.batch_get_item.return_value = {'Responses': {}, 'UnprocessedKeys': {'t': {'Keys': [{'pk': secret}]}}}
    with pytest.raises(people.NotRead) as refused:
        people._batch_items(dynamodb, 't', [{'pk': secret, 'sk': 'META'}, {'pk': 'PROJECT#p1', 'sk': 'META'}], ('pk',))
    assert str(refused.value) == 'DynamoDB left a key unprocessed'


def test_the_project_and_form_readers_read_only_what_they_count(people):
    """A project's owner and members (never an email), a form's enabled flag (never its name or questions)."""
    dynamodb, projects = MagicMock(), MagicMock()
    projects.name = 'voc-projects'
    projects.query.return_value = {'Items': [{'sk': 'p1'}]}
    dynamodb.batch_get_item.return_value = {'Responses': {'voc-projects': [{'pk': 'PROJECT#p1', 'owner_sub': 'o'}]}}
    people.project_people(dynamodb, projects, 5)
    request = dynamodb.batch_get_item.call_args.kwargs['RequestItems']['voc-projects']
    names = request['ExpressionAttributeNames']
    assert [names[alias.strip()] for alias in request['ProjectionExpression'].split(',')] == ['pk', 'owner_sub',
                                                                                             'members']
    aggregates = MagicMock()
    aggregates.query.return_value = {'Items': [{'sk': 'FORM#ff_1', 'enabled': True}]}
    people.form_rows(aggregates, 5)
    call = aggregates.query.call_args.kwargs
    names = call['ExpressionAttributeNames']
    assert [names[alias.strip()] for alias in call['ProjectionExpression'].split(',')] == ['sk', 'enabled']


def test_the_links_registry_past_its_cap_refuses(people):
    projects = MagicMock()
    projects.query.return_value = {'Items': [{'sk': SHARE}], 'LastEvaluatedKey': {'pk': 'x'}}
    with pytest.raises(people.quiet.CapReached, match='more than 2 pages of the review links registry'):
        people.link_rows(MagicMock(), projects, 2)


def test_the_links_registry_is_the_deployments(people):
    from shared.project_keys import DEPLOYMENT_LINK_REGISTRY_PK, REVIEW_REGISTRIES_MARKER_SK

    assert DEPLOYMENT_LINK_REGISTRY_PK == 'DOCSHARE_IDS'
    assert people.is_share_id(REVIEW_REGISTRIES_MARKER_SK) is False


# ── The forms ────────────────────────────────────────────────────────────────

def test_the_forms_are_read_from_their_partition_and_enabled_as_the_public_route_reads_it(people, tables):
    """Any truthy ``enabled`` takes submissions (``_open_form``): a form saved before 7.71.00 with ``"true"`` or ``1``
    is enabled, and so is checked."""
    aggregates = tables['aggregates']
    for item in [{'pk': 'FEEDBACK_FORM', 'sk': 'FORM#fd_1', 'enabled': True, 'name': 'A form'},
                 {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#fd_2', 'enabled': False},
                 {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#fd_3', 'enabled': 'true'},
                 {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#fd_4'},
                 {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#fd_6', 'enabled': 1},
                 {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#fd_7', 'enabled': 0},
                 {'pk': 'FEEDBACK_FORM', 'sk': 'FORM#fd_8', 'enabled': ''},
                 {'pk': 'FEEDBACK_FORM', 'sk': 'FORMREV#fd_1#1', 'enabled': True},
                 {'pk': 'FEEDBACK_FORM', 'sk': 'FORMSESSION#fd_1#s', 'enabled': True},
                 {'pk': 'FEEDBACK_FORM_TEST', 'sk': 'FORM#fd_5', 'enabled': True},
                 {'pk': f'WS#{WS}#FEEDBACK_FORM', 'sk': 'FORM#ff_1', 'enabled': True}]:
        aggregates.put_item(Item=item)
    assert sorted(people.form_rows(aggregates, 5)) == [('fd_1', True), ('fd_2', False), ('fd_3', True),
                                                       ('fd_4', False), ('fd_6', True), ('fd_7', False),
                                                       ('fd_8', False)]


def test_an_older_form_enabled_as_a_string_refuses_when_its_id_is_not_routed(people, tables):
    tables['aggregates'].put_item(Item={'pk': 'FEEDBACK_FORM', 'sk': 'FORM#a1b2c3d4', 'enabled': 'true'})
    ready, _detail, block = people.forms_verdict(0, people.form_rows(tables['aggregates'], 5))
    assert (ready, block['enabled_unroutable']) == (False, 1)


def test_the_forms_past_their_cap_refuse(people):
    aggregates = MagicMock()
    aggregates.query.side_effect = [{'Items': [{'sk': 'FORM#a'}], 'LastEvaluatedKey': {'k': 1}},
                                    {'Items': [{'sk': 'FORM#b'}]}]
    assert people.form_rows(aggregates, 2) == [('a', False), ('b', False)]
    assert aggregates.query.call_args.kwargs['ExclusiveStartKey'] == {'k': 1}
    aggregates.query.side_effect = [{'Items': [], 'LastEvaluatedKey': {'k': 1}}] * 2
    with pytest.raises(people.quiet.CapReached, match='more than 2 pages of the forms'):
        people.form_rows(aggregates, 2)


ROUTABLE = 'ff_' + '0123456789abcdef' * 2


@pytest.mark.parametrize(('form', 'routable'), [
    (ROUTABLE, True), ('fd_' + '0' * 32, False), ('abcd1234', False), ('ff_' + '0' * 31, False),
    ('ff_' + '0' * 33, False), ('ff_' + 'A' * 32, False), (ROUTABLE + '\n', False), ('x' + ROUTABLE, False)])
def test_an_enabled_form_refuses_unless_the_public_routes_route_its_id(people, form, routable):
    passed, detail, block = people.forms_verdict(0, [(form, True)])
    assert passed is routable
    assert block['enabled_unroutable'] == int(not routable)
    if not routable:
        assert 'enabled forms have an id the public routes do not route' in detail


def test_a_form_that_is_off_never_refuses(people):
    passed, detail, block = people.forms_verdict(2, [('fd_' + '0' * 32, False), ('abcd1234', False)])
    assert (passed, detail) == (True, '2 live review links and 0 enabled forms, each to route at M3')
    assert block == {'live_links': 2, 'forms': 2, 'enabled_forms': 0, 'enabled_unroutable': 0, 'first_unroutable': []}


def test_the_unroutable_forms_are_counted_whole_and_the_first_ten_named(people):
    forms = [(f'fd_{index:02}', True) for index in range(12)]
    passed, detail, block = people.forms_verdict(0, forms)
    assert passed is False
    assert block['enabled_unroutable'] == 12
    assert block['first_unroutable'] == [f'fd_{index:02}' for index in range(10)]
    assert 'fd_09' in detail
    assert 'fd_10' not in detail


def test_the_routable_form_id_is_the_handlers_own():
    """api/feedback_form_handler.py is not imported (it needs the API's environment): its text holds the pattern."""
    handler = (repo_root() / 'lambda' / 'api' / 'feedback_form_handler.py').read_text('utf-8')
    assert "FORM_ID_PREFIX = 'ff_'" in handler
    assert 'FORM_ID_BYTES = 16' in handler
    # (since 7.352.00 the routes also look up a prototype's `pf_` pin form; M1 still counts only `ff_` routable: a
    # deployment's pin form has no lookup row, so its embed would not reach default after M3 either)
    assert ("_ROUTABLE_FORM_ID = re.compile(rf'{FORM_ID_PREFIX}[0-9a-f]{{{FORM_ID_BYTES * 2}}}|pf_[0-9a-f]{{16}}')"
            in handler)
    assert "_FORM_PREFIX = 'FORM#'" in handler
    assert "if table is None or not _ROUTABLE_FORM_ID.fullmatch(form_id):" in handler  # the routes' one test


def test_the_routable_pattern_and_the_forms_partition_are_copied_exactly(people):
    assert people.ROUTABLE_FORM_ID.pattern == r'ff_[0-9a-f]{32}'
    assert (people.FORMS_PK, people.FORM_SK_PREFIX) == ('FEEDBACK_FORM', 'FORM#')
    handler = (repo_root() / 'lambda' / 'api' / 'feedback_form_handler.py').read_text('utf-8')
    assert re.search(r"return \{'pk': _forms_partition\(scope\), 'sk': f'FORM#\{form_id\}'\}", handler)


# ── The webhook senders ──────────────────────────────────────────────────────

def _manifest(folder: Path, plugin: str, webhook: object) -> None:
    (folder / plugin).mkdir()
    infrastructure = {} if webhook is None else {'webhook': webhook}
    (folder / plugin / 'manifest.json').write_text(json.dumps({'id': plugin, 'infrastructure': infrastructure}))


def test_the_plugins_with_a_webhook_are_those_whose_manifest_enables_one(people, tmp_path):
    _manifest(tmp_path, 'b_hook', {'enabled': True})
    _manifest(tmp_path, 'a_hook', {'enabled': True, 'path': '/webhooks/a_hook'})
    _manifest(tmp_path, 'off', {'enabled': False})
    _manifest(tmp_path, 'truthy', {'enabled': 'yes'})
    _manifest(tmp_path, 'none', None)
    _manifest(tmp_path, '_template', {'enabled': True})
    (tmp_path / 'no_manifest').mkdir()
    assert people.webhook_plugins(tmp_path) == ['a_hook', 'b_hook']


def test_the_checkouts_webhook_plugins_are_github_issues_alone(people):
    assert people.webhook_plugins(repo_root() / 'plugins') == ['github_issues']


def test_a_plugins_deliveries_are_its_metric_summed_over_thirty_days(people):
    cloudwatch = MagicMock()
    cloudwatch.get_metric_statistics.return_value = {'Datapoints': [{'Sum': 2.0}, {'Sum': 5.0}, {}]}
    assert people.deliveries(cloudwatch, 'github_issues', NOW) == 7
    assert cloudwatch.get_metric_statistics.call_args.kwargs == {
        'Namespace': 'VoC', 'MetricName': 'WebhookItemsIngested',
        'Dimensions': [{'Name': 'service', 'Value': 'voc-webhook-github_issues'}],
        'StartTime': NOW - timedelta(days=30), 'EndTime': NOW, 'Period': 86_400, 'Statistics': ['Sum']}
    cloudwatch.get_metric_statistics.return_value = {'Datapoints': []}
    assert people.deliveries(cloudwatch, 'github_issues', NOW) == 0
    cloudwatch.get_metric_statistics.return_value = {}
    assert people.deliveries(cloudwatch, 'github_issues', NOW) is None


def test_the_webhooks_pass_naming_each_that_delivered_and_refuse_on_one_not_read(people):
    assert people.webhooks_verdict({'a': 0, 'b': 3, 'c': 1}) == (
        True, ("3 plugins with a webhook; delivered in the last 30 days, each to reconfigure to default's address "
               'within the 30 days: b, c'))
    assert people.webhooks_verdict({'a': 0}) == (True, '1 plugins with a webhook, none delivered in the last 30 days')
    assert people.webhooks_verdict({}) == (True, '0 plugins with a webhook, none delivered in the last 30 days')
    assert people.webhooks_verdict({'a': 3, 'b': None}) == (False, 'deliveries not read: b')


def test_the_webhook_metric_is_the_codes_own(people):
    base = (repo_root() / 'plugins' / '_shared' / 'base_webhook.py').read_text('utf-8')
    assert f'metric_name="{people.WEBHOOK_METRIC}"' in base
    logging = (repo_root() / 'lambda' / 'shared' / 'logging.py').read_text('utf-8')
    assert f'metrics = Metrics(namespace="{people.WEBHOOK_NAMESPACE}")' in logging
    stack = (repo_root() / 'lib' / 'stacks' / 'api-stack.ts').read_text('utf-8')
    assert 'POWERTOOLS_SERVICE_NAME: `voc-webhook-${plugin.id}`' in stack
    assert people.WEBHOOK_SERVICE.format(plugin='x') == 'voc-webhook-x'
    loader = (repo_root() / 'lib' / 'plugin-loader.ts').read_text('utf-8')
    assert 'return plugins.filter(p => p.infrastructure.webhook?.enabled);' in loader


# ── The freeze and the public senders ────────────────────────────────────────

def test_the_freeze_is_at_least_sixteen_minutes_with_its_parts(people):
    passed, detail, block = people.freeze_estimate(1200, 30)
    assert passed is True
    assert detail.startswith('at least 16 minutes: the wait (15 minutes and twice the 30-second cache), then one read '
                             'of 1200 rows')
    assert '30 current objects' in detail
    assert 'the rehearsal measures their time' in detail
    assert block == {'fixed_wait_seconds': 960, 'longest_function_seconds': 900, 'cache_seconds': 30,
                     'rows_to_read': 1200, 'objects_to_copy': 30}


@pytest.mark.parametrize(('rows', 'objects', 'detail'), [
    (None, 3, 'not estimated: the rows not counted'), (3, None, 'not estimated: the objects not counted'),
    (None, None, 'not estimated: the rows and the objects not counted')])
def test_the_freeze_is_not_estimated_on_a_count_not_made(people, rows, objects, detail):
    assert people.freeze_estimate(rows, objects)[:2] == (False, detail)
    assert people.freeze_estimate(0, 0)[0] is True  # zero is a count


def test_the_freezes_wait_is_the_designs_and_the_streams_timeout():
    design = (repo_root().parent / 'docs' / 'multi-workspace.md').read_text('utf-8')
    assert "A reader's cache of the row (30 seconds)" in design
    assert 'the longest a function runs is 15 minutes, the stream Lambda\'s' in design
    assert 'so M3 waits the\n   longest function timeout plus twice the cache before the delta' in design
    stream = (repo_root() / 'lib' / 'stacks' / 'api-assistant-lambdas.ts').read_text('utf-8')
    assert 'export const CHAT_STREAM_TIMEOUT = cdk.Duration.minutes(15);' in stream


def test_the_fixed_wait_adds_twice_the_cache(people):
    assert people.FIXED_WAIT_SECONDS == people.LONGEST_FUNCTION_SECONDS + 2 * people.FREEZE_CACHE_SECONDS == 960


def test_every_public_sender_shorter_than_the_freeze_is_named(people):
    passed, detail = people.senders_verdict(['github_issues'])
    assert passed is True
    assert detail.startswith('3 public senders; shorter than the freeze (at least 16 minutes): github_issues webhook')
    assert "the forms' widget (no automatic retry and nothing kept" in detail
    assert "the review links' reviewers (no automatic retry" in detail


def test_a_sender_as_long_as_the_freeze_is_not_named_and_an_unknown_webhook_is(people, monkeypatch):
    monkeypatch.setattr(people, 'WEBHOOK_SENDERS', {'long': people.Sender('long hook', 960, 'retries'),
                                                    'short': people.Sender('short hook', 959, 'gone')})
    monkeypatch.setattr(people, 'PUBLIC_SENDERS', ())
    passed, detail = people.senders_verdict(['long', 'short', 'new_hook'])
    assert passed is True
    assert detail == ('2 public senders; shorter than the freeze (at least 16 minutes): short hook (gone); window not '
                      'known: new_hook')
    monkeypatch.setattr(people, 'WEBHOOK_SENDERS', {'long': people.Sender('long hook', 960, 'retries')})
    assert people.senders_verdict(['long'])[1].endswith('(at least 16 minutes): none')


def test_github_does_not_redeliver_and_its_poll_picks_the_item_up_every_thirty_minutes(people):
    handler = (repo_root() / 'plugins' / 'github_issues' / 'webhook' / 'handler.py').read_text('utf-8')
    assert ('GitHub does not redeliver a failed\n        # delivery by itself; the scheduled poll picks the item '
            'up') in handler
    manifest = json.loads((repo_root() / 'plugins' / 'github_issues' / 'manifest.json').read_text('utf-8'))
    assert manifest['infrastructure']['ingestor']['schedule'] == 'rate(30 minutes)'
    sender = people.WEBHOOK_SENDERS['github_issues']
    assert sender.retry_seconds == 0
    assert 'rate 30 minutes' in sender.then
    assert set(people.WEBHOOK_SENDERS) <= set(people.webhook_plugins(repo_root() / 'plugins'))  # none stale


def test_the_forms_widget_keeps_nothing_and_retries_only_when_asked(people):
    widget = (repo_root() / 'lambda' / 'api' / 'static' / 'feedback-widget.js').read_text('utf-8')
    for storage in ('localStorage', 'sessionStorage', 'indexedDB', 'document.cookie'):
        assert storage not in widget
    assert widget.count('fetch(this.apiEndpoint + this.submitEndpoint') == 1  # one submission POST
    # the only resubmits are the Try again button's callbacks
    assert re.findall(r'[^\n]*self\.submit\(endingIndex\)[^\n]*', widget) == [
        '        self.showNotice(self.words.submitFailed, self.words.retry, function() { self.submit(endingIndex); });',
        '    this.showNotice(this.words.submitFailed, this.words.retry, function() { self.submit(endingIndex); });']
    assert 'setTimeout(function() { self.submit' not in widget
    assert people.PUBLIC_SENDERS[0].retry_seconds == 0


def test_a_reviewers_comment_is_sent_once_with_no_retry(people):
    page = (repo_root() / 'frontend' / 'src' / 'pages' / 'Review' / 'ReviewDocument.tsx').read_text('utf-8')
    assert 'useMutation' not in page
    assert re.findall(r'retry: \w+', page) == ['retry: false']
    assert 'await api.comment(shareId, comment)' in page
    api = (repo_root() / 'frontend' / 'src' / 'api' / 'documentReviewApi.ts').read_text('utf-8')
    assert 'retry' not in api
    assert people.PUBLIC_SENDERS[1].retry_seconds == 0


# ── The constants held to the stacks ─────────────────────────────────────────

def test_the_user_pool_and_its_groups_are_the_stacks(people):
    auth = (repo_root() / 'lib' / 'stacks' / 'core-auth.ts').read_text('utf-8')
    assert f"new cognito.UserPool(stack, '{people.USER_POOL_LOGICAL_ID}', {{" in auth
    for group, _role in people.GROUP_ROLES:
        assert f"groupName: '{group}'," in auth
    from shared.project_access import ADMIN_GROUP, MEMBER_ROLES

    assert people.GROUP_ROLES[0][0] == ADMIN_GROUP
    assert people.GROUP_ROLES[1][1] in MEMBER_ROLES


def test_the_service_subjects_are_the_access_modules():
    from shared.project_access import SYNTHETIC_SUBJECT_PREFIXES

    assert set(SYNTHETIC_SUBJECT_PREFIXES) == {'mcp:', 'agent:'}


def test_the_links_of_a_deleted_project_are_counted_by_project_never_by_link(people, tables):
    """A link whose project's META is a tombstone (a finished or a stopped delete) or missing is one the projects'
    wave's docshares step refuses (deleted_project_link): counted by project. A live project's link, the persona
    library's container, the registry's marker and a row not shaped like a link or a project are not."""
    import boto3

    projects = tables['projects']
    shares = ['shr_' + letter * 32 for letter in 'abcdef']
    for item in [
            {'pk': 'DOCSHARE_IDS', 'sk': shares[0], 'project_id': 'proj_live'},
            {'pk': 'DOCSHARE_IDS', 'sk': shares[1], 'project_id': 'proj_gone'},
            {'pk': 'DOCSHARE_IDS', 'sk': shares[2], 'project_id': 'proj_gone'},
            {'pk': 'DOCSHARE_IDS', 'sk': shares[3], 'project_id': 'proj_missing'},
            {'pk': 'DOCSHARE_IDS', 'sk': shares[4], 'project_id': 'proj_stopped'},
            {'pk': 'DOCSHARE_IDS', 'sk': shares[5], 'project_id': COMPANY_PERSONAS_CONTAINER},
            {'pk': 'DOCSHARE_IDS', 'sk': 'MIGRATION#review-registries', 'project_id': 'proj_gone'},
            {'pk': 'DOCSHARE_IDS', 'sk': 'shr_short', 'project_id': 'proj_gone'},
            {'pk': 'DOCSHARE_IDS', 'sk': 'shr_' + '1' * 32, 'project_id': 'a#b'},  # a link, its project malformed
            {'pk': 'PROJECT#proj_live', 'sk': 'META', 'status': 'active'},
            {'pk': 'PROJECT#proj_gone', 'sk': 'META', 'status': 'deleted', 'deletion_started_at': NOW.isoformat()},
            {'pk': 'PROJECT#proj_stopped', 'sk': 'META', 'status': 'active', 'deletion_started_at': NOW.isoformat()}]:
        projects.put_item(Item=item)
    found = people.deleted_project_links(boto3.resource('dynamodb', region_name='us-east-1'), projects, 5)
    assert found == {'proj_gone': 2, 'proj_missing': 1, 'proj_stopped': 1}
    assert not any(share in json.dumps(found) for share in shares)


def test_the_deleted_projects_links_reader_reads_only_ids_and_the_delete_marks(people):
    """The registry's sort key and project alone; each META's key, status and deletion mark alone (never a name)."""
    dynamodb, projects = MagicMock(), MagicMock()
    projects.name = 'voc-projects'
    projects.query.return_value = {'Items': [{'sk': SHARE, 'project_id': 'p1'}]}
    dynamodb.batch_get_item.return_value = {'Responses': {'voc-projects': [{'pk': 'PROJECT#p1', 'status': 'deleted'}]}}
    assert people.deleted_project_links(dynamodb, projects, 5) == {'p1': 1}
    query = projects.query.call_args.kwargs
    assert (query['ProjectionExpression'], set(query['ExpressionAttributeNames'].values())) == (
        '#s, #j', {'pk', 'sk', 'project_id'})
    got = dynamodb.batch_get_item.call_args.kwargs['RequestItems']['voc-projects']
    assert set(got['ExpressionAttributeNames'].values()) == {'pk', 'status', 'deletion_started_at'}


def test_the_deleted_projects_links_reader_past_its_cap_refuses(people):
    projects = MagicMock()
    projects.query.return_value = {'Items': [{'sk': SHARE, 'project_id': 'p1'}], 'LastEvaluatedKey': {'pk': 'x'}}
    with pytest.raises(people.quiet.CapReached, match='more than 2 pages of the review links registry'):
        people.deleted_project_links(MagicMock(), projects, 2)
