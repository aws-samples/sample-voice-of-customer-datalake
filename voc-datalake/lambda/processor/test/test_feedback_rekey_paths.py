"""The processor across the feedback re-key (8.00.00, G22/G23; shared/feedback_rekey.py): a new item is keyed by its
source alone, never the brand; a workspace's item carries the workspace's own brand (or its source); and until a
scope's re-key is done a review stored under its old brand key is still found (a resend is a duplicate, an issue's
newer copy refreshes it), a copy's refresh is written onto its original too, and after the mark only the new key is
read. Driven through the real ``record_handler`` against moto, with gsi4-by-feedback-id as the stack builds it."""
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from unittest.mock import patch

import boto3
import pytest

from processor import handler
from processor.test import test_source_updates as issues
from shared import feedback_rekey, workspace_brand
from shared.feedback_rekey import REKEY_OF, REKEYED_TO
from shared.source_profiles import SourceSettings
from shared.test.moto_tables import create_pk_sk_table

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BRAND = 'Example Air'


@pytest.fixture(autouse=True)
def _fresh_caches():
    feedback_rekey.reset_cache()
    workspace_brand.reset_cache()
    handler._settings_cache[('dimensions', WS)] = (float('inf'), [])
    handler._settings_cache[('sources', WS)] = (float('inf'), SourceSettings(
        [{'id': 'webscraper', 'label': 'Reviews', 'pii': 'allow'},
         {'id': 'github_issues', 'label': 'Issues', 'pii': 'allow'}], None))
    yield
    feedback_rekey.reset_cache()
    workspace_brand.reset_cache()


def _feedback_with_gsi4() -> Any:
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    return resource.create_table(
        TableName='test-feedback-rekey', BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}, {'AttributeName': 'sk', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': name, 'AttributeType': 'S'} for name in ('pk', 'sk', 'gsi4pk')],
        GlobalSecondaryIndexes=[{'IndexName': 'gsi4-by-feedback-id', 'Projection': {'ProjectionType': 'ALL'},
                                 'KeySchema': [{'AttributeName': 'gsi4pk', 'KeyType': 'HASH'}]}])


@contextmanager
def world(answers: list[dict] | None = None) -> Iterator[tuple[Any, Any, Any]]:
    """``issues.world`` with a gsi4-capable voc-feedback and a voc-aggregates (the marks, a workspace's brand)."""
    with issues.world(answers) as (_, llm):
        feedback = _feedback_with_gsi4()
        aggregates = create_pk_sk_table('test-aggregates')
        with patch.object(handler, 'feedback_table', feedback), patch.object(handler, 'aggregates_table', aggregates), \
                patch('shared.workspace_brand.get_aggregates_table', return_value=aggregates):
            yield feedback, llm, aggregates


def review(**fields: Any) -> dict:
    return {'id': 'rev-1', 'source_platform': 'webscraper', 'source_channel': 'reviews', 'text': 'Late parcel again',
            'created_at': '2026-01-01T00:00:00Z', 'brand_name': BRAND, **fields}


def _stored_under_old_key(feedback: Any, message: dict, prefix: str = '') -> dict:
    """The review as a release before 8.00.00 stored it: keyed by the brand, its gsi4 key on it."""
    feedback_id = handler.feedback_id_of(message)
    item = {'pk': f'{prefix}SOURCE#{BRAND}', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
            'gsi4pk': f'{prefix}FEEDBACK#{feedback_id}', 'source_platform': message['source_platform'],
            'brand_name': BRAND, 'original_text': message['text'], 'date': '2026-01-02',
            'issue_attributes': message.get('issue_attributes')}
    item = {name: value for name, value in item.items() if value is not None}
    feedback.put_item(Item=item)
    return item


def _copied(feedback: Any, original: dict) -> dict[str, str]:
    """``original`` as the copy script leaves it: its copy at the source's key holding the index keys, the original
    naming it and holding none. The copy's key."""
    copy_key = {'pk': f"SOURCE#{original['source_platform']}", 'sk': original['sk']}
    feedback.put_item(Item={**original, **copy_key, REKEY_OF: {'pk': original['pk'], 'sk': original['sk']}})
    feedback.put_item(Item={**{k: v for k, v in original.items() if k != 'gsi4pk'}, REKEYED_TO: copy_key})
    return copy_key


def _items(feedback: Any) -> dict[str, dict]:
    return {item['pk']: item for item in feedback.scan()['Items']}


class TestNewKeys:
    def test_a_new_item_is_keyed_by_its_source_and_keeps_the_brand_as_its_label(self):
        with world() as (feedback, _, _):
            issues.deliver(review())
            (item,) = _items(feedback).values()
        assert item['pk'] == 'SOURCE#webscraper'
        assert item['brand_name'] == BRAND

    def test_a_workspace_item_carries_the_workspaces_own_brand_never_the_deployments(self):
        with world() as (feedback, _, aggregates):
            aggregates.put_item(Item={'pk': f'WS#{WS}#SETTINGS#brand', 'sk': 'config', 'brand_name': 'Initech'})
            issues.deliver(review(workspace_id=WS))
            (item,) = _items(feedback).values()
        assert item['pk'] == f'WS#{WS}#SOURCE#webscraper'
        assert item['brand_name'] == 'Initech'

    def test_a_workspace_with_no_brand_labels_its_item_with_the_source(self):
        with world() as (feedback, _, _):
            issues.deliver(review(workspace_id=WS))
            (item,) = _items(feedback).values()
        assert item['brand_name'] == 'webscraper'


class TestBeforeTheMark:
    def test_a_resend_of_a_review_stored_under_its_old_key_is_a_duplicate(self):
        with world() as (feedback, llm, _):
            _stored_under_old_key(feedback, review())
            assert issues.deliver(review()) == {'status': 'skipped', 'reason': 'duplicate'}
            assert set(_items(feedback)) == {f'SOURCE#{BRAND}'}
        assert llm.call_count == 0

    def test_in_a_workspace_too(self):
        with world() as (feedback, _, _):
            _stored_under_old_key(feedback, review(), prefix=f'WS#{WS}#')
            assert issues.deliver(review(workspace_id=WS)) == {'status': 'skipped', 'reason': 'duplicate'}
            assert set(_items(feedback)) == {f'WS#{WS}#SOURCE#{BRAND}'}

    def test_an_issue_stored_under_its_old_key_takes_its_newer_copy_there(self):
        with world() as (feedback, _, _):
            _stored_under_old_key(feedback, issues.issue_message())
            issues.deliver(issues.issue_message(issues.CHANGED, labels=['bug', 'regression']))
            items = _items(feedback)
        assert set(items) == {f'SOURCE#{BRAND}'}
        assert items[f'SOURCE#{BRAND}']['issue_attributes']['labels'] == ['bug', 'regression']

    def test_a_copys_refresh_is_written_onto_its_original_which_keeps_no_index_key(self):
        with world() as (feedback, _, _):
            copy_key = _copied(feedback, _stored_under_old_key(feedback, issues.issue_message()))
            issues.deliver(issues.issue_message(issues.CHANGED, state='closed'))
            items = _items(feedback)
        assert items['SOURCE#github_issues']['issue_attributes']['state'] == 'closed'
        moved = items[f'SOURCE#{BRAND}']
        assert moved['issue_attributes']['state'] == 'closed'
        assert moved[REKEYED_TO] == copy_key
        assert REKEY_OF not in moved
        assert 'gsi4pk' not in moved
        assert 'gsi1pk' not in moved


class TestAfterTheMark:
    def test_only_the_new_key_is_read_and_nothing_is_mirrored(self):
        with world() as (feedback, _, aggregates):
            aggregates.put_item(Item={'pk': 'FEEDBACK_REKEY', 'sk': 'MARK', 'all_scopes': True})
            _copied(feedback, _stored_under_old_key(feedback, issues.issue_message()))
            issues.deliver(issues.issue_message(issues.CHANGED, state='closed'))
            items = _items(feedback)
        assert items['SOURCE#github_issues']['issue_attributes']['state'] == 'closed'
        assert items[f'SOURCE#{BRAND}']['issue_attributes']['state'] == 'open'

    def test_a_review_left_under_its_old_key_is_not_looked_up_once_done(self):
        """The mark is written only once every item of the scope is copied: an item left under an old key then is no
        review a reader takes (here: a resend stores it under its new key)."""
        with world() as (feedback, _, aggregates):
            aggregates.put_item(Item={'pk': 'FEEDBACK_REKEY', 'sk': 'MARK', 'all_scopes': True})
            _stored_under_old_key(feedback, review())
            assert issues.deliver(review())['status'] == 'success'
            assert set(_items(feedback)) == {f'SOURCE#{BRAND}', 'SOURCE#webscraper'}

    def test_a_deployment_born_on_8_00_00_reads_only_the_new_keys(self):
        with world() as (feedback, _, aggregates):
            aggregates.put_item(Item={'pk': 'REVIEW_INDEX', 'sk': 'MARK', 'born': True, 'all_scopes': True})
            _stored_under_old_key(feedback, review(), prefix=f'WS#{WS}#')
            assert issues.deliver(review(workspace_id=WS))['status'] == 'success'
