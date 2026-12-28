"""Which person fields an in-place change replaced (shared/silver_people.py, 8.00.00 G95): a CSV correction that
replaces an author, an address or a CSV row id names the field on the item, so an erasure of the old value reads the
Silver version that alone holds it."""
from __future__ import annotations

import re

import pytest

from shared.csv_updates import csv_update
from shared.silver_people import REPLACED_PEOPLE_FIELD, replaced_people_marker

NOW = '2026-11-20T09:00:00+00:00'


@pytest.mark.parametrize(('stored', 'fields', 'expected'), [
    ({'author': 'Jane'}, {'author': 'John'}, ['author']),
    ({'author': 'Jane'}, {'author': None}, ['author']),
    ({'csv_row_id': 'r1'}, {'csv_row_id': 'r2'}, ['csv_row_id']),
    ({'metadata': {'email': 'jane@example.com'}}, {'metadata': {'email': 'john@example.com'}}, ['email']),
    ({'metadata': {'submitter_email': 'Jane@Example.com'}}, {'metadata': None}, ['email']),
    ({'author': 'Jane', REPLACED_PEOPLE_FIELD: ['email']}, {'author': 'John'}, ['author', 'email']),
])
def test_a_replaced_value_names_its_field(stored, fields, expected):
    assert replaced_people_marker(stored, fields) == {REPLACED_PEOPLE_FIELD: expected}


@pytest.mark.parametrize(('stored', 'fields'), [
    ({'author': 'Jane'}, {'author': 'Jane'}),
    ({}, {'author': 'John'}),
    ({'author': 'Jane'}, {'title': 'x'}),
    ({'metadata': {'email': 'jane@example.com'}}, {'metadata': {'email': 'JANE@example.com', 'app': '2'}}),
    ({'metadata': {'app': '1'}}, {'metadata': {'email': 'new@example.com'}}),
])
def test_a_change_that_replaces_no_value_names_nothing(stored, fields):
    assert replaced_people_marker(stored, fields) == {}


def _stored() -> dict:
    """A CSV row's stored item, filed by Jane Doe."""
    return {'pk': 'SOURCE#web', 'sk': 'FEEDBACK#f1', 'csv_content_hash': 'a' * 32, 'csv_dataset': 'reviews',
            'csv_row_id': 'r1', 'author': 'Jane Doe'}


def _csv(stored: dict, author: str) -> dict:
    raw = {'csv_content_hash': 'b' * 32, 'csv_dataset': 'reviews', 'csv_row_id': 'r1', 'author': author,
           'text': 'same text', 'source_platform': 'web'}
    return csv_update(stored, raw, 'allow', NOW)


def test_a_csv_correction_of_the_author_names_it_on_the_item():
    kwargs = _csv(_stored(), 'John Roe')
    names = kwargs['ExpressionAttributeNames']
    alias = next(alias for alias, name in names.items() if name == REPLACED_PEOPLE_FIELD)
    # The whole placeholder after `alias = ` (`:f1` is a prefix of `:f10`, so a substring match finds the wrong one).
    placeholder = re.search(rf'{re.escape(alias)} = (:\w+)', kwargs['UpdateExpression'])
    assert placeholder is not None
    value = kwargs['ExpressionAttributeValues'][placeholder.group(1)]
    assert value == ['author']


def test_a_csv_correction_that_keeps_the_author_names_nothing():
    assert REPLACED_PEOPLE_FIELD not in _csv(_stored(), 'Jane Doe')['ExpressionAttributeNames'].values()
