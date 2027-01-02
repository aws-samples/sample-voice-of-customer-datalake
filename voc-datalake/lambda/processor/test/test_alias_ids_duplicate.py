"""A review stored under one of a message's ``alias_ids`` is that review (8.00.00, ingestion-plugins-05 #2): a Web
Reviews target that switches its read method, or a relayed review stored under the key before its text prefix, is
skipped as a duplicate, never stored twice. The stored item keeps its id. Through the real ``record_handler``.

The skipped copy's raw archive is under its OWN stem, which no item names: its folder joins the stored item's
``also_archived_as`` (shared/raw_archive_links.py ``link_alias_archive``), so an erasure of that item deletes it too
(shared/retention.py ``other_archive_folders``; jobs/retention/test/test_other_archive_erasure.py). Before, the
skipped copy's folder was left to a whole-source erasure only.
"""
from __future__ import annotations

import os
from typing import Any, Final
from unittest.mock import patch

from processor import handler
from processor.test import test_source_updates as issues
from processor.test.test_workspace_path import review
from shared import retention

DIGEST: Final = '0123456789abcdef'


def _archived(stem: str, day: str = '2026/12/02', root: str = 'raw/') -> str:
    return f"s3://{os.environ['RAW_DATA_BUCKET']}/{root}webscraper/{day}/{stem}/{DIGEST}.json"


def _delivered(*messages: dict) -> tuple[list[dict], list[dict[str, Any]]]:
    """Each message delivered in order: the outcomes and the stored items, by source id."""
    with issues.world([issues.insights()] * len(messages)) as (feedback, _llm):  # (one model answer per review)
        outcomes = [issues.deliver(message) for message in messages]
        stored = sorted(feedback.scan()['Items'], key=lambda item: str(item['source_id']))
    return outcomes, stored


def test_a_review_stored_under_an_alias_is_a_duplicate():
    outcomes, stored = _delivered(review(id='web_browser'),
                                  review(id='web_relayed', alias_ids=['web_other', 'web_browser']))
    assert (outcomes[1], [item['source_id'] for item in stored]) == (
        {'status': 'skipped', 'reason': 'duplicate'}, ['web_browser'])


def test_an_alias_nothing_is_stored_under_stores_the_review_under_its_own_id():
    outcomes, stored = _delivered(review(id='web_first'), review(id='web_second', alias_ids=['web_other']))
    assert (outcomes[1]['status'], [item['source_id'] for item in stored]) == ('success', ['web_first', 'web_second'])


def test_the_skipped_copys_own_archive_folder_joins_the_stored_item_and_its_erasure():
    """Fails without the link: the copy under ``web_relayed/`` was named by no item."""
    outcomes, (item,) = _delivered(
        review(id='web_browser', s3_raw_uri=_archived('web_browser', '2026/12/01')),
        review(id='web_relayed', alias_ids=['web_browser'], s3_raw_uri=_archived('web_relayed')))
    assert outcomes[1] == {'status': 'skipped', 'reason': 'duplicate'}
    assert item['also_archived_as'] == {'webscraper/2026/12/02/web_relayed'}
    assert 'also_archived_on' not in item
    folders = [other.folder for other in retention.other_archive_folders(item)]
    assert folders == ['raw/webscraper/2026/12/02/web_relayed/']


def test_a_foreign_copy_is_never_linked():
    """Another stem than the record's own id, another scope's root or an upload file: refused at link time."""
    bucket = os.environ['RAW_DATA_BUCKET']
    foreign = [_archived('someone_else'),
               _archived('web_relayed', root='ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/raw/'),
               f's3://{bucket}/raw/csv_upload/2026/12/02/web_relayed.csv',
               _archived('web_relayed').replace(bucket, 'another-bucket')]
    copies = [review(id='web_relayed', alias_ids=['web_browser'], s3_raw_uri=uri) for uri in foreign]
    outcomes, (item,) = _delivered(review(id='web_browser', s3_raw_uri=_archived('web_browser', '2026/12/01')), *copies)
    assert all(outcome == {'status': 'skipped', 'reason': 'duplicate'} for outcome in outcomes[1:])
    assert 'also_archived_as' not in item


def test_a_failed_link_still_skips_the_copy_and_is_counted():
    with patch.object(handler, 'link_alias_archive', side_effect=handler.ClientError(
            {'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow'}}, 'UpdateItem')), \
         patch.object(handler, 'count_metric') as counted:
        outcomes, stored = _delivered(review(id='web_browser'), review(id='web_relayed', alias_ids=['web_browser']))
    assert (outcomes[1], len(stored)) == ({'status': 'skipped', 'reason': 'duplicate'}, 1)
    assert 'AliasArchiveNotLinked' in [call.args[0] for call in counted.call_args_list]
