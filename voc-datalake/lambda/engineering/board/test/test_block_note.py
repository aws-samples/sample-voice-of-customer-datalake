"""(8.00.00, stream A5) A person's block keeps their reason on a note row of its own in the run's partition
(engineering/run_history.py): the task's history row, in the run's audit partition, names it and holds no text of theirs, the board's history reads the reason back, and a history row
written before 8.00.00, its reason inline, reads as it did."""
from __future__ import annotations

from typing import Any

from engineering.board.store import BoardStore
from engineering.board.test.table import RUN, TABLE, board, engineering_table
from engineering.rows import run_pk
from engineering.run_history import NOTE, NOTE_SK, history_pk

WS = 'default'
PERSON = 'human:admin-1'
REASON = 'Wrong repository, ask ops@example.com'


def _rows(client: Any, pk: str, prefix: str) -> list[dict[str, Any]]:
    return client.query(TableName=TABLE, KeyConditionExpression='pk = :pk AND begins_with(sk, :p)',
                        ExpressionAttributeValues={':pk': {'S': pk}, ':p': {'S': prefix}})['Items']


def _blocked(store: BoardStore) -> str:
    task = store.post(WS, RUN, role='fixer', title='Fix the page size', spec={'issue': 1}, parent_task='', priority=0,
                      actor='coordinator-1')
    store.block(WS, RUN, task.task.task_id, reason=REASON, actor=PERSON)
    return task.task.task_id


def test_a_block_s_reason_is_on_a_note_row_the_history_row_names() -> None:
    with engineering_table() as client:
        task_id = _blocked(board(client))
        (log,) = [row for row in _rows(client, history_pk(WS, RUN), f'TASKLOG#{task_id}#') if row['op']['S'] == 'block']
        (note,) = _rows(client, run_pk(WS, RUN), 'NOTE#')
        actor = next(row for row in _rows(client, run_pk(WS, RUN), 'ACTOR#') if row['sk'] == log['actor_sk'])
        assert ('reason' in log, 'actor' in log, log[NOTE_SK]['S'], note['sk']['S'], note[NOTE]['S']) == (
            False, False, f'NOTE#{log["sk"]["S"]}', f'NOTE#{log["sk"]["S"]}', REASON)
        # (R3A) who blocked it, on the actor row the history row names
        assert (log['actor_sk']['S'], actor['actor']['S']) == (f'ACTOR#{log["sk"]["S"]}', PERSON)


def test_the_board_history_reads_the_reason_back_and_a_redacted_note_as_it_is() -> None:
    with engineering_table() as client:
        store = board(client)
        task_id = _blocked(store)
        assert store.history(WS, RUN)[task_id][-1].reason == REASON
        (note,) = _rows(client, run_pk(WS, RUN), 'NOTE#')
        client.put_item(TableName=TABLE, Item={**note, NOTE: {'S': 'Wrong repository, ask [removed]'}})
        assert store.history(WS, RUN)[task_id][-1].reason == 'Wrong repository, ask [removed]'


def test_a_history_row_from_before_keeps_its_inline_reason() -> None:
    with engineering_table() as client:
        client.put_item(TableName=TABLE, Item={
            'pk': {'S': run_pk(WS, RUN)}, 'sk': {'S': 'TASKLOG#old-1#2026-11-01T00:00:00+00:00#needs_human'},
            'task_id': {'S': 'old-1'}, 'state': {'S': 'needs_human'}, 'actor': {'S': PERSON},
            'at': {'S': '2026-11-01T00:00:00+00:00'}, 'attempt': {'N': '1'}, 'op': {'S': 'block'},
            'reason': {'S': 'Typed before 8.00.00'}})
        (move,) = board(client).history(WS, RUN)['old-1']
        assert (move.op, move.reason, move.actor) == ('block', 'Typed before 8.00.00', PERSON)


def test_a_platform_reason_stays_on_the_history_row() -> None:
    with engineering_table() as client:
        store = board(client)
        task = store.post(WS, RUN, role='fixer', title='Fix', spec={'issue': 2}, parent_task='', priority=0,
                          actor='coordinator-1')
        store.reprioritise(WS, RUN, task.task.task_id, priority=2, actor=PERSON)
        (log,) = [row for row in _rows(client, history_pk(WS, RUN), 'TASKLOG#') if row['op']['S'] == 'priority']
        assert (log['reason']['S'], NOTE_SK in log, _rows(client, run_pk(WS, RUN), 'NOTE#')) == ('priority 2', False, [])
