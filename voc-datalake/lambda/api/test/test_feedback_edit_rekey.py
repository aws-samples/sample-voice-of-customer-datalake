"""PUT /feedback/{id}/category and /dimensions across the feedback re-key (8.00.00, G22/G23; shared/feedback_rekey.py):
the edit finds the review by its id (gsi4 lists the copy, never the moved original) and, until the scope's re-key is
done, writes the change onto the original too, which keeps no index key; once done, the original is left as it is."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from category_access_fixtures import CATEGORIES_CONFIG
from feedback_edit_fixtures import ADMIN_CLAIMS, ITEM
from moto import mock_aws
from moto_helpers import invoke, rest_event, seeded_category_edit_tables

import feedback_edit_handler
from shared import feedback_rekey
from shared.feedback_rekey import REKEY_OF, REKEYED_TO

ORIGINAL_KEY = {'pk': 'SOURCE#Example Air', 'sk': ITEM['sk']}
COPY = {**ITEM, REKEY_OF: ORIGINAL_KEY, 'source_platform': 'web'}
ORIGINAL = {**{name: value for name, value in ITEM.items() if not name.startswith('gsi')}, **ORIGINAL_KEY,
            'source_platform': 'web', REKEYED_TO: {'pk': ITEM['pk'], 'sk': ITEM['sk']}}


@pytest.fixture(autouse=True)
def _fresh_marks():
    feedback_rekey.reset_cache()
    yield
    feedback_rekey.reset_cache()


@pytest.fixture
def world() -> Iterator[tuple[Any, Any]]:
    with mock_aws():
        feedback, aggregates = seeded_category_edit_tables(COPY, CATEGORIES_CONFIG)
        feedback.put_item(Item=ORIGINAL)
        yield feedback, aggregates


def _put(world, lambda_context, path: str, body: dict) -> tuple[int, Any]:
    feedback, aggregates = world
    event = rest_event('PUT', f'/feedback/f1/{path}', claims=ADMIN_CLAIMS, body=body, path_params={'id': 'f1'})
    return invoke(feedback_edit_handler, event, lambda_context, feedback=feedback, aggregates=aggregates)


def _get(world, key: dict) -> dict:
    return world[0].get_item(Key=key)['Item']


def test_a_category_edit_of_a_copy_reaches_its_original_before_the_mark(world, lambda_context):
    status, body = _put(world, lambda_context, 'category', {'category': 'billing'})

    assert status == 200, body
    copy, original = _get(world, {'pk': ITEM['pk'], 'sk': ITEM['sk']}), _get(world, ORIGINAL_KEY)
    assert (copy['category'], copy['gsi2pk']) == ('billing', 'CATEGORY#billing')
    assert original['category'] == 'billing'
    assert original['category_source'] == copy['category_source'] == 'manual'
    assert not any(name.startswith('gsi') for name in original)  # the index keys stay the copy's alone
    assert original[REKEYED_TO] == {'pk': ITEM['pk'], 'sk': ITEM['sk']}
    assert REKEY_OF not in original


def test_a_dimensions_edit_too(world, lambda_context):
    status, body = _put(world, lambda_context, 'dimensions', {'tags': ['vip']})

    assert status == 200, body
    assert _get(world, ORIGINAL_KEY)['tags'] == ['vip']


def test_after_the_mark_the_original_is_left_as_it_is(world, lambda_context):
    world[1].put_item(Item={'pk': 'FEEDBACK_REKEY', 'sk': 'MARK', 'all_scopes': True})

    status, _ = _put(world, lambda_context, 'category', {'category': 'billing'})

    assert status == 200
    assert _get(world, {'pk': ITEM['pk'], 'sk': ITEM['sk']})['category'] == 'billing'
    assert _get(world, ORIGINAL_KEY)['category'] == 'delivery'
