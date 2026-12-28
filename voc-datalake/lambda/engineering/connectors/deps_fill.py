"""voc-engineering-cache's dependency mode: the dependency caches' filler (docs/autonomous-engineering.md, "The
dependency caches").

Trusted code that runs no repository code. A checkout fill that made its entry finds the commit's lock files in the
bare repository it just fetched (``find_lockfiles``: ``git ls-tree`` and ``git cat-file``, which only read objects),
keeps the ones the caches can honour (``lockfiles.parse``), stashes each create-only as its entry's ``LOCKFILE`` and
starts a dependency fill of it asynchronously (``DepsTrigger``); nothing waits for it. The fill
(``{"mode": "deps", "connection", "lockfile", "generation", "kind", "hand_overs"}``, ``DepsFiller.fill``):

1. ``READY`` there: nothing to do (``ready``); ``REFUSED`` there: the lock file was refused in this generation
   (``refused``); another fill holds the entry's claim (``WS#<ws>#CACHE#<connection>`` / ``DEPS#<hash>#G#<N>``): ``busy``;
2. the stashed lock file read and checked to be the one its hash names, then parsed again;
3. what it names fetched from the public registries only (``registries.REGISTRY_HOSTS``): PyPI's file list of each
   pinned version, crates.io's index file of each crate; then every artifact by its URL, ``DOWNLOADS`` at once, its
   bytes checked against the hash the lock file pins and stored create-only under ``store/`` (one already there, from
   an earlier fill of the entry, is kept);
4. ``READY`` written last, create-only: the manifest of every file (``cache_layout.deps_manifest``).

A lock file the caches cannot honour, an artifact whose bytes are not its pinned hash, one over
``MAX_ARTIFACT_BYTES`` or an entry over ``MAX_DEPS_BYTES`` / ``MAX_DEPS_FILES`` writes ``REFUSED`` (its reason) and
ends the entry for this generation: the gate installs online. A fill that runs out of its time hands itself on, its
stored files kept, at most ``MAX_HAND_OVERS`` times; a registry that is down or rate limiting is ``CacheFailed``
(the next checkout fill of a commit with the same lock file starts the fill again).
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import secrets
import tempfile
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import cache
from typing import Any, Final, Protocol

from engineering.connectors import lockfiles
from engineering.connectors.cache import (
    FAILED_HOLD_SECONDS,
    FILL_DEADLINE_SECONDS,
    RAW_BUCKET_ENV,
    STEP_TIMEOUT_SECONDS,
    CacheFailed,
    FillClaims,
    TableFillClaims,
    invocation_ends_by,
)
from engineering.connectors.cache_layout import (
    MAX_ARTIFACT_BYTES,
    MAX_DEPS_BYTES,
    EntryFile,
    EntryRefused,
    check_deps_entry,
    check_deps_size,
    deps_claim_key,
    deps_lockfile_key,
    deps_manifest,
    deps_prefix,
    deps_ready_key,
    deps_store_key,
    generation_at,
)
from engineering.connectors.deps_layout import MAX_LOCKFILE_BYTES, kind_of
from engineering.connectors.deps_store import FUNCTION_NAME_ENV, DepsStore, LambdaHandOn, S3DepsStore, deps_event
from engineering.connectors.lockfiles import Artifact, CrateIndex, Lockfile, Pin
from engineering.connectors.registries import DeadlinePassed, Fetcher, HttpsFetcher, RegistryBusy
from engineering.runtime.checkpoints import SHA
from shared.concurrency import ordered_map
from shared.logging import logger

#: The artifacts downloaded at once (each at most MAX_ARTIFACT_BYTES in the function's 3 GB of scratch).
DOWNLOADS: Final = 8
#: How many times a fill of one entry hands itself on before it gives up (about half an hour of fills).
MAX_HAND_OVERS: Final = 8
#: A metadata answer read at most: PyPI's JSON of one version, crates.io's index file of one crate.
MAX_METADATA_BYTES: Final = 8 * 1024 * 1024
#: No download or read starts this close to the fill's deadline (seconds): what is left is handed on.
LATE_MARGIN_SECONDS: Final = 15
#: The most lock files of one commit a checkout fill hands on, of at most this many candidates parsed.
MAX_LOCKFILES: Final = 10
MAX_CANDIDATES: Final = 50
#: The most a ``git ls-tree`` listing of the commit may be (about 200,000 paths).
MAX_LISTING_BYTES: Final = 64 * 1024 * 1024
#: Directories whose lock files are someone else's (an installed or vendored package's), never a root of the repository.
SKIPPED_DIRS: Final = frozenset({'node_modules', 'vendor', 'target', '.git', 'dist', 'build', '.venv', 'venv'})
REFUSED: Final = 'REFUSED'
_OBJECT_ID: Final = SHA


class GitReader(Protocol):
    def read(self, args: Sequence[str], *, env: Mapping[str, str], timeout: float, limit: int) -> bytes:
        """A git command's output (at most ``limit`` bytes, else ``GitFailed``)."""
        ...


def find_lockfiles(git: GitReader, repository: str, commit: str, env: Mapping[str, str]) -> list[Lockfile]:
    """The lock files at ``commit`` in the bare ``repository`` the caches can honour, shallowest first, at most
    ``MAX_LOCKFILES``: git only lists and reads objects (no checkout, nothing of the repository runs)."""
    git_dir = f'--git-dir={repository}'
    listing = git.read([git_dir, 'ls-tree', '-r', '-l', '-z', '--full-tree', commit], env=env,
                       timeout=3 * STEP_TIMEOUT_SECONDS, limit=MAX_LISTING_BYTES)
    candidates: list[tuple[int, str, str, str]] = []
    for record in listing.split(b'\0'):
        meta, tab, raw_path = record.partition(b'\t')
        fields = meta.split()
        if not tab or len(fields) != 4 or fields[1] != b'blob' or not fields[3].isdigit():
            continue
        path, oid = raw_path.decode('utf-8', 'replace'), fields[2].decode('ascii', 'replace')
        kind = kind_of(path)
        if kind is None or not _OBJECT_ID.match(oid) or SKIPPED_DIRS & set(path.split('/')[:-1]) \
                or not 0 < int(fields[3]) <= MAX_LOCKFILE_BYTES:
            continue
        candidates.append((path.count('/'), path, kind, oid))
    found: list[Lockfile] = []
    for _depth, path, kind, oid in sorted(candidates)[:MAX_CANDIDATES]:
        body = git.read([git_dir, 'cat-file', 'blob', oid], env=env, timeout=STEP_TIMEOUT_SECONDS,
                        limit=MAX_LOCKFILE_BYTES)
        try:
            lockfiles.parse(kind, body)
        except EntryRefused as refused:
            logger.info('engineering cache: a lock file the dependency caches cannot honour',
                        extra={'path': path[:200], 'reason': str(refused)[:300]})
            continue
        found.append(Lockfile(path, kind, body))
        if len(found) == MAX_LOCKFILES:
            break
    return found


@dataclass(frozen=True)
class DepsTrigger:
    """Each lock file of a commit just cached, stashed create-only beside its entry and its fill started (none for an
    entry whose READY is there): the number of fills started."""

    store: DepsStore
    hand_on: Callable[[Mapping[str, Any]], None]

    def __call__(self, connection: str, generation: int, found: Sequence[Lockfile]) -> int:
        started: set[str] = set()
        for lockfile in found:
            digest = hashlib.sha256(lockfile.body).hexdigest()
            if digest in started or self.store.stat(
                    deps_ready_key(connection, digest, generation, lockfile.kind)) is not None:
                continue
            self.store.put_bytes(deps_lockfile_key(connection, digest, generation, lockfile.kind), lockfile.body)
            self.hand_on(deps_event(connection, digest, generation, lockfile.kind))
            started.add(digest)
        return len(started)


@dataclass
class _Run:
    """One fill's shared state across its workers: its entry, its deadline, the bytes stored so far, and whether a
    worker failed (the others then start nothing more)."""

    connection: str
    lockfile: str
    generation: int
    kind: str
    deadline: float
    stored_bytes: int = 0
    stopped: bool = False
    #: The fill's claim was freed before its hand-on (nothing to release after it).
    released: bool = False
    lock: threading.Lock = field(default_factory=threading.Lock)

    def key(self, path: str) -> str:
        return deps_store_key(self.connection, self.lockfile, self.generation, self.kind, path)

    def count(self, size: int) -> None:
        with self.lock:
            self.stored_bytes += size
            if self.stored_bytes > MAX_DEPS_BYTES:
                self.stopped = True
                raise EntryRefused(f'the lock file\'s artifacts are over the dependency cache\'s cap of '
                                   f'{MAX_DEPS_BYTES // (1024 * 1024)} MB')


@dataclass
class DepsFiller:
    """The fill of one dependency entry: its seams are the registries, the store, the claims, the hand-on and the
    clock."""

    fetcher: Fetcher
    store: DepsStore
    claims: FillClaims
    #: A fill of the entry started again, asynchronously (``deps_store.LambdaHandOn``; tests record it).
    hand_on: Callable[[Mapping[str, Any]], None]
    clock: Callable[[], float] = time.time
    holder: Callable[[], str] = field(default=lambda: secrets.token_hex(16))
    scratch: str = tempfile.gettempdir()
    deadline_seconds: float = FILL_DEADLINE_SECONDS
    downloads: int = DOWNLOADS

    def fill(self, connection: str, lockfile: str, generation: int, kind: str, *, hand_overs: int = 0,
             ends_by: float | None = None) -> str:
        """The entry ``ready`` (it was there), ``filled`` (this fill wrote READY), ``handed_on``
        (out of time: the next fill goes on), ``busy`` (another fill holds it) or ``refused`` (this generation's lock
        file cannot be honoured: ``REFUSED`` says why)."""
        check_deps_entry(connection, lockfile, generation, kind)
        if abs(generation - generation_at(self.clock())) > 1:
            raise EntryRefused('the generation is not the cache\'s current one')
        if not 0 <= hand_overs <= MAX_HAND_OVERS:
            raise EntryRefused(f'a dependency fill is handed on at most {MAX_HAND_OVERS} times')
        ready = deps_ready_key(connection, lockfile, generation, kind)
        refused = f'{deps_prefix(connection, lockfile, generation, kind)}{REFUSED}'
        if self.store.stat(ready) is not None:
            return 'ready'
        if self.store.stat(refused) is not None:
            return 'refused'
        holder, now = self.holder(), self.clock()
        claim = deps_claim_key(connection, lockfile, generation, kind)
        if self.claims.take(claim, holder, now) is not None:
            return 'busy'
        deadline = now + self.deadline_seconds if ends_by is None else min(now + self.deadline_seconds, ends_by)
        run = _Run(connection, lockfile, generation, kind, deadline)
        held_for = 0.0
        try:
            return self._fill_claimed(run, hand_overs, lambda: self.claims.release(claim, holder, self.clock()))
        except CacheFailed:
            held_for = FAILED_HOLD_SECONDS
            raise
        finally:
            if not run.released:
                try:
                    self.claims.release(claim, holder, self.clock() + held_for)
                except Exception:   # (its lease ends on its own)
                    logger.exception('engineering cache: a claim could not be released',
                                     extra={'connection': connection})

    def _fill_claimed(self, run: _Run, hand_overs: int, release: Callable[[], None]) -> str:
        """The fill once its claim is held: the entry refused (``REFUSED`` written), handed on (``release`` frees the
        claim first: the next fill takes it as it starts), or READY written."""
        prefix = deps_prefix(run.connection, run.lockfile, run.generation, run.kind)
        try:
            files = self._gather(run)
            if files is not None:
                check_deps_size(files)
        except EntryRefused as refusal:
            self.store.put_bytes(f'{prefix}{REFUSED}', str(refusal)[:1000].encode(), 'text/plain; charset=utf-8')
            logger.warning('engineering cache: a dependency entry refused',
                           extra={'connection': run.connection, 'kind': run.kind, 'reason': str(refusal)[:300]})
            return 'refused'
        if files is None:
            if hand_overs >= MAX_HAND_OVERS:
                raise CacheFailed(f'the dependency fill did not finish in {MAX_HAND_OVERS + 1} invocations')
            release()
            run.released = True
            self.hand_on(deps_event(run.connection, run.lockfile, run.generation, run.kind, hand_overs + 1))
            return 'handed_on'
        body = deps_manifest(run.connection, run.lockfile, run.generation, run.kind, files, self.clock())
        created = self.store.put_bytes(deps_ready_key(run.connection, run.lockfile, run.generation, run.kind), body,
                                       'application/json')
        return 'filled' if created else 'ready'

    def _gather(self, run: _Run) -> list[EntryFile] | None:
        """Every file of the entry, stored; None when the fill ran out of its time first."""
        body = self.store.read(deps_lockfile_key(run.connection, run.lockfile, run.generation, run.kind),
                               MAX_LOCKFILE_BYTES)
        if body is None:
            raise EntryRefused('the lock file was not stashed beside its entry (LOCKFILE)')
        if hashlib.sha256(body).hexdigest() != run.lockfile:
            raise EntryRefused('the stashed lock file is not the one its hash names')
        wanted = lockfiles.parse(run.kind, body)
        wheels = self._map(lambda pin: self._wheels(run, pin), wanted.pins, run)
        if any(found is None for found in wheels):
            return None
        artifacts = [*wanted.artifacts, *(artifact for found in wheels if found for artifact in found)]
        files = [*self._map(lambda crate: self._index(run, crate), wanted.indexes, run),
                 *self._map(lambda artifact: self._artifact(run, artifact), artifacts, run)]
        kept = [entry for entry in files if entry is not None]
        return kept if len(kept) == len(files) else None

    def _map[T, R](self, work: Callable[[T], R], items: Sequence[T], run: _Run) -> list[R]:
        """``work`` on each item, ``downloads`` at once; a worker that fails stops the others' next starts."""
        def guarded(item: T) -> R:
            try:
                done = work(item)
            except Exception:
                run.stopped = True
                raise
            return done
        return ordered_map(guarded, items, max_workers=self.downloads)

    def _late(self, run: _Run) -> bool:
        return run.stopped or self.clock() >= run.deadline - LATE_MARGIN_SECONDS

    def _read(self, run: _Run, url: str) -> bytes | None:
        """A metadata answer, None past the deadline."""
        if self._late(run):
            return None
        sink = io.BytesIO()
        try:
            self.fetcher.download(url, sink, limit=MAX_METADATA_BYTES, deadline=run.deadline)
        except DeadlinePassed:
            return None
        except RegistryBusy as busy:
            raise CacheFailed(str(busy)) from None
        return sink.getvalue()

    def _wheels(self, run: _Run, pin: Pin) -> list[Artifact] | None:
        """The wheels of a pinned requirement, from PyPI's file list of its version; None past the deadline."""
        body = self._read(run, pin.metadata_url)
        if body is None:
            return None
        try:
            metadata = json.loads(body)
        except ValueError:
            raise CacheFailed('PyPI answered a file list that is not JSON') from None
        return lockfiles.wheels_of(pin, metadata)

    def _index(self, run: _Run, crate: CrateIndex) -> EntryFile | None:
        """A crate's index file in the local registry, made from the sparse index's (or kept from an earlier fill)."""
        key = run.key(crate.path)
        found = self.store.stat(key)
        if found is None:
            raw = self._read(run, crate.url)
            if raw is None:
                return None
            body = lockfiles.index_lines(crate, raw)
            self.store.put_bytes(key, body)
            found = EntryFile(key, len(body), hashlib.sha256(body).hexdigest())
        run.count(found.size)
        return EntryFile(crate.path, found.size, found.sha256)

    def _artifact(self, run: _Run, artifact: Artifact) -> EntryFile | None:
        """An artifact downloaded, checked against its pinned hash and stored (or kept from an earlier fill)."""
        key = run.key(artifact.path)
        found = self.store.stat(key)
        if found is not None:
            run.count(found.size)
            return EntryFile(artifact.path, found.size, found.sha256)
        if self._late(run):
            return None
        handle, path = tempfile.mkstemp(prefix='voc-deps-', dir=self.scratch)
        try:
            try:
                with os.fdopen(handle, 'wb') as sink:
                    digests = self.fetcher.download(artifact.url, sink, limit=MAX_ARTIFACT_BYTES, deadline=run.deadline)
            except DeadlinePassed:
                return None
            except RegistryBusy as busy:
                raise CacheFailed(str(busy)) from None
            if (artifact.sha256 and digests.sha256 != artifact.sha256) \
                    or (artifact.sha512 and digests.sha512 != artifact.sha512):
                raise EntryRefused(f'an artifact\'s bytes are not the hash its lock file pins ({artifact.path[:120]})')
            run.count(digests.size)
            self.store.put_file(key, path, digests.sha256)
            return EntryFile(artifact.path, digests.size, digests.sha256)
        finally:
            with contextlib.suppress(OSError):
                os.unlink(path)


@cache
def _filler() -> DepsFiller:
    """The dependency filler on this container's clients, built once: the registries, the raw bucket,
    voc-engineering's claim rows, and this function for its hand-on."""
    import boto3

    from engineering.connectors.handler import TABLE_ENV

    return DepsFiller(fetcher=HttpsFetcher(), store=S3DepsStore(boto3.client('s3'), os.environ[RAW_BUCKET_ENV]),
                      claims=TableFillClaims(boto3.client('dynamodb'), os.environ[TABLE_ENV]), hand_on=hand_on())


@cache
def hand_on() -> LambdaHandOn:
    """This function, invoked asynchronously (Lambda names it in ``AWS_LAMBDA_FUNCTION_NAME``), built once a container."""
    import boto3

    return LambdaHandOn(boto3.client('lambda'), os.environ[FUNCTION_NAME_ENV])


def _whole(value: object, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise EntryRefused(f'the {name} is a whole number')
    return value


def handle(event: Mapping[str, Any], context: object) -> dict[str, Any]:
    """A dependency fill's event (``cache.lambda_handler`` routes ``mode: deps`` here): the fill's status. A lock file
    refused is answered and logged (``refused``); an event off its shape raises ``EntryRefused``, a failure
    ``CacheFailed``."""
    connection, lockfile, kind = (str(event.get(name, ''))[:128] for name in ('connection', 'lockfile', 'kind'))
    generation = _whole(event.get('generation'), 'generation')
    hand_overs = _whole(event.get('hand_overs', 0), 'hand-over count')
    started = time.monotonic()
    filler = _filler()
    try:
        status = filler.fill(connection, lockfile, generation, kind, hand_overs=hand_overs,
                             ends_by=invocation_ends_by(context, filler.clock()))
    except (EntryRefused, CacheFailed) as error:
        logger.warning('engineering cache: no dependency entry',
                       extra={'connection': connection[:64], 'kind': kind[:16], 'error_type': type(error).__name__})
        raise
    logger.info('engineering cache: dependencies', extra={
        'connection': connection, 'kind': kind, 'generation': generation, 'hand_overs': hand_overs,
        'status': status, 'seconds': round(time.monotonic() - started, 1)})
    return {'connection': connection, 'lockfile': lockfile, 'generation': generation, 'kind': kind, 'status': status}
