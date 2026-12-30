"""A raw replay re-applies the source's current PII policy, in the stricter direction only (8.00.00, G135;
jobs/category_reprocess/pii_replay.py, TENETS.md D3).

Against moto: the source profiles are read from the aggregates table the worker reads, the updates really run.
"""
import json
from datetime import UTC, datetime
from typing import ClassVar
from unittest.mock import MagicMock, patch

import pytest

from jobs.category_reprocess import handler, pii_replay
from jobs.category_reprocess.test.test_handler import feedback_item, german_review_nlp
from shared import reprocess_jobs as jobs
from shared.source_profiles import SourceProfilesUnavailable

EMAIL = 'ana@example.com'
TEXT = f'Parcel two weeks late, write to {EMAIL}'


def _profiles(tables, pii: str) -> None:
    tables['aggregates'].put_item(Item={'pk': 'SETTINGS#sources', 'sk': 'config',
                                        'sources': [{'id': 'web', 'label': 'Web', 'pii': pii}]})


def _item(tables) -> dict:
    return tables['feedback'].get_item(Key={'pk': 'SOURCE#web', 'sk': 'FEEDBACK#a'})['Item']


def _replay(tables, worker_context) -> dict:
    job = jobs.start_job(tables['aggregates'], mode='raw', days=0, include_manual=False, started_by='alice',
                         now=datetime.now(UTC), started_by_sub='sub-alice')
    assert job is not None
    handler.run_job({'job_id': job['sk']}, worker_context)
    return jobs.job_view(jobs.get_job(tables['aggregates'], job['sk']) or {})


@pytest.mark.usefixtures('invoke_mock')
class TestRawReplayPolicy:
    INSIGHTS: ClassVar[dict] = {'category': 'shipping', 'subcategory': 'late', 'urgency': 'high',
                                'sentiment_score': -0.5, 'direct_customer_quote': 'two weeks late',
                                'problem_summary': 'Late parcel'}

    @pytest.fixture(autouse=True)
    def model(self):
        model = MagicMock(return_value=json.dumps(self.INSIGHTS))
        with german_review_nlp({}), patch('shared.categorization.converse', model):
            yield model

    @staticmethod
    def _model_read(model: MagicMock) -> str:
        return json.dumps([str(call) for call in model.call_args_list])

    def test_a_stricter_policy_today_redacts_the_stored_texts_and_the_models_input(self, tables, worker_context,
                                                                                  model, kept_versions):
        _profiles(tables, 'redact')
        tables['feedback'].put_item(Item=feedback_item(
            'a', original_text=TEXT, title=f'From {EMAIL}', author='Ana Example',
            metadata={'email': EMAIL, 'order': 'A-1'}, normalized_text=f'Old translation for {EMAIL}'))
        view = _replay(tables, worker_context)
        after = _item(tables)
        assert view['updated'] == 1
        assert after['pii_policy'] == 'redact'
        assert EMAIL not in after['original_text']
        assert '[EMAIL]' in after['original_text']
        assert EMAIL not in after['title']
        assert 'author' not in after
        assert after['metadata'] == {'email': '[EMAIL]', 'order': 'A-1'}
        assert after['category'] == 'shipping'
        assert EMAIL not in self._model_read(model)
        # The version kept first holds the stricter texts, the old translation redacted too, and says so.
        redaction = kept_versions.call_args.kwargs['redaction']
        assert EMAIL not in json.dumps(redaction.fields, default=str)
        assert redaction.fields['normalized_text'] == 'Old translation for [EMAIL]'
        assert redaction.fields['author'] is None
        assert redaction.stamp['change_reason'] == 'reprocess'

    def test_summary_only_today_keeps_derived_fields_only(self, tables, worker_context):
        _profiles(tables, 'summary_only')
        tables['feedback'].put_item(Item=feedback_item('a', original_text=TEXT, author='Ana Example',
                                                       metadata={'email': EMAIL}))
        _replay(tables, worker_context)
        after = _item(tables)
        assert after['pii_policy'] == 'summary_only'
        assert after['original_text'] == 'Late parcel'
        for field in ('normalized_text', 'direct_customer_quote', 'author', 'title', 'metadata'):
            assert field not in after

    def test_a_looser_policy_today_never_loosens_a_review(self, tables, worker_context, model, kept_versions):
        """Stored redacted, its source allows today: the archived raw item (kept while it allowed) is redacted before
        the model reads it, and the stored texts and policy stay."""
        _profiles(tables, 'allow')
        tables['feedback'].put_item(Item=feedback_item('a', pii_policy='redact', original_text='Parcel late [EMAIL]',
                                                       s3_raw_uri='s3://bucket/raw/web/a.json'))
        archived = {'text': TEXT, 'source_platform': 'web', 'source_channel': 'reviews', 'rating': 1}
        with patch.object(handler, '_raw_record_from_s3', return_value=archived):
            _replay(tables, worker_context)
        after = _item(tables)
        assert after['pii_policy'] == 'redact'
        assert after['original_text'] == 'Parcel late [EMAIL]'
        assert EMAIL not in self._model_read(model)
        assert kept_versions.call_args.kwargs['redaction'] is None

    def test_an_allowed_review_of_an_allowing_source_replays_as_before(self, tables, worker_context, model,
                                                                      kept_versions):
        _profiles(tables, 'allow')
        tables['feedback'].put_item(Item=feedback_item('a', original_text=TEXT, author='Ana Example'))
        _replay(tables, worker_context)
        after = _item(tables)
        assert 'pii_policy' not in after
        assert after['original_text'] == TEXT
        assert after['author'] == 'Ana Example'
        assert EMAIL in self._model_read(model)
        assert kept_versions.call_args.kwargs['redaction'] is None

    def test_an_unreadable_profile_fails_the_review_and_leaves_it(self, tables, worker_context):
        tables['feedback'].put_item(Item=feedback_item('a', original_text=TEXT))
        with patch.object(pii_replay, 'cached_source_profile_strict', side_effect=SourceProfilesUnavailable):
            view = _replay(tables, worker_context)
        assert view['failed'] == 1
        assert _item(tables)['category'] == 'billing'


@pytest.mark.parametrize(('stored', 'current', 'expected'), [
    (None, 'allow', pii_replay.ReplayPolicy('allow', tightened=False)),
    (None, 'redact', pii_replay.ReplayPolicy('redact', tightened=True)),
    ('redact', 'summary_only', pii_replay.ReplayPolicy('summary_only', tightened=True)),
    ('summary_only', 'redact', pii_replay.ReplayPolicy('summary_only', tightened=False)),
    ('redact', 'allow', pii_replay.ReplayPolicy('redact', tightened=False)),
    ('a-later-policy', 'redact', pii_replay.ReplayPolicy('summary_only', tightened=False)),
])
def test_the_replay_policy_is_the_stricter_of_the_stored_and_todays(stored, current, expected):
    item = {'pk': 'SOURCE#web', 'source_platform': 'web', **({'pii_policy': stored} if stored else {})}
    with patch.object(pii_replay, 'cached_source_profile_strict', return_value={'pii': current}):
        assert pii_replay.replay_policy(item) == expected


def test_a_workspace_review_reads_its_own_workspaces_profiles():
    ws = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
    reader = MagicMock(return_value={'pii': 'redact'})
    with patch.object(pii_replay, 'cached_source_profile_strict', reader):
        pii_replay.replay_policy({'pk': f'WS#{ws}#SOURCE#web', 'source_platform': 'web'})
    source, scope = reader.call_args.args
    assert source == 'web'
    assert scope.ws == ws
