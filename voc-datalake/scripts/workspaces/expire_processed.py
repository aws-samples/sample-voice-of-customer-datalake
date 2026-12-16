"""Option C part 2's command (the owner, 12-08 ~14:25; voc-lead's 18:46 (b)): default's copies of the import bucket's
archived files expire on their source's own date. It is to be the first command of M4's cleanup script, operator-run
and reviewed (docs/multi-workspace.md, M4: the cleanup removes after the cut-over; its report reviewed by a second
person, the maintainers approving the first real run); until that script exists it is this standalone command, so the
documented 90 days never wait on M4.

    python3 scripts/workspaces/expire_processed.py expire-processed [--apply] [--max-pages N]

Opening checks, before any write (each refusal by name): the cut-over's mark names a workspace (``not_marked``),
writes are open (the freeze lifted: ``writes_not_open``), that workspace holds the ``default`` slug
(``default_not_the_migrations``) and is ``active`` (``default_not_active``); an apply needs the migration's own data key
(``no_migration_key``). Then each listing page of ``ws/{d}/processed/`` is judged (migration_processed_expiry.py) and,
applied, each due copy deleted as the bucket's rule deletes, under one hold of the migration lock for a page that has
one (an erasure that waits is yielded to first). A refusal of the delete's (``copy_unversioned``, ``outside_the_copies``)
or an AWS fault stops the run by name with its counts so far.

Each delete has its record in default's control partition (``WS#{d}`` / ``MIGRATION#expired#processed#{keyed digest of
the key}#{version}``: the state, when, the run's holder, why, the source's date, the date it fell due, the version,
the delete marker's once made, and the release; no key, no content, no operator's identity), swept with default's
hard delete (D4). A completed apply settles each record a stop left open (``pending`` or ``marked``): its copy's key
found by keyed digest in a listing read before any hold, then under one hold of the lock the record read again and its
key's versions read now (migration_processed_expiry.py ``settled``): ``deleted``, ``changed`` (its own marker taken
off an upload it hid) or ``not_current``, each a write of the settle's own (its holder, release, time and why, the
delete's kept beside them) only while the record is as it was read. A record whose delete never took is left open
(``still_current``); one whose marker cannot be told is left open (``unresolved``), never guessed, and the run then
refuses ``settle_unresolved`` (exit 1), naming each such record (digest and version, no key) and the day the upload it
may hide can be gone by; a settle whose keys listing passes ``--max-pages`` refuses ``settle_more_pages`` (exit 1)
the same way, naming each open record, for a rerun with more pages. An applied run is recorded in ``MIGRATION#runs`` with its operator (the deployment's partition, as M2's
steps are), the report saying whether it could be. The report counts, never names a key. A dry run judges and counts
what an apply would delete, writing nothing. Each run walks the whole prefix again (copies fall due over time), up to
``--max-pages``."""
from __future__ import annotations

import sys
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))  # migrate_copy and its modules, beside this script

import script_paths  # noqa: F401 — first: lambda/ on sys.path, so a clean checkout starts (7.605.00)

# isort: split
import migrate_copy as m2  # this folder: M2's steps (the lock's run wrapper, the reporter, the wiring)
import migration_processed_expiry as expiry  # this folder: the judging and the delete
from botocore.exceptions import BotoCoreError, ClientError

from shared import migration_lock
from shared.migration_mark import deployment_moved, marked_workspace
from shared.workspace_ids import DEFAULT_WORKSPACE_SLUG

m1 = m2.m1  # scripts/workspaces/migrate_default.py, as M2 loaded it
copier = m2.copier
#: M4's holders (the cleanup's commands): the migration's prefix, as M2's ``m2-`` and M3's ``m3-``.
HOLDER_PREFIX: Final = f'{migration_lock.MIGRATION_HOLDER_PREFIX}m4-'

STEP: Final = 'expire-processed'
REPORT_NAME: Final = 'migrate-expire-processed'
NOT_MARKED: Final = 'not_marked'
WRITES_NOT_OPEN: Final = 'writes_not_open'
DEFAULT_NOT_THE_MIGRATIONS: Final = 'default_not_the_migrations'
DEFAULT_NOT_ACTIVE: Final = 'default_not_active'
#: The migration's data key is gone (a record's digest needs it): nothing deleted.
NO_MIGRATION_KEY: Final = 'no_migration_key'
RECORD_SK: Final = 'MIGRATION#expired#processed#'
#: Why each delete was made, in its record (D4): the import bucket's staging retention (DATA-1), on the source's date.
REASON: Final = 'import_staging_retention_90_days'
EXPIRED: Final = 'expired'
WOULD_EXPIRE: Final = 'would_expire'
MORE_PAGES: Final = 'more_pages'
#: The run record's fields (M2's ``run_record``): what the run did, never a key.
RUN_FIELDS: Final = ('step', 'status', 'outcome', 'reason', 'error_code', 'workspace_id', 'created_at', 'operator',
                     'pages', 'processed', 'settled', 'unresolved_records', 'open_records')
#: The settle's own listing past ``--max-pages`` (it lists every version and marker, so it fills before the walk's):
#: nothing settled, each open record named with its ``act_by``, for a rerun with more pages.
SETTLE_MORE_PAGES: Final = 'settle_more_pages'
#: The settle's counts: each state it wrote, and the records it left open (``still_current``, ``unresolved``).
SETTLED: Final = (expiry.DELETED, expiry.CHANGED, expiry.NOT_CURRENT, expiry.STILL_CURRENT, expiry.UNRESOLVED)
#: The settle's own why, beside the delete's ``reason`` (D4): a record a stop left open, settled by its key's versions.
SETTLE_REASON: Final = 'open_after_a_stop'
#: Every other record settled, one or more left ``unresolved``: the run refuses to call itself done (exit 1), each such
#: record named by its sort key's digest and version (no key) with the day its hidden upload may be gone by.
SETTLE_UNRESOLVED: Final = 'settle_unresolved'


@dataclass(frozen=True)
class Lock:
    """The migration lock as M2's page hold uses it (``_held_or_stopped``): take, release, and whether an erasure
    waits for it (it is yielded to first)."""

    take_lock: Callable[[str], None]
    release_lock: Callable[[str], None]
    erasure_waiting: Callable[[], bool] = lambda: False


@dataclass(frozen=True)
class Store:
    """What the command reads and writes, each injected (``store_for`` wires boto3)."""

    #: The migration lock, held one page at a time.
    lock: Lock
    marked: Callable[[], str | None] = lambda: None
    moved: Callable[[], bool] = lambda: False
    default_holder: Callable[[], str | None] = lambda: None
    meta: Callable[[str], Mapping[str, Any] | None] = lambda _ws: None
    migration_key: Callable[[str], bytes] = lambda _ws: b''
    page: Callable[[str, str | None, datetime], tuple[list[expiry.Judged], str | None]] = (
        lambda _ws, _after, _now: ([], None))
    delete: Callable[[str, expiry.Judged, Callable[[expiry.Judged, str], None]], str] = (
        lambda _ws, _copy, _record: expiry.DELETED)
    put_record: Callable[[Mapping[str, Any]], None] = lambda _row: None
    #: Default's records a stop left open (``expiry.OPEN``).
    open_records: Callable[[str], list[dict[str, Any]]] = lambda _ws: []
    #: The keys of the copies whose keyed digests (under the migration's key) are asked for, by digest
    #: (``expiry.key_names``, ``max_pages`` pages at most); read before the settle's hold.
    key_names: Callable[[str, bytes, Collection[str], int], Mapping[str, str]] = (
        lambda _ws, _key, _digests, _pages: {})
    #: One copy's history read now (``expiry.history``), under the settle's hold.
    history: Callable[[str, str, int], expiry.History | None] = lambda _ws, _name, _pages: None
    remove_marker: Callable[[str, str, str], None] = lambda _ws, _key, _marker: None
    #: An open record's settled row, written only while the record is as it was read (``settle_record``); False when
    #: it was not (written since: a walk's delete under the same record, or a lock taken over once stale).
    settle: Callable[[Mapping[str, Any], Mapping[str, Any]], bool] = lambda _row, _read: True
    operator: Callable[[], str] = lambda: ''
    release: Callable[[], str] = lambda: ''
    record_run: Callable[[str, Mapping[str, Any]], bool] = lambda _holder, _report: True


def opening(store: Store) -> str | dict[str, str]:
    """The marked default's id, else the refusal's reason (``{'reason': …}``), read before any write."""
    ws = store.marked()
    if ws is None:
        return {'reason': NOT_MARKED}
    if not store.moved():
        return {'reason': WRITES_NOT_OPEN}
    if store.default_holder() != ws:
        return {'reason': DEFAULT_NOT_THE_MIGRATIONS}
    if (store.meta(ws) or {}).get('status') != 'active':
        return {'reason': DEFAULT_NOT_ACTIVE}
    return ws


def record_key(ws: str, key: bytes, copy: expiry.Judged) -> dict[str, str]:
    """A delete's record's key: its copy's key by keyed digest (no key in it, none guessable) and the version deleted,
    so each version's delete keeps a record of its own."""
    return {'pk': f'WS#{ws}', 'sk': f'{RECORD_SK}{copier.keyed_digest(key, copy.key)}#{copy.version_id}'}


def record_row(ws: str, key: bytes, copy: expiry.Judged, state: str, *, holder: str, release: str,
               at: str) -> dict[str, Any]:
    """A delete's contentless record: its key, its state, when, who (the run's holder; the operator stands in that
    run's record in ``MIGRATION#runs``, the deployment's, so no operator's identity sits in default's partition, as M2
    keeps it), why (``REASON``), the source's date, the date it fell due, the version, the delete marker's version once
    the delete answered, and the release."""
    return {**record_key(ws, key, copy), 'state': state, 'at': at, 'holder': holder, 'reason': REASON,
            'source_date': copy.stamp, 'due': copy.due.isoformat() if copy.due else None,
            'version_id': copy.version_id, **({'marker': copy.marker} if copy.marker else {}), 'release': release}


def settled_row(row: Mapping[str, Any], state: str, *, holder: str, release: str, at: str) -> dict[str, Any]:
    """An open record settled ``state``: the settle's own holder, release, time and why (``SETTLE_REASON``), the
    delete's kept beside them, and the open state it was read in (``settled_from``); a record once ``unresolved``
    keeps its ``unresolved_at``, so a later ``not_current`` (its hidden upload aged out, or put back by hand) still
    says it was."""
    return {**row, 'state': state, 'holder': holder, 'release': release, 'at': at, 'settle_reason': SETTLE_REASON,
            'settled_from': row.get('state'), 'delete_holder': row.get('holder'),
            'delete_release': row.get('release'), 'delete_at': row.get('at')}


def unresolved_record(row: Mapping[str, Any]) -> dict[str, str | None]:
    """An open record as the report names it: its sort key's digest and version (no key), and the day an upload it may
    hide can be gone by (its delete's time plus the bucket's noncurrent days: the operator's deadline; None when the
    record's time does not read as one)."""
    try:
        by: str | None = (datetime.fromisoformat(str(row['at'])) + timedelta(days=expiry.NONCURRENT_DAYS)).isoformat()
    except (KeyError, ValueError):
        by = None
    return {'record': str(row['sk'])[len(RECORD_SK):], 'act_by': by}


def record_digest(row: Mapping[str, Any]) -> str:
    """The keyed digest of an open record's copy, from its sort key (``record_key``)."""
    return str(row['sk'])[len(RECORD_SK):].rsplit('#', 1)[0]


@dataclass
class _Tally:
    """What a run has judged and done: the verdicts' counts, the earliest waiting date, the deletes made, the copies
    changed since they were read, the open records settled by state and those left open (``SETTLED``)."""

    verdicts: dict[str, int]
    next_due: str | None = None
    deleted: int = 0
    changed: int = 0
    settled: dict[str, int] = field(default_factory=lambda: dict.fromkeys(SETTLED, 0))

    def add(self, page: Mapping[str, Any]) -> None:
        for verdict in expiry.VERDICTS:
            self.verdicts[verdict] += int(page.get(verdict, 0))
        due = page.get('next_due')
        if due is not None and (self.next_due is None or due < self.next_due):
            self.next_due = due

    def shown(self, apply: bool) -> dict[str, Any]:
        """The report's counts: ``expired`` (applied, with ``due`` and ``changed``) or ``would_expire`` (a dry run),
        ``waiting``, ``unstamped``, ``malformed``, the earliest waiting date; never a key."""
        done = ({EXPIRED: self.deleted, expiry.DUE: self.verdicts[expiry.DUE], expiry.CHANGED: self.changed}
                if apply else {WOULD_EXPIRE: self.verdicts[expiry.DUE]})
        kept = {verdict: self.verdicts[verdict] for verdict in (expiry.WAITING, expiry.UNSTAMPED, expiry.MALFORMED)}
        return {'processed': {**done, **kept, **({'next_due': self.next_due} if self.next_due else {})}}


def expire_processed_step(store: Store, *, apply: bool, holder: str, now: Callable[[], datetime],
                          max_pages: int) -> dict[str, Any]:
    """The command's one run (the module docstring); an applied run's report recorded (``record_run``)."""
    report = _run(store, apply=apply, holder=holder, now=now, max_pages=max_pages)
    if apply:  # M2's steps' form: a record that could not be written is said in the report
        return {**report, 'run_recorded': store.record_run(holder, report)}
    return report


def _run(store: Store, *, apply: bool, holder: str, now: Callable[[], datetime], max_pages: int) -> dict[str, Any]:
    report = m2.Reporter(STEP, apply, now)
    found = opening(store)
    if not isinstance(found, str):
        return report(m1.REFUSED, **found)
    ws, at = found, now()
    key = store.migration_key(ws) if apply else b''
    if apply and not key:
        return report(m1.REFUSED, reason=NO_MIGRATION_KEY, workspace_id=ws)
    operator, release = (store.operator(), store.release()) if apply else ('', '')
    tally, lock = _Tally(dict.fromkeys(expiry.VERDICTS, 0)), m2.LockState()
    after, pages = None, 0

    def stop(status: str, **more: Any) -> dict[str, Any]:
        return report(status, workspace_id=ws, pages=pages, **tally.shown(apply), **more, **lock.shown(),
                      **({'operator': operator, 'settled': dict(tally.settled)} if apply else {}))

    while pages < max_pages:
        try:
            judged, last = store.page(ws, after, at)
        except (ClientError, BotoCoreError) as error:
            return stop(m1.ERROR, error_code=m1.s0.error_code(error))
        pages += 1
        tally.add(expiry.counted(judged))
        due = [copy for copy in judged if copy.verdict == expiry.DUE]
        if apply and due:
            work = _page_work(store, ws, key, due, tally, holder=holder, release=release, now=now)
            stopped = _held(store.lock, holder, work, lock, stop)
            if stopped is not None:
                return stopped
        if last is None:
            if apply:
                stopped = _settle_open(store, ws, key, tally, (holder, release, max_pages), now=now, lock=lock,
                                       stop=stop)
                if stopped is not None:
                    return stopped
            return stop(m1.READY, outcome=EXPIRED if apply else WOULD_EXPIRE)
        after = last
    return stop(m1.READY, outcome=MORE_PAGES)


def _held(lock: Lock, holder: str, work: Callable[[], None], state: Any,
          stop: Callable[..., dict[str, Any]]) -> dict[str, Any] | None:
    """``work`` under one hold of the migration lock, as M2's page holds (an erasure that waits yielded to first:
    ``erasure_waiting``; another holder: ``migration_lock``); None when it ran to its end, else the stop's report: a
    refusal by its reason, an AWS fault by its code. The lock is released whatever happened; a failed release is kept
    in ``state`` for the report."""
    if lock.erasure_waiting():
        return stop(m1.REFUSED, reason=m2.ERASURE_WAITING)
    try:
        lock.take_lock(holder)
    except migration_lock.MigrationLockHeld:
        return stop(m1.REFUSED, reason=m2.MIGRATION_LOCK)
    stopped: dict[str, Any] | None = None
    try:
        work()
    except m2.objects.ObjectRefused as refused:
        stopped = {'status': m1.REFUSED, 'reason': refused.reason}
    except (ClientError, BotoCoreError) as error:
        stopped = {'status': m1.ERROR, 'error_code': m1.s0.error_code(error)}
    finally:
        try:
            lock.release_lock(holder)
        except (ClientError, BotoCoreError):
            state.released = False  # it frees itself once stale; the report says so
    return None if stopped is None else stop(stopped.pop('status'), **stopped)


def _page_work(store: Store, ws: str, key: bytes, due: list[expiry.Judged], tally: _Tally, *, holder: str,
               release: str, now: Callable[[], datetime]) -> Callable[[], None]:
    """One page's deletes, run under the page's hold: each due copy deleted with its record (``record_row``), a
    delete counted as soon as it went through."""
    def record(copy: expiry.Judged, state: str) -> None:
        if state == expiry.DELETED:
            tally.deleted += 1
        store.put_record(record_row(ws, key, copy, state, holder=holder, release=release, at=now().isoformat()))

    def work() -> None:
        for copy in due:
            if store.delete(ws, copy, record) == expiry.CHANGED:
                tally.changed += 1

    return work


def _settle_open(store: Store, ws: str, key: bytes, tally: _Tally, run: tuple[str, str, int], *,
                 now: Callable[[], datetime], lock: Any, stop: Callable[..., dict[str, Any]]) -> dict[str, Any] | None:
    """After a completed apply: each record still open is a delete a stop cut short. Before any hold (reads only), the
    open records and their copies' keys (``key_names``: the whole prefix's versions listing, at most ``max_pages``
    pages, else ``settle_more_pages`` naming each open record, for a rerun with more pages); then under one hold of the
    lock (none taken when no record is open), each record read again and its own key's history read now (``history``),
    its state by ``expiry.settled``, its own marker taken off when that is the state, and its settle written only while
    the record is as it was read (an ``unresolved`` one stamped ``unresolved_at`` once, kept open). None when every
    record was settled or left ``still_current``; the stop's report otherwise: ``_held``'s, ``settle_more_pages``, or
    ``settle_unresolved`` naming each record left ``unresolved`` (``run``: the holder, the release, the page cap)."""
    holder, _release, max_pages = run
    try:
        first = store.open_records(ws)
    except (ClientError, BotoCoreError) as error:
        return stop(m1.ERROR, error_code=m1.s0.error_code(error))
    if not first:
        return None
    try:
        names = store.key_names(ws, key, {record_digest(row) for row in first}, max_pages)
    except expiry.MorePages:
        # records left open may each hide an upload (their act-by day named): refused, as settle_unresolved is
        return stop(m1.REFUSED, reason=SETTLE_MORE_PAGES, open_records=[unresolved_record(row) for row in first])
    except (ClientError, BotoCoreError) as error:
        return stop(m1.ERROR, error_code=m1.s0.error_code(error))
    asked = {record_digest(row) for row in first}
    unresolved: list[dict[str, str | None]] = []

    def work() -> None:
        for row in store.open_records(ws):
            if record_digest(row) not in asked:  # opened since the keys were listed: the next run's
                continue
            state = _settle_one(store, ws, row, names.get(record_digest(row)), run, now)
            if state is not None:
                tally.settled[state] += 1
            if state == expiry.UNRESOLVED:
                unresolved.append(unresolved_record(row))

    stopped = _held(store.lock, holder, work, lock, stop)
    if stopped is None and unresolved:
        return stop(m1.REFUSED, reason=SETTLE_UNRESOLVED, unresolved_records=unresolved)
    return stopped


def _settle_one(store: Store, ws: str, row: Mapping[str, Any], name: str | None, run: tuple[str, str, int],
                now: Callable[[], datetime]) -> str | None:
    """One open record under the settle's hold (``_judged_open``): left open (``still_current``; ``unresolved``,
    stamped ``unresolved_at`` once, kept open as it was read), or its own marker taken off when that is the state and
    its settle written over the record as it was read. The state to count, or None when that write was refused (the
    record changed since it was read)."""
    holder, release, max_pages = run
    state, take_off = _judged_open(store, ws, row, name, max_pages)
    if state in (expiry.STILL_CURRENT, expiry.UNRESOLVED):
        if state == expiry.UNRESOLVED and 'unresolved_at' not in row:
            store.settle({**row, 'unresolved_at': now().isoformat()}, row)
        return state
    if take_off and name is not None:
        store.remove_marker(ws, name, str(row['marker']))
    if store.settle(settled_row(row, state, holder=holder, release=release, at=now().isoformat()), row):
        return state
    return None


def _judged_open(store: Store, ws: str, row: Mapping[str, Any], name: str | None,
                 max_pages: int) -> tuple[str, bool]:
    """An open record's state and whether its own marker comes off (``expiry.settled``), by its key's history read now
    (none when the listing found no key of its digest: every entry of the key gone); a history past the page cap is
    ``unresolved``, never guessed."""
    marker = row.get('marker')
    try:
        found = None if name is None else store.history(ws, name, max_pages)
    except expiry.MorePages:
        return expiry.UNRESOLVED, False
    return expiry.settled(str(row.get('version_id') or ''), str(marker) if marker else None, found)


def open_records(workspaces: Any, ws: str) -> list[dict[str, Any]]:
    """Default's delete records a stop left open (``expiry.OPEN``; strongly consistent, every page of the records'
    prefix)."""
    found: list[dict[str, Any]] = []
    start: Mapping[str, Any] | None = None
    states = {f':open{index}': state for index, state in enumerate(expiry.OPEN)}
    while True:
        response = workspaces.query(
            KeyConditionExpression='#pk = :pk AND begins_with(#sk, :sk)',
            FilterExpression=f"#s IN ({', '.join(states)})",
            ExpressionAttributeNames={'#pk': 'pk', '#sk': 'sk', '#s': 'state'},
            ExpressionAttributeValues={':pk': f'WS#{ws}', ':sk': RECORD_SK, **states},
            ConsistentRead=True, **({'ExclusiveStartKey': dict(start)} if start else {}))
        found.extend(response.get('Items', []))
        start = response.get('LastEvaluatedKey')
        if not start:
            return found


def settle_record(workspaces: Any, row: Mapping[str, Any], read: Mapping[str, Any]) -> bool:
    """``row`` written only while its record is as it was read (``read``: the same open state and the same marker, or
    none), so a write made since (a walk's delete under the same record, a marker named since) stands; False then."""
    marker = read.get('marker')
    try:
        workspaces.put_item(
            Item=dict(row),
            ConditionExpression='#s = :read AND ' + ('#m = :marker' if marker else 'attribute_not_exists(#m)'),
            ExpressionAttributeNames={'#s': 'state', '#m': 'marker'},
            ExpressionAttributeValues={':read': read['state'], **({':marker': marker} if marker else {})})
    except ClientError as error:
        if m1.s0.error_code(error) == 'ConditionalCheckFailedException':
            return False
        raise
    return True


def store_for(aws: Any, deployment: Any, now: Callable[[], datetime] = m1.utc_now) -> Store:
    """The command's store on boto3 (M1's deployment: its tables, buckets and key)."""
    dynamodb = aws.resource('dynamodb')
    workspaces = dynamodb.Table(deployment.tables['workspaces'])
    aggregates = dynamodb.Table(deployment.family_tables['voc-aggregates'])
    s3, bucket = aws.client('s3'), m1.bucket_names(deployment.resources)['import']
    lock = m2.lock_wiring(aggregates, now)
    return Store(
        marked=lambda: marked_workspace(workspaces), moved=lambda: deployment_moved(workspaces),
        default_holder=lambda: m1.slug_holder(workspaces, DEFAULT_WORKSPACE_SLUG),
        meta=lambda ws: m1.workspace_meta(workspaces, ws),
        migration_key=lambda ws: m2.migration_key(workspaces, aws.client('kms'), m1.kms_key(deployment.resources), ws,
                                                  False),
        page=lambda ws, after, at: expiry.judged_page(s3, bucket, ws, after, at),
        delete=lambda ws, copy, record: expiry.expire(s3, bucket, ws, copy, record),
        put_record=lambda row: workspaces.put_item(Item=dict(row)),
        open_records=lambda ws: open_records(workspaces, ws),
        key_names=lambda ws, key, digests, pages: expiry.key_names(
            s3, bucket, ws, lambda name: copier.keyed_digest(key, name), digests, max_pages=pages),
        history=lambda ws, name, pages: expiry.history(s3, bucket, ws, name, max_pages=pages),
        remove_marker=lambda ws, name, marker: expiry.remove_marker(s3, bucket, ws, name, marker),
        settle=lambda row, read: settle_record(workspaces, row, read),
        operator=lambda: m1.s0.applied_by(str(aws.client('sts').get_caller_identity()['Arn'])),
        release=m1.checkout_version,
        record_run=lambda holder, report: m2.record_run(aggregates, holder, report, m1.checkout_version(),
                                                        now().isoformat(), RUN_FIELDS),
        lock=Lock(take_lock=lock.take, release_lock=lock.release,
                  erasure_waiting=lambda: m2.erasure_waiting(aggregates, now())))


def main(argv: list[str] | None = None) -> int:
    """Run the command on boto3 (M1's wiring), write the report on every outcome, print its outcome."""
    options = m2.step_arguments("Default's processed copies expired on their source's own date.", (STEP,),
                                REPORT_NAME).parse_args(argv)
    context: dict[str, Any] = {'region': options.region, 'stacks': m1.deployment_stacks(options.prefix)}
    holder = HOLDER_PREFIX + m2.secrets.token_hex(6)  # this run's own, as M2's and M3's ``new_holder``

    def run(aws: Any) -> dict[str, Any]:
        deployment = m1.read_deployment(aws, options.prefix)
        return expire_processed_step(store_for(aws, deployment), apply=options.apply, holder=holder, now=m1.utc_now,
                                     max_pages=options.max_pages)

    return m2.run_and_report(options, context, run, REPORT_NAME)


if __name__ == '__main__':
    sys.exit(main())
