"""voc-retention and other people's assistant conversations and memories (8.00.00, W7b item 6; jobs/retention/
review_reach.py, review_backfill.py, shared/review_copies.py), on moto: each review an erasure deletes reaches, through
the citation index, the conversations and memories of its own scope that cite it, by Query (no Scan once the one-off
chat-record stamping is done): its record, quotes and citations go, the artifact is kept, marked ``erased_evidence``
and counted; one indexed later meets the erasure's mark; the deployment's erasure reaches every workspace's copies, a
workspace's own erasure its own alone (D8)."""
from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import patch

import pytest
from boto3.dynamodb.types import Binary

from api.test.moto_helpers import conversations_table
from jobs.retention import handler, review_backfill
from jobs.retention.test.conftest import erasure_rows, put_feedback
from jobs.retention.test.test_brief_erasure import JANE, JOB_ID, _erase
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_workspace_erasure import WS, put_workspace_feedback
from shared import review_citations as citations
from shared.indexes import MEMORY_BY_STATUS_INDEX
from shared.memory_store import status_partition
from shared.retention import CONVERSATIONS_REDACTED_COUNTER, MEMORIES_REDACTED_COUNTER
from shared.retention_defaults import RETENTION_DEFAULTS_KEY, STATE_STRIPPED
from shared.review_copies import index_memory
from shared.review_quotes import ERASED_RECORD, ERASED_TEXT
from shared.test.moto_tables import create_table_with_gsi1
from shared.ws_repo import WorkspaceScope, partition_scope

CONVERSATIONS: Final = 'test-review-conversations'
MEMORY: Final = 'test-review-memory'
REVIEW: Final = 'The checkout page froze twice and I lost my whole basket of groceries'
SCOPE: Final = WorkspaceScope(WS)
UPDATED: Final = '2026-12-01T09:00:00+00:00'


@pytest.fixture
def copies(aws) -> Iterator[dict[str, Any]]:
    """voc-conversations (with its kind index) and voc-memory (with its status index), the handler pointed at them."""
    del aws
    tables = {'conversations': conversations_table(CONVERSATIONS),
              'memory': create_table_with_gsi1(None, MEMORY, MEMORY_BY_STATUS_INDEX)}
    with patch.object(handler, 'CONVERSATIONS_TABLE', CONVERSATIONS), patch.object(handler, 'MEMORY_TABLE', MEMORY):
        yield tables


def _session(copies, pk: str, sk: str = 'CONV#c1', ids: tuple[str, ...] = ('f1', 'f2'), **fields: Any) -> dict:
    """An assistant session that read reviews ``ids`` and quoted the first one's words."""
    tool = json.dumps({'items': [{'feedback_id': one, 'original_text': REVIEW if one == 'f1' else 'fine'}
                                 for one in ids]})
    messages = [{'id': 'u1', 'role': 'user', 'content': 'What froze?'},
                {'id': 't1', 'role': 'tool', 'toolCallId': 'x', 'content': tool},
                {'id': 'a1', 'role': 'assistant', 'content': f'One customer said "{REVIEW}" [fb:{ids[0]}]'}]
    item = {'pk': pk, 'sk': sk, 'kind': 'assistant', 'title': 'What froze?', 'updated_at': UPDATED, 'revision': 5,
            'messages_json': json.dumps(messages), 'page_json': '{}', **fields}
    copies['conversations'].put_item(Item=item)
    return {'pk': pk, 'sk': sk}


def _conversation(copies, key: dict) -> dict[str, Any]:
    return copies['conversations'].get_item(Key=key)['Item']


def _messages(copies, key: dict) -> list[dict[str, Any]]:
    return json.loads(_conversation(copies, key)['messages_json'])


def _memory(copies, pk: str, statement: str, ref: str = 'c1', memory_id: str = 'mem_1') -> dict:
    copies['memory'].put_item(Item={
        'pk': pk, 'sk': f'MEM#{memory_id}', 'memory_id': memory_id, 'statement': statement,
        'search_text': statement.lower(), 'embedding': Binary(b'x'),
        'gsi1pk': status_partition('company' if pk.endswith('MEM#company') else 'personal', 'active',
                                   workspace=partition_scope(pk)),
        'gsi1sk': UPDATED, 'sources': [{'type': 'session', 'ref': ref, 'at': UPDATED}]})
    return {'pk': pk, 'sk': f'MEM#{memory_id}'}


def _cursor(copies, ref: str, owner: str, prefix: str = '') -> None:
    copies['memory'].put_item(Item={'pk': f'{prefix}MEMCURSOR', 'sk': f'SESSION#{ref}', 'owner_sub': owner})


def _index_everything(copies, aws) -> None:
    """The ``review_citations`` walk to its end, as a window with nothing to retain runs it."""
    tables = {**copies, 'aggregates': aws['aggregates'], 'workspace_members': aws['workspaces']}
    assert review_backfill.run_alone(tables, {}, lambda: True, lambda _p: None, handler.workspaces.utc_now) == {
        'status': 'completed'}


class TestAnotherPersonsConversation:
    def test_the_reviews_record_quote_and_citation_go_the_conversation_stays_marked(self, aws, copies, worker_context):
        put_feedback(aws, 'f1', metadata=JANE, original_text=REVIEW)
        put_feedback(aws, 'f2', metadata={'email': 'john@example.com'}, original_text='fine')
        key = _session(copies, 'USER#ana')

        assert _erase(aws, worker_context)['status'] == 'completed'

        row, messages = _conversation(copies, key), _messages(copies, key)
        assert json.loads(messages[1]['content'])['items'] == [ERASED_RECORD, {'feedback_id': 'f2',
                                                                                'original_text': 'fine'}]
        assert messages[2]['content'] == f'One customer said "{ERASED_TEXT}" {ERASED_TEXT}'
        assert (row['revision'], row['erased_evidence']['job_id'], row['erased_evidence']['count']) == (5, JOB_ID, 3)
        assert erasure_rows(aws, JOB_ID)[0][CONVERSATIONS_REDACTED_COUNTER] == 1

    def test_the_reviews_index_rows_go_and_its_mark_stays(self, aws, copies, worker_context):
        put_feedback(aws, 'f1', metadata=JANE, original_text=REVIEW)
        put_feedback(aws, 'f2', metadata={'email': 'john@example.com'})
        _session(copies, 'USER#ana')
        _erase(aws, worker_context)
        assert citations.citations(aws['aggregates'], citations.CONVERSATIONS, 'f1', scope=None) == []
        assert [row['artifact_pk'] for row in citations.citations(
            aws['aggregates'], citations.CONVERSATIONS, 'f2', scope=None)] == ['USER#ana']
        assert set(citations.marks(aws['aggregates'], citations.CONVERSATIONS, ['f1', 'f2'], scope=None)) == {'f1'}

    def test_a_chat_record_saved_before_8_is_stamped_and_reached(self, aws, copies, worker_context):
        put_feedback(aws, 'f1', metadata=JANE, original_text=REVIEW)
        copies['conversations'].put_item(Item={
            'pk': 'USER#bob', 'sk': 'CONV#conv-1', 'title': 'Chat', 'updated_at': UPDATED,
            'messages': [{'role': 'assistant', 'content': f'Quote: {REVIEW}', 'sources': [{'feedback_id': 'f1'}]}]})
        _erase(aws, worker_context)
        row = _conversation(copies, {'pk': 'USER#bob', 'sk': 'CONV#conv-1'})
        assert (row['kind'], row['messages']) == ('chat', [{'role': 'assistant', 'content': f'Quote: {ERASED_TEXT}',
                                                            'sources': [ERASED_RECORD]}])

    def test_a_conversation_saved_again_after_the_erasure_is_redacted_when_indexed(self, aws, copies, worker_context):
        put_feedback(aws, 'f1', metadata=JANE, original_text=REVIEW)
        _erase(aws, worker_context)
        key = _session(copies, 'USER#ana', ids=('f1',), updated_at='2026-12-02T09:00:00+00:00')

        assert review_backfill.index_conversation(aws['aggregates'], copies['conversations'], key) == 1

        assert 'groceries' not in _conversation(copies, key)['messages_json']
        assert _conversation(copies, key)['erased_evidence']['job_id'] == JOB_ID

    def test_once_the_stamping_is_done_no_erasure_scans_the_conversations_or_memories(self, aws, copies,
                                                                                    worker_context):
        _index_everything(copies, aws)
        put_feedback(aws, 'f1', metadata=JANE, original_text=REVIEW)
        # Saved after the last pass began, as the stream stamps it (the walk reads what was updated since).
        _session(copies, 'USER#ana', updated_at=handler.workspaces.utc_now().isoformat())
        scanned: list[str] = []
        events = aws['feedback'].meta.client.meta.events
        events.register('provide-client-params.dynamodb.Scan', lambda params, **_: scanned.append(params['TableName']))
        _erase(aws, worker_context)
        assert (CONVERSATIONS not in scanned, MEMORY not in scanned) == (True, True)
        assert erasure_rows(aws, JOB_ID)[0][CONVERSATIONS_REDACTED_COUNTER] == 1


class TestMemories:
    def test_a_memory_learned_from_a_citing_session_loses_the_quote_and_its_embedding(self, aws, copies,
                                                                                      worker_context):
        put_feedback(aws, 'f1', metadata=JANE, original_text=REVIEW)
        _session(copies, 'USER#ana')
        _cursor(copies, 'c1', 'ana')
        key = _memory(copies, 'MEM#company', f'Customers say "{REVIEW}"')
        other = _memory(copies, 'MEM#company', 'Delivery is quick', ref='c9', memory_id='mem_2')

        _erase(aws, worker_context)

        row = copies['memory'].get_item(Key=key)['Item']
        assert (row['statement'], row['search_text'], 'embedding' in row) == (
            f'Customers say "{ERASED_TEXT}"', f'customers say "{ERASED_TEXT}"'.lower(), False)
        assert (row['erased_evidence']['job_id'], row['cited_feedback_ids']) == (JOB_ID, {'f1', 'f2'})
        assert 'erased_evidence' not in copies['memory'].get_item(Key=other)['Item']
        assert erasure_rows(aws, JOB_ID)[0][MEMORIES_REDACTED_COUNTER] == 1

    def test_a_memory_that_cites_without_quoting_is_marked_and_kept_whole(self, aws, copies, worker_context):
        put_feedback(aws, 'f1', metadata=JANE, original_text=REVIEW)
        _session(copies, 'USER#ana')
        key = _memory(copies, 'MEM#user#ana', 'Ana tracks checkout bugs')
        _erase(aws, worker_context)
        row = copies['memory'].get_item(Key=key)['Item']
        assert (row['statement'], 'embedding' in row, row['erased_evidence']['count']) == (
            'Ana tracks checkout bugs', True, 1)

    def test_the_extractor_leaves_a_marked_reviews_index_row_and_takes_it_out(self, aws, copies, worker_context):
        put_feedback(aws, 'f1', metadata=JANE, original_text=REVIEW)
        _erase(aws, worker_context)
        key = _memory(copies, 'MEM#company', f'New: "{REVIEW}"', memory_id='mem_9')
        assert index_memory(aws['aggregates'], copies['memory'], key, ['f1'], scope=None, drop_marked=False) == 1
        assert ERASED_TEXT in copies['memory'].get_item(Key=key)['Item']['statement']
        assert len(citations.citations(aws['aggregates'], citations.MEMORIES, 'f1', scope=None)) == 1


class TestWorkspaces:
    def test_the_deployments_erasure_reaches_a_workspaces_copies_in_its_own_index(self, aws, copies, worker_context):
        _list_workspace(aws, WS, 'Alpha')
        put_workspace_feedback(aws, WS, 'f1', metadata=JANE, original_text=REVIEW)
        key = _session(copies, f'WS#{WS}#USER#ana')
        _erase(aws, worker_context)
        assert 'groceries' not in _conversation(copies, key)['messages_json']
        assert citations.citations(aws['aggregates'], citations.CONVERSATIONS, 'f1', scope=SCOPE) == []

    def test_a_workspaces_own_erasure_reaches_its_own_conversations_only(self, aws, copies, worker_context):
        _list_workspace(aws, WS, 'Alpha')
        put_workspace_feedback(aws, WS, 'f1', metadata=JANE, original_text=REVIEW)
        mine = _session(copies, f'WS#{WS}#USER#ana')
        theirs = _session(copies, 'USER#bob')
        _index_everything(copies, aws)

        assert handler.handle_event(workspace_job(aws, 'email', JANE['email']), worker_context)['status'] == (
            'completed')

        assert 'groceries' not in _conversation(copies, mine)['messages_json']
        assert 'groceries' in _conversation(copies, theirs)['messages_json']
        assert workspace_job_row(aws)[CONVERSATIONS_REDACTED_COUNTER] == 1

    def test_a_workspaces_own_erasure_indexes_its_conversations_saved_since_the_last_pass(self, aws, copies,
                                                                                         worker_context):
        """G98 (TENETS.md D5, D8): the workspace's own job runs the citation index pass in its own scope first (its
        owners' list, then each owner's partition there), so a conversation saved after the deployment's last pass is
        reached at once, never a day later; it reads no other scope's conversations (no kind index Query)."""
        _list_workspace(aws, WS, 'Alpha')
        _index_everything(copies, aws)
        put_workspace_feedback(aws, WS, 'f1', metadata=JANE, original_text=REVIEW)
        saved = handler.workspaces.utc_now().isoformat()
        mine = _session(copies, f'WS#{WS}#USER#ana', updated_at=saved)
        copies['conversations'].put_item(Item={'pk': f'WS#{WS}#CONVERSANTS', 'sk': 'ana', 'first_at': saved})
        theirs = _session(copies, 'USER#bob', updated_at=saved)
        indexes: list[str] = []
        events = copies['conversations'].meta.client.meta.events
        events.register('provide-client-params.dynamodb.Query',
                        lambda params, **_: indexes.append(str(params.get('IndexName', ''))))

        assert handler.handle_event(workspace_job(aws, 'email', JANE['email']), worker_context)['status'] == (
            'completed')

        assert 'groceries' not in _conversation(copies, mine)['messages_json']
        assert 'groceries' in _conversation(copies, theirs)['messages_json']
        assert workspace_job_row(aws)[CONVERSATIONS_REDACTED_COUNTER] == 1
        assert 'gsi1-by-kind-updated-at' not in indexes

    def test_the_workspace_pass_reads_only_what_changed_since_the_kinds_last_passes(self, aws):
        assert review_backfill.indexed_until({}) == ''
        state = {'kinds': {'assistant': {'after': '2026-12-02'}, 'chat': {'after': '2026-12-01'}}}
        assert review_backfill.indexed_until(state) == '2026-12-01'
        assert review_backfill.indexed_until({'kinds': {'assistant': {'after': '2026-12-02'}}}) == ''
        with pytest.raises(ValueError, match='a carried workspace citation walk is not one'):
            review_backfill.workspace_step({'aggregates': aws['aggregates']}, SCOPE, {'part': 'elsewhere'})

    def test_an_index_row_never_names_another_scopes_artifact(self, aws):
        with pytest.raises(ValueError, match='not an artifact'):
            citations.index(aws['aggregates'], citations.CONVERSATIONS, {'pk': 'USER#ana', 'sk': 'CONV#c1'}, ['f1'],
                            scope=SCOPE)
        with pytest.raises(ValueError, match='not an artifact'):
            citations.index(aws['aggregates'], citations.MEMORIES, {'pk': f'WS#{WS}#MEM#company', 'sk': 'MEM#m'},
                            ['f1'], scope=None)


class TestTheWalkOnItsOwn:
    @pytest.mark.usefixtures('copies')
    def test_a_window_with_nothing_to_retain_starts_it(self, aws, worker_context, invoke_mock):
        aws['aggregates'].put_item(Item={**RETENTION_DEFAULTS_KEY, 'windows': [], 'state': STATE_STRIPPED,
                                         'written_at': '2026-11-28T00:00:00+00:00'})
        handler.handle_event({'mode': 'retention'}, worker_context)
        assert [(call.args[1]['mode'], call.args[1][review_backfill.GENERATION]) for call in
                invoke_mock.call_args_list] == [(review_backfill.MODE, 0)]

    def test_it_hands_over_with_its_cursor_and_ends_once_every_part_is_done(self, aws, copies, worker_context,
                                                                           invoke_mock):
        _session(copies, 'USER#ana')
        worker_context.get_remaining_time_in_millis.return_value = 1_000
        event = {'mode': review_backfill.MODE, review_backfill.GENERATION: 0, 'cursor': {'since': '2026-12-26'}}
        assert handler.handle_event(event, worker_context) == {'status': 'continued'}
        [call] = invoke_mock.call_args_list
        assert call.args[1] == {**event, review_backfill.GENERATION: 1}
        worker_context.get_remaining_time_in_millis.return_value = 900_000
        assert handler.handle_event(call.args[1], worker_context) == {'status': 'completed'}
        assert [row['artifact_pk'] for row in citations.citations(
            aws['aggregates'], citations.CONVERSATIONS, 'f1', scope=None)] == ['USER#ana']
