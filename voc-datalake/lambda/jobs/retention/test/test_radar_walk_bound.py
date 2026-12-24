"""voc-retention: a workspace job's Radar walk reaches every brand its owner list names, whatever the brand key's
letters (radar_walk.py; voc-lead's VBF row of 12-08, 01:02).

The walk's owner-list read stopped at the workspace's Radar prefix plus U+FFFF (``_PAST_THE_LAST``), on the premise
that a brand key holds only ``[a-z0-9_-]``, as ``shared.radar_brands.is_brand_key`` holds every new brand. 7.434.00's
M2 Radar step admits a legacy brand keyed by any fixed point of ``brand_key(label)``, which keeps letters of any
script, those past the Basic Multilingual Plane too (``brand_key('\\U0001D400cme Labs')`` is ``'\\U0001D400cme-labs'``),
and copies it into default. DynamoDB orders sort keys by their UTF-8 bytes, so such a key sorts after the bound: its
review partitions were never read (TENETS.md D5's 7.434.00 gap). The read is now bounded by the prefix itself
(``begins_with``). The reviews here are written by the store's own writer under such a key, as the copy writes them.
"""
from __future__ import annotations

from typing import Any, Final

from jobs.retention import handler, radar_walk
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_radar_workspace_erasure import JANE, _present, _store
from jobs.retention.test.test_workspace_erasure import WS
from shared import radar_store, retention
from shared.radar_brands import brand_key
from shared.ws_repo import WorkspaceScope

#: A brand whose key holds a letter past the BMP (U+1D400, MATHEMATICAL BOLD CAPITAL A), as brand_key keeps it.
WIDE_BRAND: Final = brand_key('\U0001D400cme Labs')


def _store_wide(aws: dict[str, Any], feedback_id: str = 'r9') -> dict[str, Any]:
    """Jane's review of the wide brand in ``WS``'s Radar, stored by the processor's own writer (its owner-list row
    first)."""
    scope = WorkspaceScope(WS)
    review = {'feedback_id': feedback_id, 'source_id': feedback_id, 'source_platform': 'web', 'date': '2026-11-20',
              'source_created_at': '2026-11-20', 'author': JANE, 'metadata': {}, 'category': 'delivery',
              'sentiment_label': 'negative'}
    stored = radar_store.radar_item(review, WIDE_BRAND, 'Acme Labs', workspace=scope)
    assert radar_store.store_item(aws['radar'], WIDE_BRAND, stored, workspace=scope)
    return stored


def test_a_workspace_job_erases_a_review_of_a_brand_keyed_past_the_bmp(aws, worker_context):
    wide = _store_wide(aws)
    narrow = _store(aws, WS)

    result = handler.handle_event(workspace_job(aws, 'author', JANE), worker_context)

    assert (result['status'], result.get('deleted_radar_items')) == ('completed', 2)
    assert (_present(aws, wide), _present(aws, narrow)) == (False, False)


def test_the_walk_lists_both_brands_partitions_page_by_page(aws):
    wide, narrow = _store_wide(aws), _store(aws, WS)
    page = radar_walk.owned_review_pages(aws['radar'], WorkspaceScope(WS), retention.erase_filter(
        'author', JANE, None, retention.STORE_RADAR, WorkspaceScope(WS)), 1)
    found, cursor = [], None
    for _ in range(20):
        answer = page(cursor)
        found.extend(answer['Items'])
        cursor = answer.get('LastEvaluatedKey')
        if cursor is None:
            break

    assert sorted(row['pk'] for row in found) == sorted([wide['pk'], narrow['pk']])
