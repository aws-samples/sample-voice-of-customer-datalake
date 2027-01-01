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


def test_a_history_row_goes_to_the_run_s_audit_partition_and_its_typed_text_to_a_note_row() -> None:
    log = {'pk': 'WS#default#RUN#x', 'sk': 'RUNLOG#2026-11-21T09:00:00Z#signal#00aa11bb', 'actor': 'sub-1',
           'note': 'Holding for the review'}
    row, note = run_history.plain_rows(log, 'note', WS, RUN)
    assert row == {'pk': f'WS#default#AUDIT#engineering#run#{RUN}', 'sk': log['sk'], 'actor': 'sub-1',
                   'note_sk': f'NOTE#{log["sk"]}'}
    assert note == {'pk': f'WS#default#RUN#{RUN}', 'sk': f'NOTE#{log["sk"]}', 'note': 'Holding for the review'}
    assert run_history.plain_rows({**log, 'note': ''}, 'note', WS, RUN) == [
        {'pk': row['pk'], 'sk': log['sk'], 'actor': 'sub-1'}]


def test_the_readers_read_the_old_rows_and_the_new_ones_in_order_with_their_notes() -> None:
    with mock_aws():
        client = create_table()
        old = {'pk': {'S': f'WS#{WS}#RUN#{RUN}'}, 'sk': {'S': 'TASKLOG#t1#2026-11-01T00:00:00+00:00#open'},
               'reason': {'S': 'typed before'}}
        client.put_item(TableName=TABLE, Item=old)
        new = {'pk': {'S': 'x'}, 'sk': {'S': 'TASKLOG#t1#2026-11-02T00:00:00+00:00#needs_human'},
               'reason': {'S': 'typed since'}}
        for item in run_history.typed_rows(new, 'reason', WS, RUN):
            client.put_item(TableName=TABLE, Item=item)
        rows = run_history.typed_history_rows(client, TABLE, WS, RUN, 'TASKLOG#', 'reason')
    assert [(row['sk']['S'], row['reason']['S']) for row in rows] == [
        (old['sk']['S'], 'typed before'), (new['sk']['S'], 'typed since')]
    assert rows[1]['pk']['S'] == run_history.history_pk(WS, RUN)


def test_the_partition_s_name_is_the_same_everywhere_it_is_keyed() -> None:
    # voc-retention's walk (its own bundle), the grants (engineering-core-writes.ts) and the audit-row guard
    assert engineering_actors.history_partition(WS, RUN) == run_history.history_pk(WS, RUN)
    writes = (LIB / 'stacks' / 'engineering-core-writes.ts').read_text(encoding='utf-8')
    assert f"RUN_HISTORY_FAMILY = '{run_history.RUN_HISTORY_FAMILY}'" in writes
    guard = (LIB / 'utils' / 'audit-row-guard.ts').read_text(encoding='utf-8')
    assert re.search(r"RUN_HISTORY_PARTITIONS = historyPartitions\('run'\)", guard)
    assert f"runHistory: [`WS#${{workspace}}#{run_history.RUN_HISTORY_FAMILY}#*`]" in (
        LIB / 'utils' / 'migration-default.ts').read_text(encoding='utf-8')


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
