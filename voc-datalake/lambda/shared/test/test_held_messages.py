"""A deleting workspace's held messages (8.00.00, G107; shared/held_messages.py): held while the delete can still be
cancelled, never after it began; write-once; sent back oldest first by a replay, each row then deleted (moto)."""
from __future__ import annotations

import gzip
import json
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest

from shared import held_messages
from shared.held_messages import HeldMessage
from shared.test.moto_tables import moto_pk_sk_table
from shared.workspace_deletes import job_key
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
NOW = datetime(2026, 12, 27, 9, 0, tzinfo=UTC)
BODY = json.dumps({'id': 'rev-1', 'source_platform': 'webscraper', 'text': 'The box was crushed',
                   'ingested_at': '2026-12-27T08:59:00Z', 'workspace_id': WS})


@pytest.fixture
def workspaces() -> Iterator[Any]:
    yield from moto_pk_sk_table('test-workspaces')


def _job(workspaces, status: str, phase: str = 'fence', ws: str = WS) -> None:
    workspaces.put_item(Item={**job_key(ws), 'status': status, 'phase': phase, 'workspace_id': ws})


def _message(n: int = 1, body: str = BODY) -> HeldMessage:
    found = held_messages.held_message(f'msg-{n}', str(1_766_826_000_000 + n), body)
    assert found is not None
    return found


def _held(workspaces, ws: str = WS) -> list[dict]:
    rows = workspaces.query(KeyConditionExpression='pk = :pk AND begins_with(sk, :h)',
                            ExpressionAttributeValues={':pk': f'WS#{ws}', ':h': 'HELD#'})['Items']
    return sorted(rows, key=lambda row: row['sk'])


def _hold(workspaces, message: HeldMessage, ws: str = WS) -> str:
    return held_messages.hold_message(workspaces, WorkspaceScope(ws), message, job_key(ws), NOW)


def _replay_first_page(workspaces) -> tuple[list[str], held_messages.ReplayCounts, held_messages.HeldPage]:
    """The workspace's first page of held rows replayed: the bodies sent, the counts, the page."""
    sent: list[str] = []
    counts = held_messages.ReplayCounts()
    page = held_messages.held_page(workspaces, WorkspaceScope(WS), None)
    held_messages.replay_rows(workspaces, WorkspaceScope(WS), page, sent.append, counts)
    return sent, counts, page


class TestHolding:
    @pytest.mark.parametrize('status', ['waiting', 'failed'])
    def test_a_message_is_held_while_the_delete_can_be_cancelled(self, workspaces, status):
        _job(workspaces, status)
        assert _hold(workspaces, _message()) == held_messages.HELD
        (row,) = _held(workspaces)
        assert row['sk'] == 'HELD#1766826000001#msg-1'
        assert gzip.decompress(row['held_body'].value).decode('utf-8') == BODY
        assert (row['held_sent'], row['held_at']) == ('1766826000001', NOW.isoformat())
        # nothing else: what the processor's grant allows (lib/stacks/processing-roles.ts PROCESSOR_HOLD_ATTRIBUTES)
        assert set(row) == {'held_at', 'held_body', 'held_sent', 'pk', 'sk'}

    def test_a_redelivery_holds_nothing_new(self, workspaces):
        _job(workspaces, 'waiting')
        assert _hold(workspaces, _message()) == held_messages.HELD
        assert _hold(workspaces, _message()) == held_messages.ALREADY_HELD
        assert len(_held(workspaces)) == 1

    @pytest.mark.parametrize(('status', 'phase'), [
        ('running', 'feedback'),     # the delete began: its sweeps remove what is written
        ('waiting', 'feedback'),     # not in the fence
        ('completed', 'complete'),
        ('cancelled', 'fence'),      # cancelled meanwhile: the processor asks the status again
    ])
    def test_nothing_is_held_once_the_delete_cannot_be_cancelled(self, workspaces, status, phase):
        _job(workspaces, status, phase)
        assert _hold(workspaces, _message()) == held_messages.NOT_CANCELLABLE
        assert _held(workspaces) == []

    def test_nothing_is_held_with_no_delete(self, workspaces):
        assert _hold(workspaces, _message()) == held_messages.NOT_CANCELLABLE
        assert _held(workspaces) == []

    def test_another_workspaces_delete_holds_nothing_for_this_one(self, workspaces):
        _job(workspaces, 'waiting', ws=OTHER)
        assert _hold(workspaces, _message()) == held_messages.NOT_CANCELLABLE
        assert _held(workspaces) == _held(workspaces, OTHER) == []

    def test_a_body_too_large_to_hold_writes_nothing(self, workspaces, monkeypatch):
        _job(workspaces, 'waiting')
        monkeypatch.setattr(held_messages, 'MAX_HELD_BYTES', len(gzip.compress(BODY.encode('utf-8'))) - 1)
        assert _hold(workspaces, _message()) == held_messages.TOO_LARGE
        assert _held(workspaces) == []

    @pytest.mark.parametrize(('message_id', 'sent', 'body'), [
        (None, '1', BODY), ('a#b', '1', BODY), ('m', '', BODY), ('m', '12x', BODY), ('m', '1', None), ('', '1', BODY),
    ])
    def test_a_delivery_that_cannot_be_keyed_is_never_held(self, message_id, sent, body):
        assert held_messages.held_message(message_id, sent, body) is None


class TestReplay:
    def test_each_body_is_sent_oldest_first_as_it_came_then_its_row_deleted(self, workspaces):
        _job(workspaces, 'waiting')
        for n in (3, 1, 2):
            _hold(workspaces, _message(n, body=json.dumps({'n': n})))
        sent, counts, page = _replay_first_page(workspaces)
        assert [json.loads(body)['n'] for body in sent] == [1, 2, 3]
        assert (counts.replayed, counts.unreadable, page.following) == (3, 0, None)
        assert _held(workspaces) == []

    def test_a_failed_send_keeps_its_row_and_the_rows_after_it(self, workspaces):
        _job(workspaces, 'waiting')
        for n in (1, 2):
            _hold(workspaces, _message(n))

        def send(_body: str) -> None:
            raise RuntimeError('queue down')

        page = held_messages.held_page(workspaces, WorkspaceScope(WS), None)
        with pytest.raises(RuntimeError):
            held_messages.replay_rows(workspaces, WorkspaceScope(WS), page, send, held_messages.ReplayCounts())
        assert len(_held(workspaces)) == 2

    def test_an_unreadable_row_is_counted_and_kept_never_sent(self, workspaces):
        workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'HELD#0000000000001#bad', 'held_body': b'not gzip'})
        sent, counts, _page = _replay_first_page(workspaces)
        assert (sent, counts.unreadable, len(_held(workspaces))) == ([], 1, 1)

    def test_a_page_reads_only_the_held_rows_of_its_own_workspace(self, workspaces):
        _job(workspaces, 'waiting')
        _job(workspaces, 'waiting', ws=OTHER)
        workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'MEMBER#sub-ada', 'role': 'admin'})
        _hold(workspaces, _message(1))
        _hold(workspaces, _message(2), ws=OTHER)
        page = held_messages.held_page(workspaces, WorkspaceScope(WS), None)
        assert [sort_key for sort_key, _body in page.rows] == ['HELD#1766826000001#msg-1']
