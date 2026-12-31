"""`scripts/retention/replay_stream_failures.py`: the aggregator's discarded stream ranges replayed by a rebuild of
the days they touched (docs/processing-pipeline.md, 8.00.00).

The queue and the tables are moto's; the stream is a small fake (`_Streams`), because what is under test is how a
range is read (from its first sequence number to its last, never past it) and turned into days and scopes, not
moto's stream emulation. The script is loaded by path because `scripts/` is not a package.
"""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import MagicMock

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root, scoped_script
from shared.ws_repo import WorkspaceScope

_SCRIPT = repo_root() / 'scripts' / 'retention' / 'replay_stream_failures.py'
A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
NOW = datetime(2026, 3, 10, 12, 0, tzinfo=UTC)
STREAM = 'arn:aws:dynamodb:us-east-1:000000000000:table/voc-feedback/stream/2026-01-01T00:00:00.000'
OLD = '2026-01-01T00:00:00+00:00'


@pytest.fixture(scope='module')
def replay():
    yield from scoped_script('replay_stream_failures', _SCRIPT)


def _pointer(start: str = '100', end: str = '300', arrived: datetime = NOW - timedelta(hours=2)) -> str:
    return json.dumps({'requestContext': {'condition': 'RetryAttemptsExhausted'}, 'DDBStreamBatchInfo': {
        'shardId': 'shardId-1', 'startSequenceNumber': start, 'endSequenceNumber': end,
        'approximateArrivalOfFirstRecord': arrived.isoformat(),
        'approximateArrivalOfLastRecord': (arrived + timedelta(minutes=1)).isoformat(),
        'batchSize': 3, 'streamArn': STREAM}})


def _record(sequence: int, pk: str, new_day: str | None = None, old_day: str | None = None) -> dict[str, Any]:
    images: dict[str, Any] = {'SequenceNumber': str(sequence), 'Keys': {'pk': {'S': pk}, 'sk': {'S': 'FEEDBACK#1'}}}
    if new_day:
        images['NewImage'] = {'pk': {'S': pk}, 'date': {'S': new_day}}
    if old_day:
        images['OldImage'] = {'pk': {'S': pk}, 'date': {'S': old_day}}
    return {'dynamodb': images}


class _Streams:
    """The two stream calls the script makes, over a fixed list of records in pages of two."""

    def __init__(self, records: list[dict[str, Any]], *, trimmed: bool = False) -> None:
        self.records, self.trimmed, self.started_at = records, trimmed, None

    def get_shard_iterator(self, **kwargs: Any) -> dict[str, str]:
        if self.trimmed:
            raise ClientError({'Error': {'Code': 'TrimmedDataAccessException', 'Message': 'trimmed'}},
                              'GetShardIterator')
        assert kwargs['ShardIteratorType'] == 'AT_SEQUENCE_NUMBER'
        self.started_at = kwargs['SequenceNumber']
        start = int(kwargs['SequenceNumber'])
        sequences = [int(record['dynamodb']['SequenceNumber']) for record in self.records]
        position = next(i for i, sequence in enumerate(sequences) if sequence >= start)
        return {'ShardIterator': str(position)}

    def get_records(self, **request: Any) -> dict[str, Any]:
        position = int(request['ShardIterator'])
        page = self.records[position:position + 2]
        following = position + 2
        return {'Records': page, **({'NextShardIterator': str(following)} if following < len(self.records) else {})}


def _parsed(replay, body: str):
    return replay.parse_message({'MessageId': 'm1', 'ReceiptHandle': 'r1', 'Body': body})


def test_a_pointer_is_parsed_and_anything_else_is_not(replay):
    failed = _parsed(replay, _pointer())
    assert (failed.shard_id, failed.start, failed.end, failed.stream_arn) == ('shardId-1', '100', '300', STREAM)
    assert _parsed(replay, 'not json') is None
    assert _parsed(replay, json.dumps({'other': 1})) is None


def test_a_readable_range_names_each_images_day_in_its_scope_and_stops_at_its_end(replay):
    streams = _Streams([
        _record(50, 'SOURCE#web', new_day='2026-03-01'),               # before the range: never read
        _record(100, 'SOURCE#web', new_day='2026-03-09'),              # an INSERT
        _record(200, f'WS#{A.ws}#SOURCE#web', new_day='2026-03-09', old_day='2026-02-20'),  # an edit moved its day
        _record(250, 'WS#nope#SOURCE#web', new_day='2026-03-09'),      # a WS# key naming no workspace
        _record(300, 'SOURCE#web', old_day='2026-01-15'),              # a removal
        _record(400, 'SOURCE#web', new_day='2026-03-10'),              # after the range: never read
    ])
    plan = replay.Replay(ranges=[_parsed(replay, _pointer())])

    replay.find_days(streams, plan, NOW, [None])

    assert streams.started_at == '100'
    assert plan.days == {None: {'2026-03-09', '2026-01-15'}, A: {'2026-03-09', '2026-02-20'}}
    assert (plan.records_read, plan.unscoped_records, plan.trimmed) == (4, 1, [])
    assert replay.windows(plan) == [(None, ('2026-01-15', '2026-03-09')), (A, ('2026-02-20', '2026-03-09'))]


@pytest.mark.parametrize(('streams_trimmed', 'arrived'), [
    (False, NOW - timedelta(days=3)),   # older than the stream keeps: not even asked
    (True, NOW - timedelta(hours=2)),   # the stream answers it trimmed
])
def test_a_trimmed_range_derives_its_arrival_days_for_each_scope_given(replay, streams_trimmed, arrived):
    plan = replay.Replay(ranges=[_parsed(replay, _pointer(arrived=arrived))])

    replay.find_days(_Streams([], trimmed=streams_trimmed), plan, NOW, [None, A])

    day = arrived.date().isoformat()
    assert plan.days == {None: {day}, A: {day}}
    assert len(plan.trimmed) == 1


@pytest.fixture
def world() -> Iterator[dict[str, Any]]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        sqs = boto3.client('sqs', region_name='us-east-1')
        url = sqs.create_queue(QueueName='voc-aggregator-stream-failures-test')['QueueUrl']
        feedback = create_pk_sk_table('rp-feedback', resource)
        aggregates = create_pk_sk_table('rp-aggregates', resource)
        for n in (1, 2):
            feedback.put_item(Item={'pk': 'SOURCE#web', 'sk': f'FEEDBACK#{n}', 'feedback_id': f'f{n}',
                                    'date': '2026-03-09', 'processed_at': OLD, 'category': 'delivery'})
        # The counters the discarded batch never applied: one of the two items is missing from them.
        aggregates.put_item(Item={'pk': 'METRIC#daily_total', 'sk': '2026-03-09', 'count': 1})
        yield {'sqs': sqs, 'url': url, 'feedback': feedback, 'aggregates': aggregates}


def _run(replay, world: dict[str, Any], streams: _Streams, *, apply: bool, delete: bool):
    plan, outcome = replay.Replay(), replay.Outcome()
    replay.read_queue(world['sqs'], world['url'], plan)
    replay.find_days(streams, plan, NOW, [None])
    clean = replay.rebuild_windows(world['feedback'], world['aggregates'], plan, apply=apply, settle_hours=24,
                                   allow_recent=False, outcome=outcome)
    replay.release_messages(world['sqs'], world['url'], plan, delete=apply and delete and clean, outcome=outcome)
    return plan, outcome, clean


def _visible(world: dict[str, Any]) -> int:
    return len(world['sqs'].receive_message(QueueUrl=world['url'], MaxNumberOfMessages=10).get('Messages', []))


def _total(world: dict[str, Any]) -> int:
    return int(world['aggregates'].get_item(Key={'pk': 'METRIC#daily_total', 'sk': '2026-03-09'})['Item']['count'])


def test_an_applied_replay_rebuilds_the_days_and_deletes_the_pointer(replay, world):
    world['sqs'].send_message(QueueUrl=world['url'], MessageBody=_pointer())
    streams = _Streams([_record(100, 'SOURCE#web', new_day='2026-03-09')])

    _plan, outcome, clean = _run(replay, world, streams, apply=True, delete=True)

    assert clean
    assert _total(world) == 2
    assert outcome.deleted_messages == 1
    assert _visible(world) == 0


def test_a_dry_run_writes_nothing_and_leaves_the_pointer_on_the_queue(replay, world):
    world['sqs'].send_message(QueueUrl=world['url'], MessageBody=_pointer())
    world['sqs'].send_message(QueueUrl=world['url'], MessageBody='not a pointer')
    streams = _Streams([_record(100, 'SOURCE#web', new_day='2026-03-09')])

    plan, outcome, _clean = _run(replay, world, streams, apply=False, delete=True)

    assert _total(world) == 1
    assert (outcome.deleted_messages, len(plan.malformed_messages)) == (0, 1)
    assert _visible(world) == 2  # both made visible again, each read once


def test_a_trimmed_ranges_pointer_is_kept_after_its_derived_rebuild(replay, world):
    world['sqs'].send_message(QueueUrl=world['url'], MessageBody=_pointer(arrived=NOW - timedelta(days=1, hours=3)))

    plan, outcome, clean = _run(replay, world, _Streams([]), apply=True, delete=True)

    assert clean
    assert len(plan.trimmed) == 1
    assert outcome.deleted_messages == 0
    assert _visible(world) == 1


def test_a_receipt_that_ran_out_is_counted_and_the_run_goes_on_to_its_summary(replay):
    """8.00.00 review (retention-06): rebuilds longer than the messages' hold leave receipts SQS no longer takes; each
    is counted and left on the queue, never an uncaught error that loses the summary after the counters were written."""
    plan = replay.Replay(ranges=[_parsed(replay, _pointer())], malformed_messages=['handle-2'])
    sqs = MagicMock()
    gone = ClientError({'Error': {'Code': 'MessageNotInflight', 'Message': 'not in flight'}}, 'ChangeMessageVisibility')
    sqs.delete_message.side_effect = ClientError({'Error': {'Code': 'ReceiptHandleIsInvalid', 'Message': 'expired'}},
                                                 'DeleteMessage')
    sqs.change_message_visibility.side_effect = gone
    outcome = replay.Outcome()

    replay.release_messages(sqs, 'https://queue', plan, delete=True, outcome=outcome)

    assert (outcome.deleted_messages, outcome.unreleased_messages) == (0, 2)
    assert any('not released:   2' in line for line in replay.summary_lines(plan, outcome, True))


def test_the_queue_is_found_by_its_name_or_named(replay, world):
    assert replay.queue_url_of(world['sqs'], None) == world['url']
    assert replay.queue_url_of(world['sqs'], 'https://example.invalid/q') == 'https://example.invalid/q'
    world['sqs'].create_queue(QueueName='voc-aggregator-stream-failures-other')
    with pytest.raises(SystemExit, match='pass --queue-url'):
        replay.queue_url_of(world['sqs'], None)
