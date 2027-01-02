"""A voice session's transcript saved as a ``persona_interview`` document (7.69.00, shared/voice_transcripts.py), on
moto's DynamoDB and S3: synthetic, the person's turns redacted, the persona's citations kept to its own pack, a key
quote only when it was said, the usage line, and the session's scratch files gone, every version.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from unittest.mock import Mock, patch

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from jobs.workspace_export.project_fields import EXCLUDED, EXPORTED
from shared import voice_sessions as voice
from shared import voice_transcripts as transcripts
from shared.exceptions import NotFoundError, ValidationError
from shared.test.moto_tables import create_pk_sk_table

NOW = datetime(2026, 11, 21, 11, 0, tzinfo=UTC)
SID = '00000000-0000-4000-8000-000000000001'
CONFIG = {'project_id': 'p1', 'persona_id': 'persona_1', 'session_id': SID}
SUMMARY = json.dumps({'summary': 'Maria wants faster delivery.',
                      'key_quotes': ['nine days is too long', 'I never said this']})


@pytest.fixture
def stores():
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        projects = create_pk_sk_table('voc-projects', resource)
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket='raw')
        s3.put_bucket_versioning(Bucket='raw', VersioningConfiguration={'Status': 'Enabled'})
        projects.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'name': 'Checkout',
                                'document_count': 0})
        projects.put_item(Item={**voice.pointer_key('p1', SID, workspace=None), 'session_id': SID,
                                'persona_id': 'persona_1'})
        projects.put_item(Item={
            **voice.session_key(SID), 'session_id': SID, 'project_id': 'p1', 'persona_id': 'persona_1',
            'starter_sub': 'sub-ada', 'status': 'finalizing', 'created_at': NOW.isoformat(),
            'connected_at': NOW.isoformat(), 'model_id': 'amazon.nova-2-5-sonic', 'voice_id': 'tiffany',
            'language': 'en', 'seconds': 95, 'transcript_parts': 2, transcripts.USAGE_FINAL_FIELD: NOW.isoformat(),
            'tokens': {'speech_in': Decimal(1900), 'speech_out': Decimal(800), 'text_in': Decimal(6000),
                       'text_out': Decimal(120)}})
        _put(s3, voice.evidence_key(voice.scratch_prefix(SID, workspace=None)), {'session_id': SID, 'persona': {'persona_id': 'persona_1', 'name': 'Maria'},
                                           'evidence': [{'feedback_id': 'fb1', 'text': 'Nine days.'}]})
        _put(s3, voice.transcript_key(voice.scratch_prefix(SID, workspace=None), 1), {'session_id': SID, 'part': 1, 'turns': [
            {'role': 'user', 'text': 'Hi Maria, write me at ada@example.com later.', 'feedback_ids': ['fb1']},
            {'role': 'assistant', 'text': 'Honestly, nine days is too long.', 'feedback_ids': ['fb1', 'fb-not-mine']},
        ]})
        _put(s3, voice.transcript_key(voice.scratch_prefix(SID, workspace=None), 2), {'session_id': SID, 'part': 2, 'turns': [
            {'role': 'assistant', 'text': 'And the tracking', 'interrupted': True, 'feedback_ids': []},
            {'role': 'system', 'text': 'ignored'}, {'role': 'user', 'text': '   '},
        ]})
        yield voice.Stores(projects=projects, aggregates=None, feedback=None, s3=s3, bucket='raw', now=lambda: NOW)


def _put(s3: Any, key: str, value: dict) -> None:
    s3.put_object(Bucket='raw', Key=key, Body=json.dumps(value).encode('utf-8'))


def _document(store: voice.Stores, document_id: str) -> dict[str, Any]:
    return store.projects.get_item(Key={'pk': 'PROJECT#p1', 'sk': f'DOC#{document_id}'})['Item']


def _session(store: voice.Stores) -> dict[str, Any]:
    return store.projects.get_item(Key=voice.session_key(SID))['Item']


def _claim_again(store: voice.Stores) -> None:
    """What the starter's next read does with a session kept for a retry (shared/voice_sessions.py ``_finalize``:
    ended -> finalizing)."""
    store.projects.update_item(Key=voice.session_key(SID), UpdateExpression='SET #s = :f',
                               ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':f': 'finalizing'})


def _finalize(store: voice.Stores, summary: str = SUMMARY) -> dict[str, Any]:
    with patch.object(transcripts.usage_meter, 'log_stream_usage') as usage:
        result = transcripts.finalize(store, CONFIG, workspace=None, summarize=lambda _prompt, _system: summary)
    return {**result, 'usage': usage}


class TestTheRelaysLastWrite:
    """(8.00.00, D3 residual) End may start the job before the relay's end wrote its last turns and usage: the job
    waits for the row's ``usage_final`` (bounded), then counts what the relay wrote last."""

    def _not_final_yet(self, store: voice.Stores) -> None:
        store.projects.update_item(Key=voice.session_key(SID), UpdateExpression='REMOVE #f',
                                   ExpressionAttributeNames={'#f': transcripts.USAGE_FINAL_FIELD})

    def test_it_counts_the_usage_the_relay_wrote_after_the_job_started(self, stores):
        self._not_final_yet(stores)
        naps: list[float] = []

        def relay_finishes(seconds: float) -> None:
            naps.append(seconds)
            if len(naps) == 2:   # the relay's end lands during the job's second wait
                stores.projects.update_item(
                    Key=voice.session_key(SID), UpdateExpression='SET tokens.text_out = :t, #f = :f',
                    ExpressionAttributeNames={'#f': transcripts.USAGE_FINAL_FIELD},
                    ExpressionAttributeValues={':t': Decimal(1120), ':f': NOW.isoformat()})

        with patch.object(transcripts.usage_meter, 'log_stream_usage') as usage:
            transcripts.finalize(stores, CONFIG, workspace=None, summarize=lambda _p, _s: SUMMARY, sleep=relay_finishes)
        assert naps == [transcripts.FINAL_USAGE_POLL_SECONDS] * 2
        assert usage.call_args_list[0].kwargs == {'input_tokens': 7900, 'output_tokens': 800 + 1120}

    def test_a_relay_that_never_says_so_is_waited_for_at_most_the_bound(self, stores):
        self._not_final_yet(stores)
        naps: list[float] = []
        with patch.object(transcripts.usage_meter, 'log_stream_usage'):
            result = transcripts.finalize(stores, CONFIG, workspace=None, summarize=lambda _p, _s: SUMMARY,
                                          sleep=naps.append)
        assert sum(naps) == transcripts.FINAL_USAGE_WAIT_SECONDS
        assert result['document_id']

    def test_a_row_that_says_so_is_not_waited_for(self, stores):
        naps: list[float] = []
        with patch.object(transcripts.usage_meter, 'log_stream_usage'):
            transcripts.finalize(stores, CONFIG, workspace=None, summarize=lambda _p, _s: SUMMARY, sleep=naps.append)
        assert naps == []


class TestTheDocument:
    def test_is_a_synthetic_persona_interview_with_its_lineage(self, stores):
        document = _document(stores, _finalize(stores)['document_id'])
        assert (document['document_type'], document['synthetic'], document['created_by_sub']) == (
            'persona_interview', True, 'sub-ada')
        assert document['input_feedback_ids'] == ['fb1']
        assert document['derivation'] == {
            'kind': 'persona_interview', 'persona_ids': ['persona_1'], 'voice_session': SID, 'seconds': 95,
            'model_id': 'amazon.nova-2-5-sonic', 'voice_id': 'tiffany', 'feedback_count': 1}
        assert document['title'] == 'Interview with Maria'

    def test_its_title_names_the_persona_and_no_date_the_card_shows_it(self, stores):
        """(7.627.00, the owner's item 7) The session's start date is not in the title: the document card's row shows
        the date, and a dated title repeated it."""
        document = _document(stores, _finalize(stores)['document_id'])
        assert document['title'] == 'Interview with Maria'
        assert '2026' not in document['title']

    def test_its_row_holds_only_fields_the_export_classifies(self, stores):
        # 7.619.00: the document is built in a helper handed to create_counted_project_child by name, which the static
        # check (jobs/workspace_export/test/test_project_fields.py) cannot read; read back as stored.
        document = _document(stores, _finalize(stores)['document_id'])
        assert {'synthetic', 'input_feedback_ids', 'derivation'} <= set(document)
        assert sorted(set(document) - EXPORTED - EXCLUDED) == []

    def test_redacts_the_person_and_cites_only_the_pack(self, stores):
        content = _document(stores, _finalize(stores)['document_id'])['content']
        assert content.startswith(transcripts.SYNTHETIC_LABEL)
        assert 'ada@example.com' not in content
        assert '**Maria:** Honestly, nine days is too long. [fb:fb1]' in content
        assert 'fb-not-mine' not in content
        assert 'ignored' not in content

    def test_keeps_a_key_quote_only_when_it_was_said(self, stores):
        content = _document(stores, _finalize(stores)['document_id'])['content']
        assert '## Summary\n\nMaria wants faster delivery.' in content
        assert '> "nine days is too long"' in content
        assert 'I never said this' not in content
        assert '**Maria:** And the tracking _(interrupted)_' in content

    def test_says_so_on_a_persona_turn_whose_citations_the_cost_caps_stopped(self, stores):
        """(8.00.00, G267) The relay made no citation call for this turn (it would have passed a voice cost cap): the
        document says so on it, never on a person's turn, whatever the part claims."""
        _put(stores.s3, voice.transcript_key(voice.scratch_prefix(SID, workspace=None), 2), {'session_id': SID, 'part': 2,
             'turns': [{'role': 'user', 'text': 'And the tracking?', 'feedback_ids': [], 'citations_skipped': True},
                       {'role': 'assistant', 'text': 'It never updates.', 'feedback_ids': [],
                        'citations_skipped': True},
                       {'role': 'assistant', 'text': 'Not once.', 'feedback_ids': [], 'citations_skipped': 'yes'}]})
        content = _document(stores, _finalize(stores)['document_id'])['content']
        assert f'**Maria:** It never updates. {transcripts.CITATIONS_SKIPPED_NOTE}' in content
        assert '**You:** And the tracking?\n' in content
        assert '**Maria:** Not once.\n' in content
        assert content.count(transcripts.CITATIONS_SKIPPED_NOTE) == 1

    def test_a_failed_summary_still_saves_the_transcript(self, stores):
        content = _document(stores, _finalize(stores, summary='no json at all')['document_id'])['content']
        assert '_No summary could be made for this interview._' in content
        assert '## Key quotes' not in content


class TestTheSession:
    def test_logs_nova_sonic_s_tokens_and_closes_the_session(self, stores):
        result = _finalize(stores)
        result['usage'].assert_called_once_with('amazon.nova-2-5-sonic', 'InvokeModelWithBidirectionalStream',
                                                input_tokens=7900, output_tokens=920)
        session = _session(stores)
        assert (session['status'], session['transcript_document_id']) == ('finalized', result['document_id'])

    def test_logs_the_citation_calls_tokens_as_a_converse_line_beside_nova_sonic_s(self, stores):
        """(8.00.00, review finding stream-04) The relay's citation calls, kept on the row by its meter, are logged
        here under the job's workspace, so the cost rollup and the daily token cap count them."""
        stores.projects.update_item(Key=voice.session_key(SID), UpdateExpression='SET citation_usage = :c',
                                    ExpressionAttributeValues={':c': [{
                                        'model_id': 'global.anthropic.claude-sonnet-5-5', 'calls': 3,
                                        'input_tokens': 7200, 'output_tokens': 90, 'cache_read_tokens': 0,
                                        'cache_write_tokens': 0}]})
        with patch.object(transcripts.workspace_token_cap, 'count_stream_tokens') as counted:
            result = _finalize(stores)
        assert [call.args for call in result['usage'].call_args_list] == [
            ('amazon.nova-2-5-sonic', 'InvokeModelWithBidirectionalStream'),
            ('global.anthropic.claude-sonnet-5-5', 'Converse')]
        assert result['usage'].call_args_list[1].kwargs == {
            'input_tokens': 7200, 'output_tokens': 90, 'cache_read_tokens': 0, 'cache_write_tokens': 0}
        # Nova Sonic's own tokens first (8.00.00: they count to the workspace's day too), then the citation calls'
        assert [call.args for call in counted.call_args_list] == [(8820,), (7290,)]

    def test_counts_nova_sonic_s_tokens_to_the_workspace_s_day(self, stores):
        """(8.00.00, D3 residual) They were logged but never counted to the daily token cap."""
        with patch.object(transcripts.workspace_token_cap, 'count_stream_tokens') as counted:
            _finalize(stores)
        counted.assert_called_once_with(7900 + 920)

    def test_deletes_every_version_of_its_scratch_files(self, stores):
        _finalize(stores)
        listed = stores.s3.list_object_versions(Bucket='raw', Prefix=voice.scratch_prefix(SID, workspace=None))
        assert listed.get('Versions', []) == []
        assert listed.get('DeleteMarkers', []) == []

    def test_a_silent_session_saves_no_document(self, stores):
        stores.projects.update_item(Key=voice.session_key(SID), UpdateExpression='SET transcript_parts = :zero',
                                    ExpressionAttributeValues={':zero': 0})
        assert _finalize(stores)['document_id'] is None
        assert _session(stores)['status'] == 'finalized'

    def test_a_part_of_another_session_is_left_out(self, stores):
        _put(stores.s3, voice.transcript_key(voice.scratch_prefix(SID, workspace=None), 1), {'session_id': 'someone-else', 'turns': [
            {'role': 'user', 'text': 'not this one'}]})
        content = _document(stores, _finalize(stores)['document_id'])['content']
        assert 'not this one' not in content
        assert 'And the tracking' in content

    def test_runs_once(self, stores):
        first = _finalize(stores)
        assert _finalize(stores)['document_id'] == first['document_id']
        stores.projects.update_item(Key=voice.session_key(SID), UpdateExpression='SET #s = :ended',
                                    ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':ended': 'ended'})
        with pytest.raises(NotFoundError):
            _finalize(stores)

    def test_a_failure_marks_it_failed(self, stores):
        with patch.object(transcripts, 'create_counted_project_child', side_effect=RuntimeError('ddb')), \
                pytest.raises(RuntimeError):
            _finalize(stores)
        assert _session(stores)['status'] == 'failed'

    def test_a_session_whose_evidence_an_erasure_deleted_files_nothing_and_leaves_no_scratch(self, stores):
        """The owner's "Fix it first" (12-13, jobs/retention/voice_scratch.py): an erasure deletes a session whose
        evidence cites what it erased; a session live then goes on (the relay read its evidence once, at its start), so
        its later parts are written again under its folder. Its transcript job finds no evidence: it files no document
        that could quote the erased review (before, it filed one with no citations), closes the session failed, and
        deletes what the relay wrote after."""
        stores.s3.delete_object(Bucket='raw', Key=voice.evidence_key(voice.scratch_prefix(SID, workspace=None)))
        with pytest.raises(transcripts.EvidenceGone):
            _finalize(stores)
        assert _session(stores)['status'] == 'failed'
        documents = Key('pk').eq('PROJECT#p1') & Key('sk').begins_with('DOC#')
        assert stores.projects.query(KeyConditionExpression=documents)['Items'] == []
        listed = stores.s3.list_object_versions(Bucket='raw', Prefix=voice.scratch_prefix(SID, workspace=None))
        assert listed.get('Versions', []) + listed.get('DeleteMarkers', []) == []

    def test_an_evidence_read_that_fails_keeps_the_session_and_its_files_for_a_retry(self, stores):
        """(7.588.00's landing review) Only evidence that is gone ends the interview: a read that fails for another
        reason (S3 throttled, a network error) raises and leaves the session's evidence and parts kept, so saving it
        again files the interview, never deleting it for good on a passing fault. Since the 8.00.00 review the session
        goes back to ``ended`` (finalizing was never claimed again: it waited for the scratch's expiry), so its
        starter's next read retries it."""
        real_get = stores.s3.get_object
        throttled = boto3.client('s3', region_name='us-east-1').exceptions.ClientError(
            {'Error': {'Code': 'SlowDown', 'Message': 'Please reduce your request rate.'}}, 'GetObject')

        def get_object(**kwargs: Any) -> Any:
            if kwargs['Key'].endswith('evidence.json'):
                raise throttled
            return real_get(**kwargs)

        with patch.object(stores.s3, 'get_object', side_effect=get_object), \
                pytest.raises((type(throttled), transcripts.EvidenceGone)) as raised:
            _finalize(stores)
        assert isinstance(raised.value, type(throttled)), f'the passing fault ended the interview: {raised.value!r}'
        assert _session(stores)['status'] == 'ended'
        listed = stores.s3.list_objects_v2(Bucket='raw', Prefix=voice.scratch_prefix(SID, workspace=None))
        assert voice.evidence_key(voice.scratch_prefix(SID, workspace=None)) in [o['Key'] for o in listed['Contents']]
        _claim_again(stores)
        assert _finalize(stores)['document_id']


WS_A ='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


class TestTheRowsPrefix:
    """(7.587.00's landing review) The row's ``evidence_prefix`` is one the relay's role may write (its
    ``dynamodb:Attributes``), and the transcript job deletes every version under it with the projects role, which reaches
    every workspace's library, prototypes, avatars and product documents. So only the row's own places are taken: its
    own workspace's ``ws/{ws}/scratch/voice/<session>/`` and the deployment's ``scratch/voice/<session>/`` (a row written
    before it named one); anything else is refused, named, and nothing is deleted."""

    @pytest.mark.parametrize('forged', [
        f'ws/{WS_OTHER}/library/', f'ws/{WS_A}/library/', f'ws/{WS_A}/scratch/voice/', 'library/', 'scratch/voice/',
        f'ws/{WS_OTHER}/scratch/voice/{SID}/', f'ws/{WS_A}/scratch/voice/00000000-0000-4000-8000-000000000009/',
        f'ws/{WS_A}/scratch/voice/{SID}/../../library/', f'ws/{WS_A}/scratch/voice/{SID}', 7])
    def test_a_forged_prefix_is_refused_and_the_job_deletes_nothing(self, stores, forged):
        # A workspace's row: its own place is ws/{WS_A}/scratch/voice/<SID>/, every forged value another.
        assert voice.prefix_of({'session_id': SID, 'workspace_id': WS_A,
                                'evidence_prefix': f'ws/{WS_A}/scratch/voice/{SID}/'}) == f'ws/{WS_A}/scratch/voice/{SID}/'
        with pytest.raises(voice.ScratchPrefixRefused):
            voice.prefix_of({'session_id': SID, 'workspace_id': WS_A, 'evidence_prefix': forged})
        # The fixture's row (the deployment's) forged the same way: its transcript job reads and deletes nothing there.
        stores.projects.update_item(Key=voice.session_key(SID), UpdateExpression='SET evidence_prefix = :p',
                                    ExpressionAttributeValues={':p': forged})
        kept = [f'ws/{WS_A}/library/doc_1/original.pdf', 'library/doc_1/original.pdf',
                f'ws/{WS_OTHER}/library/doc_1/original.pdf']
        for key in kept:
            stores.s3.put_object(Bucket='raw', Key=key, Body=b'%PDF')
        with pytest.raises(voice.ScratchPrefixRefused):
            _finalize(stores)
        listed = stores.s3.list_object_versions(Bucket='raw', Prefix='')
        assert set(kept) <= {entry['Key'] for entry in listed.get('Versions', [])}
        assert not listed.get('DeleteMarkers')
        assert _session(stores)['status'] == 'failed'   # (closed; nothing deleted)

    def test_the_rows_own_places_are_taken(self):
        own = f'ws/{WS_A}/scratch/voice/{SID}/'
        row = {'session_id': SID, 'workspace_id': WS_A}
        assert [voice.prefix_of({**row, 'evidence_prefix': named}) for named in (own, f'scratch/voice/{SID}/')] \
            == [own, f'scratch/voice/{SID}/']
        # A row written before it named one: the deployment's place, where its files are.
        assert voice.prefix_of(row) == f'scratch/voice/{SID}/'
        assert voice.prefix_of({'session_id': SID, 'evidence_prefix': f'scratch/voice/{SID}/'}) == f'scratch/voice/{SID}/'
        with pytest.raises(voice.ScratchPrefixRefused):
            voice.prefix_of({'session_id': SID, 'evidence_prefix': own})   # (a deployment's row, a workspace's place)


PRODUCT_SID = '00000000-0000-4000-8000-000000000002'
PRODUCT_CONFIG = {'project_id': 'p1', 'kind': 'product_interview', 'session_id': PRODUCT_SID}


class TestTheProductInterview:
    """7.104.00: a product interview's transcript is one of the Product tab's sources, never a document."""

    @pytest.fixture
    def product(self, stores):
        stores.projects.put_item(Item={**voice.pointer_key('p1', PRODUCT_SID, workspace=None), 'session_id': PRODUCT_SID,
                                       'kind': 'product_interview'})
        stores.projects.put_item(Item={
            **voice.session_key(PRODUCT_SID), 'session_id': PRODUCT_SID, 'project_id': 'p1', 'kind': 'product_interview',
            'starter_sub': 'sub-ada', 'status': 'finalizing', 'created_at': NOW.isoformat(),
            'connected_at': NOW.isoformat(), 'model_id': 'amazon.nova-2-5-sonic', 'language': 'en', 'seconds': 60,
            'transcript_parts': 1, 'tokens': {'speech_in': Decimal(100), 'text_out': Decimal(20)},
            transcripts.USAGE_FINAL_FIELD: NOW.isoformat()})
        _put(stores.s3, voice.evidence_key(voice.scratch_prefix(PRODUCT_SID, workspace=None)), {'session_id': PRODUCT_SID, 'kind': 'product_interview'})
        _put(stores.s3, voice.transcript_key(voice.scratch_prefix(PRODUCT_SID, workspace=None), 1), {'session_id': PRODUCT_SID, 'part': 1, 'turns': [
            {'role': 'assistant', 'text': 'What is the product called?', 'feedback_ids': ['fb1']},
            {'role': 'user', 'text': 'Parcel Tracker. Mail me at ada@example.com.'},
            {'role': 'assistant', 'text': 'Who is it for', 'interrupted': True},
        ]})
        return stores

    def _finalize(self, store: voice.Stores, saved: dict | None = None) -> tuple[dict[str, Any], Any, Any]:
        summarize = Mock(return_value=SUMMARY)
        with patch.object(transcripts.product_sources, 'save_interview_source',
                          return_value=saved or {'doc_id': 'doc-voice'}) as save, \
                patch.object(transcripts.usage_meter, 'log_stream_usage') as usage:
            result = transcripts.finalize(store, PRODUCT_CONFIG, workspace=None, summarize=summarize)
        assert summarize.call_count == 0
        usage.assert_called_once_with('amazon.nova-2-5-sonic', 'InvokeModelWithBidirectionalStream',
                                      input_tokens=100, output_tokens=20)
        return result, save, store.projects.get_item(Key=voice.session_key(PRODUCT_SID))['Item']

    def test_is_saved_as_a_voice_source_with_no_summary_call(self, product):
        result, save, session = self._finalize(product)
        project_id, answers = save.call_args.args
        assert (project_id, answers.mode, answers.session_id, answers.proposal_id) == ('p1', 'voice', PRODUCT_SID, None)
        assert answers.created_by == {'sub': 'sub-ada', 'kind': 'user'}
        assert (result, session['status'], session['source_doc_id']) == ({'source_doc_id': 'doc-voice'}, 'finalized',
                                                                          'doc-voice')
        assert 'transcript_document_id' not in session
        assert product.projects.get_item(Key={'pk': 'PROJECT#p1', 'sk': 'META'})['Item']['document_count'] == 0

    def test_labels_the_interviewer_and_redacts_the_person(self, product):
        _result, save, _session = self._finalize(product)
        text = save.call_args.args[1].text
        assert text.startswith('# Voice interview about the product (2026-11-21)')
        assert '**AI interviewer:** What is the product called?' in text
        assert '**Team member:** Parcel Tracker.' in text
        assert 'ada@example.com' not in text
        assert '**AI interviewer:** Who is it for _(interrupted)_' in text
        assert 'fb1' not in text

    def test_redacts_the_interviewers_echo_of_the_persons_words_too(self, product):
        # Review S1 (7.104.00 round 2): the interviewer confirms in a few words what it heard, so its turn repeated the
        # address the person's turn had redacted, and the source saved it under "(personal data redacted)".
        _put(product.s3, voice.transcript_key(voice.scratch_prefix(PRODUCT_SID, workspace=None), 1), {'session_id': PRODUCT_SID, 'part': 1, 'turns': [
            {'role': 'user', 'text': 'Support is at help@parcel.example and +1 415 555 0100.'},
            {'role': 'assistant', 'text': 'So support is at help@parcel.example and +1 415 555 0100, right?'},
        ]})
        _result, save, _session = self._finalize(product)
        text = save.call_args.args[1].text
        assert '**AI interviewer:** So support is at' in text
        assert ('help@parcel.example' not in text, '555 0100' not in text) == (True, True)

    def test_deletes_its_scratch_files_and_runs_once(self, product):
        self._finalize(product)
        listed = product.s3.list_object_versions(Bucket='raw', Prefix=voice.scratch_prefix(PRODUCT_SID, workspace=None))
        assert (listed.get('Versions', []), listed.get('DeleteMarkers', [])) == ([], [])
        with patch.object(transcripts.product_sources, 'save_interview_source') as again:
            assert transcripts.finalize(product, PRODUCT_CONFIG, workspace=None) == {'source_doc_id': 'doc-voice'}
        again.assert_not_called()

    def test_a_silent_interview_saves_no_source(self, product):
        product.projects.update_item(Key=voice.session_key(PRODUCT_SID), UpdateExpression='SET transcript_parts = :zero',
                                     ExpressionAttributeValues={':zero': 0})
        with patch.object(transcripts.product_sources, 'save_interview_source') as save:
            assert transcripts.finalize(product, PRODUCT_CONFIG, workspace=None) == {'source_doc_id': None}
        save.assert_not_called()

    def test_a_refused_source_marks_it_failed(self, product):
        with patch.object(transcripts.product_sources, 'save_interview_source',
                          side_effect=ValidationError('This project already has 20 sources')), \
                pytest.raises(ValidationError):
            transcripts.finalize(product, PRODUCT_CONFIG, workspace=None)
        assert product.projects.get_item(Key=voice.session_key(PRODUCT_SID))['Item']['status'] == 'failed'

    def test_a_project_that_filled_up_during_the_interview_still_gets_it_past_the_cap(self, product):
        # The start found room (voice_sessions.mint); sources added meanwhile filled the project: the interview is
        # kept as a source past the cap rather than lost, and the session says so.
        full = ValidationError('A project holds at most 20 sources', code='too_many_sources')
        with patch.object(transcripts.product_sources, 'save_interview_source',
                          side_effect=[full, {'doc_id': 'doc-voice'}]) as save, \
                patch.object(transcripts.usage_meter, 'log_stream_usage'):
            assert transcripts.finalize(product, PRODUCT_CONFIG, workspace=None) == {'source_doc_id': 'doc-voice'}
        assert [call.args[1].past_the_cap for call in save.call_args_list] == [False, True]
        session = product.projects.get_item(Key=voice.session_key(PRODUCT_SID))['Item']
        assert (session['status'], session['source_doc_id'], voice.view(session)['over_source_cap']) == (
            'finalized', 'doc-voice', True)

    def test_a_source_saved_within_the_cap_is_not_marked(self, product):
        _result, _save, session = self._finalize(product)
        assert voice.view(session)['over_source_cap'] is False

    def test_a_product_job_never_saves_a_persona_session_or_the_reverse(self, product):
        with pytest.raises(NotFoundError):
            transcripts.finalize(product, {**PRODUCT_CONFIG, 'session_id': SID}, workspace=None)
        with pytest.raises(NotFoundError):
            transcripts.finalize(product, {**CONFIG, 'session_id': PRODUCT_SID}, workspace=None)

    def test_a_failed_name_and_address_check_keeps_the_session_for_a_retry(self, product, monkeypatch):
        # (8.00.00, G121) The same as a persona session's (TestAnOwedNameAndAddressCheck): nothing saved, ended, marked.
        monkeypatch.setenv('PII_COMPREHEND', '1')
        failing = Mock()
        failing.detect_pii_entities.side_effect = RuntimeError('throttled')
        with patch('shared.pii_redaction._comprehend', return_value=failing), \
                patch.object(transcripts.product_sources, 'save_interview_source') as save, \
                pytest.raises(transcripts.EntityModelFailed):
            transcripts.finalize(product, PRODUCT_CONFIG, workspace=None)
        save.assert_not_called()
        session = product.projects.get_item(Key=voice.session_key(PRODUCT_SID))['Item']
        assert (session['status'], session['pii_check']) == ('ended', 'pending')


class TestAnOwedNameAndAddressCheck:
    """(8.00.00, G121) Comprehend fails on the person's turns: nothing is saved with the patterns' redaction alone; the
    session goes back to ``ended`` with its files kept and marked, so its starter's next read saves it."""

    @staticmethod
    def _comprehend(*, fails: bool) -> Mock:
        client = Mock()
        if fails:
            client.detect_pii_entities.side_effect = RuntimeError('throttled')
        else:
            client.detect_pii_entities.return_value = {'Entities': []}
        return client

    def test_a_failed_check_keeps_the_session_for_a_retry(self, stores, monkeypatch):
        monkeypatch.setenv('PII_COMPREHEND', '1')
        with patch('shared.pii_redaction._comprehend', return_value=self._comprehend(fails=True)), \
                patch.object(transcripts.usage_meter, 'log_stream_usage') as usage, \
                pytest.raises(transcripts.EntityModelFailed):
            transcripts.finalize(stores, CONFIG, workspace=None, summarize=lambda _p, _s: SUMMARY)
        session = _session(stores)
        assert (session['status'], session['pii_check']) == ('ended', 'pending')
        assert 'transcript_document_id' not in session
        listed = stores.s3.list_objects_v2(Bucket='raw', Prefix=voice.scratch_prefix(SID, workspace=None))
        assert len(listed.get('Contents', [])) == 3  # the evidence and both parts, kept
        usage.assert_not_called()

    def test_the_retry_saves_it_and_removes_the_mark(self, stores, monkeypatch):
        monkeypatch.setenv('PII_COMPREHEND', '1')
        with patch('shared.pii_redaction._comprehend', return_value=self._comprehend(fails=True)), \
                pytest.raises(transcripts.EntityModelFailed):
            transcripts.finalize(stores, CONFIG, workspace=None, summarize=lambda _p, _s: SUMMARY)
        # the starter's next read claims it again (shared/voice_sessions.py ``_finalize``: ended -> finalizing)
        stores.projects.update_item(Key=voice.session_key(SID), UpdateExpression='SET #s = :f',
                                    ExpressionAttributeNames={'#s': 'status'},
                                    ExpressionAttributeValues={':f': 'finalizing'})
        with patch('shared.pii_redaction._comprehend', return_value=self._comprehend(fails=False)):
            result = _finalize(stores)
        session = _session(stores)
        assert (session['status'], session['transcript_document_id']) == ('finalized', result['document_id'])
        assert 'pii_check' not in session
