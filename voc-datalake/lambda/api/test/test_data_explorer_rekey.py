"""PUT /data-explorer/feedback across the feedback re-key (8.00.00, G22/G23; shared/feedback_rekey.py): an edit of a
re-key copy, whichever key the editor sent, lands on the copy and, until the scope's re-key is done, on its original
too (which keeps no index key); a review stored under its old brand key and not copied yet is found by its id."""
from unittest.mock import patch

import boto3
import pytest
from category_access_fixtures import CATEGORIES_CONFIG
from moto import mock_aws
from moto_helpers import CATEGORY_EDIT_ADMIN_CLAIMS as ADMIN_CLAIMS
from moto_helpers import CATEGORY_EDIT_ITEM as ITEM
from moto_helpers import invoke, rest_event, seeded_category_edit_tables

import data_explorer_handler
from shared import feedback_rekey
from shared.feedback_rekey import REKEY_OF, REKEYED_TO
from shared.test.source_profile_fixtures import no_source_profiles

_no_profiles = pytest.fixture(autouse=True)(no_source_profiles)

ORIGINAL_KEY = {'pk': 'SOURCE#Example Air', 'sk': ITEM['sk']}
COPY = {**ITEM, 'source_platform': 'web', REKEY_OF: ORIGINAL_KEY}
ORIGINAL = {**{name: value for name, value in COPY.items() if not name.startswith('gsi') and name != REKEY_OF},
            **ORIGINAL_KEY, REKEYED_TO: {'pk': ITEM['pk'], 'sk': ITEM['sk']}}


@pytest.fixture(autouse=True)
def _fresh_marks():
    feedback_rekey.reset_cache()
    yield
    feedback_rekey.reset_cache()


def _tables(*items: dict):
    feedback, aggregates = seeded_category_edit_tables(items[0], CATEGORIES_CONFIG)
    for item in items[1:]:
        feedback.put_item(Item=item)
    return feedback, aggregates


def _save(aggregates, lambda_context, data):
    event = rest_event('PUT', '/data-explorer/feedback', claims=ADMIN_CLAIMS, body={'feedback_id': 'f1', 'data': data})
    with patch.object(data_explorer_handler, 'dynamodb', boto3.resource('dynamodb', region_name='us-east-1')), \
            patch.object(data_explorer_handler, 'FEEDBACK_TABLE', 'feedback'):
        return invoke(data_explorer_handler, event, lambda_context, aggregates=aggregates)


def _get(feedback, key: dict) -> dict:
    return feedback.get_item(Key=key)['Item']


@pytest.mark.parametrize('sent', [COPY, ORIGINAL], ids=['the copy', 'its moved original'])
def test_an_edit_lands_on_the_copy_and_its_original(lambda_context, sent):
    with mock_aws():
        feedback, aggregates = _tables(COPY, ORIGINAL)
        status, body = _save(aggregates, lambda_context, {**sent, 'original_text': 'edited'})
        copy, original = _get(feedback, {'pk': ITEM['pk'], 'sk': ITEM['sk']}), _get(feedback, ORIGINAL_KEY)
    assert status == 200, body
    assert copy['original_text'] == original['original_text'] == 'edited'
    assert not any(name.startswith('gsi') for name in original)


def test_a_review_not_copied_yet_is_found_under_its_old_key(lambda_context):
    old = {**ITEM, 'pk': 'SOURCE#Example Air', 'source_platform': 'web'}
    with mock_aws():
        feedback, aggregates = _tables(old)
        status, body = _save(aggregates, lambda_context, {**old, 'original_text': 'edited'})
        assert _get(feedback, {'pk': old['pk'], 'sk': old['sk']})['original_text'] == 'edited'
    assert status == 200, body
