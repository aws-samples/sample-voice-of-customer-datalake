"""An item received again on a later day records that day's archive folder (8.00.00, G94; shared/raw_archive_links.py).

On moto, through the real ``record_handler``: a plugin's review fetched again the next day is a duplicate, and its new
archive folder joins the stored item's ``also_archived_on``, so an erasure deletes it with the item
(jobs/retention/test/test_other_archive_erasure.py). On the old code the duplicate's folder was named by nothing.
"""
from __future__ import annotations

from typing import Any, Final

import pytest

from processor.test.test_csv_updates import deliver, items, world

BUCKET: Final = 'test-raw-data'
DIGEST: Final = '0123456789abcdef'


@pytest.fixture(autouse=True)
def _raw_bucket(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)


def _review(day: str, **extra: Any) -> dict[str, Any]:
    """A scraper's review as its ingestor queues it, archived the day it was read."""
    return {'id': 'rev-1', 'source_platform': 'webscraper', 'source_channel': 'review', 'text': 'Late again',
            'created_at': '2026-12-01T00:00:00Z', 'pii_policy_applied': 'allow',
            's3_raw_uri': f's3://{BUCKET}/raw/webscraper/{day}/rev-1/{DIGEST}.json', **extra}


def test_a_review_read_again_the_next_day_records_that_days_folder() -> None:
    with world() as (feedback, _llm):
        deliver(_review('2026/12/01'))
        assert deliver(_review('2026/12/02')) == {'status': 'skipped', 'reason': 'duplicate'}
        (item,) = items(feedback)
    assert item['s3_raw_uri'].endswith(f'/2026/12/01/rev-1/{DIGEST}.json')
    assert item['also_archived_on'] == {'webscraper/2026/12/02'}


def test_a_copy_that_is_not_the_items_own_archive_records_nothing() -> None:
    other_stem = f's3://{BUCKET}/raw/webscraper/2026/12/02/rev-9/{DIGEST}.json'
    upload = f's3://{BUCKET}/raw/csv_upload/2026/12/02/up.csv'
    with world() as (feedback, _llm):
        deliver(_review('2026/12/01'))
        deliver(_review('2026/12/02', s3_raw_uri=other_stem))
        deliver(_review('2026/12/02', s3_raw_uri=upload))
        (item,) = items(feedback)
    assert 'also_archived_on' not in item
