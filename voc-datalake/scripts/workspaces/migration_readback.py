"""3h-M3, the verify's read-back of the prefix walks' objects (7.603.00; voc-lead's ruling of 12-15 01:04, option A: every
byte against the recorded digest; docs/multi-workspace.md, the cut-over's step 3).

M3's delta pass walks each prefix walk's sources again under the freeze and records, page by page, the keyed digest
of the object default holds for each (migrate_copy.py ``_copy_objects_page``: ``object_record`` over the source's key,
the copy's bytes' SHA-256 and its kept headers' and tags' digest). ``verify_objects`` reads every copy of every walk
whose bucket the deployment has back, whole: a GET of its current version (its bytes hashed as they stream, never
whole in memory) and a GetObjectTagging (migration_objects.py ``read_back_copy``), digests it as the copy step did, and
compares the multiset with the recorded one per family (``migration_verify.recorded``: a step's delta walk not done
refuses ``delta_not_done``). A copy whose bytes, headers or tags changed, one gone and one more each count; any
difference refuses ``objects_differ`` by family with how many are missing and extra, never a key or a value.

**Bounded and resumable.** Each walk's copies are read a listing page at a time (``PAGE_KEYS`` keys, the page ending
once ``PAGE_BYTES`` were listed, as the copy's walk pages), ``CONCURRENCY`` reads at once, the hold renewed before each
page (``lock_lost``) and the page's digests written in a record of its own with the walk's checkpoint
(``MIGRATION#objects#readback-{family}#delta#{pass}``, its records ``…#held#{page:06}``): a stopped read-back resumes
at its next page, never from the start, and a reader reads only the pages the checkpoint counts. The compare reads
records only. Every step's delta walk is checked done before any byte is read (``delta_not_done`` for a GetItem). Each
run's answer is its own read: a walk an earlier run read to its end is read again from its start, and only a walk a
stopped run left part read resumes at its next page, trusting the pages read before (several walks may, each left by
the run that was reading it). A read the store refuses (unwired) answers by
its name. Its cost (the runbook's): one full read of every copied object inside the freeze, one GetObjectTagging per
copy, and a tally of one entry per object of a step on the operator's machine (as the rows' verify); one object that
takes longer than the hold's hour to read stops it (the hold is renewed per page).

**A processed copy the expiry runner is due to delete** (its source's stamped date past the import bucket's own rule,
migration_processed_expiry.py ``judge``): its source may be gone by that rule (delta-gone's note, ``objects_expired``),
so its digest is kept apart (``due``): it matches a recorded one when its source is still there, and is left out when
none is recorded, never counted one more. Due is judged as each copy is read (``at``): a copy read before it fell due
is counted, a refusal, and the next run reads it again."""
from __future__ import annotations

# jscpd:ignore-start — the header the M3 checks' modules open with (migration_last_check.py's): this folder on the
# path, then M2's steps, step 5's routes and the verify's reader.
import sys
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))   # this folder

import migrate_copy as m2  # this folder: M2's steps, their store and the object half's walks
import migration_routes as routes  # this folder: the packed digests' reader
import migration_verify as verify  # this folder: the delta's records' reader and the verify's answers

# jscpd:ignore-end of the header

copier = m2.copier
objects = m2.objects
expiry = m2.objects_gone.expiry

OBJECTS_DIFFER: Final = 'objects_differ'
#: The copies one page reads at most (the copy walk's own), and the bytes after which a page ends (its last object
#: may carry it over).
PAGE_KEYS: Final = objects.PAGE_KEYS
PAGE_BYTES: Final = objects.PAGE_BYTES
#: The copies read at once within a page, fixed.
CONCURRENCY: Final = 8


def readback_key(ws: str, family: str, delta: str) -> dict[str, str]:
    """A walk's read-back checkpoint key in the delta pass ``delta`` (beside delta-gone's object half's, in the same
    checkpoint table)."""
    return copier.checkpoint_key(ws, m2.OBJECTS_GONE_TABLE, copier.walk_step(f'readback-{family}', delta))


def _page_of(listed: Sequence[objects.Listed], last: str | None) -> tuple[list[objects.Listed], str | None]:
    """A listing page cut once ``PAGE_BYTES`` were listed (the object that reaches it included), and the walk's next
    cursor (None at the walk's end)."""
    taken: list[objects.Listed] = []
    listed_bytes = 0
    for entry in listed:
        taken.append(entry)
        listed_bytes += entry.size
        if listed_bytes >= PAGE_BYTES and len(taken) < len(listed):
            return taken, entry.key
    return taken, last


def _held_record(key: Mapping[str, str], page: int, family: str, digests: Sequence[bytes],
                 due: Sequence[bytes]) -> dict[str, Any]:
    return {'pk': key['pk'], 'sk': f"{key['sk']}#held#{page:06}", 'family': family, 'digests': b''.join(digests),
            'due': b''.join(due)}


def _read_page(store: m2.Store, walk: m2.objects_gone.GoneWalk, bucket: str, ws: str, digest_key: bytes,
               keys: Sequence[str], now: datetime) -> tuple[list[bytes], list[bytes]]:
    """The page's copies read back, ``CONCURRENCY`` at once (the threads only read; nothing is written from them),
    each digested as its copy step digested it: the digests, and the due processed copies' apart. A copy gone since
    the listing is not held (the recorded side then shows it missing)."""
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        read = list(pool.map(lambda key: store.read_back_object(bucket, key), keys))
    digests: list[bytes] = []
    due: list[bytes] = []
    for key, back in zip(keys, read, strict=True):
        if back is None:
            continue
        record = objects.object_record(walk.source_of(ws, key), objects.Copied('', back.sha256, back.headers_sha256))
        digest = bytes.fromhex(copier.keyed_digest(digest_key, record))
        if walk.expires and expiry.judge(key, {'Metadata': back.metadata}, now).verdict == expiry.DUE:
            due.append(digest)
        else:
            digests.append(digest)
    return digests, due


def _read_walk(store: m2.Store, walk: m2.objects_gone.GoneWalk, bucket: str, ws: str, digest_key: bytes,
               renew: Callable[[], bool], now: datetime) -> None:
    """A walk's copies read back to its end, a page under each renewal (LockLost): from its checkpoint's cursor when
    a stopped run left it part read, else from its start, a walk an earlier run read to its end included (each run's
    answer is its own read: only the walk a stopped run was reading resumes)."""
    key = readback_key(ws, walk.family, store.delta)
    row = store.checkpoint(key) or {}
    cursor = row.get('cursor') if not row.get('done') else None
    pages = int(row.get('pages', 0)) if cursor else 0
    done = False
    while not done:
        if not renew():
            raise verify.LockLost
        listed, last = store.bucket_page(bucket, walk.copies(ws), cursor)
        page, cursor = _page_of(listed, last)
        digests, due = _read_page(store, walk, bucket, ws, digest_key, [entry.key for entry in page], now)
        pages += 1
        done = cursor is None
        if not renew():   # the hold still the run's before the page's record is written
            raise verify.LockLost
        store.put_checkpoint({**key, 'pages': pages, 'done': done, 'release': m2.m1.checkout_version(),
                              'at': now.isoformat(), **({'cursor': cursor} if cursor else {})},
                             [_held_record(key, pages, walk.family, digests, due)])


def _delta_done(store: m2.Store, ws: str, table: str, step: str) -> bool:
    """Whether the step's delta walk of this pass is done (its checkpoint: ``recorded`` reads its records only then)."""
    checkpoint = store.checkpoint(copier.checkpoint_key(ws, table, copier.walk_step(step, store.delta)))
    return bool(checkpoint and checkpoint.get('done'))


def _held(store: m2.Store, ws: str, family: str, tally: verify.Tally, renew: Callable[[], bool]) -> int:
    """A walk's read-back records taken off ``tally`` (each page's digests; its due ones only where a recorded one
    is left to match), the pages as the checkpoint counts them, a Query page at a time under each renewal: the copies
    judged."""
    key = readback_key(ws, family, store.delta)
    pages = int((store.checkpoint(key) or {}).get('pages', 0))
    prefix = f"{key['sk']}#held#"
    judged = 0
    batches = iter(store.records(ws, prefix))
    while True:
        if not renew():
            raise verify.LockLost
        batch = next(batches, None)
        if batch is None:
            return judged
        for row in batch:
            if int(str(row['sk']).removeprefix(prefix)) > pages:
                continue   # an earlier read-back of this pass's page past the count
            for digest in routes.unpacked_digests(row):
                tally[(family, bytes.fromhex(digest))] -= 1
                judged += 1
            for digest in routes.unpacked_digests({'digests': row.get('due') or b''}):
                entry = (family, bytes.fromhex(digest))
                if tally[entry] > 0:
                    tally[entry] -= 1
                    judged += 1


def verify_objects(store: m2.Store, ws: str, renew: Callable[[], bool], *, at: str) -> dict[str, Any]:
    """The module docstring's read-back for default ``ws``, in the delta pass ``store.delta``, at ``at`` (an ISO time:
    the due copies' yardstick): its answer."""
    if not store.delta:
        return {'status': verify.REFUSED, 'reason': verify.DELTA_ONLY}
    digest_key = store.migration_key(ws, False)
    if not digest_key:
        return {'status': verify.REFUSED, 'reason': verify.NO_MIGRATION_KEY}
    now = datetime.fromisoformat(at)
    walks = _deployed_walks(store)
    if isinstance(walks, dict):
        return walks
    steps = _by_step([walk for walk, _bucket in walks])
    for table, step in steps:   # before any byte is read: a delta walk not done is refused for a GetItem
        if not _delta_done(store, ws, table, step):
            return {'status': verify.REFUSED, 'reason': verify.DELTA_NOT_DONE, 'table': table, 'step': step}
    try:
        for walk, bucket in walks:
            try:
                _read_walk(store, walk, bucket, ws, digest_key, renew, now)
            except objects.ObjectRefused as refused:   # a read the store refuses (unwired), by its name
                return {'status': verify.REFUSED, 'reason': refused.reason or 'object_refused', 'family': walk.family}
        differences, judged = _compared(store, ws, steps, renew)
    except verify.LockLost:
        return {'status': verify.REFUSED, 'reason': verify.LOCK_LOST}
    if differences:
        return {'status': verify.REFUSED, 'reason': OBJECTS_DIFFER, 'differences': differences}
    return {'status': verify.READY, 'summary': {'objects_verified': judged, 'walks_verified': len(walks)}}


def _deployed_walks(store: m2.Store) -> list[tuple[m2.objects_gone.GoneWalk, str]] | dict[str, Any]:
    """Every prefix walk whose bucket the deployment has, with its bucket; or the refusal of a raw or import bucket
    the stacks lack (``objects_bucket_missing``)."""
    walks: list[tuple[m2.objects_gone.GoneWalk, str]] = []
    for walk in m2.objects_gone.WALKS:
        try:
            bucket = m2.walk_bucket(store, walk)
        except m2.m1.SetupError:
            return {'status': verify.REFUSED, 'reason': m2.OBJECTS_BUCKET_MISSING, 'family': walk.family}
        if bucket:
            walks.append((walk, bucket))
    return walks


def _compared(store: m2.Store, ws: str, steps: Mapping[tuple[str, str], list[str]],
              renew: Callable[[], bool]) -> tuple[list[dict[str, Any]], int]:
    """Each step's recorded digests against its walks' read-back records: the differences, and the copies judged."""
    differences: list[dict[str, Any]] = []
    judged = 0
    for (table, step), families in steps.items():
        tally: verify.Tally = Counter()
        verify.recorded(store, ws, table, step, tally, renew)   # done, checked first (else nothing: every copy extra)
        for family in families:
            judged += _held(store, ws, family, tally, renew)
        differences += verify.tally_differences(table, tally)
    return differences, judged


def _by_step(walks: Sequence[m2.objects_gone.GoneWalk]) -> dict[tuple[str, str], list[str]]:
    """The walks' families by the step whose records hold them (``walk_step_records``), in the walks' order."""
    found: dict[tuple[str, str], list[str]] = {}
    for walk in walks:
        found.setdefault(m2.walk_step_records(walk.family), []).append(walk.family)
    return found
