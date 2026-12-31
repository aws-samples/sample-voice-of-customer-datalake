#!/usr/bin/env python3
"""Replay the aggregator's discarded stream ranges: rebuild the counters of every day they touched.

After 3 retries the aggregator's DynamoDB stream source gives up on a failing batch and puts a POINTER to it on the
``voc-aggregator-stream-failures`` queue (the shard id and the first and last sequence numbers, never the records):
those records' counters were never applied (docs/processing-pipeline.md, "Replaying discarded stream ranges"). This
script turns each pointer into the days and scopes it touched and rebuilds them with ``rebuild_aggregates.py``, as
absolute values, never by replaying a delta (a delta replayed onto a row that moved since would count twice):

1. READ THE QUEUE without consuming it: every message is received with a visibility timeout and made visible again at
   the end, unless ``--delete-replayed`` removes the ones read back from the stream once every rebuild applied
   cleanly (a trimmed range's message stays: see 2).
2. FIND THE DAYS. A range the stream still holds (records live 24 hours) is read back from the stream
   (``dynamodbstreams`` ``GetShardIterator`` at its first sequence number, ``GetRecords`` up to its last): each
   record's old and new image name a ``date`` and a scope (the deployment's, or the workspace of a ``WS#…`` key).
   A range the stream has trimmed cannot be read: its days are derived from the batch's arrival times (the INSERTs
   of that window), for the deployment and each ``--workspace`` given, and the summary says so, because an edit or a
   removal in it of an item dated earlier is not found that way (run ``rebuild_aggregates.py`` with no window then).
3. REBUILD each scope over one window, its first day to its last (the days between rebuilt too: absolute values,
   so a correct day stays correct), with the rebuild's own rules: dry run unless ``--apply``, its settle window
   (``--settle-hours``, ``--allow-recent``) and its conditional puts.

DRY RUN BY DEFAULT. Never deletes a counter; ``--delete-replayed`` (with ``--apply``) deletes only queue messages.

Usage:
    python scripts/retention/replay_stream_failures.py [--stack VocCoreStack] [--region us-west-2]
    python scripts/retention/replay_stream_failures.py --queue-url https://sqs... --apply --delete-replayed
"""
import json
import sys
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

# `retention_common` puts `scripts/` (and through it `lambda/`) on the path for shared.*.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import rebuild_aggregates
from botocore.exceptions import ClientError
from retention_common import resolve_tables, table_parser

from operator_common import workspace_arg
from shared.earliest_date import parse_iso_date
from shared.ws_repo import WorkspaceScope, partition_scope

#: How long a DynamoDB stream keeps a record.
STREAM_RETENTION = timedelta(hours=24)
#: What a range read from the stream may still need: a record arriving within this of the cut-off is read as trimmed.
RETENTION_MARGIN = timedelta(minutes=30)
#: The queue's messages stay hidden this long while a run reads them (made visible again at its end).
VISIBILITY_SECONDS = 900
#: Empty ``GetRecords`` pages in a row after which an open shard's range is taken as read to its end.
MAX_EMPTY_PAGES = 5
QUEUE_BASE_NAME = 'voc-aggregator-stream-failures'

Scope = WorkspaceScope | None


@dataclass(frozen=True)
class FailedRange:
    """One pointer on the queue: Lambda's ``DDBStreamBatchInfo`` and the message that carried it."""
    message_id: str
    receipt_handle: str
    stream_arn: str
    shard_id: str
    start: str
    end: str
    first_arrival: str
    last_arrival: str


@dataclass
class Replay:
    """The days each scope must be rebuilt for, and what could not be read."""
    days: dict[Scope, set[str]] = field(default_factory=dict)
    ranges: list[FailedRange] = field(default_factory=list)
    #: Receipt handles of the messages that are not a stream batch pointer (left on the queue, never deleted).
    malformed_messages: list[str] = field(default_factory=list)
    trimmed: list[FailedRange] = field(default_factory=list)
    records_read: int = 0
    #: Records whose key starts ``WS#`` but names no workspace (the aggregator counts them nowhere either).
    unscoped_records: int = 0
    undated_images: int = 0

    def add(self, scope: Scope, day: str) -> None:
        self.days.setdefault(scope, set()).add(day)


def parse_message(message: Mapping[str, Any]) -> FailedRange | None:
    """The range a queue message points at; None for a message that is not a stream batch pointer."""
    try:
        info = json.loads(str(message.get('Body') or ''))['DDBStreamBatchInfo']
        return FailedRange(
            message_id=str(message['MessageId']), receipt_handle=str(message['ReceiptHandle']),
            stream_arn=str(info['streamArn']), shard_id=str(info['shardId']),
            start=str(info['startSequenceNumber']), end=str(info['endSequenceNumber']),
            first_arrival=str(info['approximateArrivalOfFirstRecord']),
            last_arrival=str(info['approximateArrivalOfLastRecord']))
    except (ValueError, KeyError, TypeError):
        return None


def read_queue(sqs: Any, queue_url: str, replay: Replay) -> None:
    """Every message on the queue, each hidden for the run (``VISIBILITY_SECONDS``)."""
    while True:
        messages = sqs.receive_message(QueueUrl=queue_url, MaxNumberOfMessages=10, WaitTimeSeconds=1,
                                       VisibilityTimeout=VISIBILITY_SECONDS).get('Messages', [])
        if not messages:
            return
        for message in messages:
            parsed = parse_message(message)
            if parsed is None:
                # Hidden like the rest until the run ends (made visible again then), so it is read once.
                replay.malformed_messages.append(str(message['ReceiptHandle']))
            else:
                replay.ranges.append(parsed)


def _instant(value: str) -> datetime | None:
    try:
        moment = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def is_trimmed(failed: FailedRange, now: datetime) -> bool:
    """Whether the stream no longer holds the range's first record (or the arrival time cannot be read)."""
    first = _instant(failed.first_arrival)
    return first is None or first < now - STREAM_RETENTION + RETENTION_MARGIN


def _image_day(image: Mapping[str, Any] | None) -> str | None:
    day = (image or {}).get('date', {})
    value = day.get('S') if isinstance(day, Mapping) else None
    return value if isinstance(value, str) and parse_iso_date(value) is not None else None


def _record_scope(record: Mapping[str, Any]) -> tuple[bool, Scope]:
    """``(known, scope)`` of a stream record from its key (``known`` False for a ``WS#`` key naming no workspace)."""
    pk = ((record.get('dynamodb') or {}).get('Keys') or {}).get('pk', {}).get('S')
    try:
        return True, partition_scope(pk)
    except ValueError:
        return False, None


def _take(record: Mapping[str, Any], replay: Replay) -> None:
    replay.records_read += 1
    known, scope = _record_scope(record)
    if not known:
        replay.unscoped_records += 1
        return
    images = record.get('dynamodb') or {}
    for image in (images.get('OldImage'), images.get('NewImage')):
        if image is None:
            continue
        day = _image_day(image)
        if day is None:
            replay.undated_images += 1
        else:
            replay.add(scope, day)


def read_range(streams: Any, failed: FailedRange, replay: Replay) -> None:
    """The range's records, read back from the stream: each image's day, in its scope."""
    iterator = streams.get_shard_iterator(StreamArn=failed.stream_arn, ShardId=failed.shard_id,
                                          ShardIteratorType='AT_SEQUENCE_NUMBER',
                                          SequenceNumber=failed.start).get('ShardIterator')
    last, empty = int(failed.end), 0
    while iterator and empty < MAX_EMPTY_PAGES:
        page = streams.get_records(ShardIterator=iterator, Limit=1000)
        records = page.get('Records', [])
        empty = 0 if records else empty + 1
        for record in records:
            if int(record['dynamodb']['SequenceNumber']) > last:
                return
            _take(record, replay)
        iterator = page.get('NextShardIterator')


def derive_days(failed: FailedRange, scopes: Iterable[Scope], replay: Replay) -> None:
    """A trimmed range's days: those its batch arrived on, in each of ``scopes``."""
    first, last = _instant(failed.first_arrival), _instant(failed.last_arrival)
    replay.trimmed.append(failed)
    if first is None or last is None:
        return
    day = first.date()
    while day <= last.date():
        for scope in scopes:
            replay.add(scope, day.isoformat())
        day += timedelta(days=1)


def find_days(streams: Any, replay: Replay, now: datetime, trimmed_scopes: list[Scope]) -> None:
    for failed in replay.ranges:
        if is_trimmed(failed, now):
            derive_days(failed, trimmed_scopes, replay)
            continue
        try:
            read_range(streams, failed, replay)
        except Exception as error:  # botocore ClientError; boto3 is imported lazily
            if _error_code(error) != 'TrimmedDataAccessException':
                raise
            derive_days(failed, trimmed_scopes, replay)


def _error_code(error: Exception) -> str | None:
    response = getattr(error, 'response', None)
    return response.get('Error', {}).get('Code') if isinstance(response, dict) else None


def windows(replay: Replay) -> list[tuple[Scope, tuple[str, str]]]:
    """One rebuild window per scope, its first day to its last; the deployment first, then by workspace id."""
    ordered = sorted(replay.days, key=lambda scope: '' if scope is None else scope.ws)
    return [(scope, (min(replay.days[scope]), max(replay.days[scope]))) for scope in ordered]


@dataclass
class Outcome:
    plans: list[Any] = field(default_factory=list)
    deleted_messages: int = 0
    #: (8.00.00 review) messages whose receipt no longer held (a run longer than ``VISIBILITY_SECONDS``): left on the
    #: queue, visible again once their hold ends, for the next run; never a crash that loses the summary
    unreleased_messages: int = 0
    refused: str | None = None


def rebuild_windows(feedback_table: Any, aggregates_table: Any, replay: Replay, *, apply: bool, settle_hours: int,
                    allow_recent: bool, outcome: Outcome) -> bool:
    """Run the rebuild for each window; False when one was refused (the settle window) or met a changed row."""
    for scope, window in windows(replay):
        try:
            plan = rebuild_aggregates.run(feedback_table, aggregates_table, apply, window=window,
                                          settle_hours=settle_hours, allow_recent=allow_recent, scope=scope)
        except rebuild_aggregates.RecentFeedbackError as error:
            outcome.refused = str(error)
            return False
        outcome.plans.append(plan)
    return all(not plan.conflicted for plan in outcome.plans)


def release_messages(sqs: Any, queue_url: str, replay: Replay, *, delete: bool, outcome: Outcome) -> None:
    """Delete the messages of the ranges read back from the stream (``delete``); make every other one visible again
    for the next run. A trimmed range's message is never deleted here: its days were derived, not read, so it stays
    the record that a whole rebuild (no window) is still owed."""
    trimmed = {failed.message_id for failed in replay.trimmed}
    for failed in replay.ranges:
        if delete and failed.message_id not in trimmed:
            if _released(lambda handle=failed.receipt_handle: sqs.delete_message(
                    QueueUrl=queue_url, ReceiptHandle=handle), outcome):
                outcome.deleted_messages += 1
        else:
            _released(lambda handle=failed.receipt_handle: sqs.change_message_visibility(
                QueueUrl=queue_url, ReceiptHandle=handle, VisibilityTimeout=0), outcome)
    for receipt_handle in replay.malformed_messages:
        _released(lambda handle=receipt_handle: sqs.change_message_visibility(
            QueueUrl=queue_url, ReceiptHandle=handle, VisibilityTimeout=0), outcome)


def _released(call: Callable[[], object], outcome: Outcome) -> bool:
    """One message's delete or release; a receipt SQS no longer takes (its hold ran out while the rebuilds ran:
    ``MessageNotInflight``, ``ReceiptHandleIsInvalid``) is counted and left, so the run goes on to its summary."""
    try:
        call()
    except ClientError:
        outcome.unreleased_messages += 1
        return False
    return True


def summary_lines(replay: Replay, outcome: Outcome, apply: bool) -> list[str]:
    lines = [
        'APPLIED' if apply else 'DRY RUN (pass --apply to write)',
        f'  ranges on the queue:           {len(replay.ranges)}',
        f'  messages not a stream pointer: {len(replay.malformed_messages)}',
        f'  records read from the stream:  {replay.records_read}',
        f'  ranges the stream trimmed:     {len(replay.trimmed)}'
        + (' (days derived from their arrival; edits and removals of items dated earlier are not found: '
           'run rebuild_aggregates.py with no window)' if replay.trimmed else ''),
        f'  WS# keys naming no workspace:  {replay.unscoped_records}',
        f'  images naming no day:          {replay.undated_images}',
    ]
    for scope, (first, last) in windows(replay):
        lines.append(f'  rebuild {scope.ws if scope is not None else "the deployment"}: {first} .. {last}')
    if outcome.refused:
        lines.append(f'  REFUSED: {outcome.refused}')
    for plan in outcome.plans:
        lines.extend(f'    {line}' for line in rebuild_aggregates.summary_lines(plan, apply))
    lines.append(f'  queue messages deleted:        {outcome.deleted_messages}')
    if outcome.unreleased_messages:
        lines.append(f'  queue messages not released:   {outcome.unreleased_messages} (their hold ran out during the '
                     'rebuilds: they are visible again; run again to delete the replayed ones)')
    return lines


def queue_url_of(sqs: Any, queue_url: str | None) -> str:
    """``queue_url``, else the one queue whose name starts with ``QUEUE_BASE_NAME`` (the stack names it
    ``voc-aggregator-stream-failures`` plus the deployment's suffix); SystemExit when there is none or several."""
    if queue_url:
        return queue_url
    urls = [str(url) for url in sqs.list_queues(QueueNamePrefix=QUEUE_BASE_NAME).get('QueueUrls', [])]
    if len(urls) != 1:
        raise SystemExit(f'{len(urls)} queues are named {QUEUE_BASE_NAME}*: pass --queue-url')
    return urls[0]


def main(argv: list[str] | None = None) -> int:
    parser = table_parser((__doc__ or '').split('\n\n')[0])
    parser.add_argument('--queue-url', help=f'the {QUEUE_BASE_NAME} queue URL (default: the one queue so named)')
    parser.add_argument('--workspace', type=workspace_arg, action='append', default=[],
                        help='also rebuild this workspace for a range the stream trimmed (repeatable)')
    parser.add_argument('--settle-hours', type=int, default=rebuild_aggregates.DEFAULT_SETTLE_HOURS,
                        help="the rebuild's settle window (default 24)")
    parser.add_argument('--allow-recent', action='store_true',
                        help='rebuild even with recent feedback (check the aggregator IteratorAge first)')
    parser.add_argument('--delete-replayed', action='store_true',
                        help='with --apply, delete the queue messages once every rebuild applied cleanly')
    args = parser.parse_args(argv)
    session = resolve_tables(args)
    rebuild_aggregates.prepare_aggregator_env(args.aggregates_table, session.region_name)
    sqs, dynamodb = session.client('sqs'), session.resource('dynamodb')
    queue_url = queue_url_of(sqs, args.queue_url)

    replay, outcome = Replay(), Outcome()
    read_queue(sqs, queue_url, replay)
    find_days(session.client('dynamodbstreams'), replay, datetime.now(UTC), [None, *args.workspace])
    clean = rebuild_windows(dynamodb.Table(args.feedback_table), dynamodb.Table(args.aggregates_table), replay,
                            apply=args.apply, settle_hours=args.settle_hours, allow_recent=args.allow_recent,
                            outcome=outcome)
    release_messages(sqs, queue_url, replay, delete=args.apply and args.delete_replayed and clean, outcome=outcome)
    print('\n'.join(summary_lines(replay, outcome, args.apply)))
    if outcome.refused:
        return 2
    return 0 if clean else 1


if __name__ == '__main__':
    raise SystemExit(main())
