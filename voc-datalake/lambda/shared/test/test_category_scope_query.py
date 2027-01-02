"""`shared.category_scope_query`: the pushed-down scope admits exactly what `admits_item` admits."""
from __future__ import annotations

import boto3
import pytest
from moto import mock_aws

from shared.category_access import UNRESTRICTED, CategoryScope, admits_item
from shared.category_scope_query import MAX_IN_OPERANDS, admits_nothing, combine, scope_filter

ROWS = [
    {'pk': 'a', 'category': 'delivery', 'source_platform': 'web'},
    {'pk': 'b', 'category': 'billing', 'source_platform': 'app'},
    {'pk': 'c', 'source_platform': 'web'},                       # uncategorised -> 'other'
    {'pk': 'd', 'category': '', 'source_platform': 'tickets'},   # empty -> 'other'
    {'pk': 'e', 'category': 'delivery'},                         # no source
]
#: A scraper's rows under its name and under that name's key (shared/source_keys.py: `Shop Reviews` -> `shop_reviews`).
NAMED_ROWS = [
    {'pk': 'f', 'category': 'delivery', 'source_platform': 'Shop Reviews'},
    {'pk': 'g', 'category': 'delivery', 'source_platform': 'shop_reviews'},
]


@pytest.fixture
def table():
    with mock_aws():
        created = boto3.resource('dynamodb', region_name='us-east-1').create_table(
            TableName='scope-query', KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'pk', 'AttributeType': 'S'}], BillingMode='PAY_PER_REQUEST')
        for row in ROWS:
            created.put_item(Item=row)
        yield created


def _admitted(table, scope: CategoryScope) -> set[str]:
    condition = scope_filter(scope)
    kwargs = {'FilterExpression': condition} if condition is not None else {}
    return {row['pk'] for row in table.scan(**kwargs)['Items']}


@pytest.mark.parametrize('scope', [
    CategoryScope(all=False, categories=frozenset({'delivery'})),
    CategoryScope(all=False, categories=frozenset({'other'})),
    CategoryScope(all=True, source_deny=frozenset({'tickets'})),
    CategoryScope(all=False, categories=frozenset({'delivery', 'other'}), source_deny=frozenset({'web'})),
])
def test_pushed_down_scope_matches_the_policy(table, scope):
    assert _admitted(table, scope) == {row['pk'] for row in ROWS if admits_item(scope, row)}


def test_unrestricted_and_oversized_scopes_push_nothing():
    assert scope_filter(UNRESTRICTED) is None
    assert scope_filter(None) is None
    many = frozenset(f'c{n}' for n in range(MAX_IN_OPERANDS))
    assert scope_filter(CategoryScope(all=False, categories=many)) is None


def test_admits_nothing():
    assert admits_nothing(CategoryScope(all=False))
    assert admits_nothing(CategoryScope(all=True, source_allow=frozenset()))
    assert not admits_nothing(CategoryScope(all=False, categories=frozenset({'delivery'})))
    assert not admits_nothing(UNRESTRICTED)


def test_combine_skips_none():
    assert combine(None, None) is None


def test_an_explicit_source_grant_is_not_pushed_down_without_the_stored_names():
    # (it admits a name by its key too, which no IN of the granted ids names: pushed, it would hide `Shop Reviews`)
    assert scope_filter(CategoryScope(all=True, source_allow=frozenset({'web'}))) is None
    # an empty grant admits nothing (`admits_nothing`): no IN of no operand is sent
    assert scope_filter(CategoryScope(all=True, source_allow=frozenset()), ['web']) is None


def test_a_grant_past_the_in_limit_is_left_to_the_filter():
    # metrics-feedback-04: the granted ids plus the names keying to them are one IN, at most 100 operands
    granted = frozenset(f's{n}' for n in range(MAX_IN_OPERANDS))
    names = [f'S{n}' for n in range(3)]
    assert scope_filter(CategoryScope(all=True, source_allow=granted), []) is not None
    assert scope_filter(CategoryScope(all=True, source_allow=granted), names) is None


@pytest.fixture
def named_table(table):
    for row in NAMED_ROWS:
        table.put_item(Item=row)
    return table


@pytest.mark.parametrize('scope', [
    CategoryScope(all=True, source_allow=frozenset({'shop_reviews'})),
    CategoryScope(all=True, source_deny=frozenset({'shop_reviews'})),
    CategoryScope(all=False, categories=frozenset({'delivery'}), source_deny=frozenset({'web'})),
], ids=['granted', 'restricted', 'restricted-with-categories'])
def test_the_pushed_down_scope_reads_every_row_the_policy_admits_whatever_the_names_form(named_table, scope):
    policy = {row['pk'] for row in [*ROWS, *NAMED_ROWS] if admits_item(scope, row)}
    assert policy <= _admitted(named_table, scope)
    # (and both forms of the name fall on the same side of the rule)
    assert ('f' in policy) == ('g' in policy)


#: Every stored `source_platform` of the seeded rows: the scope's counted sources (`METRIC#daily_source#<name>` keys).
STORED_NAMES = ['web', 'app', 'tickets', 'Shop Reviews', 'shop_reviews']


@pytest.mark.parametrize('scope', [
    CategoryScope(all=True, source_allow=frozenset({'shop_reviews'})),
    CategoryScope(all=True, source_allow=frozenset({'web', 'shop_reviews'})),
    CategoryScope(all=False, categories=frozenset({'other'}), source_allow=frozenset({'web', 'tickets'})),
], ids=['granted-by-key', 'granted-two', 'granted-with-categories'])
def test_a_grant_pushed_down_with_the_stored_names_reads_exactly_what_the_policy_admits(named_table, scope):
    # metrics-feedback-04: with the counted names the grant is pushed down as `IN (ids + names keying to them)`,
    # so a capped walk reads only the caller's rows, `Shop Reviews` under the grant `shop_reviews` included
    condition = scope_filter(scope, STORED_NAMES)
    assert condition is not None
    admitted = {row['pk'] for row in named_table.scan(FilterExpression=condition)['Items']}
    assert admitted == {row['pk'] for row in [*ROWS, *NAMED_ROWS] if admits_item(scope, row)}
