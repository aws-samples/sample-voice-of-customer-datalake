"""A document sentence traced back to the lake (shared/document_lineage.py; TENETS.md D4; G138).

The sentences and their citations are read from the document's text; each cited review is resolved, as the caller
may see it, to its Silver row's provenance and its raw bucket keys (the Bronze versions in its item folder and its
Silver history), listed only under its own scope's roots. The feedback table is moto's; the bucket is a small fake
that answers ListObjectsV2 by prefix, so a case can tell which prefixes were listed.
"""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from moto import mock_aws

from shared import document_lineage as dl
from shared.category_access import UNRESTRICTED, CategoryScope
from shared.exceptions import ValidationError
from shared.feedback_partitions import feedback_id_partition
from shared.persona_grounding import Reader
from shared.test.moto_tables import create_feedback_table_by_date_and_id
from shared.time_budget import WalkBudget
from shared.ws_repo import WorkspaceScope

BUCKET = 'raw-bucket'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
FOLDER = 'raw/web/2026/11/27/f1/'
CURRENT = f'{FOLDER}0123456789abcdef.json'
OLDER = f'{FOLDER}fedcba9876543210.json'
SILVER = 'silver/web/f1/20261127T090000000000Z-0a1b2c3d.json'
MOMENT = datetime(2026, 11, 27, 9, 0, tzinfo=UTC)


class FakeBucket:
    """ListObjectsV2 by prefix over fixed keys (sorted, as S3 lists them), recording every prefix asked."""

    def __init__(self, keys: list[str]) -> None:
        self.keys = sorted(keys)
        self.prefixes: list[str] = []

    def list_objects_v2(self, *, Bucket: str, Prefix: str, MaxKeys: int) -> dict[str, Any]:
        assert Bucket == BUCKET
        self.prefixes.append(Prefix)
        found = [key for key in self.keys if key.startswith(Prefix)]
        return {'Contents': [{'Key': key, 'LastModified': MOMENT} for key in found[:MaxKeys]],
                'IsTruncated': len(found) > MaxKeys}


def _review(scope: WorkspaceScope | None, feedback_id: str, **extra: Any) -> dict[str, Any]:
    prefix = f'WS#{scope.ws}#' if scope is not None else ''
    return {'pk': f'{prefix}SOURCE#web', 'sk': f'FEEDBACK#{feedback_id}', 'feedback_id': feedback_id,
            'gsi4pk': feedback_id_partition(scope, feedback_id), 'gsi1pk': f'{prefix}DATE#2026-11-27',
            'gsi1sk': f'2026-11-27T09:00:00+00:00#{feedback_id}', 'source_platform': 'web', 'category': 'delivery',
            'sentiment_label': 'negative', 'original_text': 'The parcel came two weeks late',
            'author': 'A. Traveller', 'processed_at': '2026-11-27T09:00:00+00:00', **extra}


@pytest.fixture
def feedback() -> Iterator[Any]:
    with mock_aws():
        table = create_feedback_table_by_date_and_id('feedback')
        table.put_item(Item=_review(None, 'f1', s3_raw_uri=f's3://{BUCKET}/{CURRENT}', pipeline_version='8.0.0'))
        table.put_item(Item=_review(None, 'f2', category='billing'))
        table.put_item(Item=_review(None, 'app1', tags=['voc_app']))
        yield table


def _reader(table: Any, scope: CategoryScope = UNRESTRICTED) -> Reader:
    return Reader(projects_table=None, feedback_table=table, scope=scope)


def _bucket() -> FakeBucket:
    return FakeBucket([OLDER, CURRENT, SILVER, 'raw/web/2026/11/27/f10/aaaaaaaaaaaaaaaa.json'])


def _document(content: str, **extra: Any) -> dict[str, Any]:
    return {'document_id': 'd1', 'document_type': 'focus_group', 'content': content, **extra}


def _lineage(table: Any, document: dict, *, ids: object = None, bucket: FakeBucket | None = None,
             scope: CategoryScope = UNRESTRICTED, workspace: WorkspaceScope | None = None) -> dict[str, Any]:
    lake = dl.Lake(bucket if bucket is not None else _bucket(), BUCKET)
    return dl.lineage(_reader(table, scope), lake, document, ids, workspace=workspace)


# ── Sentences ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_each_citing_sentence_keeps_its_place_words_and_ids():
    content = ('# Round 1\nAda: Delivery is slow. [fb:f1] I wait **weeks** [fb:f2].\n'
               'Bo: Prices are fine.\nBo: Refunds take long.\n[fb:f2] [fb:f1]')
    sentences, truncated = dl.cited_sentences(content)
    assert truncated is False
    assert sentences == [
        {'index': 1, 'text': 'Ada: Delivery is slow.', 'feedback_ids': ['f1']},
        {'index': 2, 'text': 'I wait weeks .', 'feedback_ids': ['f2']},
        {'index': 4, 'text': 'Bo: Refunds take long.', 'feedback_ids': ['f2', 'f1']},
    ]


def test_an_ids_underscores_are_read_from_the_raw_text():
    sentences, _ = dl.cited_sentences('Seen twice [fb:a__b].')
    assert sentences[0]['feedback_ids'] == ['a__b']


def test_no_text_cites_nothing():
    assert dl.cited_sentences(None) == ([], False)
    assert dl.cited_sentences('No citation here. None at all.') == ([], False)


def test_past_the_cap_the_sentences_say_so(monkeypatch):
    monkeypatch.setattr(dl, 'MAX_SENTENCES', 2)
    sentences, truncated = dl.cited_sentences('A [fb:a]. B [fb:b]. C [fb:c].')
    assert ([s['feedback_ids'] for s in sentences], truncated) == ([['a'], ['b']], True)


# ── Resolution ─────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_cited_review_is_resolved_to_its_silver_row_and_its_raw_keys(feedback):
    bucket = _bucket()
    answer = _lineage(feedback, _document('Late. [fb:f1]'), bucket=bucket)
    review = answer['reviews'][0]
    at = MOMENT.isoformat()
    assert review == {
        'feedback_id': 'f1', 'status': 'resolved', 'source_platform': 'web',
        'processed_at': '2026-11-27T09:00:00+00:00', 'category': 'delivery', 'sentiment_label': 'negative',
        'pipeline_version': '8.0.0',
        'raw': {'archived': True, 'current': CURRENT, 'truncated': False, 'versions': [
            {'key': CURRENT, 'last_modified': at}, {'key': OLDER, 'last_modified': at}]},
        'silver': {'versions': [{'key': SILVER, 'last_modified': at}], 'truncated': False},
    }
    # The folder's own prefix (its trailing slash keeps `f10`'s folder out), and never the review's words or author.
    assert bucket.prefixes == [FOLDER, 'silver/web/f1/']
    assert 'original_text' not in review
    assert 'author' not in review
    assert (answer['traced_by'], answer['cited_ids'], answer['pending_ids']) == ('citations', ['f1'], [])


def test_a_legacy_archive_is_listed_first_beside_its_folder(feedback):
    legacy = 'raw/web/2026/11/27/f2.json'
    feedback.put_item(Item=_review(None, 'f2', s3_raw_uri=f's3://{BUCKET}/{legacy}'))
    raw = _lineage(feedback, _document('Billing. [fb:f2]'))['reviews'][0]['raw']
    assert (raw['current'], raw['versions']) == (legacy, [{'key': legacy, 'last_modified': None}])


@pytest.mark.parametrize('uri', [
    None, 's3://another-bucket/raw/web/2026/11/27/f2/0123456789abcdef.json', f's3://{BUCKET}/silver/web/f2/x.json',
    f's3://{BUCKET}/ws/{WS}/raw/web/2026/11/27/f2/0123456789abcdef.json',
])
def test_a_raw_uri_outside_the_reviews_own_bronze_root_lists_nothing(feedback, uri):
    """No copy (a redact source), another bucket, another tier, a workspace's root for a deployment review."""
    if uri is not None:
        feedback.put_item(Item=_review(None, 'f2', s3_raw_uri=uri))
    bucket = _bucket()
    raw = _lineage(feedback, _document('Billing. [fb:f2]'), bucket=bucket)['reviews'][0]['raw']
    assert raw == {'archived': False, 'current': None, 'versions': [], 'truncated': False}
    assert bucket.prefixes == ['silver/web/f2/']


def test_a_listing_past_its_page_says_truncated(feedback, monkeypatch):
    monkeypatch.setattr(dl, 'MAX_KEYS', 1)
    raw = _lineage(feedback, _document('Late. [fb:f1]'))['reviews'][0]['raw']
    assert (len(raw['versions']), raw['truncated']) == (1, True)


def test_hidden_erased_unknown_and_app_feedback_are_one_unavailable_answer(feedback):
    delivery_only = CategoryScope(all=False, categories=frozenset({'delivery'}))
    answer = _lineage(feedback, _document('A [fb:f2]. B [fb:gone]. C [fb:app1]. D [fb:f1].'), scope=delivery_only)
    assert [(r['feedback_id'], r['status']) for r in answer['reviews']] == [
        ('f2', 'unavailable'), ('gone', 'unavailable'), ('app1', 'unavailable'), ('f1', 'resolved')]
    assert answer['reviews'][0] == {'feedback_id': 'f2', 'status': 'unavailable'}


def test_a_workspaces_review_is_its_own_and_listed_under_its_own_root(feedback):
    scope = WorkspaceScope(WS)
    key = f'ws/{WS}/raw/web/2026/11/27/f1/0123456789abcdef.json'
    feedback.put_item(Item=_review(scope, 'f1', category='billing', s3_raw_uri=f's3://{BUCKET}/{key}'))
    bucket = FakeBucket([key, CURRENT])
    review = _lineage(feedback, _document('Late. [fb:f1]'), bucket=bucket, workspace=scope)['reviews'][0]
    assert (review['category'], review['raw']['current']) == ('billing', key)
    assert bucket.prefixes == [f'ws/{WS}/raw/web/2026/11/27/f1/', f'ws/{WS}/silver/web/f1/']
    # Another workspace's request finds nothing of it.
    other = _lineage(feedback, _document('Late. [fb:f1]'), workspace=WorkspaceScope(OTHER_WS))['reviews'][0]
    assert other == {'feedback_id': 'f1', 'status': 'unavailable'}


def test_without_a_bucket_nothing_is_listed(feedback):
    answer = dl.lineage(_reader(feedback), dl.Lake(None, ''), _document('Late. [fb:f1]'), None, workspace=None)
    review = answer['reviews'][0]
    assert (review['raw']['archived'], review['silver']['versions']) == (False, [])


# ── What is traced, and the bounds ─────────────────────────────────────────────────────────────────────────────

def test_a_document_that_cites_nothing_is_traced_by_the_reviews_it_was_written_from(feedback):
    document = _document('# PR/FAQ\nA launch.', document_type='prfaq', input_feedback_ids=['f1', 'f2', 'f1', 7])
    answer = _lineage(feedback, document)
    assert (answer['traced_by'], answer['evidence_count'], answer['sentences']) == ('evidence', 2, [])
    assert [r['feedback_id'] for r in answer['reviews']] == ['f1', 'f2']


def test_past_the_cap_the_rest_are_pending(feedback, monkeypatch):
    monkeypatch.setattr(dl, 'MAX_RESOLVED', 2)
    answer = _lineage(feedback, _document('A [fb:f1] [fb:f2] [fb:x] [fb:y].'))
    assert [r['feedback_id'] for r in answer['reviews']] == ['f1', 'f2']
    assert (answer['pending_ids'], answer['pending_count']) == (['x', 'y'], 2)


def test_an_exhausted_budget_resolves_nothing_more(feedback):
    spent = WalkBudget(0, clock=lambda: 0.0)
    answer = dl.lineage(_reader(feedback), dl.Lake(_bucket(), BUCKET), _document('A [fb:f1].'), None,
                        workspace=None, budget=spent)
    assert (answer['reviews'], answer['pending_ids']) == ([], ['f1'])


def test_ids_name_a_part_of_either_list(feedback):
    document = _document('A [fb:f1] [fb:f2].', input_feedback_ids=['f9'])
    answer = _lineage(feedback, document, ids=' f2 , f9,f2')
    assert [r['feedback_id'] for r in answer['reviews']] == ['f2', 'f9']


@pytest.mark.parametrize('ids', ['f1,other', ['f1'], ','.join(f'f{n}' for n in range(30))])
def test_ids_outside_the_document_or_past_the_cap_are_a_400(feedback, ids):
    document = _document(' '.join(f'[fb:f{n}].' for n in range(30)))
    with pytest.raises(ValidationError):
        _lineage(feedback, document, ids=ids)


@pytest.mark.parametrize('ids', [None, '', '  '])
def test_no_ids_is_the_default_list(ids):
    assert dl.requested_ids(ids, ['f1']) is None
