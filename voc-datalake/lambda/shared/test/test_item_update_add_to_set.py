"""``ItemUpdate.add_to_set`` (follow-up d, shared/source_updates.py): one update ADDs members to a string set, held
under a cap by its own condition, beside the SET and REMOVE clauses it already builds; on moto, so the expression is
the one DynamoDB takes."""
from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.source_updates import MAX_SET_MEMBERS, ItemUpdate

STORED = {'pk': 'SOURCE#tickets', 'sk': 'FEEDBACK#c1'}
FILES = 'also_in_files'


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        made = resource.create_table(
            TableName='feedback', BillingMode='PAY_PER_REQUEST',
            KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
            AttributeDefinitions=[{'AttributeName': 'pk', 'AttributeType': 'S'},
                                  {'AttributeName': 'sk', 'AttributeType': 'S'}])
        made.put_item(Item={**STORED, 'title': 'old', 'author': 'Jane'})
        yield made


def _uri(n: int) -> str:
    return f's3://raw/raw/csv_upload/2026/01/01/up-{n}.csv'


def _stored(table: Any) -> dict[str, Any]:
    return table.get_item(Key=STORED)['Item']


def test_the_add_clause_names_its_field_and_values() -> None:
    update = ItemUpdate(STORED)
    update.add_to_set(FILES, [_uri(1), _uri(2)])
    kwargs = update.kwargs()
    assert kwargs['UpdateExpression'].startswith('ADD ')
    [alias] = [name for name, field in kwargs['ExpressionAttributeNames'].items() if field == FILES]
    [values] = [value for value in kwargs['ExpressionAttributeValues'].values() if isinstance(value, set)]
    assert (f'{alias} :' in kwargs['UpdateExpression'], values) == (True, {_uri(1), _uri(2)})


def test_members_are_added_to_the_set(table: Any) -> None:
    update = ItemUpdate(STORED)
    update.add_to_set(FILES, [_uri(1)])
    table.update_item(**update.kwargs())
    update = ItemUpdate(STORED)
    update.add_to_set(FILES, [_uri(2), _uri(1)])
    table.update_item(**update.kwargs())
    assert _stored(table)[FILES] == {_uri(1), _uri(2)}


def test_an_update_that_would_pass_the_cap_is_refused_and_one_that_fits_lands(table: Any) -> None:
    table.update_item(Key=STORED, UpdateExpression='SET #f = :f', ExpressionAttributeNames={'#f': FILES},
                      ExpressionAttributeValues={':f': {_uri(n) for n in range(MAX_SET_MEMBERS - 1)}})
    over = ItemUpdate(STORED)
    over.add_to_set(FILES, [_uri(100), _uri(101)])
    with pytest.raises(ClientError, match='ConditionalCheckFailed'):
        table.update_item(**over.kwargs())
    fits = ItemUpdate(STORED)
    fits.add_to_set(FILES, [_uri(100)])
    table.update_item(**fits.kwargs())
    assert len(_stored(table)[FILES]) == MAX_SET_MEMBERS


def test_no_values_add_nothing() -> None:
    update = ItemUpdate(STORED)
    update.assign({'title': 'new'})
    before = update.kwargs()
    update.add_to_set(FILES, [])
    update.add_to_set(FILES, [''])
    assert update.kwargs() == before


def test_set_remove_and_add_land_together(table: Any) -> None:
    update = ItemUpdate(STORED)
    update.assign({'title': 'new', 'author': None})
    update.add_to_set(FILES, [_uri(1)])
    kwargs = update.kwargs()
    assert [clause in kwargs['UpdateExpression'] for clause in ('SET ', ' REMOVE ', ' ADD ')] == [True, True, True]
    table.update_item(**kwargs)
    stored = _stored(table)
    assert (stored['title'], 'author' in stored, stored[FILES]) == ('new', False, {_uri(1)})
