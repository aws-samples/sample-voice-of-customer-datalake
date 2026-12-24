"""`scripts/retention/redrive_csv_links.py` (7.204.00): the csv_links batches lost to the processing DLQ, redriven by an
operator. On moto (SQS and DynamoDB): the dry run writes and deletes nothing and leaves the queue as it was; every
message that is not a valid batch of an active scope is released, never written; --apply links each id with the
processor's own writes, records each batch before deleting its message, counts the ids whose item is gone per file,
leaves a batch with a failed write in the queue, writes nothing twice when run again, and holds one lock.

Lives under `lambda/` so the default testpaths run it; the script is loaded by path (`scripts/` is not a package).
"""
from __future__ import annotations

import json
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.csv_links import CSV_LINKS
from shared.feedback_keys import feedback_item_id
from shared.feedback_partitions import item_key
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import load_module_from_path, repo_root
from shared.ws_repo import WorkspaceScope

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'redrive_csv_links.py'
BUCKET = 'test-raw-data'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
GONE_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
NO_META_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
SOURCE = 'manual_import'
DAY = '2026/01/15'
FIRST = f's3://{BUCKET}/raw/csv_upload/{DAY}/up-1.csv'
AGAIN = f's3://{BUCKET}/raw/csv_upload/{DAY}/up-2.csv'
WS_FIRST = f's3://{BUCKET}/ws/{WS}/raw/csv_upload/{DAY}/up-1.csv'
WS_AGAIN = f's3://{BUCKET}/ws/{WS}/raw/csv_upload/{DAY}/up-2.csv'
NOW = datetime(2026, 11, 30, 12, 0, tzinfo=UTC)


@pytest.fixture(scope='module')
def script() -> Iterator[Any]:
    module = load_module_from_path('redrive_csv_links', _SCRIPT)
    try:
        yield module
    finally:
        sys.modules.pop(module.__name__, None)


@dataclass
class World:
    sqs: Any
    url: str
    feedback: Any
    workspaces: Any
    aggregates: Any


@pytest.fixture
def world() -> Iterator[World]:
    with mock_aws():
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        sqs = boto3.client('sqs', region_name='us-east-1')
        url = sqs.create_queue(QueueName='voc-processing-dlq')['QueueUrl']
        world = World(sqs, url, create_pk_sk_table('voc-feedback', dynamodb),
                      create_pk_sk_table('voc-workspaces', dynamodb), create_pk_sk_table('voc-aggregates', dynamodb))
        world.workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': 'active'})
        world.workspaces.put_item(Item={'pk': f'WS#{GONE_WS}', 'sk': 'META', 'status': 'deleting'})
        yield world


def _key(row: str, ws: str | None = None) -> dict[str, str]:
    return item_key(None if ws is None else WorkspaceScope(ws), SOURCE, feedback_item_id(SOURCE, row))


def _stored(world: World, row: str, uri: str = FIRST, ws: str | None = None) -> None:
    world.feedback.put_item(Item={**_key(row, ws), 'source_id': row, 's3_raw_uri': uri})


def _queue(world: World, body: object) -> None:
    world.sqs.send_message(QueueUrl=world.url, MessageBody=body if isinstance(body, str) else json.dumps(body))


def _batch(ids: list[str], uri: str = AGAIN, ws: str | None = None) -> dict[str, Any]:
    return {CSV_LINKS: {'source_platform': SOURCE, 'ids': ids, 's3_raw_uri': uri}, **({'workspace_id': ws} if ws else {})}


def _run(script: Any, world: World, *, apply: bool, **kwargs: Any) -> Any:
    return script.run(sqs=world.sqs, url=world.url, feedback_table=world.feedback, workspaces_table=world.workspaces,
                      aggregates=world.aggregates, bucket=BUCKET, apply=apply, **{'now': lambda: NOW, **kwargs})


def _in_queue(world: World) -> int:
    attributes = world.sqs.get_queue_attributes(QueueUrl=world.url, AttributeNames=[
        'ApproximateNumberOfMessages', 'ApproximateNumberOfMessagesNotVisible'])['Attributes']
    return int(attributes['ApproximateNumberOfMessages']) + int(attributes['ApproximateNumberOfMessagesNotVisible'])


def _visible(world: World) -> int:
    return int(world.sqs.get_queue_attributes(QueueUrl=world.url, AttributeNames=['ApproximateNumberOfMessages'])
               ['Attributes']['ApproximateNumberOfMessages'])


def _audit(world: World) -> list[dict[str, Any]]:
    assert world.feedback.query(KeyConditionExpression='pk = :pk',
                                ExpressionAttributeValues={':pk': 'AUDIT#delete'})['Items'] == []
    return world.aggregates.query(KeyConditionExpression='pk = :pk',
                                ExpressionAttributeValues={':pk': 'AUDIT#delete'})['Items']


def _every_row(world: World) -> dict[str, list[dict[str, Any]]]:
    """Every row of the three tables, by table, in key order."""
    return {name: sorted(table.scan()['Items'], key=lambda row: (row['pk'], row['sk']))
            for name, table in (('feedback', world.feedback), ('workspaces', world.workspaces),
                                ('aggregates', world.aggregates))}


def _links(world: World, row: str, ws: str | None = None) -> object:
    return world.feedback.get_item(Key=_key(row, ws))['Item'].get('also_in_files')


class _Throttled:
    """A feedback table whose every write is throttled: a batch's link write raises, so link_batch counts it failed."""

    def update_item(self, *_args: Any, **_kwargs: Any) -> None:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'slow down'}},
                          'UpdateItem')


def _apply_args(world: World, operator: str, *extra: str) -> list[str]:
    """``main``'s arguments for an ``--apply`` by ``operator`` over the moto world's queue."""
    return ['--profile', 'operator', '--queue-url', world.url, '--feedback-table', 'f', '--workspaces-table', 'w',
            '--aggregates-table', 'a', '--raw-bucket', BUCKET, '--apply', '--operator', operator, *extra]


def _one_batch_waiting(world: World) -> tuple[list[str], list[str]]:
    """One stored item and its batch in the DLQ; the lists a test records its clients' regions and prompts in."""
    _stored(world, 'r1')
    _queue(world, _batch(['r1']))
    return [], []


def _answering(asked: list[str]) -> Any:
    """The owner's prompt, answered ``redrive``, each prompt kept in ``asked``."""
    def ask(prompt: str) -> str:
        asked.append(prompt)
        return 'redrive'
    return ask


def _recording_clients(world: World, made: list[str]) -> Any:
    """The script's client factory over the moto world, recording each region it is asked for in ``made``."""

    def clients(region: str) -> dict[str, Any]:
        made.append(region)
        return {'sqs': world.sqs, 'feedback': world.feedback, 'workspaces': world.workspaces,
                'aggregates': world.aggregates}

    return clients


def test_the_dry_run_writes_and_deletes_nothing_and_leaves_every_message_visible(script: Any, world: World) -> None:
    _stored(world, 'r1')
    _queue(world, _batch(['r1']))
    _queue(world, _batch(['r1'], WS_AGAIN, WS))
    before = _every_row(world)
    report = _run(script, world, apply=False)
    # (every table exactly as it was: no link, no audit row, no lock row, nothing in voc-workspaces)
    assert _every_row(world) == before
    assert (_links(world, 'r1'), _audit(world), _in_queue(world), _visible(world)) == (None, [], 2, 2)
    assert {key: row['batches'] for key, row in report.rows.items()} == {('deployment', SOURCE): 1, (WS, SOURCE): 1}
    assert report.stopped == 'empty'
    shown = script.render(report, apply=False)
    assert f'file {script.digest(AGAIN)} (deployment): 1 batch(es)' in shown
    assert f'file {script.digest(WS_AGAIN)} ({WS}): 1 batch(es)' in shown
    assert all(text not in shown for text in (AGAIN, WS_AGAIN, 'r1'))


def test_other_and_malformed_messages_and_an_inactive_workspaces_are_released_and_never_written(
        script: Any, world: World) -> None:
    _stored(world, 'r1', WS_FIRST, GONE_WS)
    _queue(world, {'source_platform': SOURCE, 'id': 'x', 'text': 'a review'})
    _queue(world, 'not json')
    _queue(world, {CSV_LINKS: {'source_platform': SOURCE, 'ids': [], 's3_raw_uri': AGAIN}})
    _queue(world, _batch(['r1'], f's3://{BUCKET}/ws/{GONE_WS}/raw/csv_upload/{DAY}/up-2.csv', GONE_WS))
    _queue(world, _batch(['r1'], f's3://{BUCKET}/ws/{NO_META_WS}/raw/csv_upload/{DAY}/up-2.csv', NO_META_WS))
    report = _run(script, world, apply=True, operator='admin-1')
    assert (report.other, report.malformed, report.inactive, report.deleted) == (2, 1, 2, 0)
    assert (_links(world, 'r1', GONE_WS), _audit(world), _visible(world)) == (None, [], 5)
    assert 'Item' not in world.feedback.get_item(Key=_key('r1', NO_META_WS))


def test_a_dry_run_counts_an_inactive_workspaces_batch_apart_and_lists_none_of_it(script: Any, world: World) -> None:
    _queue(world, _batch(['r1'], f's3://{BUCKET}/ws/{GONE_WS}/raw/csv_upload/{DAY}/up-2.csv', GONE_WS))
    _queue(world, _batch(['r1']))
    report = _run(script, world, apply=False)
    assert (report.inactive, set(report.rows), _visible(world)) == (1, {('deployment', SOURCE)}, 2)
    head, marker, listed = script.render(report, apply=False).partition('released, never written)')
    assert marker
    assert GONE_WS not in listed   # (counted in the head line's total, never listed by scope or file)
    assert 'inactive or gone workspaces 1' in head


def test_a_workspace_that_starts_deleting_after_the_sort_is_not_written(script: Any, world: World) -> None:
    _stored(world, 'w1', WS_FIRST, WS)
    _queue(world, _batch(['w1'], WS_AGAIN, WS))
    sort = script.sort_messages

    def then_deleting(*args: Any) -> Any:
        sorted_out = sort(*args)
        world.workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'status': 'deleting'})
        return sorted_out

    with patch.object(script, 'sort_messages', then_deleting):
        report = _run(script, world, apply=True, operator='admin-1')
    assert (report.inactive, report.deleted, _links(world, 'w1', WS), _audit(world), _visible(world)) == (
        1, 0, None, [], 1)


def test_apply_links_each_id_records_the_batch_then_deletes_its_message(script: Any, world: World) -> None:
    _stored(world, 'r1')
    _stored(world, 'w1', WS_FIRST, WS)
    _queue(world, _batch(['r1']))
    _queue(world, _batch(['w1'], WS_AGAIN, WS))
    report = _run(script, world, apply=True, operator='admin-1')
    assert (_links(world, 'r1'), _links(world, 'w1', WS)) == ({AGAIN}, {WS_AGAIN})
    audit = sorted(_audit(world), key=lambda row: row['sk'])
    assert [(row['kind'], row['actor'], row['linked'], row['target'].get('workspace')) for row in audit] == [
        ('csv_links_redrive', {'sub': 'admin-1', 'kind': 'operator'}, 1, None),
        ('csv_links_redrive', {'sub': 'admin-1', 'kind': 'operator'}, 1, WS)]
    assert all(uri not in json.dumps(row, default=str) for row in audit for uri in (AGAIN, WS_AGAIN))
    assert all(row_id not in json.dumps(row['target']) for row in audit for row_id in ('r1', 'w1'))
    assert (report.deleted, _in_queue(world)) == (2, 0)


def test_the_ids_whose_item_is_gone_are_counted_per_file_and_nothing_is_created(script: Any, world: World) -> None:
    _stored(world, 'r1')
    _queue(world, _batch(['r1', 'erased']))
    report = _run(script, world, apply=True, operator='admin-1')
    (row,) = report.files.values()
    assert row == {'batches': 1, 'linked': 1, 'already': 0, 'gone': 1}
    assert 'Item' not in world.feedback.get_item(Key=_key('erased'))
    assert 'most likely erased' in script.render(report, apply=True)
    assert AGAIN not in script.render(report, apply=True)


def test_a_batch_with_a_failed_write_stays_in_the_queue_unrecorded(script: Any, world: World) -> None:
    _stored(world, 'r1')
    _queue(world, _batch(['r1']))
    # (the real batch: its one write raises, link_batch counts it failed, nothing is recorded or deleted)
    with patch.object(script, 'table_view', return_value=_Throttled()):
        report = _run(script, world, apply=True, operator='admin-1')
    assert (report.failed, report.deleted, _audit(world), _visible(world)) == (1, 0, [], 1)


def test_a_failed_audit_row_leaves_the_batch_in_the_queue_and_the_run_goes_on(script: Any, world: World) -> None:
    _stored(world, 'r1')
    _stored(world, 'r2')
    _queue(world, _batch(['r1']))
    _queue(world, _batch(['r2']))
    record = script.record_delete_once
    calls: list[str] = []

    def once_refused(table: Any, **kwargs: Any) -> None:
        calls.append(kwargs['record_id'])
        if len(calls) == 1:
            raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'try again'}}, 'PutItem')
        record(table, **kwargs)

    with patch.object(script, 'record_delete_once', once_refused):
        report = _run(script, world, apply=True, operator='admin-1')
    assert (report.failed, report.deleted, len(_audit(world)), _visible(world)) == (1, 1, 1, 1)


def test_a_second_run_writes_nothing_more(script: Any, world: World) -> None:
    _stored(world, 'r1')
    _queue(world, _batch(['r1']))
    _run(script, world, apply=True, operator='admin-1')
    _queue(world, _batch(['r1']))   # (the same batch again: a second copy that reached the DLQ)
    report = _run(script, world, apply=True, operator='admin-1')
    assert _links(world, 'r1') == {AGAIN}
    assert report.deleted == 1
    (row,) = report.files.values()
    assert row == {'batches': 1, 'linked': 0, 'already': 1, 'gone': 0}   # (linked already is never "gone")
    assert 'most likely erased' not in script.render(report, apply=True)
    assert len(_audit(world)) == 2   # (one row per message: two messages)


def test_one_run_at_a_time_and_the_lock_is_released(script: Any, world: World) -> None:
    script.take_lock(world.aggregates, 'other-run', NOW)
    with pytest.raises(script.RedriveLocked):
        _run(script, world, apply=True, operator='admin-1')
    script.release_lock(world.aggregates, 'other-run', NOW)
    _run(script, world, apply=True, operator='admin-1')
    lock = world.aggregates.get_item(Key=script.LOCK_KEY)['Item']
    assert 'released_at' in lock


def test_the_scan_stops_at_its_bounds_and_says_which(script: Any, world: World) -> None:
    for n in range(5):
        _queue(world, _batch([f'r{n}']))
    by_count = script.scan(world.sqs, world.url, hold=300, max_messages=3, max_seconds=60)
    assert by_count.stopped == 'max_messages'
    ticks = iter([0.0, 0.0, 100.0])
    by_time = script.scan(world.sqs, world.url, hold=300, max_messages=10, max_seconds=60, clock=lambda: next(ticks))
    assert by_time.stopped == 'max_seconds'


def test_apply_needs_an_operator_and_the_owners_confirmation(script: Any, world: World,
                                                            capsys: pytest.CaptureFixture[str]) -> None:
    tables = ['--queue-url', world.url, '--feedback-table', 'f', '--workspaces-table', 'w', '--aggregates-table', 'a',
              '--raw-bucket', BUCKET]
    args = ['--profile', 'operator', *tables]
    made: list[str] = []
    # (a recorder: no AWS client is made before the owner's answer, so a refusal is the answer's, never AWS's)
    clients = _recording_clients(world, made)

    with pytest.raises(SystemExit) as no_profile:
        script.main([*tables, '--apply', '--operator', 'admin-1'], ask=lambda _prompt: 'redrive', clients=clients)
    assert (no_profile.value.code, made) == (2, [])   # (--profile is required: never a default one)
    no_operator = script.main([*args, '--apply'], clients=clients)
    assert no_operator == 2
    assert '--apply needs --operator ID' in capsys.readouterr().err
    _stored(world, 'r1')
    _queue(world, _batch(['r1']))
    asked: list[str] = []

    def answered_no(prompt: str) -> str:
        asked.append(prompt)
        return 'no'

    refused = script.main([*args, '--apply', '--operator', 'admin-1'], ask=answered_no, clients=clients)
    assert refused == 1
    assert (len(asked), made, _links(world, 'r1'), _visible(world)) == (1, [], None, 1)
    assert 'not confirmed: nothing done' in capsys.readouterr().err
    confirmed = script.main([*args, '--apply', '--operator', 'admin-1'], ask=lambda _prompt: ' redrive ',
                            clients=clients)
    assert confirmed == 0
    # (no --region and no profile region: the queue's own, us-east-1)
    assert (made, _links(world, 'r1'), _in_queue(world)) == (['us-east-1'], {AGAIN}, 0)
    with pytest.raises(ValueError, match='--operator'):
        _run(script, world, apply=True, operator=' ')


def _counting(renew: Any, renewed: list[tuple[int, int]]) -> Any:
    """``set_visibility`` as it is, each call's (messages, seconds) kept in ``renewed``."""
    def counted(sqs: Any, url: str, messages: Any, held_for: int) -> int:
        batch = list(messages)
        renewed.append((len(batch), held_for))
        return renew(sqs, url, batch, held_for)
    return counted


def _three_batches(world: World) -> list[float]:
    """Three stored items, each with its batch in the DLQ; the run's clock (seconds, moved by the test)."""
    for row in ('r0', 'r1', 'r2'):
        _stored(world, row)
        _queue(world, _batch([row]))
    return [0.0]


def _applied_on_the_clock(script: Any, world: World, seconds: list[float]) -> Any:
    """The run applied by ``admin-1`` on the test's clock (``seconds[0]``, moved by the test), ``NOW`` its start."""
    return _run(script, world, apply=True, operator='admin-1', clock=lambda: seconds[0],
                now=lambda: NOW + timedelta(seconds=seconds[0]))


def test_a_long_apply_renews_every_waiting_hold_each_half_hold(script: Any, world: World) -> None:
    seconds = _three_batches(world)
    renewed: list[tuple[int, int]] = []
    # (each batch takes 200 s: over half the 300 s hold)
    with patch.object(script, 'apply_one', _batches_taking(script, seconds, 200)), \
            patch.object(script, 'set_visibility', _counting(script.set_visibility, renewed)):
        report = _applied_on_the_clock(script, world, seconds)
    assert [entry for entry in renewed if entry[1] == 300] == [(2, 300), (1, 300)]
    assert (report.deleted, report.lost, _in_queue(world)) == (3, 0, 0)


def test_the_renewals_are_counted_from_the_scans_start_when_the_holds_began(script: Any, world: World) -> None:
    seconds = _three_batches(world)
    real_scan = script.scan
    renewed: list[tuple[int, int]] = []

    def slow_scan(*args: Any, **kwargs: Any) -> Any:
        found = real_scan(*args, **kwargs)
        seconds[0] += 160   # (the scan took 160 s of the 300 s holds it took: over half of them)
        return found

    with patch.object(script, 'scan', slow_scan), \
            patch.object(script, 'set_visibility', _counting(script.set_visibility, renewed)):
        report = _applied_on_the_clock(script, world, seconds)
    assert [entry for entry in renewed if entry[1] == 300] == [(3, 300)]   # (every hold, before the first batch)
    assert report.deleted == 3


def _batches_taking(script: Any, seconds: list[float], step: float, then: Any = lambda: None) -> Any:
    """``apply_one`` as it is, each batch taking ``step`` seconds of the run's clock, then ``then()``."""
    one = script.apply_one

    def slow_batch(*args: Any, **kwargs: Any) -> None:
        one(*args, **kwargs)
        seconds[0] += step
        then()
    return slow_batch


def test_a_long_apply_renews_its_lock_well_inside_the_hour(script: Any, world: World) -> None:
    seconds = _three_batches(world)
    # (each batch takes 400 s of wall clock: the lock is renewed before the third, at 800 s. The monotonic clock
    # stands still, as it does while the machine sleeps: the lock is timed on the wall clock its staleness uses)
    with patch.object(script, 'apply_one', _batches_taking(script, seconds, 400)):
        report = _run(script, world, apply=True, operator='admin-1', hold=900, clock=lambda: 0.0,
                      now=lambda: NOW + timedelta(seconds=seconds[0]))
    lock = world.aggregates.get_item(Key=script.LOCK_KEY)['Item']
    assert (report.deleted, report.lock_lost) == (3, False)
    assert lock['locked_at'] == (NOW + timedelta(seconds=800)).isoformat()   # (renewed, not the 12:00 it was taken at)
    assert 'released_at' in lock


def test_a_lock_another_run_took_over_stops_the_apply_and_leaves_the_rest(script: Any, world: World) -> None:
    seconds = _three_batches(world)

    def another_run_takes_the_lock() -> None:
        # (past the renewal: another run took the lock, as put_free_lock lets a stale one go)
        world.aggregates.put_item(Item={**script.LOCK_KEY, 'job_id': 'other-run', 'locked_at': NOW.isoformat()})

    with patch.object(script, 'apply_one', _batches_taking(script, seconds, 700, another_run_takes_the_lock)):
        report = _run(script, world, apply=True, operator='admin-1', hold=900, clock=lambda: seconds[0],
                      now=lambda: NOW + timedelta(seconds=seconds[0]))
    assert (report.deleted, report.lock_lost, _visible(world)) == (1, True, 2)
    other = world.aggregates.get_item(Key=script.LOCK_KEY)['Item']
    assert (other['job_id'], 'released_at' in other) == ('other-run', False)   # (never touched, never released)
    assert 'the lock was taken over by another redrive' in script.render(report, apply=True)


def test_a_lock_renewal_that_fails_stops_the_apply_and_leaves_the_rest(script: Any, world: World) -> None:
    seconds = _three_batches(world)
    throttled = ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'UpdateItem')
    # (each batch takes 700 s: past the renewal, which DynamoDB then throttles)
    with patch.object(script, 'apply_one', _batches_taking(script, seconds, 700)), \
            patch.object(script, 'renew_lock', side_effect=throttled):
        try:
            report = _run(script, world, apply=True, operator='admin-1', hold=900, clock=lambda: seconds[0],
                          now=lambda: NOW + timedelta(seconds=seconds[0]))
        except ClientError:
            pytest.fail('a failed lock renewal ended the run with no report (the batches done unreported)')
    assert (report.deleted, report.lock_lost, _visible(world)) == (1, True, 2)
    assert 'STOPPED: the lock could not be renewed' in script.render(report, apply=True)


def test_a_failed_lock_release_still_reports_the_run(script: Any, world: World) -> None:
    _stored(world, 'r1')
    _queue(world, _batch(['r1']))
    refused = ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'UpdateItem')
    with patch.object(script, 'release_lock', side_effect=refused):
        report = _run(script, world, apply=True, operator='admin-1')
    assert (report.deleted, report.lock_left) == (1, True)
    assert 'the lock could not be released' in script.render(report, apply=True)


def test_the_hold_must_outlast_the_scan_and_a_message_seen_twice_counts_once(script: Any, world: World) -> None:
    args = ['--profile', 'operator', '--queue-url', world.url, '--feedback-table', 'f', '--workspaces-table', 'w',
            '--aggregates-table', 'a', '--raw-bucket', BUCKET]
    under_the_scan = script.main([*args, '--hold', '200', '--max-seconds', '240'])
    over_12_hours = script.main([*args, '--hold', '50000'])
    # (a scan renews no lock: it stays within one lock renewal, so an apply's lock is never stale before its first)
    past_a_renewal = script.main([*args, '--hold', '3600', '--max-seconds', '700'])
    assert (under_the_scan, over_12_hours, past_a_renewal) == (2, 2, 2)
    with pytest.raises(ValueError, match='--hold'):
        _run(script, world, apply=False, hold=240, max_seconds=240)
    _queue(world, _batch(['r1']))
    ticks = iter(float(n) for n in range(100))
    # (a hold of 0: the same message comes back on every receive, under a new receipt)
    found = script.scan(world.sqs, world.url, hold=0, max_messages=10, max_seconds=5, clock=lambda: next(ticks))
    assert (len(found.messages), found.stopped) == (1, 'max_seconds')


def test_each_audit_row_names_the_aws_identity_the_run_is_made_as(script: Any, world: World) -> None:
    _stored(world, 'r1')
    _queue(world, _batch(['r1']))
    # (an assumed role's session name is often the person's own address: the row, never erased, keeps the role only)
    _run(script, world, apply=True, operator='admin-1',
         principal='arn:aws:sts::123456789012:assumed-role/VocOperators/jane.doe@example.com')
    (row,) = _audit(world)
    assert row['reason'].endswith('; run as assumed-role/VocOperators')
    assert 'jane' not in json.dumps(row, default=str)
    assert '123456789012' not in row['reason']


def test_only_a_roles_name_is_kept_of_an_aws_principal(script: Any) -> None:
    assert script.principal_role('arn:aws:sts::123456789012:assumed-role/VocOperators/session-1') == (
        'assumed-role/VocOperators')
    assert script.principal_role('arn:aws:iam::123456789012:role/VocOperators') == 'role/VocOperators'
    assert script.principal_role('arn:aws:iam::123456789012:role/ops/team/VocOperators') == 'role/VocOperators'
    # (a role may be named like an address: then nothing of it is kept)
    assert script.principal_role('arn:aws:sts::123456789012:assumed-role/jane@example.com/s') == ''
    # (a user's name, or anything else, may be a person's: nothing of it is kept)
    assert script.principal_role('arn:aws:iam::123456789012:user/jane.doe@example.com') == ''
    assert script.principal_role('arn:aws:sts::123456789012:federated-user/jane') == ''
    assert script.principal_role('') == ''


def test_an_email_operator_is_refused_before_any_client_or_write(script: Any, world: World,
                                                                capsys: pytest.CaptureFixture[str]) -> None:
    made, asked = _one_batch_waiting(world)
    clients = _recording_clients(world, made)
    refused = script.main(_apply_args(world, 'jane.doe@example.com'), ask=_answering(asked), clients=clients)
    assert (refused, made, asked) == (2, [], [])   # (refused before the owner is asked, before any AWS client)
    assert 'never an email' in capsys.readouterr().err
    with pytest.raises(ValueError, match='never an email'):
        _run(script, world, apply=True, operator='jane.doe@example.com')
    assert (_links(world, 'r1'), _audit(world), _visible(world)) == (None, [], 1)


def test_a_run_with_a_failed_batch_exits_non_zero(script: Any, world: World) -> None:
    _stored(world, 'r1')
    _queue(world, _batch(['r1']))
    clients = _recording_clients(world, [])
    args = ['--profile', 'operator', '--queue-url', world.url, '--feedback-table', 'f', '--workspaces-table', 'w',
            '--aggregates-table', 'a', '--raw-bucket', BUCKET, '--apply', '--operator', 'admin-1']
    with patch.object(script, 'table_view', return_value=_Throttled()):
        code = script.main(args, ask=lambda _prompt: 'redrive', clients=clients)
    assert code == 1   # (its batch is left in the queue: a run that redrove nothing is not a success)
    assert _visible(world) == 1
    # (a batch lost to its hold, left for a later run, is not a success either)
    gone_hold = ClientError({'Error': {'Code': 'MessageNotInflight', 'Message': 'not in flight'}},
                            'ChangeMessageVisibility')
    with patch.object(world.sqs, 'change_message_visibility', side_effect=gone_hold):
        lost = script.main(args, ask=lambda _prompt: 'redrive', clients=clients)
    # (left in the queue, out of view until its hold ends, never written)
    assert (lost, _in_queue(world), _links(world, 'r1')) == (1, 1, None)


def test_a_queue_urls_region_is_read_from_it(script: Any) -> None:
    assert script.queue_region('https://sqs.eu-west-1.amazonaws.com/123456789012/voc-processing-dlq') == 'eu-west-1'
    assert script.queue_region('https://eu-west-1.queue.amazonaws.com/123456789012/voc-processing-dlq') == 'eu-west-1'
    assert script.queue_region('https://sqs.cn-north-1.amazonaws.com.cn/123456789012/q') == 'cn-north-1'
    # (every shape AWS gives a queue URL: FIPS, a VPC endpoint, dual-stack, the bare legacy host, any case, a port)
    for url, region in (
            ('https://sqs-fips.us-east-1.amazonaws.com/123456789012/q', 'us-east-1'),
            ('https://vpce-0a1b2c3d4e5f-abcdefgh.sqs.us-east-1.vpce.amazonaws.com/123456789012/q', 'us-east-1'),
            ('https://sqs.eu-central-2.api.aws/123456789012/q', 'eu-central-2'),
            ('https://queue.amazonaws.com/123456789012/q', 'us-east-1'),
            ('https://SQS.US-WEST-2.amazonaws.com/123456789012/q', 'us-west-2'),
            ('https://sqs.us-gov-west-1.amazonaws.com:443/123456789012/q', 'us-gov-west-1')):
        assert script.queue_region(url) == region, url
    # (none read from a host that is not an SQS endpoint, a lookalike included)
    for url in ('http://localhost:4566/000000000000/q', 'https://sqs.us-east-1.amazonaws.com.example.com/1/q',
                'https://sqs.not-a-region.amazonaws.com/1/q', ''):
        assert script.queue_region(url) is None, url


def _region_args(world: World, *extra: str) -> list[str]:
    return _apply_args(world, 'admin-1', *extra)


def test_a_region_other_than_the_queues_is_refused_before_the_owner_or_any_client(
        script: Any, world: World, capsys: pytest.CaptureFixture[str]) -> None:
    made, asked = _one_batch_waiting(world)
    ask = _answering(asked)
    clients = _recording_clients(world, made)
    # (the queue is in us-east-1: same-named tables in another region would be written, and its messages deleted)
    by_flag = script.main(_region_args(world, '--region', 'us-west-2'), ask=ask, clients=clients)
    by_profile = script.main(_region_args(world), ask=ask, clients=clients, profile_region=lambda _p: 'us-west-2')
    assert (by_flag, by_profile, made, asked) == (2, 2, [], [])
    assert 'the queue is in us-east-1, but --region names us-west-2' in capsys.readouterr().err
    assert (_links(world, 'r1'), _audit(world), _visible(world)) == (None, [], 1)


def test_a_queue_url_whose_region_cannot_be_read_is_refused_never_trusted(
        script: Any, world: World, capsys: pytest.CaptureFixture[str]) -> None:
    made: list[str] = []
    asked: list[str] = []
    unread = ['https://sqs.example.internal/123456789012/voc-processing-dlq' if arg == world.url else arg
              for arg in _region_args(world)]
    # (never the profile's region instead: that region's tables would be written, and the queue's messages deleted)
    refused = script.main(unread, ask=_answering(asked), clients=_recording_clients(world, made),
                          profile_region=lambda _p: 'us-west-2')
    assert (refused, made, asked) == (2, [], [])
    assert "cannot tell the queue's region from its URL" in capsys.readouterr().err


def test_a_profile_that_cannot_be_read_is_refused_before_the_owner(script: Any, world: World,
                                                                   capsys: pytest.CaptureFixture[str]) -> None:
    from botocore.exceptions import ProfileNotFound
    asked: list[str] = []

    def no_such_profile(profile: str) -> None:
        raise ProfileNotFound(profile=profile)

    refused = script.main(_region_args(world), ask=_answering(asked), profile_region=no_such_profile)
    assert (refused, asked) == (2, [])
    assert 'the profile could not be read: ProfileNotFound' in capsys.readouterr().err


def test_the_profiles_region_is_the_default_and_the_queues_when_none_is_named(script: Any, world: World) -> None:
    made: list[str] = []
    clients = _recording_clients(world, made)
    dry = [arg for arg in _region_args(world) if arg not in ('--apply', '--operator', 'admin-1')]
    from_profile = script.main(dry, clients=clients, profile_region=lambda _p: 'us-east-1')
    from_queue = script.main(dry, clients=clients, profile_region=lambda _p: None)
    from_flag = script.main([*dry, '--region', 'us-east-1'], clients=clients, profile_region=lambda _p: 'us-west-2')
    assert (from_profile, from_queue, from_flag, made) == (0, 0, 0, ['us-east-1', 'us-east-1', 'us-east-1'])
