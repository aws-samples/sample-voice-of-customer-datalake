"""An erasure by email takes the address out of the free text people typed (8.00.00, G90; TENETS.md D5;
shared/erasure_redact.py: the literal address, case-insensitive, becomes ``[removed]``; the words around it, and every
other address, stay).

- the projects walk: a comment thread's text and each reply's, the deployment's and a workspace's;
- the prototype pins: each reply's text;
- the agents' run journals: each event's summary, with or without an account (journal_text.py);
- the feedback boards: a request's title, description and text fields and a +1's, whoever filed them (board_text.py):
  this job's record first, the raw copies swept, no id tombstone and no lineage for a row matched by its text alone.

Each rewrite is conditioned on the text as read and counted in ``free_text_redacted``.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import MagicMock

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from jobs.retention import journal_text, pins, project_people
from jobs.retention.deidentify import RowKeptChanging
from jobs.retention.test.conftest import BUCKET, PROJECTS_TABLE
from jobs.retention.test.test_board_workspace_erasure import ADDRESS, OTHER, REQUEST, _erase
from jobs.retention.test.test_board_workspace_erasure import _seed as _seed_board
from jobs.retention.test.test_project_erasure import (
    DEP_LIVE,
    LIVE,
    REVIEWER,
    SERIES,
    A,
    _run,
    _seed,
    _seed_deployment,
    _tables,
    _threads,
)
from jobs.retention.test.test_workspace_erasure import WS
from shared import agents_store
from shared import document_comments as comments
from shared.erasure_redact import LiteralRedactor
from shared.feature_requests_store import request_key, support_key
from shared.retention import BOARD_COUNTER, FREE_TEXT_COUNTER
from shared.test.moto_tables import create_table_with_gsi1
from shared.ws_repo import WorkspaceScope, agent_run_pk

KEPT: Final = 'sam@partner.example'
AGENT: Final = 'ag_0000000000b1'
RUN: Final = 'ar_0000000000b1'


@pytest.fixture
def projects_env(monkeypatch):
    monkeypatch.setenv('PROJECTS_TABLE', PROJECTS_TABLE)


def _member_thread(aws, project_id: str, scope: WorkspaceScope | None) -> None:
    """A member's thread whose text names the reviewer's address (shouted) and another, and whose reply names it."""
    thread = comments.thread_item(project_id=project_id, series_id=SERIES['series_id'],
                                  document={'document_id': 'doc_1', 'version': 1},
                                  author=comments.user_author('sub-ada', 'Ada'),
                                  text=f'Ask {REVIEWER.upper()} or {KEPT} first', anchor=None, workspace=scope)
    thread['replies'] = [comments.reply_item(comments.user_author('sub-kim', 'Kim'), f'Mailed {REVIEWER} today.')]
    comments.put_thread(aws['projects'], thread, workspace=scope)


@pytest.mark.usefixtures('projects_env')
class TestCommentThreads:
    def test_the_address_leaves_a_threads_and_its_replies_text_in_both_scopes(self, aws):
        _seed(aws)
        _seed_deployment(aws)
        _member_thread(aws, LIVE, A)
        _member_thread(aws, DEP_LIVE, None)
        run, cursor = _run(), None
        eraser = project_people.ProjectPeopleEraser(run, _tables(aws), REVIEWER, aws['s3'], BUCKET)
        for _step in range(5000):
            cursor = eraser.step(cursor)
            if cursor is None:
                break

        assert cursor is None
        for project_id, scope in ((LIVE, A), (DEP_LIVE, None)):
            [thread] = [row for row in _threads(aws, project_id, scope) if row['text'].startswith('Ask ')]
            assert thread['text'] == f'Ask [removed] or {KEPT} first'
            assert thread['replies'][0]['text'] == 'Mailed [removed] today.'
            # The author, a member, is not the person: kept.
            assert thread['author']['name'] == 'Ada'
            assert 'Member note' in {row['text'] for row in _threads(aws, project_id, scope)}
        assert run[FREE_TEXT_COUNTER] == 2

    def test_a_thread_without_the_address_is_not_judged_changed(self):
        eraser = project_people.ProjectPeopleEraser(_run(), {'projects': MagicMock(), 'aggregates': MagicMock()},
                                                    REVIEWER)
        assert eraser.changes('thread', {'pk': 'p', 'sk': 'C#1', 'text': f'Ask {KEPT}',
                                         'replies': [{'text': 'fine'}]}) == {}


class TestPinReplies:
    def test_a_replys_text_loses_the_address_and_keeps_its_name(self):
        reply = {'by': 'sub-lead', 'name': 'lead', 'text': f'cc {REVIEWER.upper()} and {KEPT}', 'at': 'x'}
        assert pins.replies_without([reply], REVIEWER) == [{**reply, 'text': f'cc [removed] and {KEPT}'}]
        assert pins.holds_free_text([reply], REVIEWER)

    def test_a_reply_named_by_the_address_also_loses_it_from_its_text(self):
        reply = {'by': 'sub-rae', 'name': REVIEWER, 'text': f'I am {REVIEWER}', 'at': 'x'}
        assert pins.replies_without([reply], REVIEWER) == [
            {**reply, 'name': comments.TEAM_MEMBER_NAME, 'text': 'I am [removed]'}]


def _agents_table() -> Any:
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    return create_table_with_gsi1(resource, 'voc-agents-free-text', agents_store.AGENTS_INDEX)


def _seed_journal(table: Any, scope: WorkspaceScope | None, summaries: list[str]) -> str:
    """An agent of ``scope`` listed, with one run whose journal holds ``summaries``; the journal's partition."""
    listing = agents_store.listing_pk(agents_store.AGENTS_GSI_PK, workspace=scope)
    table.put_item(Item={**agents_store.agent_key(AGENT, workspace=scope), 'agent_id': AGENT, 'gsi1pk': listing,
                         'gsi1sk': '2026-11-20T09:00:00+00:00'})
    table.put_item(Item={**agents_store.run_key(AGENT, RUN, workspace=scope), 'run_id': RUN})
    journal = f'RUN#{RUN}' if scope is None else agent_run_pk(scope, RUN)
    for seq, summary in enumerate(summaries, start=1):
        table.put_item(Item={'pk': journal, 'sk': f'EVT#{seq:08d}', 'kind': 'node_finished', 'summary': summary})
    return journal


def _summaries(table: Any, journal: str) -> list[str]:
    rows = table.query(KeyConditionExpression=Key('pk').eq(journal) & Key('sk').begins_with('EVT#'))['Items']
    return [str(row['summary']) for row in sorted(rows, key=lambda row: row['sk'])]


@pytest.mark.usefixtures('aws')
class TestRunJournals:
    @pytest.mark.parametrize('scope', [None, WorkspaceScope(WS)])
    def test_each_summary_loses_the_address_whatever_the_account(self, scope):
        table = _agents_table()
        journal = _seed_journal(table, scope, [f'Drafted a reply to {REVIEWER.upper()}', f'Read {KEPT}', 'Done'])
        run: dict[str, Any] = {}
        part = None
        for _step in range(50):
            part = journal_text.step(run, {'agents': table}, scope, part, LiteralRedactor(REVIEWER))
            if part is None:
                break

        assert part is None
        assert _summaries(table, journal) == ['Drafted a reply to [removed]', f'Read {KEPT}', 'Done']
        assert run[FREE_TEXT_COUNTER] == 1

    def test_a_rerun_changes_nothing(self):
        table = _agents_table()
        journal = _seed_journal(table, None, [f'Reply to {REVIEWER}'])
        runs: list[dict[str, Any]] = [{}, {}]
        for run in runs:
            part = journal_text.step(run, {'agents': table}, None, None, LiteralRedactor(REVIEWER))
            while part is not None:
                part = journal_text.step(run, {'agents': table}, None, part, LiteralRedactor(REVIEWER))
        assert _summaries(table, journal) == ['Reply to [removed]']
        assert [run.get(FREE_TEXT_COUNTER) for run in runs] == [1, None]

    def test_an_event_that_keeps_changing_fails_the_step(self):
        view = MagicMock()
        row = {'pk': f'RUN#{RUN}', 'sk': 'EVT#00000001', 'summary': f'to {REVIEWER}'}
        view.query.return_value = {'Items': [row]}
        view.update_item.side_effect = ClientError(
            {'Error': {'Code': 'ConditionalCheckFailedException', 'Message': 'x'}}, 'UpdateItem')
        with pytest.raises(RowKeptChanging):
            journal_text._redact_event(view, row, LiteralRedactor(REVIEWER))

    @pytest.mark.parametrize('carried', [{'runs': []}, 'nope', {**journal_text._START, 'listed': 'no'}])
    def test_a_carried_part_of_the_wrong_shape_fails_the_step(self, carried):
        with pytest.raises(ValueError, match='journals walk'):
            journal_text.step({}, {'agents': MagicMock()}, None, carried, LiteralRedactor(REVIEWER))


def _board_rows(aws) -> tuple[dict[str, str], dict[str, str]]:
    """A request filed by someone else whose description names the address (shouted), and another's +1 whose note
    does; their keys."""
    table = aws['feature_requests']
    support_id = _seed_board(table, None, reporter=OTHER, supporter='lee@example.com')
    request, support = request_key(REQUEST), support_key(REQUEST, support_id)
    table.update_item(Key=request, UpdateExpression='SET description = :d',
                      ExpressionAttributeValues={':d': f'Asked by {ADDRESS.upper()} and {KEPT}'})
    table.update_item(Key=support, UpdateExpression='SET note = :n',
                      ExpressionAttributeValues={':n': f'Same as {ADDRESS}'})
    return request, support


class TestBoards:
    def test_a_rows_free_text_loses_the_address_without_touching_its_person(self, aws, worker_context):
        request, support = _board_rows(aws)
        table = aws['feature_requests']

        result = _erase(aws, worker_context)

        assert result['status'] == 'completed'
        stored_request = table.get_item(Key=request)['Item']
        assert stored_request['description'] == f'Asked by [removed] and {KEPT}'
        assert stored_request['reporter_email'] == OTHER
        assert table.get_item(Key=support)['Item']['note'] == 'Same as [removed]'
        assert result[FREE_TEXT_COUNTER] == 2
        # Neither row is the person's: no de-identification counted, so no lineage to mark.
        assert BOARD_COUNTER not in result
        records = aws['aggregates'].query(
            KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feature_requests'))['Items']
        assert sorted(record['field'] for record in records) == ['free_text', 'free_text']
        assert all(ADDRESS not in str(record).lower() for record in records)
        assert REQUEST not in {record['sk'] for record in records}

    def test_a_row_without_the_address_in_its_text_is_left_as_it_was(self, aws, worker_context):
        table = aws['feature_requests']
        _seed_board(table, None, reporter=OTHER, supporter='lee@example.com')
        before = table.get_item(Key=request_key(REQUEST))['Item']

        result = _erase(aws, worker_context)

        assert result['status'] == 'completed'
        assert table.get_item(Key=request_key(REQUEST))['Item'] == before
        assert FREE_TEXT_COUNTER not in result
        assert aws['aggregates'].query(
            KeyConditionExpression=Key('pk').eq('AUDIT#tombstone#feature_requests'))['Items'] == []
