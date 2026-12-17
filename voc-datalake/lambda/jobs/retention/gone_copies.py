"""voc-retention's ``erase_gone_copies`` mode (the owner's item 1 of 12-15: the erasure path deletes default's copies
of sources erased after M2; docs/multi-workspace.md, M3's delta).

M3's delta judges every object M2 copied into the migration's default again (scripts/workspaces/
migration_objects_gone.py): a copy whose source is gone from the deployment since it was copied stops M3, its source's
key recorded in default's control partition of voc-workspaces (migrate_copy.py ``objects_gone_records``: ``WS#{d}`` /
``MIGRATION#objects#delta-gone-{family}#delta#{pass}#gone#{page:06}#{part:03}``, its ``gone`` keys, part 0's
``parts``; the walk's checkpoint at the same key without the ``#gone#`` part, its ``pages``). Nothing in the migration
deletes such a copy: a raw-data delete is only the deleters' (TENETS.md D1, D5). This mode is that delete, started by
the operator (its script is release (ii)'s, the owner's to run by hand) between M3's refused run and the next.

**The records are read by their keys, never listed** (``records``): the checkpoint's ``pages``, each page's part 0
and its ``parts``, each part by its own GetItem, as M3's own reader bounds them (migrate_copy.py ``objects_gone_keys``),
so the role reads no row it cannot name (its grant: GetItem of these attributes only, never a Query of a workspace's
partition).

**What it deletes, and only that** (voc-lead's 08:20 limit; the owner's A and B of 12-15 08:56, on D5; the rule's
one home is shared/gone_labels.py, shared with M3's readers, every name below from it but this module's own
``DELETABLE``, ``candidates`` and ``Walk``): a copy whose source a deployment tombstone covers
(``AUDIT#tombstone#{source_platform}`` / ``{feedback_id}``,
jobs/retention/copies.py ``tombstone_key``, its ``mode`` an erasure's or a retention window's: ``ERASED_MODES``),
deleted after the copy's newest version (``tombstone_covers``: rule A's time bound, voc-lead's 14:16), or
one under the source of a completed whole-source erasure of the deployment (``AUDIT#retention``, ``field: source``:
``source_runs``) every version of whose copy was made before that run started (``run_covering``: its source was
there then, so that
erasure should have reached it); the copy's tombstone carries the basis the source went under (its tombstone's or
its run's, else the job's). Only two families' keys name the item they hold (``label_of``): ``silver/
{platform}/{feedback_id}/...`` outright, and a per-item raw archive, ``raw/{platform}/{Y}/{M}/{D}/{stem}...``, whose
plain stem is the item's own message id (shared/archive_keys.py), its ``feedback_id`` derived as the processor derives
it (shared/feedback_keys.py ``feedback_item_id``), or, for a feedback form's submission, the ``feedback_id`` itself
(shared/feedback_form_raw.py: ``STEM_IS_FEEDBACK_ID``). A raw or Silver key that names no item (a hashed or ``noid-``
stem, a whole file) is covered only by a whole-source run; every key of the other families (memory-imports,
processed, engineering) and the boards' requests never. What nothing covers is counted (``gone_unlabelled`` when it
names no item, ``gone_not_erased`` when it does, or when its copy came after its source's run), never deleted, and
still stops M3 for the owner. A wrong derivation can only miss a tombstone, never find another item's.

**Each key is checked again before its delete:** the copy's key is the source's below default's prefix (shared/
retention.py ``migration_copy_key``: raw and Silver only, no ``..``); never one under default's S3 import originals
(``copy_kept_by_iam``: counted ``gone_unlabelled``); a source that has a current version again is skipped
(``gone_copy_source_back``) and a copy with no version left is skipped (``gone_copy_absent``). Otherwise its tombstone
is written first (``AUDIT#tombstone#migration_copy`` / ``{d}#{family}#{HMAC}``: the HMAC-SHA256 of the copy's key,
keyed by the erasure's own secret, runs.py ``take_rekey_key``, so no row holds the copy's key; ``covered_by`` names the
source's tombstone, whose key, the item's ``feedback_id``, that tombstone holds already), then every version and
delete marker of the exact key goes (``gone_copies_erased``).

**When it runs:** only while default is the migration's (shared/platform_workspaces.py ``migrating_default`` names
the event's workspace) and M3's freeze row is not standing (``refused``: ``frozen``); it holds the migration lock from
its first read to its finish (``refused``: ``migration_lock_held`` when another holder has it, the lock not marked
wanted; a first invocation's refusal fails its still-queued job row with why and frees the lock again: the
operator starts a new job), but yields it to a waiting erasure or daily window (7.612.00, TENETS D5, as M2's steps
do): before each record, a lock a waiter marked wanted is freed at once and the run hands over ``yielded`` (never
after the last record: the finish frees it then); that next invocation
waits for the lock back (a try every ``WAIT_SECONDS``, taken only once the erasure's mark is gone, so never before
its next try), hands over unchanged while it waits (``lock_waits``, at most ``MAX_LOCK_WAITS``: then ``Stopped:
waited_too_long``), then reads the freeze and default again before its next record. A daily retention window
starting marks the lock wanted too and tries within its invocation (handler.py, 7.612.00), so the job yields to it
the same way and the window runs that day.
A job row that names another pass or workspace than its event is failed, never walked. Its job row is default's erasure
job partition's (``WS#{d}#JOB#erasure`` / ``eg_<12 hex>``, put by the operator script), claimed as an erasure job is. It
walks the families in order, a record (at most 100 keys) at a time, and hands over to a fresh invocation with its cursor
(the family, the next record's page and part) and counts, its counts written on the job row, at most ``MAX_GENERATIONS``
times. A hand-over that finds the freeze, another default, or the lock taken from it (one that did not yield it: a
yielded run waits, above), a lock it can no longer renew, or an invoke that fails ends the job ``failed``, the lock
freed. It ends ``completed`` or ``failed`` on its job row and one
``AUDIT#retention`` row, its counts only, never a key; the lock is freed whatever the finish's own writes do.

A failed job stays failed (an erasure job's rule): the operator starts a new one. Its keys deleted before stay gone
(``gone_copy_absent`` then); a key whose tombstone was written and whose delete failed gets the new job's tombstone
too, beside the first: two records of one delete, each its own job's.
"""
from __future__ import annotations

import hashlib
import hmac
import re
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from jobs.retention import registries
from jobs.retention.copies import tombstone_key
from jobs.retention.exports import erasure_holder
from jobs.retention.migration_hold import MAX_TRIES, WAIT_SECONDS
from jobs.retention.runs import (
    AUDIT_PK,
    LOCK_WAITS,
    STATUS_QUEUED,
    STATUS_RUNNING,
    UNFINISHED_JOB,
    claim_erasure_job,
    spend_rekey_key,
    take_rekey_key,
)
from shared import migration_lock
from shared.aws import is_conditional_check_failure
from shared.erasure_jobs import job_key
from shared.gone_labels import (
    SourceRun,
    erased_ids,
    label_of,
    newest_version,
    run_covering,
    source_runs,
    tombstone_covers,
)
from shared.ingest_tables import table_view
from shared.legal_basis import legal_basis_or_legacy
from shared.logging import logger
from shared.migration_freeze import deployment_frozen
from shared.platform_workspaces import migrating_default
from shared.reprocess_jobs import STATUS_COMPLETED, STATUS_FAILED
from shared.retention import (
    copy_kept_by_iam,
    delete_key_versions,
    migration_copy_key,
)
from shared.timestamps import now_iso
from shared.workspace_ids import is_workspace_id
from shared.ws_repo import WORKSPACE_FIELD, WorkspaceScope, scope_from_message

MODE: Final = 'erase_gone_copies'
#: The families whose copies this mode may delete, its own (never the labelling rule's ``LABELLED``, which M3's
#: readers may widen for a report): raw and Silver, as shared/retention.py ``migration_copy_key`` also holds them.
DELETABLE: Final = frozenset({'raw', 'silver'})
JOB_ID_RE: Final = re.compile(r'\Aeg_[0-9a-f]{12}\Z')
#: A delta pass's name (LOCKSTEP scripts/workspaces/migration_copy.py ``_PASS_NAME``).
PASS_RE: Final = re.compile(r'\A[A-Za-z0-9_.:+-]{1,128}\Z')
#: M3's records of the gone sources (LOCKSTEP scripts/workspaces/migrate_copy.py ``objects_gone_key``,
#: migration_copy.py ``checkpoint_key`` and ``walk_step``): the checkpoint's sort key of one family in one pass.
CHECKPOINT_SK: Final = 'MIGRATION#objects#delta-gone-{family}#delta#{delta}'
GONE_MARK: Final = '#gone#'
#: Every family M3's object half records, in its order (LOCKSTEP migration_objects_gone.py ``WALKS``).
FAMILIES: Final = ('raw', 'silver', 'memory-imports', 'processed', 'engineering')
#: The copies' own tombstones: one partition beside the sources', never an item's key.
TOMBSTONE_SOURCE: Final = 'migration_copy'
STORE_S3: Final = 's3'
#: The record attributes read (the role's GetItem grant names them: lib/utils/workspace-resolution-grants.ts).
RECORD_ATTRIBUTES: Final = ('pk', 'sk', 'gone', 'parts', 'pages')
COUNTERS: Final = ('gone_read', 'gone_copies_erased', 'gone_unlabelled', 'gone_not_erased', 'gone_copy_source_back',
                   'gone_copy_absent')
MAX_GENERATIONS: Final = 500
#: (7.612.00, TENETS D5) A run that yielded the lock to a waiting erasure (``Walk.walk``) carries ``YIELDED`` and
#: waits for the lock back at its next invocation as an erasure waits for it (migration_hold.py's ``WAIT_SECONDS``
#: and ``MAX_TRIES``), then hands over unchanged, each wait counted (``LOCK_WAITS``, never a generation), at most
#: ``MAX_LOCK_WAITS`` (an erasure's own cap, jobs/retention/handler.py): past it the job fails, named.
YIELDED: Final = 'yielded'
MAX_LOCK_WAITS: Final = 2000
WAITED_TOO_LONG: Final = 'waited_too_long'
#: The job row's ``phase`` while a yielded run waits for the lock back.
WAITING_PHASE: Final = 'waiting_for_migration_lock'
_AWS_ERRORS: Final = (ClientError, BotoCoreError)
#: The wait between tries (a seam: the tests sleep nothing).
_sleep: Callable[[float], None] = time.sleep


class RecordMissing(RuntimeError):
    """A part a page's part 0 counts is not there: M3's records are not whole, never read as no keys."""


class LockLost(RuntimeError):
    """The run's migration lock could not be renewed (it went stale and another holder took it)."""


def copy_tombstone_sk(ws: str, family: str, copy: str, secret: str) -> str:
    """The copy's tombstone's sort key: its place and family, and the HMAC of its key under the erasure's secret."""
    digest = hmac.new(bytes.fromhex(secret), copy.encode(), hashlib.sha256).hexdigest()
    return f'{ws}#{family}#{digest}'


def _stored(value: object) -> int:
    """A count as DynamoDB returns it (a whole Decimal), 0 for anything else."""
    if isinstance(value, Decimal) and value == value.to_integral_value() and value >= 0:
        return int(value)
    return _count(value) or 0


def _count(value: object, least: int = 0) -> int | None:
    """A carried count: an int (never a bool) of at least ``least``, else None."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= least else None


def parse_event(event: Mapping[str, Any]) -> dict[str, Any] | None:
    """The run's state from its event (the first or a hand-over's), or None for an event it does not run (a carried
    state off its shape included)."""
    ws, delta, job_id = event.get(WORKSPACE_FIELD), event.get('delta'), event.get('job_id')
    if not (is_workspace_id(ws) and isinstance(delta, str) and PASS_RE.match(delta)
            and isinstance(job_id, str) and JOB_ID_RE.match(job_id)):
        return None
    raw = event.get('run')
    carried: Mapping[str, Any] = raw if isinstance(raw, dict) else {}
    held = carried.get('cursor')
    cursor: Mapping[str, Any] = held if isinstance(held, dict) else {}
    family = cursor.get('family', FAMILIES[0])
    page, part = _count(cursor.get('page', 1), 1), _count(cursor.get('part', 0))
    counts = {name: _count(carried.get(name, 0)) for name in (*COUNTERS, 'generation', LOCK_WAITS)}
    if family not in FAMILIES or page is None or part is None or None in counts.values():
        return None
    return {'mode': MODE, WORKSPACE_FIELD: ws, 'delta': delta, 'job_id': job_id,
            'run_id': job_id, 'started_at': str(carried.get('started_at') or now_iso()),
            'family': family, 'page': page, 'part': part, YIELDED: carried.get(YIELDED) is True, **counts}


def _carried(run: Mapping[str, Any], *, generations: int = 1) -> dict[str, Any]:
    """The state a hand-over carries: its generation moved on by ``generations`` (0 for a wait, which does no work)."""
    return {'run_id': run['run_id'], 'started_at': run['started_at'], 'generation': run['generation'] + generations,
            'cursor': {'family': run['family'], 'page': run['page'], 'part': run['part']},
            **{name: run[name] for name in (*COUNTERS, LOCK_WAITS)}, **({YIELDED: True} if run[YIELDED] else {})}


def _read(workspaces: Any, ws: str, sk: str) -> dict[str, Any] | None:
    """One record (or checkpoint) of default's partition, strongly consistent, ``RECORD_ATTRIBUTES`` only."""
    names = {f'#a{n}': name for n, name in enumerate(RECORD_ATTRIBUTES)}
    response = workspaces.get_item(Key={'pk': f'WS#{ws}', 'sk': sk}, ConsistentRead=True,
                                   ProjectionExpression=', '.join(names), ExpressionAttributeNames=names)
    return response.get('Item')


def records(workspaces: Any, ws: str, family: str, delta: str,
             start: tuple[int, int]) -> Iterator[tuple[int, int, list[str]]]:
    """The family's gone records of the pass from the page and part ``start`` on, each ``(page, part, keys)``,
    bounded as M3's own reader (migrate_copy.py ``objects_gone_keys``): the pages its checkpoint counts, each page's
    parts its part 0 counts. A counted page or part that is not there raises (M3 writes each, an empty page's too)."""
    checkpoint = CHECKPOINT_SK.format(family=family, delta=delta)
    pages = _stored((_read(workspaces, ws, checkpoint) or {}).get('pages'))
    page, part = start
    while page <= pages:
        head = _read(workspaces, ws, f'{checkpoint}{GONE_MARK}{page:06}#000')
        parts = _stored((head or {}).get('parts'))
        if head is None:
            raise RecordMissing(family)   # M3 writes every counted page's part 0, an empty page's too
        while part < parts:
            row = head if part == 0 else _read(workspaces, ws, f'{checkpoint}{GONE_MARK}{page:06}#{part:03}')
            if row is None:
                raise RecordMissing(family)
            yield page, part, [str(key) for key in row.get('gone', [])]
            part += 1
        page, part = page + 1, 0


def _versions(s3: Any, bucket: str, key: str) -> list[dict[str, Any]]:
    """Every version and delete marker of the exact ``key`` (ListObjectVersions by its prefix, paged)."""
    found: list[dict[str, Any]] = []
    for page in s3.get_paginator('list_object_versions').paginate(Bucket=bucket, Prefix=key):
        found += [{**entry, 'marker': False} for entry in page.get('Versions', []) if entry.get('Key') == key]
        found += [{**entry, 'marker': True} for entry in page.get('DeleteMarkers', []) if entry.get('Key') == key]
    return found


def _present(versions: Sequence[Mapping[str, Any]]) -> bool:
    """Whether the key's current version holds data (not a delete marker)."""
    return any(entry.get('IsLatest') and not entry['marker'] for entry in versions)


def candidates(family: str, sources: Sequence[str],
               scope: WorkspaceScope) -> tuple[list[tuple[str, tuple[str, str] | None, str]], int]:
    """Of a record's source keys, those whose copy this mode may delete once an erasure covers them (a raw or Silver
    copy below default's prefix, never the S3 import originals): each ``(source, its item's label or None, its
    copy's key)``; and how many it never deletes, whatever covers them: ``gone_unlabelled``."""
    found: list[tuple[str, tuple[str, str] | None, str]] = []
    unlabelled = 0
    for source in sources:
        copy = migration_copy_key(source, scope) if family in DELETABLE else None
        if copy is None or copy_kept_by_iam(copy, scope):
            unlabelled += 1
        else:
            found.append((source, label_of(family, source), copy))
    return found, unlabelled


class Walk:
    """One invocation's walk of the records: its tables, bucket, clock and the run's state."""

    def __init__(self, tables: Mapping[str, Any], s3: Any, bucket: str, run: dict[str, Any], secret: str,
                 legal_basis: str, time_left: Callable[[], bool]) -> None:
        self.aggregates, self.workspaces = tables['aggregates'], tables['workspaces']
        self.s3, self.bucket, self.run, self.secret = s3, bucket, run, secret
        self.legal_basis, self.time_left = legal_basis, time_left
        self.scope: WorkspaceScope = scope_from_message(run)
        self._runs: list[SourceRun] | None = None

    def runs(self) -> list[SourceRun]:
        """The whole-source runs, read once an invocation, when a key needs them."""
        if self._runs is None:
            self._runs = source_runs(self.aggregates)
        return self._runs

    def walk(self) -> bool:
        """Every family from the run's cursor; True when it ended, False when the invocation's time ran out (the
        cursor then names the next record) or a waiter marked the lock (``yielded``, the cursor the same). LockLost
        when the lock could not be renewed after a record."""
        run = self.run
        for family in FAMILIES[FAMILIES.index(run['family']):]:
            if family != run['family']:
                run['family'], run['page'], run['part'] = family, 1, 0
            for page, part, sources in records(self.workspaces, self.scope.ws, family, run['delta'],
                                                (run['page'], run['part'])):
                if _an_erasure_waits(self.aggregates):
                    # (7.612.00, TENETS D5) an erasure or a daily window tried the lock: yield it before this record,
                    # as M2's steps do before a page (so only while a next record exists: after the last, the finish
                    # frees it), first, so a waiter never waits on a hand-over that still holds it; the hand-over
                    # frees it and the next invocation waits for it back (``_lock_back``)
                    run['page'], run['part'] = page, part
                    run[YIELDED] = True
                    return False
                if not self.time_left():
                    run['page'], run['part'] = page, part
                    return False
                self.record(family, sources)
                run['page'], run['part'] = page, part + 1
                if not migration_lock.renew(self.aggregates, erasure_holder(run), datetime.now(UTC)):
                    raise LockLost
        return True

    def record(self, family: str, sources: Sequence[str]) -> None:
        """One record's keys: each labelled one checked again and deleted, every other counted."""
        run = self.run
        run['gone_read'] += len(sources)
        found, unlabelled = candidates(family, sources, self.scope)
        run['gone_unlabelled'] += unlabelled
        erased = erased_ids(self.aggregates, [label for _source, label, _copy in found if label is not None])
        for source, label, copy in found:
            covered = erased.get(label) if label is not None else None
            if covered is None and not any(source.startswith(each.prefixes) for each in self.runs()):
                run['gone_not_erased' if label is not None else 'gone_unlabelled'] += 1
                continue
            if _present(_versions(self.s3, self.bucket, source)):
                run['gone_copy_source_back'] += 1
                continue
            versions = _versions(self.s3, self.bucket, copy)
            if not versions:
                run['gone_copy_absent'] += 1
                continue
            newest = newest_version(versions)
            if covered is not None and not tombstone_covers(covered, newest):
                covered = None   # the copy came after its item's erasure (or a time unknown): not that erasure's
            if covered is None:
                by = run_covering(self.runs(), source, newest)
                if by is None:
                    run['gone_not_erased'] += 1   # erased, but copied after (or a time unknown)
                    continue
                covered = by.cover
            self.tombstone(family, copy, covered)
            delete_key_versions(self.s3, self.bucket, copy)
            run['gone_copies_erased'] += 1

    def tombstone(self, family: str, copy: str, covered: Mapping[str, str]) -> None:
        """The copy's tombstone, put before its delete (once: a retried key keeps its first)."""
        run = self.run
        item = {**tombstone_key(TOMBSTONE_SOURCE, copy_tombstone_sk(self.scope.ws, family, copy, self.secret)),
                'source': TOMBSTONE_SOURCE, 'store': STORE_S3, 'family': family, 'mode': MODE,
                'run_id': run['run_id'], 'job_id': run['job_id'],
                # the basis the source went under (its tombstone's or its run's), else the job's
                'legal_basis': covered.get('legal_basis') or self.legal_basis,
                'deleted_at': now_iso(), WORKSPACE_FIELD: self.scope.ws,
                'covered_by': {name: covered[name] for name in ('pk', 'sk', 'mode', 'field') if name in covered}}
        try:
            self.aggregates.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise


#: A queued job row of this mode only (``_fail_queued``): never a running one, nor another kind's.
_QUEUED_OF_THE_MODE: Final = '#status = :queued AND #kind = :mode'


def _job_update(aggregates: Any, run: Mapping[str, Any], sets: Mapping[str, Any], *, finished: bool,
                queued_only: bool = False) -> None:
    """Set ``sets`` and the counts on the run's job row, only while it is unfinished (a finished row never changes),
    or with ``queued_only`` only while it is this mode's and still queued."""
    scope = scope_from_message(run)
    status = sets.get('status')
    fields = {**{name: run[name] for name in COUNTERS}, **{name: value for name, value in sets.items()
                                                           if name != 'status'}}
    names = {'#status': 'status', **{f'#f{n}': name for n, name in enumerate(fields)},
             **({'#kind': 'kind'} if queued_only else {})}
    allowed = {':mode': MODE} if queued_only else {':running': STATUS_RUNNING}
    values = {':queued': STATUS_QUEUED, ':now': now_iso(), **allowed,
              **{f':f{n}': value for n, value in enumerate(fields.values())}, **({':status': status} if status else {})}
    stamp = 'finished_at' if finished else 'progress_at'
    clauses = [*(f'#f{n} = :f{n}' for n in range(len(fields))), f'{stamp} = :now',
               *(['#status = :status'] if status else [])]
    try:
        table_view(scope, aggregates).update_item(
            job_key(run['job_id'], scope), UpdateExpression='SET ' + ', '.join(clauses),
            ConditionExpression=_QUEUED_OF_THE_MODE if queued_only else UNFINISHED_JOB,
            ExpressionAttributeNames=names, ExpressionAttributeValues=values)
    except ClientError as e:
        if not is_conditional_check_failure(e):
            raise


def _finish(aggregates: Any, run: Mapping[str, Any], status: str, error: str | None = None) -> dict[str, Any]:
    """The job row's outcome (only while unfinished), the run's audit row, the secret spent once completed; the lock
    released whatever those writes do."""
    counts = {name: run[name] for name in COUNTERS}
    try:
        _job_update(aggregates, run, {'status': status, **({'error': error} if error else {})}, finished=True)
        now = now_iso()
        aggregates.put_item(Item={'pk': AUDIT_PK, 'sk': f"{now}#{run['run_id']}", 'run_id': run['run_id'],
                                  'mode': MODE, 'status': status, 'job_id': run['job_id'],
                                  WORKSPACE_FIELD: run[WORKSPACE_FIELD], 'started_at': run['started_at'],
                                  'finished_at': now, **counts, **({'error': error} if error else {})})
        if status == STATUS_COMPLETED:
            spend_rekey_key(aggregates, run, datetime.now(UTC))
    finally:
        _release(aggregates, run)
    return {'status': status, 'run_id': run['run_id'], **counts}


def _fail_queued(aggregates: Any, run: Mapping[str, Any], error: str) -> None:
    """A first invocation that is refused: its job row, still ``queued``, reads ``failed`` with why (only while queued
    and this mode's, ``kind``: a running or finished row, or another job's, is never changed), so the operator
    reading it never waits on a job that will not run. Best effort: a fault is logged by type, the refusal still
    answered."""
    try:
        _job_update(aggregates, run, {'status': STATUS_FAILED, 'error': error}, finished=True, queued_only=True)
    except _AWS_ERRORS as e:
        logger.warning('Could not fail a refused job', extra={'error_type': type(e).__name__})


def _release(aggregates: Any, run: Mapping[str, Any]) -> None:
    try:
        migration_lock.release(aggregates, erasure_holder(run), datetime.now(UTC))
    except _AWS_ERRORS as error:   # best effort: a lock left taken goes stale
        logger.warning('Could not release the migration lock', extra={'error_type': type(error).__name__})


def _refused(run: Mapping[str, Any] | None, aggregates: Any, workspaces: Any, bucket: str) -> dict[str, Any] | None:
    """Why the mode runs nothing for this event (ignored, or refused by name), or None when it runs."""
    if run is None or workspaces is None or not bucket:
        logger.error('An erase_gone_copies event it cannot run', extra={'mode': MODE})
        return {'status': 'ignored'}
    try:
        migration_lock.take(aggregates, erasure_holder(run), datetime.now(UTC), mark=False)
    except migration_lock.MigrationLockHeld:
        return {'status': 'refused', 'reason': 'migration_lock_held'}
    # read only once the lock is held, so no M3 step can freeze or mark between these reads and the walk
    try:
        reason = ('frozen' if deployment_frozen(workspaces)
                  else 'not_the_migrating_default' if migrating_default(workspaces) != run[WORKSPACE_FIELD] else None)
    except _AWS_ERRORS:
        if run['generation'] == 0:
            _release(aggregates, run)   # never left held by a read's fault
            raise
        reason = 'unreadable'   # a later invocation's running job ends, named, its lock freed (handle)
    if reason is None:
        return None
    if run['generation'] == 0:
        _release(aggregates, run)   # (a later invocation's finish frees it: handle)
    return {'status': 'refused', 'reason': reason}


def _walked(aggregates: Any, workspaces: Any, s3: Any, bucket: str, run: dict[str, Any], job: Mapping[str, Any],
            time_left: Callable[[], bool], hand_over: Callable[[dict[str, Any]], object]) -> dict[str, Any]:
    """The claimed job's walk, then its finish or its hand-over (its counts on the job row first)."""
    scope = scope_from_message(run)
    try:
        secret = take_rekey_key(aggregates, scope, job, datetime.now(UTC))
        walk = Walk({'aggregates': aggregates, 'workspaces': workspaces}, s3, bucket, run, secret,
                    legal_basis_or_legacy(job.get('legal_basis')), time_left)
        ended = walk.walk()
        if not ended:
            _job_update(aggregates, run, {'phase': run['family']}, finished=False)
            if run[YIELDED]:
                _release(aggregates, run)   # (7.612.00) yielded: the waiting erasure takes it at its next try
            elif not migration_lock.renew(aggregates, erasure_holder(run), datetime.now(UTC)):
                raise LockLost
            hand_over({'mode': MODE, WORKSPACE_FIELD: run[WORKSPACE_FIELD], 'delta': run['delta'],
                       'job_id': run['job_id'], 'run': _carried(run)})
    except (*_AWS_ERRORS, ValueError, RuntimeError) as e:
        failure = type(e).__name__
    else:
        # the finish outside the walk's handling: a fault in its own writes is never recorded as a second, failed run
        return _finish(aggregates, run, STATUS_COMPLETED) if ended else {'status': 'continued', 'run_id': run['run_id']}
    # The error TYPE only: a message (or a traceback) could quote a key back.
    logger.error('erase_gone_copies failed', extra={'error_type': failure})
    registries.emit(registries.FAILED_METRIC, failure)
    return _finish(aggregates, run, STATUS_FAILED, f'Run failed ({failure})')


def _lock_back(aggregates: Any, run: dict[str, Any], time_left: Callable[[], bool],
               hand_over: Callable[[dict[str, Any]], object]) -> dict[str, Any] | None:
    """(7.612.00) A yielded run's wait for the lock back: None once taken (``_refused`` then reads the freeze and
    default again, the lock already this run's), else ``waiting`` after a hand-over unchanged, or, past
    ``MAX_LOCK_WAITS``, its job failed, named (the lock, another's, left to its holder). A free lock is taken only
    once no one marks it wanted: the erasure it yielded to clears its mark when it takes the lock (or the mark lapses
    after ``migration_lock.WANTED_FOR`` if it never comes), so this run never takes the lock back before the erasure's
    next try. Never marks the lock wanted itself: it waits for the erasure, which must never yield back to it."""
    try:
        taken = _tries(aggregates, run, time_left)
    except _AWS_ERRORS as e:   # a read or a take that faults: never a job left running, unheld, with no one waiting
        return _failed(aggregates, run, type(e).__name__)
    if taken:
        run[YIELDED] = False
        return None
    if run[LOCK_WAITS] >= MAX_LOCK_WAITS:
        return _finish(aggregates, run, STATUS_FAILED, f'Stopped: {WAITED_TOO_LONG}')
    run[LOCK_WAITS] += 1
    try:
        # the row says it waits (``erase-gone-status``: its phase and ``progress_at``), as an erasure's does
        _job_update(aggregates, run, {'phase': WAITING_PHASE, LOCK_WAITS: run[LOCK_WAITS]}, finished=False)
        hand_over({'mode': MODE, WORKSPACE_FIELD: run[WORKSPACE_FIELD], 'delta': run['delta'],
                   'job_id': run['job_id'], 'run': _carried(run, generations=0)})
    except (*_AWS_ERRORS, ValueError, RuntimeError) as e:   # as ``_walked``'s
        return _failed(aggregates, run, type(e).__name__)
    return {'status': 'waiting', 'run_id': run['run_id']}


def _tries(aggregates: Any, run: Mapping[str, Any], time_left: Callable[[], bool]) -> bool:
    """``_lock_back``'s tries, a ``WAIT_SECONDS`` sleep between two, never after the last: True once taken."""
    for attempt in range(MAX_TRIES):
        if _took_back(aggregates, run):
            return True
        if attempt == MAX_TRIES - 1 or not time_left():
            break
        _sleep(WAIT_SECONDS)
    return False


def _failed(aggregates: Any, run: dict[str, Any], failure: str) -> dict[str, Any]:
    """The job ended ``failed`` by its error's type (never a message: it could quote a key), the metric emitted."""
    logger.error('erase_gone_copies failed', extra={'error_type': failure})
    registries.emit(registries.FAILED_METRIC, failure)
    return _finish(aggregates, run, STATUS_FAILED, f'Run failed ({failure})')


def _an_erasure_waits(aggregates: Any) -> bool:
    """Whether an erasure (a holder that is not the migration's: discard_lock.py's rule) marked the lock wanted and
    has not taken it since."""
    waiting = migration_lock.wanted(aggregates, datetime.now(UTC))
    return waiting is not None and not waiting.startswith(migration_lock.MIGRATION_HOLDER_PREFIX)


def _took_back(aggregates: Any, run: Mapping[str, Any]) -> bool:
    """One try of ``_lock_back``: the lock taken for the run, only while no erasure marks it wanted (a free lock the
    erasure has not had its try at yet is left to it); False when held or still wanted."""
    if _an_erasure_waits(aggregates):
        return False
    try:
        migration_lock.take(aggregates, erasure_holder(run), datetime.now(UTC), mark=False)
    except migration_lock.MigrationLockHeld:
        return False
    return True


def handle(event: Mapping[str, Any], tables: Mapping[str, Any], s3: Any, bucket: str,
           time_left: Callable[[], bool], hand_over: Callable[[dict[str, Any]], object]) -> dict[str, Any]:
    """One invocation of the mode (the module docstring)."""
    run = parse_event(event)
    aggregates, workspaces = tables['aggregates'], tables.get('workspaces')
    if run is not None and run[YIELDED] and workspaces is not None and bucket:
        waited = _lock_back(aggregates, run, time_left, hand_over)
        if waited is not None:
            return waited
    refused = _refused(run, aggregates, workspaces, bucket)
    if run is None:
        return refused or {'status': 'ignored'}
    if refused is not None:
        if run['generation'] > 0 and refused['status'] == 'refused':
            # a hand-over's run held the lock and its job is running: it ends, named, the lock freed
            return _finish(aggregates, run, STATUS_FAILED, f"Stopped: {refused['reason']}")
        if refused['status'] == 'refused':
            _fail_queued(aggregates, run, f"Stopped: {refused['reason']}")
        return refused
    try:
        job = claim_erasure_job(aggregates, run['job_id'], scope_from_message(run))
    except _AWS_ERRORS:
        _release(aggregates, run)
        raise
    if job is None:
        _release(aggregates, run)
        return {'status': 'nothing_to_do'}
    if job.get('delta') != run['delta'] or job.get(WORKSPACE_FIELD) != run[WORKSPACE_FIELD]:
        # the event names another pass or workspace than the job row it claims: never walked
        return _finish(aggregates, run, STATUS_FAILED, 'Stopped: job_mismatch')
    if isinstance(job.get('erasure_id'), str):
        run['erasure_id'] = job['erasure_id']   # the secret's row, spent as it was taken (runs.py ``erasure_of``)
    if run['generation'] >= MAX_GENERATIONS:
        registries.emit(registries.FAILED_METRIC, 'TooManyHandOvers')
        return _finish(aggregates, run, STATUS_FAILED, 'Stopped after too many hand-overs')
    return _walked(aggregates, workspaces, s3, bucket, run, job, time_left, hand_over)
