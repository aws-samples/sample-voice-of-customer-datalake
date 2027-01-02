"""(8.00.00, stream A5) A run's history rows (engineering/run_history.py): where they are written, what a person typed
kept off them, the readers reading both partitions, and the names every other side keys them by."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import boto3
from moto import mock_aws

from engineering import run_history
from engineering.board.test.table import RUN, TABLE, create_table
from jobs.retention import engineering_actors

WS = 'default'
LIB = Path(__file__).resolve().parents[3] / 'lib'


def test_a_history_row_goes_to_the_run_s_audit_partition_its_actor_and_typed_text_to_rows_of_the_run() -> None:
    log = {'pk': 'WS#default#RUN#x', 'sk': 'RUNLOG#2026-11-21T09:00:00Z#signal#00aa11bb', 'actor': 'sub-1',
           'note': 'Holding for the review'}
    row, actor, note = run_history.plain_rows(log, 'note', WS, RUN)
    # (R3A) The audit row names nobody: who made the change is an actor row the erasure can rewrite.
    assert row == {'pk': f'WS#default#AUDIT#engineering#run#{RUN}', 'sk': log['sk'],
                   'actor_sk': f'ACTOR#{log["sk"]}', 'note_sk': f'NOTE#{log["sk"]}'}
    assert actor == {'pk': f'WS#default#RUN#{RUN}', 'sk': f'ACTOR#{log["sk"]}', 'actor': 'sub-1'}
    assert note == {'pk': f'WS#default#RUN#{RUN}', 'sk': f'NOTE#{log["sk"]}', 'note': 'Holding for the review'}
    assert run_history.plain_rows({**log, 'note': ''}, 'note', WS, RUN) == [
        {'pk': row['pk'], 'sk': log['sk'], 'actor_sk': actor['sk']}, actor]
    assert run_history.plain_rows({'pk': '', 'sk': log['sk'], 'note': 'kept inline'}, None, WS, RUN) == [
        {'pk': row['pk'], 'sk': log['sk'], 'note': 'kept inline'}]


def test_no_history_row_of_the_audit_partition_holds_the_actor() -> None:
    board = {'pk': {'S': 'x'}, 'sk': {'S': 'TASKLOG#t1#2026-11-02T00:00:00+00:00#open'},
             'actor': {'S': 'human:sub-1'}, 'reason': {'S': 'typed'}}
    row, actor, note = run_history.typed_rows(board, 'reason', WS, RUN)
    assert 'actor' not in row
    assert 'reason' not in row
    assert (row['actor_sk'], actor) == ({'S': f'ACTOR#{board["sk"]["S"]}'}, {
        'pk': {'S': f'WS#{WS}#RUN#{RUN}'}, 'sk': {'S': f'ACTOR#{board["sk"]["S"]}'}, 'actor': {'S': 'human:sub-1'}})
    assert note['note'] == {'S': 'typed'}
    # A platform's reason (not typed) stays on the row; its actor still goes to its own row.
    plain = run_history.typed_rows(board, None, WS, RUN)
    assert [sorted(item) for item in plain] == [['actor_sk', 'pk', 'reason', 'sk'], ['actor', 'pk', 'sk']]


def test_the_readers_read_the_old_rows_and_the_new_ones_in_order_with_their_notes() -> None:
    with mock_aws():
        client = create_table()
        old = {'pk': {'S': f'WS#{WS}#RUN#{RUN}'}, 'sk': {'S': 'TASKLOG#t1#2026-11-01T00:00:00+00:00#open'},
               'reason': {'S': 'typed before'}, 'actor': {'S': 'agent-1'}}
        client.put_item(TableName=TABLE, Item=old)
        new = {'pk': {'S': 'x'}, 'sk': {'S': 'TASKLOG#t1#2026-11-02T00:00:00+00:00#needs_human'},
               'reason': {'S': 'typed since'}, 'actor': {'S': 'human:sub-1'}}
        for item in run_history.typed_rows(new, 'reason', WS, RUN):
            client.put_item(TableName=TABLE, Item=item)
        rows = run_history.typed_history_rows(client, TABLE, WS, RUN, 'TASKLOG#', 'reason')
        client.update_item(TableName=TABLE, Key={'pk': {'S': f'WS#{WS}#RUN#{RUN}'}, 'sk': rows[1]['actor_sk']},
                           UpdateExpression='SET actor = :erased',
                           ExpressionAttributeValues={':erased': {'S': 'human:erased:person'}})
        erased = run_history.typed_history_rows(client, TABLE, WS, RUN, 'TASKLOG#', 'reason')
    assert [(row['sk']['S'], row['reason']['S'], row['actor']['S']) for row in rows] == [
        (old['sk']['S'], 'typed before', 'agent-1'), (new['sk']['S'], 'typed since', 'human:sub-1')]
    assert rows[1]['pk']['S'] == run_history.history_pk(WS, RUN)
    # (R3A) An erasure's rewrite of the actor row is what every reader reads back.
    assert erased[1]['actor'] == {'S': 'human:erased:person'}


def test_the_partition_s_name_is_the_same_everywhere_it_is_keyed() -> None:
    # voc-retention's walk (its own bundle) reads the actor and note rows, the grants (engineering-core-writes.ts) and
    # the audit-row guard name the audit partition
    assert (engineering_actors.ACTOR_PREFIX, engineering_actors.NOTE_PREFIX) == (
        run_history.ACTOR_PREFIX, run_history.NOTE_PREFIX)
    writes = (LIB / 'stacks' / 'engineering-core-writes.ts').read_text(encoding='utf-8')
    assert f"RUN_HISTORY_FAMILY = '{run_history.RUN_HISTORY_FAMILY}'" in writes
    guard = (LIB / 'utils' / 'audit-row-guard.ts').read_text(encoding='utf-8')
    assert re.search(r"RUN_HISTORY_PARTITIONS = historyPartitions\('run'\)", guard)
    # (R3A) and the erasure reads no audit partition: nothing there names a person
    assert 'runHistory' not in (LIB / 'utils' / 'migration-default.ts').read_text(encoding='utf-8')


def test_a_resource_table_s_transaction_writes_both_rows_create_only() -> None:
    with mock_aws():
        create_table()
        table: Any = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
        rows = run_history.plain_rows({'pk': '', 'sk': 'RUNLOG#a', 'note': 'why'}, 'note', WS, RUN)
        put = [{'Put': {'TableName': TABLE, 'Item': row, 'ConditionExpression': 'attribute_not_exists(sk)'}}
               for row in rows]
        table.meta.client.transact_write_items(TransactItems=put)
        found = table.get_item(Key={'pk': run_history.history_pk(WS, RUN), 'sk': 'RUNLOG#a'}).get('Item', {})
        assert found.get('note_sk') == 'NOTE#RUNLOG#a'
