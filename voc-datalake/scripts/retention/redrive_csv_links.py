"""Redrive the CSV link batches lost to the processing dead-letter queue (7.204.00; TENETS.md D5, the 7.183.00 follow-up).

A CSV dataset upload's unchanged rows link the file archived with them through ``csv_links`` messages on the processing
queue (shared/csv_links.py). A batch whose link writes kept failing is retried and then lands in the processing DLQ
(``voc-processing-dlq``, 14 days), where it stays until it expires: its items never name the file in ``also_in_files``,
so an erasure of one of them does not list that file. This script, run by an operator:

1. **scans the DLQ** with a visibility hold (``--hold`` seconds, longer than the scan, so no message is seen twice),
   ten at a time, at most ``--max-messages`` messages and ``--max-seconds`` of wall clock (it says which stopped it);
2. **sorts each message**: not a ``csv_links`` message (**other**) or one off its shape (**malformed**) is released at
   once (visibility 0) and never written; a ``csv_links`` batch is kept with its scope (``ws_repo.message_scope``);
3. **checks each scope's workspace** once (``ws_repo.WorkspaceStatusCheck``, the processor's own): a workspace gone or
   not active is **skipped**, its messages released, nothing written, so nothing is ever recreated;
4. **DRY RUN (the default)** prints, per scope and source, the batches, the ids, the oldest message's age and the
   counts above, and per file (by a digest of its URI, never the URI) its batches; it writes and deletes nothing, and
   releases every message it held, so the queue holds what it held (each message's receive count moves by one; the DLQ
   has no redrive of its own);
5. ``--apply --operator ID`` (an id: a user sub or a role name, never an email or a person's name; and the owner's typed confirmation) takes each kept batch in turn, renewing, each
   half ``--hold``, the hold of every batch still waiting (so a long run keeps them all), and renewing its own once
   more (one whose hold ran out all the same is counted **lost**, a later run's); it then
   checks its workspace again (it may have started deleting since the sort), runs the **same conditional link
   writes** the processor runs (``shared/csv_links.link_batch``: they create nothing, so an item erased meanwhile
   stays gone, and an id linked already writes nothing), then, when every write succeeded or was refused by its
   condition, **records it** (``shared/delete_audit.record_delete_once`` in voc-aggregates, beside the deployment's
   other delete records: one ``AUDIT#delete`` row per batch, kind ``csv_links_redrive``, keyed by the message id's
   digest, put only if absent, with the operator (``one_off_cli.operator_actor``: an id, never an email, kind
   ``operator``), the AWS role the run is made as (in its reason; never a session name, an account or a user), the counts,
   the source, the file's digest and the workspace's id, never an item's id or a URI) and only then **deletes the
   message**. A batch whose write, record or delete failed is released and counted ``failed`` (a later run tries it
   again); the run goes on. One run at a time: a lock row beside the erasure jobs' (voc-aggregates ``JOB#redrive`` /
   ``CSVLINKS``, ``shared/source_erasure.put_free_lock``'s rule: free when absent, released or older than an hour),
   renewed every ``LOCK_RENEW_SECONDS`` (10 minutes) of an apply so a long run is never taken for stale, and released
   at the end (a failed release is reported, and the report still prints). A lock another run took over all the same
   stops the run at its next renewal: the batches not reached are left in the queue, and the report says so.

``--hold`` must be over ``--max-seconds`` (or the scan could receive a message twice; a message seen twice is kept
once, with its newest receipt) and at most SQS's 12 hours.

The ids whose item is **gone** were most likely erased before the redrive: their erasure could not list this file. The
script counts them per file (by digest) and says so: what to do with those files is the owner's decision (this script
never deletes from them).

Why not move the messages back to the processing queue: the processor would link them, but it records no operator
and cannot count, per file, the ids whose item is gone (above): those two are what the owner's decision needs.

Usage (from voc-datalake/, with the operator's named AWS profile, never a default one):
    .venv/bin/python scripts/retention/redrive_csv_links.py --profile NAME --queue-url URL --feedback-table NAME \\
        --workspaces-table NAME --aggregates-table NAME --raw-bucket NAME [--region REGION]   (the queue URL's region is used; --region or the profile's, if set, must match it)
    ... --apply --operator ID   (a user sub or a role name, never an email or a person's name)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import uuid
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

# `lambda/`, so the link writes, the audit row and the lock are the ones the processor and the erasures use; and
# scripts/projects/, so --operator follows the one-off scripts' own rule (one_off_cli.operator_actor: an id, never an
# email, kind ``operator``).
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lambda'))
sys.path.append(str(Path(__file__).resolve().parents[1] / 'projects'))   # (after lambda/: it shadows nothing)

import one_off_cli  # pyright: ignore[reportMissingImports]  # found through the path set just above, at run time
from botocore.exceptions import BotoCoreError, ClientError

from shared.aws import is_conditional_check_failure
from shared.csv_links import CSV_LINKS, LinkCounts, link_batch
from shared.delete_audit import delete_target, record_delete_once
from shared.ingest_schemas import CsvLinkBatch, MessageValidationError, validate_link_batch
from shared.ingest_tables import table_view
from shared.source_erasure import put_free_lock, stamp_own_lock
from shared.ws_repo import (
    WorkspaceScope,
    WorkspaceStatusCache,
    WorkspaceStatusCheck,
    message_scope,
    workspace_is_active,
)

KIND: Final = 'csv_links_redrive'
REDRIVE_REASON: Final = 'the processing DLQ redrive of a csv_links batch (scripts/retention/redrive_csv_links.py)'
LOCK_KEY: Final = {'pk': 'JOB#redrive', 'sk': 'CSVLINKS'}
DEPLOYMENT: Final = 'deployment'
RECEIVE_MAX: Final = 10
HOLD_MAX: Final = 43_200
#: How often a long --apply renews its lock: well inside put_free_lock's hour, after which a lock is free to take.
LOCK_RENEW_SECONDS: Final = 600
CONFIRM: Final = 'redrive'


class RedriveLocked(Exception):
    """Another redrive holds the lock."""


class Refused(ValueError):
    """A check refused the run before any read or write: an ``--operator`` that is no id, a ``--hold`` or
    ``--max-seconds`` out of range (``run``'s own), or, before any client, a profile that cannot be read or a region
    other than the queue URL's or none it can read (``_before_any_call``). (A ValueError, so a caller of ``run`` sees
    the refusal as before.)"""


@dataclass(frozen=True)
class Message:
    message_id: str
    receipt: str
    body: str
    sent_ms: int


@dataclass(frozen=True)
class Held:
    """A ``csv_links`` batch in the DLQ, its scope (None: the deployment's) and its message."""

    message: Message
    batch: CsvLinkBatch
    scope: WorkspaceScope | None

    @property
    def scope_label(self) -> str:
        return DEPLOYMENT if self.scope is None else self.scope.ws


@dataclass
class Scan:
    messages: list[Message]
    stopped: str


@dataclass
class Report:
    """What a run found and did; never an id, a URI or a body."""

    stopped: str = ''
    other: int = 0
    malformed: int = 0
    inactive: int = 0
    rows: dict[tuple[str, str], dict[str, int]] = field(default_factory=dict)
    files: dict[tuple[str, str], dict[str, int]] = field(default_factory=dict)
    failed: int = 0
    lost: int = 0
    deleted: int = 0
    not_released: int = 0
    lock_left: bool = False
    lock_lost: bool = False
    lock_lost_why: str = ''

    def row(self, held: Held) -> dict[str, int]:
        return self.rows.setdefault((held.scope_label, held.batch.source_platform),
                                    {'batches': 0, 'ids': 0, 'oldest_ms': 0})

    def file(self, held: Held) -> dict[str, int]:
        return self.files.setdefault((held.scope_label, digest(held.batch.s3_raw_uri)),
                                     {'batches': 0, 'linked': 0, 'already': 0, 'gone': 0})


def digest(text: str) -> str:
    """A stable digest of a URI or an id (16 hex): what is printed and recorded instead of it."""
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def scan(sqs: Any, url: str, *, hold: int, max_messages: int, max_seconds: float,
         clock: Callable[[], float] = time.monotonic) -> Scan:
    """The DLQ's messages, each held ``hold`` seconds (so none is seen twice), bounded by ``max_messages`` and
    ``max_seconds``; ``stopped``: ``empty``, ``max_messages`` or ``max_seconds``."""
    started = clock()
    # (by message id: a message received again, its hold having run out, counts once, with its newest receipt)
    messages: dict[str, Message] = {}
    while True:
        if len(messages) >= max_messages:
            return Scan(list(messages.values()), 'max_messages')
        if clock() - started >= max_seconds:
            return Scan(list(messages.values()), 'max_seconds')
        answer = sqs.receive_message(QueueUrl=url, MaxNumberOfMessages=min(RECEIVE_MAX, max_messages - len(messages)),
                                     VisibilityTimeout=hold, WaitTimeSeconds=1, AttributeNames=['SentTimestamp'])
        received = answer.get('Messages', [])
        if not received:
            return Scan(list(messages.values()), 'empty')
        for m in received:
            messages[m['MessageId']] = Message(m['MessageId'], m['ReceiptHandle'], m.get('Body', ''),
                                               int(m.get('Attributes', {}).get('SentTimestamp', '0') or 0))


def classify(message: Message) -> Held | str:
    """A ``csv_links`` batch with its scope, or ``other`` / ``malformed``."""
    try:
        body = json.loads(message.body)
    except ValueError:
        return 'other'
    if not isinstance(body, dict) or CSV_LINKS not in body:
        return 'other'
    refused, scope = message_scope(body)
    if refused:
        return 'malformed'
    try:
        return Held(message, validate_link_batch(body), scope)
    except MessageValidationError:
        return 'malformed'


def release(sqs: Any, url: str, messages: Iterable[Message]) -> int:
    """Make ``messages`` visible again at once (never deleted); how many could not be (their hold had run out, or the
    call failed: they come back when their hold ends, as SQS does on its own)."""
    return set_visibility(sqs, url, messages, 0)


def set_visibility(sqs: Any, url: str, messages: Iterable[Message], seconds: int) -> int:
    """Each of ``messages`` held ``seconds`` from now (0: released), ten to a call; how many could not be."""
    batch = list(messages)
    not_released = 0
    for start in range(0, len(batch), RECEIVE_MAX):
        entries = [{'Id': str(i), 'ReceiptHandle': m.receipt, 'VisibilityTimeout': seconds}
                   for i, m in enumerate(batch[start:start + RECEIVE_MAX])]
        try:
            answer = sqs.change_message_visibility_batch(QueueUrl=url, Entries=entries)
        except (ClientError, BotoCoreError):
            not_released += len(entries)
            continue
        not_released += len(answer.get('Failed', []))
    return not_released


def sort_messages(messages: Sequence[Message], active: Callable[[WorkspaceScope], bool],
                  report: Report, now_ms: int) -> tuple[list[Held], list[Message]]:
    """The batches of active scopes to redrive, and every other message (to release); ``report`` counted."""
    keep: list[Held] = []
    let_go: list[Message] = []
    known: dict[str, bool] = {}
    for message in messages:
        found = classify(message)
        if isinstance(found, str):
            setattr(report, found, getattr(report, found) + 1)
            let_go.append(message)
            continue
        if found.scope is not None:
            known.setdefault(found.scope.ws, active(found.scope))
            if not known[found.scope.ws]:
                report.inactive += 1
                let_go.append(message)
                continue
        row = report.row(found)
        row['batches'] += 1
        row['ids'] += len(found.batch.ids)
        row['oldest_ms'] = max(row['oldest_ms'], now_ms - message.sent_ms if message.sent_ms else 0)
        report.file(found)['batches'] += 1
        keep.append(found)
    return keep, let_go


def redrive(held: Held, *, feedback_table: Any, aggregates: Any, bucket: str, operator: str,
            reason: str = REDRIVE_REASON) -> LinkCounts:
    """One batch's link writes, then (all done) its audit row, in voc-aggregates' ``AUDIT#delete`` beside the other
    deployment delete records (lib/utils/audit-row-guard.ts): what they came to."""
    counts = link_batch(held.batch, held.scope, table_view(held.scope, feedback_table), bucket)
    if counts.failed:
        return counts
    record_id = digest(held.message.message_id) if held.scope is None else f'{held.scope.ws}#{digest(held.message.message_id)}'
    record_delete_once(aggregates, kind=KIND, record_id=record_id,
                       target=delete_target(held.scope, file=digest(held.batch.s3_raw_uri),
                                            source=held.batch.source_platform),
                       actor=one_off_cli.operator_actor(operator), reason=reason,
                       counts={'linked': counts.linked, 'already': counts.already, 'gone': counts.gone,
                               'past_the_cap': counts.past_the_cap, 'ids': len(held.batch.ids)})
    return counts


def uncached_status(workspaces_table: Any) -> Callable[[WorkspaceScope], bool]:
    """``workspace_is_active`` read afresh on every call (a new cache each time): the status as it is now, not as the
    sort saw it."""
    def check(scope: WorkspaceScope) -> bool:
        return workspace_is_active(workspaces_table, scope, WorkspaceStatusCache())
    return check


def apply_one(sqs: Any, url: str, held: Held, report: Report, *, still_active: Callable[[WorkspaceScope], bool],
              feedback_table: Any, aggregates: Any, bucket: str, operator: str, reason: str, hold: int) -> None:
    """One kept batch under ``--apply``: its hold renewed once more (a failed renewal: its hold ran out), its
    workspace checked again (it may have started deleting since the sort), its writes, its audit row, then its
    message deleted; any failure counted and the message released for a later run, the rest of the run going on."""
    try:
        sqs.change_message_visibility(QueueUrl=url, ReceiptHandle=held.message.receipt, VisibilityTimeout=hold)
    except (ClientError, BotoCoreError):
        report.lost += 1   # (its hold ran out: left for a later run)
        return
    file_row = report.file(held)
    try:
        if held.scope is not None and not still_active(held.scope):
            report.inactive += 1
            report.not_released += release(sqs, url, [held.message])
            return
        counts = redrive(held, feedback_table=feedback_table, aggregates=aggregates, bucket=bucket, operator=operator,
                         reason=reason)
        file_row['linked'] += counts.linked
        file_row['already'] += counts.already
        file_row['gone'] += counts.gone
        if counts.failed:
            report.failed += 1
            report.not_released += release(sqs, url, [held.message])
            return
        sqs.delete_message(QueueUrl=url, ReceiptHandle=held.message.receipt)
    except (ClientError, BotoCoreError):
        report.failed += 1
        report.not_released += release(sqs, url, [held.message])
        return
    report.deleted += 1


def take_lock(aggregates: Any, run_id: str, now: datetime) -> None:
    put_free_lock(lambda row, **condition: aggregates.put_item(Item=row, **condition),
                  {**LOCK_KEY, 'job_id': run_id, 'locked_at': now.isoformat(),
                   'ttl': int(now.timestamp()) + 2 * 3600}, now, RedriveLocked('another redrive holds the lock'))


def renew_lock(aggregates: Any, run_id: str, now: datetime) -> None:
    """Move the lock's ``locked_at`` (and its ``ttl``) to ``now`` while this run holds it, unreleased, so a run
    longer than ``put_free_lock``'s hour is never taken for stale; raises ``RedriveLocked`` when it no longer holds
    it (another run took it over: this one must stop)."""
    try:
        aggregates.update_item(
            Key=LOCK_KEY, UpdateExpression='SET locked_at = :now, #ttl = :ttl', ExpressionAttributeNames={'#ttl': 'ttl'},
            ConditionExpression='job_id = :job AND attribute_not_exists(released_at)',
            ExpressionAttributeValues={':now': now.isoformat(), ':job': run_id, ':ttl': int(now.timestamp()) + 2 * 3600})
    except ClientError as error:
        if is_conditional_check_failure(error):
            raise RedriveLocked('the lock was taken over by another redrive: this run stopped') from error
        raise


def release_lock(aggregates: Any, run_id: str, now: datetime) -> None:
    stamp_own_lock(lambda **update: aggregates.update_item(Key=LOCK_KEY, **update), run_id, now, 'released_at')


def run(*, sqs: Any, url: str, feedback_table: Any, workspaces_table: Any, aggregates: Any, bucket: str,
        apply: bool, operator: str = '', principal: str = '', hold: int = 300, max_messages: int = 2000,
        max_seconds: float = 240, now: Callable[[], datetime] = lambda: datetime.now(UTC),
        clock: Callable[[], float] = time.monotonic) -> Report:
    """One run (the module's doc); the report. ``apply`` needs ``operator``, an id ``one_off_cli.operator_actor``
    takes (the caller asked the owner); a refused one raises ``Refused`` before any read or write. ``principal`` is
    the AWS identity the run's calls are made as (STS's caller ARN): each audit row's reason keeps only its role
    (``principal_role``, applied here alone)."""
    if apply:
        try:
            one_off_cli.operator_actor(operator.strip())   # (an id, never an email: refused before any write)
        except ValueError as refused:
            raise Refused(str(refused)) from refused
    check_hold(hold, max_seconds)
    report = Report()
    run_id = uuid.uuid4().hex
    # (the lock goes stale on the wall clock, its locked_at, and SQS judges a hold on its own: so both are renewed on
    # now(), never on the monotonic clock, which stops while the machine sleeps; the scan's own bound stays on clock)
    lock_renewed_at = now()
    if apply:
        take_lock(aggregates, run_id, lock_renewed_at)
    try:
        # (the holds start as the scan receives: their renewals are counted from its start, the earliest hold's,
        # on the wall clock SQS judges a hold by, as the lock's are)
        renewed = now()
        found = scan(sqs, url, hold=hold, max_messages=max_messages, max_seconds=max_seconds, clock=clock)
        report.stopped = found.stopped
        keep, let_go = sort_messages(found.messages, WorkspaceStatusCheck(workspaces_table), report,
                                     int(now().timestamp() * 1000))
        report.not_released += release(sqs, url, let_go)
        if not apply:
            report.not_released += release(sqs, url, [held.message for held in keep])
            return report
        role = principal_role(principal)
        reason = f'{REDRIVE_REASON}; run as {role}' if role else REDRIVE_REASON
        for index, held in enumerate(keep):
            # (every hold the scan took runs at once: the ones still waiting are renewed together each half hold,
            # so a long apply keeps them all, not only the batch at hand)
            if (now() - renewed).total_seconds() >= hold / 2:
                set_visibility(sqs, url, [waiting.message for waiting in keep[index:]], hold)
                renewed = now()
            # (the lock too, well inside its hour: a lock taken over, or one this run cannot renew, stops the run,
            # its waiting batches released, so a run never goes on past a lock it cannot be sure of)
            if (now() - lock_renewed_at).total_seconds() >= LOCK_RENEW_SECONDS:
                at = now()
                try:
                    renew_lock(aggregates, run_id, at)
                except (RedriveLocked, ClientError, BotoCoreError) as lost:
                    report.lock_lost = True
                    report.lock_lost_why = ('was taken over by another redrive' if isinstance(lost, RedriveLocked)
                                            else 'could not be renewed')
                    report.not_released += release(sqs, url, [waiting.message for waiting in keep[index:]])
                    return report
                lock_renewed_at = at
            apply_one(sqs, url, held, report, still_active=uncached_status(workspaces_table),
                      feedback_table=feedback_table, aggregates=aggregates, bucket=bucket, operator=operator.strip(),
                      reason=reason, hold=hold)
        return report
    finally:
        if apply:
            try:
                release_lock(aggregates, run_id, now())
            except (ClientError, BotoCoreError):
                report.lock_left = True   # (it frees itself an hour after its last renewal; the report still prints)


def principal_role(arn: str) -> str:
    """What an audit row keeps of the AWS identity a run is made as: its role, ``assumed-role/<role>`` or
    ``role/<role>``, never an assumed role's session name (often a person's address) nor the account. Anything else
    (an IAM user, a federated user: a name that may be a person's) keeps nothing: ``''``. The row is never erased."""
    resource = arn.split(':', 5)[-1] if arn.startswith('arn:') else arn
    kind, _, rest = resource.partition('/')
    # (an assumed role's ARN is assumed-role/<role>/<session>; a role's is role/<path.../><role>)
    role = rest.split('/', 1)[0] if kind == 'assumed-role' else rest.rsplit('/', 1)[-1]
    # (a role may be named like an address: kept only if it is an id, by the same rule as --operator)
    if kind in ('assumed-role', 'role') and role and '@' not in role and one_off_cli.OPERATOR_ID_RE.fullmatch(role):
        return f'{kind}/{role}'
    return ''


#: An AWS region's name (``us-east-1``, ``eu-central-2``, ``us-gov-west-1``, ``cn-north-1``).
REGION_RE: Final = re.compile(r'[a-z]{2}(?:-[a-z]+)+-\d+')
#: The SQS endpoint hosts a queue URL can name, its region in them: ``sqs[-fips].<region>.amazonaws.com[.cn]``,
#: a VPC endpoint's ``vpce-....sqs.<region>.vpce.amazonaws.com``, dual-stack ``sqs.<region>.api.aws``, and the legacy
#: ``<region>.queue.amazonaws.com``.
SQS_HOST_RES: Final = (
    re.compile(r'(?:vpce-[a-z0-9-]+\.)?sqs(?:-fips)?\.(?P<region>[a-z0-9-]+)\.(?:vpce\.)?amazonaws\.com(?:\.cn)?'),
    re.compile(r'sqs(?:-fips)?\.(?P<region>[a-z0-9-]+)\.api\.aws'),
    re.compile(r'(?P<region>[a-z0-9-]+)\.queue\.amazonaws\.com(?:\.cn)?'),
)
#: The one legacy host with no region in it: us-east-1's.
LEGACY_US_EAST_1_HOST: Final = 'queue.amazonaws.com'


def queue_region(url: str) -> str | None:
    """The region a queue URL's host names (lowercased, any port dropped), or None when it names none this reads."""
    host = (urlsplit(url).hostname or '').lower()
    if host == LEGACY_US_EAST_1_HOST:
        return 'us-east-1'
    for pattern in SQS_HOST_RES:
        found = pattern.fullmatch(host)
        if found and REGION_RE.fullmatch(found.group('region')):
            return found.group('region')
    return None


def resolve_region(flag: str | None, profile: str | None, url: str) -> str:
    """The region a run's clients use: the queue URL's. Raises ``Refused`` when the URL names none this can read
    (never trusting another one: the tables of that region would be written, and the queue's messages still
    deleted), or when ``--region`` or, without it, the profile's own region names another one."""
    queue = queue_region(url)
    if queue is None:
        raise Refused('cannot tell the queue\'s region from its URL: give the queue\'s own SQS URL')
    flag = (flag or '').strip().lower() or None
    chosen = flag or profile
    if chosen and chosen != queue:
        # (botocore reads AWS_DEFAULT_REGION before the profile's own: name both, so the operator checks the right one)
        named_by = '--region' if flag else 'the profile (or AWS_DEFAULT_REGION, which botocore reads first)'
        raise Refused(f'the queue is in {queue}, but {named_by} names {chosen}: '
                      f'pass --region {queue}, or set the profile\'s region to it')
    return queue


def check_hold(hold: int, max_seconds: float) -> None:
    """The hold must outlast the scan (or a message is received twice) and stay within SQS's 12 hours; the scan,
    which renews no lock, stays within one lock renewal (so an apply's lock is never stale before its first)."""
    if not max_seconds <= LOCK_RENEW_SECONDS:
        raise Refused(f'--max-seconds must be at most {LOCK_RENEW_SECONDS} (the scan renews no lock)')
    if not max_seconds < hold <= HOLD_MAX:
        raise Refused(f'--hold must be over --max-seconds ({max_seconds:g}) and at most {HOLD_MAX}')


def render(report: Report, *, apply: bool) -> str:
    """The report as text: never an id, a URI or a body."""
    lines = [(f'{"APPLIED" if apply else "DRY RUN"}: scan stopped at {report.stopped}; other {report.other}, '
              f'malformed {report.malformed}, inactive or gone workspaces {report.inactive} (released, never written)')]
    for (scope, source), row in sorted(report.rows.items()):
        lines.append(f'  {scope}  {source}: {row["batches"]} batch(es), {row["ids"]} id(s), oldest '
                     f'{row["oldest_ms"] // 60000} min')
    if apply:
        lines.append(f'  redriven and deleted: {report.deleted}; failed (left in the queue): {report.failed}; '
                     f'hold ran out (left for a later run): {report.lost}')
    if report.not_released:
        lines.append(f'  {report.not_released} message(s) could not be released: they stay out of view until their '
                     'hold ends (a run started before then does not see them)')
    if report.lock_left:
        lines.append('  the lock could not be released: it frees itself an hour after its last renewal')
    if report.lock_lost:
        lines.append(f'  STOPPED: the lock {report.lock_lost_why}; the batches not reached were left in the queue')
    for (scope, file_digest), row in sorted(report.files.items()):
        line = f'  file {file_digest} ({scope}): {row["batches"]} batch(es)'
        if apply:
            line += f', {row["linked"]} linked, {row["already"]} linked already'
            if row['gone']:
                line += (f', {row["gone"]} id(s) with no item, most likely erased before this redrive: their erasure '
                         'could not list this file (the owner decides)')
        lines.append(line)
    return '\n'.join(lines)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Redrive the csv_links batches lost to the processing DLQ.')
    for name in ('--queue-url', '--feedback-table', '--workspaces-table', '--aggregates-table', '--raw-bucket'):
        parser.add_argument(name, required=True)
    parser.add_argument('--profile', required=True, help="the operator's AWS profile (never a default one)")
    parser.add_argument('--region', default=None,
                        help="the run always uses the queue URL's region; --region, or the profile's own, if set, must match it")
    parser.add_argument('--apply', action='store_true', help='write the links, record and delete (default: dry run)')
    parser.add_argument('--operator', default='', help='with --apply: who runs it, recorded on each audit row, which is '
                        'never erased: an id (a user sub or a role name), never an email or a person\'s name')
    parser.add_argument('--hold', type=int, default=300)
    parser.add_argument('--max-messages', type=int, default=2000)
    parser.add_argument('--max-seconds', type=float, default=240)
    return parser


def _aws_clients(args: argparse.Namespace, region: str) -> Mapping[str, Any]:
    """The queue and the three tables, through the operator's named profile only, in ``region`` (the queue's,
    resolve_region), and the identity its calls are made as (STS's caller ARN, of which ``run`` keeps the role)."""
    import boto3
    session = boto3.Session(profile_name=args.profile, region_name=region)
    dynamodb = session.resource('dynamodb')
    return {'sqs': session.client('sqs'), 'feedback': dynamodb.Table(args.feedback_table),
            'workspaces': dynamodb.Table(args.workspaces_table), 'aggregates': dynamodb.Table(args.aggregates_table),
            'principal': session.client('sts').get_caller_identity()['Arn']}


def _before_any_call(args: argparse.Namespace, read_profile: Callable[[str], str | None]) -> str:
    """Every refusal before the owner is asked and before any client is made, raised as ``Refused``; the region the
    run's clients use (``resolve_region``)."""
    if args.apply and not args.operator.strip():
        raise Refused("--apply needs --operator ID (a user sub or a role name, never an email or a person's name)")
    if args.apply:
        try:
            # (the row's actor is never erased: an id, never an email)
            one_off_cli.operator_actor(args.operator.strip())
        except ValueError as refused:
            raise Refused(str(refused)) from refused
    check_hold(args.hold, args.max_seconds)
    try:
        profile = read_profile(args.profile)
    except BotoCoreError as error:   # (the profile itself could not be read: ProfileNotFound)
        raise Refused(f'the profile could not be read: {type(error).__name__}') from error
    # (the region is the queue's: an --apply elsewhere would write same-named tables there and still delete the
    # messages)
    return resolve_region(args.region, profile, args.queue_url)


def _profile_region(profile: str) -> str | None:
    """The named profile's own region (its config), read with no AWS call."""
    import boto3
    return boto3.Session(profile_name=profile).region_name


def main(argv: Sequence[str] | None = None, *, ask: Callable[[str], str] = input,
         clients: Callable[[str], Mapping[str, Any]] | None = None,
         profile_region: Callable[[str], str | None] | None = None) -> int:
    args = _parser().parse_args(argv)
    read_profile = profile_region or (_profile_region if clients is None else (lambda _profile: None))
    try:
        region = _before_any_call(args, read_profile)
    except ValueError as refused:   # (Refused, and argparse-shaped refusals: the operator, the hold, the region)
        print(str(refused), file=sys.stderr)
        return 2
    if args.apply and ask(f'Type {CONFIRM!r} to redrive and delete the batches (the owner\'s decision): ').strip() != CONFIRM:
        print('not confirmed: nothing done', file=sys.stderr)
        return 1
    try:
        made = _aws_clients(args, region) if clients is None else clients(region)
        report = run(sqs=made['sqs'], url=args.queue_url, feedback_table=made['feedback'],
                     workspaces_table=made['workspaces'], aggregates=made['aggregates'], bucket=args.raw_bucket,
                     apply=args.apply, operator=args.operator, principal=str(made.get('principal', '')),
                     hold=args.hold, max_messages=args.max_messages, max_seconds=args.max_seconds)
    except RedriveLocked as locked:
        print(str(locked), file=sys.stderr)
        return 1
    except Refused as refused:   # (run's own checks, before any read or write; never a ValueError from mid-apply)
        print(str(refused), file=sys.stderr)
        return 2
    except ClientError as error:
        print(f'an AWS call failed: {error.response.get("Error", {}).get("Code", "unknown")}', file=sys.stderr)
        return 1
    except BotoCoreError as error:
        print(f'an AWS call failed: {type(error).__name__}', file=sys.stderr)
        return 1
    print(render(report, apply=args.apply))
    # (a run that left batches in the queue, failed, lost to their hold or short of its lock, is not a success)
    return 1 if report.lock_lost or report.failed or report.lost else 0


if __name__ == '__main__':
    raise SystemExit(main())
