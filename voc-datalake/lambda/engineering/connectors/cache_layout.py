"""The checkout cache's layout and its pure rules (docs/autonomous-engineering.md, "The checkout cache").

One immutable entry per (scope, connection, commit, generation), in the raw bucket::

    engineering/cache/<scope>/<connection>/<commit>/g<N>/repo.git/...   a bare repository of that commit at depth 1
    engineering/cache/<scope>/<connection>/<commit>/g<N>/READY          its manifest, written last and create-only

``<scope>`` is the engineering scope the fill runs in (``identity.current_ws``: ``default``, or a workspace id; 8.00.00,
D8): connection ids repeat across workspaces, so no two scopes' connections of one id share an entry, a claim or a
session's mount (the session's grant is ``engineering/cache/<ws tag>/<connection tag>/*``, lib/stacks/
engineering-runtime.ts). Entries of before 8.00.00 (``engineering/cache/<connection>/…``) are never read again; the
bucket's rule expires them.

The generation ``N`` is ``floor(epoch seconds / GENERATION_SECONDS)`` (14 days), from the caller's clock: a fill writes
the current one, and a reader takes READY of generation ``N``, or of ``N - 1`` when its manifest was written under
``PREVIOUS_USABLE_DAYS`` (28) ago. The cache's lifecycle rule expires every object 30 days after it was written, so an
entry in use is always at least two days from its expiry, and none is ever rewritten: when neither is usable, a new
generation is filled beside the old one.

The repository has one ref, ``refs/heads/voc-base`` (HEAD points to it), ``uploadpack.allowFilter`` on, and its
objects in one pack; the ref stays a loose file (S3 has no empty directory, and git opens a repository only with its
``refs/``). An entry is complete only once ``READY`` exists: nobody reads one without it, so a fill redone after a
failed one may overwrite the files of the same names under ``repo.git/`` (the bucket is versioned: the old ones
become noncurrent versions, which the cache's rule expires a day later) and leave a pack of another name the
manifest does not list (the same commit's objects: harmless), never ``READY`` (``If-None-Match: *``). Each session mounts its scope's
connection prefix read-only and clones ``/mnt/voc-cache/<commit>/g<N>/repo.git`` (``runtime/checkout.py``).

The filler (``cache.py``) and the runtime's check of an entry (``runtime/checkout_cache.py``) share these rules: the
inputs' shapes, the generations, the keys, the claim's row, the size caps and the manifest. Nothing here does IO.

The dependency caches (``deps_fill.py``, layout in ``deps_layout.py``) sit beside the checkouts, one entry per
(scope, connection, lockfile hash, generation): ``engineering/cache/<scope>/<connection>/deps/<lockfile hash>/g<N>/``, its
``LOCKFILE``, its ``store/`` and its ``READY`` last; their keys, claim rows, caps and manifest are here too.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

from engineering.connectors import deps_layout
from engineering.connectors.connections import CONNECTION_ID
from engineering.connectors.deps_layout import READY
from engineering.connectors.identity import current_ws
from engineering.runtime.checkout import COMMIT_RE, GIT_DIR, check_generation
from shared.timestamps import UTC_SECOND_FORMAT

CACHE_PREFIX: Final = 'engineering/cache/'
#: The entry's bare repository, under its generation (``runtime/checkout.py`` clones ``<commit>/g<N>/repo.git``): the
#: same name as an agent's own git directory.
REPOSITORY_DIR: Final = GIT_DIR
#: One generation of the cache: an entry of the current generation is at most this old.
GENERATION_SECONDS: Final = 14 * 86_400
#: The previous generation's entry is used only while its manifest is younger than this (the lifecycle rule expires it
#: at 30 days: two days to spare).
PREVIOUS_USABLE_DAYS: Final = 28
#: The entry's one ref; HEAD points to it.
BASE_REF: Final = 'refs/heads/voc-base'
MANIFEST_FORMAT: Final = 2
WRITTEN_AT_FORMAT: Final = UTC_SECOND_FORMAT
#: The most an entry may hold, all its files together: a commit whose checkout is larger is refused, saying so
#: (the filler's time and its ephemeral storage are sized for it: lib/stacks/engineering-cache.ts).
MAX_ENTRY_BYTES: Final = 1024 * 1024 * 1024
#: The most files an entry may hold (a packed bare repository has a handful).
MAX_ENTRY_FILES: Final = 1000
#: The claim rows' partition per connection, beside the runs' (``WS#<ws>#RUN#<run>``) and their writes'.
CLAIM_PARTITION: Final = 'WS#{ws}#CACHE#{connection}'
CLAIM_KEY: Final = 'COMMIT#{commit}#G#{generation}'
#: The writer's refusals of the run's commit itself (cache.py ``fetch_refusal``): a Resume keeps the commit, so the
#: runtime's words after them say what else helps (runtime/handler.py ``_refusal_ending``).
NO_COMMIT: Final = ('the run\'s commit is not on the repository host (git: no such commit): push it to the '
                    'connection\'s repository, or start the run on a commit that is there')
FSCK_REJECTED: Final = ('the commit\'s objects failed git\'s integrity check (fsck) as they were fetched: someone checks '
                        'the repository (git fsck) and starts the run on a commit without the malformed object')
_MB: Final = 1024 * 1024
_DAY: Final = 86_400


class EntryRefused(ValueError):
    """A fill the cache will not make: a connection, commit or generation off its shape, an entry over a cap, a
    connection with no usable credential. The reason is a plain sentence, never a credential or a host's answer."""


@dataclass(frozen=True)
class EntryFile:
    """One file of an entry's repository: its path under ``repo.git/``, its size and its sha256."""

    path: str
    size: int
    sha256: str


def generation_at(now: float) -> int:
    """The cache's generation at ``now`` (epoch seconds)."""
    return int(now // GENERATION_SECONDS)


def check_entry(connection: str, commit: str, generation: int) -> None:
    """Refuse a connection id that is not a stored connection's shape, a commit that is not a full object id, or a
    generation that is not a small non-negative integer."""
    if not CONNECTION_ID.fullmatch(connection):
        raise EntryRefused('the connection is not a connection id (lower-case letters, digits and "-")')
    if not COMMIT_RE.match(commit):
        raise EntryRefused('the commit is not a full commit id (40 or 64 lower-case hexadecimal characters)')
    try:
        check_generation(generation)
    except ValueError as refused:
        raise EntryRefused(str(refused)) from None


def connection_prefix(connection: str) -> str:
    """``engineering/cache/<scope>/<connection>/``: the running scope's (``current_ws``) entries of ``connection``,
    what its sessions mount (``runtime/interface.py`` ``CacheMount``)."""
    if not CONNECTION_ID.fullmatch(connection):
        raise EntryRefused('the connection is not a connection id (lower-case letters, digits and "-")')
    return f'{CACHE_PREFIX}{current_ws()}/{connection}/'


def entry_prefix(connection: str, commit: str, generation: int) -> str:
    """``engineering/cache/<scope>/<connection>/<commit>/g<N>/``, after ``check_entry``."""
    check_entry(connection, commit, generation)
    return f'{connection_prefix(connection)}{commit}/g{generation}/'


def ready_key(connection: str, commit: str, generation: int) -> str:
    return f'{entry_prefix(connection, commit, generation)}{READY}'


def file_key(connection: str, commit: str, generation: int, path: str) -> str:
    """The key of ``path`` (relative to ``repo.git/``): never one that leaves the entry's repository."""
    parts = path.split('/')
    if not path or any(part in {'', '.', '..'} for part in parts) or any(ord(c) < 32 or c == '\\' for c in path):
        raise EntryRefused('a cached file is a plain path inside the repository')
    return f'{entry_prefix(connection, commit, generation)}{REPOSITORY_DIR}/{path}'


def claim_key(connection: str, commit: str, generation: int) -> dict[str, dict[str, str]]:
    """The claim row's key in voc-engineering (low-level form): one row per (connection, commit, generation)."""
    check_entry(connection, commit, generation)
    return {'pk': {'S': CLAIM_PARTITION.format(ws=current_ws(), connection=connection)},
            'sk': {'S': CLAIM_KEY.format(commit=commit, generation=generation)}}


def previous_usable(written_at: str, now: float) -> bool:
    """Whether the previous generation's entry, its manifest written at ``written_at``, may still be used at ``now``:
    under ``PREVIOUS_USABLE_DAYS`` old. A manifest whose time does not read is not used."""
    try:
        written = datetime.strptime(written_at, WRITTEN_AT_FORMAT).replace(tzinfo=UTC).timestamp()
    except ValueError:
        return False
    return now - written < PREVIOUS_USABLE_DAYS * _DAY


def check_size(files: Sequence[EntryFile], max_bytes: int = MAX_ENTRY_BYTES) -> int:
    """The entry's total size, or ``EntryRefused`` when it holds more than ``max_bytes`` or ``MAX_ENTRY_FILES``."""
    if len(files) > MAX_ENTRY_FILES:
        raise EntryRefused(f'the commit\'s repository has more than {MAX_ENTRY_FILES} files once packed')
    total = sum(entry.size for entry in files)
    if total > max_bytes:
        raise EntryRefused(f'the commit\'s repository is {-(-total // _MB)} MB, over the checkout cache\'s cap of '
                           f'{max_bytes // _MB} MB: work on a smaller repository, or raise the cap')
    return total


def manifest(connection: str, repository: str, commit: str, generation: int, files: Sequence[EntryFile],
             written_at: float) -> bytes:
    """``READY``'s body: the format, the repository (``owner/name``: the runtime launches no run of another on it), the
    commit, its generation and its ref, every file with its size and sha256, the total and when it was written (UTC).
    Sorted, so one entry always has one manifest. The files were held to the caps (``check_size``) before any was
    uploaded."""
    return _manifest({'format': MANIFEST_FORMAT, 'connection': connection, 'repository': repository, 'commit': commit,
                      'generation': generation, 'ref': BASE_REF}, REPOSITORY_DIR, files, written_at)


def _manifest(head: Mapping[str, object], directory: str, files: Iterable[EntryFile], written_at: float) -> bytes:
    """A ``READY`` body: ``head``, every file (under ``directory``, by path) with its size and sha256, the total and
    when it was written (UTC); sorted keys and no spaces, so one entry always has one manifest."""
    listed = sorted(files, key=lambda entry: entry.path)
    return json.dumps({
        **head,
        'files': [{'path': f'{directory}/{entry.path}', 'size': entry.size, 'sha256': entry.sha256}
                  for entry in listed],
        'bytes': sum(entry.size for entry in listed),
        'written_at': datetime.fromtimestamp(written_at, UTC).strftime(WRITTEN_AT_FORMAT),
    }, sort_keys=True, separators=(',', ':')).encode()


# --- the dependency caches (deps_layout.py: the names the gate's reader shares) -------------------------------------

#: The most files one dependency entry may hold, their bytes all together, and one artifact's (a larger one, say an
#: accelerator library's wheel, refuses the entry: the gate then installs online, as without a cache). The filler
#: downloads at most ``deps_fill.DOWNLOADS`` at once into the function's 3 GB of scratch, so one each is bounded.
MAX_DEPS_FILES: Final = 20_000
MAX_DEPS_BYTES: Final = 2 * 1024 * _MB
MAX_ARTIFACT_BYTES: Final = 256 * _MB
#: A dependency fill's claim row, in the connection's claim partition beside its checkouts'.
DEPS_CLAIM_KEY: Final = 'DEPS#{lockfile}#G#{generation}'
#: A path under an entry's ``store/``: plain segments of these characters (no ``..``, no ``/`` at either end).
_STORE_PATH_RE: Final = re.compile(r'[A-Za-z0-9_+-][A-Za-z0-9._+-]*(?:/[A-Za-z0-9_+-][A-Za-z0-9._+-]*)*\Z')


def check_deps_entry(connection: str, lockfile_hash: str, generation: int, kind: str) -> None:
    """Refuse a connection id off a stored connection's shape, a lockfile hash that is not a sha256, a generation off
    its shape or a kind the caches do not make."""
    if not CONNECTION_ID.fullmatch(connection):
        raise EntryRefused('the connection is not a connection id (lower-case letters, digits and "-")')
    if not deps_layout.LOCKFILE_HASH_RE.match(lockfile_hash):
        raise EntryRefused('the lockfile hash is not a sha256 (64 lower-case hexadecimal characters)')
    if kind not in deps_layout.KINDS:
        raise EntryRefused(f'a dependency cache is one of {sorted(deps_layout.KINDS)}')
    try:
        check_generation(generation)
    except ValueError as refused:
        raise EntryRefused(str(refused)) from None


def deps_prefix(connection: str, lockfile_hash: str, generation: int, kind: str) -> str:
    """``engineering/cache/<scope>/<connection>/deps/<lockfile hash>/g<N>/``, after ``check_deps_entry``."""
    check_deps_entry(connection, lockfile_hash, generation, kind)
    return f'{connection_prefix(connection)}{deps_layout.entry_relative(lockfile_hash, generation)}'


def deps_ready_key(connection: str, lockfile_hash: str, generation: int, kind: str) -> str:
    return f'{deps_prefix(connection, lockfile_hash, generation, kind)}{deps_layout.READY}'


def deps_lockfile_key(connection: str, lockfile_hash: str, generation: int, kind: str) -> str:
    return f'{deps_prefix(connection, lockfile_hash, generation, kind)}{deps_layout.LOCKFILE}'


def deps_store_key(connection: str, lockfile_hash: str, generation: int, kind: str, path: str) -> str:
    """The key of ``path`` under the entry's ``store/``: never one that leaves it."""
    if not _STORE_PATH_RE.match(path):
        raise EntryRefused('a cached artifact is a plain path inside the entry\'s store')
    return f'{deps_prefix(connection, lockfile_hash, generation, kind)}{deps_layout.STORE_DIR}/{path}'


def deps_claim_key(connection: str, lockfile_hash: str, generation: int, kind: str) -> dict[str, dict[str, str]]:
    """A dependency fill's claim row (low-level form): one per (connection, lockfile hash, generation)."""
    check_deps_entry(connection, lockfile_hash, generation, kind)
    return {'pk': {'S': CLAIM_PARTITION.format(ws=current_ws(), connection=connection)},
            'sk': {'S': DEPS_CLAIM_KEY.format(lockfile=lockfile_hash, generation=generation)}}


def check_deps_size(files: Sequence[EntryFile]) -> int:
    """The entry's total size, or ``EntryRefused`` past ``MAX_DEPS_FILES`` or ``MAX_DEPS_BYTES``."""
    if len(files) > MAX_DEPS_FILES:
        raise EntryRefused(f'the lock file names more than {MAX_DEPS_FILES} artifacts')
    total = sum(entry.size for entry in files)
    if total > MAX_DEPS_BYTES:
        raise EntryRefused(f'the lock file\'s artifacts are {-(-total // _MB)} MB, over the dependency cache\'s cap '
                           f'of {MAX_DEPS_BYTES // _MB} MB')
    return total


def deps_manifest(connection: str, lockfile_hash: str, generation: int, kind: str, files: Sequence[EntryFile],
                  written_at: float) -> bytes:
    """A dependency entry's ``READY``: the format, the connection, the lock file's hash and kind, the generation,
    every artifact under ``store/`` with its size and sha256, the total, when it was written and until when it is
    used (``deps_layout.usable_until``). Sorted, so one entry always has one manifest."""
    check_deps_entry(connection, lockfile_hash, generation, kind)
    return _manifest({'format': deps_layout.DEPS_MANIFEST_FORMAT, 'connection': connection, 'lockfile': lockfile_hash,
                      'kind': kind, 'generation': generation, 'usable_until': deps_layout.usable_until(written_at)},
                     deps_layout.STORE_DIR, files, written_at)
