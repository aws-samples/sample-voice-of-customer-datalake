"""voc-retention and the morning brief (8.00.00, W4a; jobs/retention/briefs.py), on moto: an erasure's lineage passes
find the scope's brief rows by Query (the deployment's through its ``BRIEFINDEX`` registry, a workspace's in its own
``WS#{ws}#BRIEF`` partition), take every erased review's quote out of them, with the model's words that may repeat it,
mark the cards that cited it, count the rows (``briefs_redacted``) and never delete one; other quotes, other
workspaces' briefs and the deployment's are left as they were."""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest
from boto3.dynamodb.conditions import Key

from briefing.providers import KIND_TRENDING
from jobs.retention import briefs, handler
from jobs.retention.test.conftest import erasure_job, erasure_rows, put_feedback
from jobs.retention.test.test_workspace_erasure import put_workspace_feedback
from shared import briefing_store as store
from shared.digests import sha256_hex
from shared.ws_repo import WorkspaceScope

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
WS_TWO: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
JOB_ID: Final = 'er_00000000b41e'
JANE: Final = {'email': 'jane@example.com'}
DAY: Final = '2026-10-17'
ERASED_TEXT: Final = 'The checkout page froze every single time I tried to pay with my card'
KEPT_TEXT: Final = 'Delivery was quick and the box arrived in perfect shape'


def _trending(erased_id: str = 'f1', kept_id: str = 'f2') -> dict[str, Any]:
    """A trending topic card as the worker stores it, its words re-written by the model around both quotes."""
    return {
        'id': 'trending_topic_0123456789abcdef', 'kind': KIND_TRENDING, 'layer': 'org', 'severity': 'info',
        'title': 'Checkout complaints rise', 'body': f'One customer wrote: "{ERASED_TEXT}".',
        'facts': {'category': 'checkout', 'category_label': 'Checkout', 'current': 9,
                  'quotes': [{'feedback_id': erased_id, 'text': ERASED_TEXT},
                             {'feedback_id': kept_id, 'text': KEPT_TEXT}]},
        'actions': [], 'feedback_ids': [erased_id, kept_id], 'urls': [],
    }


def _urgent(*ids: str) -> dict[str, Any]:
    return {'id': 'alert_urgent_0123456789abcdef', 'kind': 'alert_urgent', 'layer': 'org', 'severity': 'alert',
            'title': '4 urgent reviews this week', 'body': '', 'facts': {'current': 4}, 'actions': [],
            'feedback_ids': list(ids), 'urls': []}


def _note(body: str, prompt: str = 'What changed in delivery?') -> dict[str, Any]:
    return {'id': 'personal_note_0123456789abcdef', 'kind': 'personal_note', 'layer': 'personal',
            'severity': 'info', 'title': 'For your roadmap', 'body': body,
            'actions': [{'label': 'Ask the assistant', 'prompt': prompt}], 'feedback_ids': [], 'urls': [],
            'facts': {}}


def _put_brief(aws, key: dict[str, str], cards: list[dict[str, Any]], *, register: bool = True,
               **fields: Any) -> dict[str, str]:
    aws['aggregates'].put_item(Item={**key, 'day': DAY, 'status': 'ready', 'cards': cards, **fields})
    if register:
        store.register_partition(aws['aggregates'], key, workspace=None)
    return key


def _row(aws, key: dict[str, str]) -> dict[str, Any]:
    return aws['aggregates'].get_item(Key=key)['Item']


def _erase(aws, context, field: str = 'email', value: str = JANE['email']) -> dict[str, Any]:
    return handler.handle_event(erasure_job(aws, JOB_ID, field, value, legal_basis='GDPR art. 17'), context)


def _reader(sub: str = 'sub-ana') -> dict[str, str]:
    return store.brief_key(sub, DAY, workspace=None)


def _org() -> dict[str, str]:
    return store.org_key('0123456789abcdef01234567', DAY, workspace=None)


def _workspace_reader(ws: str) -> dict[str, str]:
    return store.brief_key('sub-ana', DAY, workspace=WorkspaceScope(ws))


def _none_erased(_ids: Any) -> set[str]:
    return set()


def _all_erased(ids: Any) -> set[str]:
    return set(ids)


def _mark(_previous: object, removed: int) -> dict[str, Any]:
    return {'count': removed}


class TestTheDeploymentsBriefs:
    def test_an_erasure_by_email_takes_the_quote_and_its_copies_out_and_keeps_the_rest(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        put_feedback(aws, 'f2', metadata={'email': 'john@example.com'})
        org = _put_brief(aws, _org(), [_trending()], summary=f'Checkout hurts: "{ERASED_TEXT}"')
        reader = _put_brief(aws, _reader(), [_trending(), _urgent('f1', 'f9'), _note(f'Echoing "{KEPT_TEXT}".')],
                            headline='Morning, Ana', summary='Checkout is trending.')

        assert _erase(aws, worker_context)['status'] == 'completed'

        for key in (org, reader):
            [card, *_rest] = _row(aws, key)['cards']
            assert card['facts']['quotes'] == [{'feedback_id': 'f2', 'text': KEPT_TEXT}]
            assert card['feedback_ids'] == ['f2']
            assert (card['erased_evidence']['count'], card['erased_evidence']['job_id']) == (1, JOB_ID)
            assert (card['title'], card['body']) == ('Checkout is trending: 9 reviews this week', '')
        assert _row(aws, org)['summary'] == ''
        row = _row(aws, reader)
        assert (row['headline'], row['summary'], row['status']) == ('Morning, Ana', 'Checkout is trending.', 'ready')
        urgent, note = row['cards'][1:]
        assert (urgent['feedback_ids'], urgent['title'], urgent['erased_evidence']['count']) == (
            ['f9'], '4 urgent reviews this week', 1)
        assert (note['body'], 'erased_evidence' in note) == (f'Echoing "{KEPT_TEXT}".', False)
        job, audit = erasure_rows(aws, JOB_ID)
        assert (job[briefs.BRIEFS_COUNTER], audit[briefs.BRIEFS_COUNTER]) == (2, 2)

    def test_an_erasure_of_one_item_reaches_its_quote_too(self, aws, worker_context):
        put_feedback(aws, 'f1', source_id='12345')
        reader = _put_brief(aws, _reader(), [_trending(), _note(f'Read this: {ERASED_TEXT}', prompt=ERASED_TEXT)])

        assert _erase(aws, worker_context, 'source_id', '12345')['status'] == 'completed'

        trending, note = _row(aws, reader)['cards']
        assert [quote['feedback_id'] for quote in trending['facts']['quotes']] == ['f2']
        assert (note['title'], note['body'], note['actions']) == (briefs.ERASED_TITLE, '', [])
        assert erasure_rows(aws, JOB_ID)[0][briefs.BRIEFS_COUNTER] == 1

    def test_a_brief_citing_no_erased_review_is_left_as_it_was(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        reader = _put_brief(aws, _reader(), [_trending('f7', 'f8')])
        before = _row(aws, reader)

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _row(aws, reader) == before
        assert briefs.BRIEFS_COUNTER not in erasure_rows(aws, JOB_ID)[0]

    def test_a_row_its_registry_does_not_list_is_not_read_no_scan(self, aws, worker_context):
        """A brief written before 8.00.00 has no registry row: the migration's briefs step lists it (docs)."""
        put_feedback(aws, 'f1', metadata=JANE)
        reader = _put_brief(aws, _reader(), [_trending()], register=False)
        with patch.object(aws['aggregates'], 'scan', side_effect=AssertionError('no Scan')):
            assert _erase(aws, worker_context)['status'] == 'completed'
        assert len(_row(aws, reader)['cards'][0]['facts']['quotes']) == 2

    def test_every_registered_partition_is_reached_across_one_row_pages(self, aws, worker_context):
        put_feedback(aws, 'f1', metadata=JANE)
        keys = [_put_brief(aws, _reader(f'sub-{n}'), [_trending()]) for n in range(3)]
        keys.append(_put_brief(aws, _org(), [_trending()]))
        aws['aggregates'].put_item(Item={**_reader('sub-0'), 'sk': '2026-10-16', 'cards': [_trending()]})
        with patch.object(briefs, 'PAGE_SIZE', 1), patch.object(briefs, 'INDEX_PAGE', 1):
            assert _erase(aws, worker_context)['status'] == 'completed'
        for key in [*keys, {**_reader('sub-0'), 'sk': '2026-10-16'}]:
            assert _row(aws, key)['cards'][0]['feedback_ids'] == ['f2']
        assert erasure_rows(aws, JOB_ID)[0][briefs.BRIEFS_COUNTER] == 5


class TestAWorkspacesBriefs:
    def test_its_own_briefs_are_redacted_never_another_workspaces_nor_the_deployments(self, aws, worker_context):
        put_workspace_feedback(aws, WS, 'f1', metadata=JANE)
        mine = _put_brief(aws, _workspace_reader(WS), [_trending()], register=False)
        org = _put_brief(aws, store.org_key('0123456789abcdef01234567', DAY, workspace=WorkspaceScope(WS)),
                         [_trending()], register=False)
        prefs = {'pk': store.brief_partition(WorkspaceScope(WS)), 'sk': 'PREF#sub-ana', 'language': 'en'}
        aws['aggregates'].put_item(Item=prefs)
        # The same id in another workspace and in the deployment is theirs, not erased.
        theirs = _put_brief(aws, _workspace_reader(WS_TWO), [_trending()], register=False)
        deployment = _put_brief(aws, _reader(), [_trending()])

        assert _erase(aws, worker_context)['status'] == 'completed'

        for key in (mine, org):
            assert _row(aws, key)['cards'][0]['feedback_ids'] == ['f2']
        for key in (theirs, deployment):
            assert len(_row(aws, key)['cards'][0]['facts']['quotes']) == 2
        assert _row(aws, {'pk': prefs['pk'], 'sk': prefs['sk']}) == prefs
        assert erasure_rows(aws, JOB_ID)[0][briefs.BRIEFS_COUNTER] == 2

    def test_a_job_that_names_the_workspace_redacts_its_briefs(self, aws, worker_context):
        put_workspace_feedback(aws, WS, 'f1')
        mine = _put_brief(aws, _workspace_reader(WS), [_trending()], register=False)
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


class TestTheRedaction:
    def test_the_trending_kind(self):
        assert briefs.TRENDING_KIND == KIND_TRENDING

    @pytest.mark.parametrize(('text', 'held'), [
        (f'She said: {ERASED_TEXT.upper()}!', True),
        ('the checkout page froze every single time', True),
        ('the checkout page froze', False),
        ('', False),
    ])
    def test_a_field_holds_a_quote_only_with_enough_of_its_words(self, text, held):
        assert briefs.holds_quote(text, [ERASED_TEXT]) is held

    def test_a_quote_of_two_words_is_looked_for_in_its_own_card_only(self):
        assert briefs.holds_quote('Great app, says one', ['Great app']) is False

    def test_a_row_that_keeps_changing_fails_the_job_named(self):
        row = {'pk': 'BRIEF#sub-ana', 'sk': DAY, 'cards': [_trending()]}
        with patch.object(briefs, '_update', return_value=False), patch.object(briefs, '_reread', return_value=row), \
                pytest.raises(briefs.BriefKeptChanging):
            briefs.redact_row(object(), {}, row, {'f1'}, _all_erased, _mark)

    def test_a_carried_partition_outside_the_scope_is_refused(self):
        at = {briefs.PARTS: [f'WS#{WS_TWO}#BRIEF']}
        with pytest.raises(ValueError, match='not one of the scope'):
            briefs.step(object(), {}, WorkspaceScope(WS), at, _none_erased, _mark)
        with pytest.raises(ValueError, match='not one of the scope'):
            briefs.step(object(), {}, None, {briefs.PARTS: ['SETTINGS#brand']}, _none_erased, _mark)


def test_the_registry_is_queried_by_prefix_orgs_first(aws):
    _put_brief(aws, _reader(), [])
    _put_brief(aws, _org(), [])
    at = briefs.step(aws['aggregates'], {}, None, {}, _none_erased, _mark)
    assert at[briefs.PARTS] == [_org()['pk']]
    rows = aws['aggregates'].query(KeyConditionExpression=Key('pk').eq(store.INDEX_PK))['Items']
    assert sorted(row['sk'] for row in rows) == sorted([_reader()['pk'], _org()['pk']])
