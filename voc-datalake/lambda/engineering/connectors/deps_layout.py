"""The dependency caches' layout, shared by their filler and their one reader (docs/autonomous-engineering.md, "The
dependency caches").

One immutable entry per (scope, connection, lockfile hash, generation), beside the connection's checkouts in the raw
bucket (``<P>`` = ``engineering/cache/<scope>/<connection>``, ``cache_layout.connection_prefix``)::

    <P>/deps/<lockfile hash>/g<N>/LOCKFILE   the lock file's bytes, as the commit holds them
    <P>/deps/<lockfile hash>/g<N>/store/...  its artifacts, laid out for the offline install
    <P>/deps/<lockfile hash>/g<N>/READY      its manifest, written last and create-only

The lockfile hash is the sha256 of the lock file's bytes, so an entry stands for exactly one lock file; ``N`` is the
checkout cache's 14-day generation (``cache_layout.generation_at``). What ``store/`` holds, per kind:

- ``npm`` (``package-lock.json``): npm's content store, ``_cacache/content-v2/sha512/<2>/<2>/<rest>``, each tarball
  under the hex of the sha512 its lock file pins (what ``npm ci --offline`` reads by integrity);
- ``pypi`` (``requirements.txt``, ``requirements-dev.txt``, every line pinned with ``--hash``): the wheels, by their
  file names (``pip install --no-index --find-links``);
- ``cargo`` (``Cargo.lock``): a Cargo local registry, ``index/<path>`` (the crates.io index lines of the locked
  versions) and ``<name>-<version>.crate``.

The reader is the gate runner's harness (``runtime/harness/deps_cache.py``), which sees the connection's prefix
read-only at ``/mnt/voc-cache``: it takes the newest generation whose READY names the lock file's hash and kind and is
still usable (``usable_until``, 28 days after it was written: the bucket's rule expires every object at 30). Nothing
here does IO, and it imports only the standard library: the agents' images ship it (Python 3.15).
"""
from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Final

#: The dependency caches' directory under a connection's prefix (beside its commits' entries, which are hex ids).
DEPS_DIR: Final = 'deps'
STORE_DIR: Final = 'store'
LOCKFILE: Final = 'LOCKFILE'
READY: Final = 'READY'
DEPS_MANIFEST_FORMAT: Final = 1
#: An entry is used for at most this long after its READY was written (the cache's rule expires it at 30 days).
USABLE_DAYS: Final = 28
TIME_FORMAT: Final = '%Y-%m-%dT%H:%M:%SZ'
#: A lock file's hash: the sha256 of its bytes, lower-case hex.
LOCKFILE_HASH_RE: Final = re.compile(r'[0-9a-f]{64}\Z')
#: The lock files the gate packs install from, by file name, and the kind of entry each makes.
LOCKFILE_KINDS: Final[dict[str, str]] = {
    'package-lock.json': 'npm',
    'requirements.txt': 'pypi',
    'requirements-dev.txt': 'pypi',
    'Cargo.lock': 'cargo',
}
KINDS: Final = frozenset(LOCKFILE_KINDS.values())
#: The largest lock file an entry is made for (a large monorepo's package-lock.json is a few MB).
MAX_LOCKFILE_BYTES: Final = 16 * 1024 * 1024
#: The most a READY manifest may be (a file list of ``MAX_DEPS_FILES``) that the reader reads.
MAX_DEPS_MANIFEST_BYTES: Final = 8 * 1024 * 1024
_DAY: Final = 86_400


def kind_of(path: str) -> str | None:
    """The entry kind of the lock file at ``path`` (by its file name), None for any other file."""
    return LOCKFILE_KINDS.get(path.rsplit('/', 1)[-1])


def entry_relative(lockfile_hash: str, generation: int) -> str:
    """``deps/<lockfile hash>/g<N>/``: an entry's place under its connection's prefix (and in the mount)."""
    return f'{DEPS_DIR}/{lockfile_hash}/g{generation}/'


def usable_until(written_at: float) -> str:
    """When an entry written at ``written_at`` (epoch seconds) stops being used: ``USABLE_DAYS`` later, in UTC."""
    return datetime.fromtimestamp(written_at + USABLE_DAYS * _DAY, UTC).strftime(TIME_FORMAT)


def ready_names(body: bytes, lockfile_hash: str, kind: str, now: float) -> bool:
    """Whether a READY ``body`` is a dependency entry's manifest of this lock file (its hash and kind) that may still be
    used at ``now``: one that does not read, or of another format, lock file or kind, is not."""
    try:
        manifest = json.loads(body)
    except ValueError:
        return False
    if not isinstance(manifest, dict) or manifest.get('format') != DEPS_MANIFEST_FORMAT:
        return False
    if manifest.get('lockfile') != lockfile_hash or manifest.get('kind') != kind:
        return False
    try:
        until = datetime.strptime(str(manifest.get('usable_until') or ''), TIME_FORMAT).replace(tzinfo=UTC)
    except ValueError:
        return False
    return now < until.timestamp()
