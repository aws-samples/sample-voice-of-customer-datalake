"""voc-retention and the morning brief (8.00.00, W7b; jobs/retention/briefs.py, brief_backfill.py), on moto: each review
an erasure deletes reaches, through the citation index, the brief rows of its own scope that cite it, and only those
(no Scan, no other row read): its quote and id go, every word the model wrote goes back to the code's titles, the row
is marked and counted (``briefs_redacted``), never deleted, and the review's index rows go. Briefs written before
8.00.00 are indexed by the ``brief_citations`` phase first, with no operator step."""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

from boto3.dynamodb.conditions import Key

from jobs.retention import brief_backfill, briefs, handler
from jobs.retention.test.conftest import erasure_job, erasure_rows, put_feedback
from jobs.retention.test.test_workspace_erasure import put_workspace_feedback
from shared import briefing_citations as citations
from shared import briefing_store as store
from shared.digests import sha256_hex
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED
from shared.test.test_brief_index_writes import TEXT, trending
from shared.ws_repo import WorkspaceScope

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_TWO: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
JOB_ID: Final = 'er_00000000b41e'
JANE: Final = {'email': 'jane@example.com'}
DAY: Final = '2026-10-17'
GENERATED: Final = '2026-10-17T09:00:00+00:00'


def _note() -> dict[str, Any]:
    return {'id': 'personal_note_0123456789abcdef', 'kind': 'personal_note', 'layer': 'personal',
            'severity': 'info', 'title': 'For your roadmap', 'body': f'Echoing: {TEXT}', 'code_title': '',
            'actions': [{'label': 'Ask the assistant', 'prompt': 'What froze?'}], 'feedback_ids': [], 'urls': [],
            'facts': {}}


def _put_brief(aws, key: dict[str, str], cards: list[dict[str, Any]], *, scope: WorkspaceScope | None = None,
               indexed: bool = True, **fields: Any) -> dict[str, str]:
    """A brief row as the worker writes it: indexed (its index rows and its mark), or as before 8.00.00 (neither)."""
    aws['aggregates'].put_item(Item={**key, 'day': DAY, 'status': 'ready', 'cards': cards, 'generated_at': GENERATED,
                                     **({citations.INDEXED_FIELD: True} if indexed else {}), **fields})
    if indexed:
        citations.index_rows(aws['aggregates'], key, citations.cited_ids(cards), GENERATED, workspace=scope)
    return key


def _row(aws, key: dict[str, str]) -> dict[str, Any]:
    return aws['aggregates'].get_item(Key=key)['Item']


def _index(aws, feedback_id: str, scope: WorkspaceScope | None = None) -> list[dict[str, Any]]:
    return citations.citations(aws['aggregates'], feedback_id, workspace=scope)


def _erase(aws, context, field: str = 'email', value: str = JANE['email']) -> dict[str, Any]:
    return handler.handle_event(erasure_job(aws, JOB_ID, field, value, legal_basis='GDPR art. 17'), context)


def _reader(sub: str = 'sub-ana', day: str = DAY) -> dict[str, str]:
    return store.brief_key(sub, day, workspace=None)


def _org() -> dict[str, str]:
    return store.org_key('0123456789abcdef01234567', DAY, workspace=None)


def _not_backfilled(aws) -> None:
    """A deployment upgraded to 8.00.00 whose backfill has not run (the ``aws`` fixture's is done)."""
    aws['aggregates'].delete_item(Key=dict(brief_backfill.PROGRESS_KEY))


class TestTheDeploymentsBriefs:
    def test_an_erasure_takes_the_review_and_every_model_word_out_of_each_citing_row(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        put_feedback(aws, 'f2', metadata={'email': 'john@example.com'})
        org = _put_brief(aws, _org(), [trending('f1', 'f2', title='Paiement bloqué', body=TEXT)],
                         summary='Un client dit que tout gèle')
        reader = _put_brief(aws, _reader(), [trending('f1', 'f2'), _note()], headline='Le paiement gèle',
                            summary='Reworded: payment hangs', card_state={'trending_topic_0123456789abcdef': 'seen'})

        assert _erase(aws, worker_context)['status'] == 'completed'

        for key in (org, reader):
            row = _row(aws, key)
            [card] = row['cards']
            assert (card['feedback_ids'], [q['feedback_id'] for q in card['facts']['quotes']]) == (['f2'], ['f2'])
            assert (card['title'], card['body'], card['erased_evidence']['job_id']) == (
                'Checkout is trending: 9 reviews this week', '', JOB_ID)
            assert (row.get('headline'), row['summary'], row['erased_evidence']['count']) == ('', '', 1)
        assert _row(aws, reader)['card_state'] == {'trending_topic_0123456789abcdef': 'seen'}
        job, audit = erasure_rows(aws, JOB_ID)
        assert (job[briefs.BRIEFS_COUNTER], audit[briefs.BRIEFS_COUNTER]) == (2, 2)

    def test_the_erased_reviews_index_rows_go_and_the_others_stay(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        _put_brief(aws, _reader(), [trending('f1', 'f2')])
        assert _erase(aws, worker_context)['status'] == 'completed'
        assert (_index(aws, 'f1'), len(_index(aws, 'f2'))) == ([], 1)

    def test_a_row_citing_no_erased_review_is_neither_read_nor_changed(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        reader = _put_brief(aws, _reader(), [trending('f7', 'f8')])
        before = _row(aws, reader)
        with patch.object(aws['aggregates'], 'scan', side_effect=AssertionError('no Scan')):
            assert _erase(aws, worker_context)['status'] == 'completed'
        assert _row(aws, reader) == before
        assert briefs.BRIEFS_COUNTER not in erasure_rows(aws, JOB_ID)[0]


class TestABriefFromBefore800:
    def test_the_first_phase_indexes_it_so_the_erasure_reaches_it(self, aws, worker_context):
        _not_backfilled(aws)
        put_feedback(aws, 'f1', metadata=JANE)
        old = _put_brief(aws, _reader(day='2026-01-05'), [trending('f1', 'f2')], indexed=False)
        assert _erase(aws, worker_context)['status'] == 'completed'
        row = _row(aws, old)
        assert (row['cards'][0]['feedback_ids'], row[citations.INDEXED_FIELD]) == (['f2'], True)
        assert brief_backfill.is_done(aws['aggregates']) is True

    def test_a_window_with_nothing_to_retain_starts_the_backfill(self, aws, worker_context, invoke_mock):
        _not_backfilled(aws)
        _put_brief(aws, _reader(), [trending('f1')], indexed=False)
        aws['aggregates'].put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': [], 'state': STATE_STRIPPED,
                                         'written_at': '2026-11-28T00:00:00+00:00'})
        handler.handle_event({'mode': 'retention'}, worker_context)
        assert [call.args[1] for call in invoke_mock.call_args_list] == [
            {'mode': brief_backfill.MODE, brief_backfill.GENERATION: 0}]

    def test_the_backfill_on_its_own_resumes_across_invocations(self, aws, worker_context, invoke_mock):
        _not_backfilled(aws)
        keys = [_put_brief(aws, _reader(f'sub-{n}'), [trending(f'f{n}')], indexed=False) for n in range(3)]
        worker_context.get_remaining_time_in_millis.return_value = 1_000
        with patch.object(brief_backfill, 'SCAN_PAGE', 1):
            result = handler.handle_event({'mode': brief_backfill.MODE, brief_backfill.GENERATION: 0}, worker_context)
            assert result['status'] == 'continued'
            worker_context.get_remaining_time_in_millis.return_value = 900_000
            assert handler.handle_event(invoke_mock.call_args.args[1], worker_context)['status'] == 'completed'
        assert all(_row(aws, key)[citations.INDEXED_FIELD] for key in keys)
        assert [len(_index(aws, f'f{n}')) for n in range(3)] == [1, 1, 1]

    def test_a_done_backfill_reads_one_row_and_scans_nothing(self, aws):
        assert brief_backfill.is_done(aws['aggregates']) is True
        with patch.object(aws['aggregates'], 'scan', side_effect=AssertionError('no Scan')):
            assert brief_backfill.step(aws['aggregates']) is True

    def test_a_workspaces_rows_are_never_scanned_for(self, aws):
        _not_backfilled(aws)
        scope = WorkspaceScope(WS)
        mine = _put_brief(aws, store.brief_key('sub-ana', DAY, workspace=scope), [trending('f1')], scope=scope,
                          indexed=False)
        assert brief_backfill.step(aws['aggregates']) is True
        assert citations.INDEXED_FIELD not in _row(aws, mine)


class TestAWorkspacesBriefs:
    def test_its_own_briefs_are_reached_never_another_workspaces_nor_the_deployments(self, aws, worker_context):
        scope, other = WorkspaceScope(WS), WorkspaceScope(WS_TWO)
        put_workspace_feedback(aws, WS, 'f1', metadata=JANE)
        mine = _put_brief(aws, store.brief_key('sub-ana', DAY, workspace=scope), [trending('f1', 'f2')], scope=scope)
        org = _put_brief(aws, store.org_key('0123456789abcdef01234567', DAY, workspace=scope), [trending('f1')],
                         scope=scope)
        # The same id in another workspace and in the deployment is theirs, not erased.
        theirs = _put_brief(aws, store.brief_key('sub-ana', DAY, workspace=other), [trending('f1')], scope=other)
        deployment = _put_brief(aws, _reader(), [trending('f1')])

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert [_row(aws, key)['cards'][0]['feedback_ids'] for key in (mine, org)] == [['f2'], []]
        assert [_row(aws, key)['cards'][0]['feedback_ids'] for key in (theirs, deployment)] == [['f1'], ['f1']]
        assert (_index(aws, 'f1', scope), len(_index(aws, 'f1', other)), len(_index(aws, 'f1'))) == ([], 1, 1)
        assert erasure_rows(aws, JOB_ID)[0][briefs.BRIEFS_COUNTER] == 2

    def test_a_job_that_names_the_workspace_reaches_its_briefs(self, aws, worker_context):
        scope = WorkspaceScope(WS)
        put_workspace_feedback(aws, WS, 'f1')
        mine = _put_brief(aws, store.brief_key('sub-ana', DAY, workspace=scope), [trending('f1', 'f2')], scope=scope)
        partition = f'WS#{WS}#JOB#erasure'
        aws['aggregates'].put_item(Item={'pk': partition, 'sk': JOB_ID, 'job_id': JOB_ID, 'status': 'queued',
                                         'field': 'source_id', 'value_hash': sha256_hex('f1'),
                                         'legal_basis': 'GDPR art. 17', 'workspace_id': WS})
        result = handler.handle_event({'mode': 'erase', 'job_id': JOB_ID, 'value': 'f1', 'workspace_id': WS},
                                      worker_context)
        assert result['status'] == 'completed'
        assert _row(aws, mine)['cards'][0]['feedback_ids'] == ['f2']
        job = aws['aggregates'].get_item(Key={'pk': partition, 'sk': JOB_ID})['Item']
        assert job[briefs.BRIEFS_COUNTER] == 1


def test_the_erasure_marks_the_review_for_a_build_that_writes_after_its_lookup(aws, worker_context):
    put_feedback(aws, 'f1', metadata=JANE)
    _erase(aws, worker_context)
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq('BRIEFCITE'))['Items']
    assert [(row['sk'], row['job_id']) for row in rows] == [(f'f1#{citations.ERASED_SK}', JOB_ID)]
