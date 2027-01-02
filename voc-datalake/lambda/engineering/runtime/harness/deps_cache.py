"""The dependency caches in the gate runner's session (8.00.00; docs/autonomous-engineering.md, "The dependency
caches").

The session sees its connection's cache prefix read-only at ``/mnt/voc-cache`` (``unit_runner.MOUNT_POINT``), the
dependency entries under ``deps/<lockfile hash>/g<N>/`` (``connectors/deps_layout.py``). For a lock file of the
checkout, ``entry_reader`` answers its entry's ``store/`` directory when one is usable: the sha256 of the file's bytes
as the checkout holds them (a change that edits the lock file has another, and installs online), the newest
generation whose READY names that hash and the file's kind and is not past its ``usable_until``. The gate packs'
``deps_cache`` condition asks it (``quality_gate/packs.py``), and a step's ``{deps}`` is that directory: the
dependency step then installs offline from it. No entry, or none usable: the step installs online, as before.
"""
from __future__ import annotations

import hashlib
import os
import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Final

from engineering.connectors.deps_layout import (
    DEPS_DIR,
    MAX_DEPS_MANIFEST_BYTES,
    MAX_LOCKFILE_BYTES,
    READY,
    STORE_DIR,
    kind_of,
    ready_names,
)
from engineering.runtime.unit_runner import MOUNT_POINT

#: A generation's directory name, and the most of them looked at (newest first).
_GENERATION: Final = re.compile(r'g(\d{1,6})\Z')
MAX_GENERATIONS_READ: Final = 3


def _read_bounded(path: Path, limit: int) -> bytes | None:
    """``path``'s bytes when it is a regular file (never through a link) of at most ``limit`` bytes, else None."""
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size > limit:
            return None
        with path.open('rb') as stream:
            body = stream.read(limit + 1)
    except OSError:
        return None
    return body if len(body) <= limit else None


def usable_store(mount: Path, lockfile_hash: str, kind: str, now: float) -> str | None:
    """The ``store/`` of the newest usable entry of ``lockfile_hash`` in ``mount``, None without one."""
    base = mount / DEPS_DIR / lockfile_hash
    try:
        names = os.listdir(base)
    except OSError:
        return None
    generations = sorted((int(match[1]) for name in names if (match := _GENERATION.match(name))), reverse=True)
    for generation in generations[:MAX_GENERATIONS_READ]:
        entry = base / f'g{generation}'
        body = _read_bounded(entry / READY, MAX_DEPS_MANIFEST_BYTES)
        if body is not None and ready_names(body, lockfile_hash, kind, now):
            return str(entry / STORE_DIR)
    return None


def entry_reader(root: Path, mount: str = MOUNT_POINT,
                 clock: Callable[[], float] = time.time) -> Callable[[str], str | None]:
    """``RepoView.deps_entry`` for the checkout at ``root``: a lock file's path (relative to ``root``) to its usable
    entry's ``store/`` in ``mount``, None for a file that is no lock file, is not there, or has no usable entry. Each
    path is looked up once."""
    resolved = root.resolve()
    looked: dict[str, str | None] = {}

    def entry(path: str) -> str | None:
        if path not in looked:
            looked[path] = _look(resolved, Path(mount), path, clock())
        return looked[path]

    return entry


def _look(root: Path, mount: Path, path: str, now: float) -> str | None:
    kind = kind_of(path)
    target = root / path
    if kind is None or not target.resolve().is_relative_to(root):
        return None
    body = _read_bounded(target, MAX_LOCKFILE_BYTES)
    if body is None:
        return None
    return usable_store(mount, hashlib.sha256(body).hexdigest(), kind, now)
