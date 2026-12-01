"""Fixture repositories for the indexer's tests: JSON manifests (``repos/<name>.json``) written into ``tmp_path``.

A manifest is ``{"files": {path: text}}`` (``"modes": {path: "120000"}`` for a link or a submodule). Nothing under
``lambda/`` is a real test file of the fixture's (pytest would collect it), so the repositories exist only as data.
The listing is git's form (mode, blob sha, path), the blob sha computed as git does, so no git runs in the tests.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import time
from collections.abc import Mapping
from pathlib import Path

from engineering.codekb.index import build as builder
from engineering.codekb.index.files import Entry

REPOS = Path(__file__).resolve().parent / 'repos'


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b'blob %d\0' % len(data) + data, usedforsecurity=False).hexdigest()


def manifest(name: str) -> dict:
    return json.loads((REPOS / f'{name}.json').read_text())


def materialise(root: Path, files: Mapping[str, str | bytes], modes: Mapping[str, str] | None = None) -> list[Entry]:
    entries = []
    for path, text in sorted(files.items()):
        data = text if isinstance(text, bytes) else text.encode()
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        entries.append(Entry(path, (modes or {}).get(path, '100644'), blob_sha(data)))
    return entries


def checkout(root: Path, files: Mapping[str, str | bytes]) -> Path:
    """``files`` written under ``root`` as a git work tree with everything staged: what kb.py and the eval index."""
    materialise(root, files)
    # A test fixture: a fixed git command on the test's own temp folder, as test_*.py files may (ruff's per-file rule).
    subprocess.run(['git', 'init', '-q', str(root)], check=True)  # noqa: S603, S607
    subprocess.run(['git', '-C', str(root), 'add', '-A'], check=True)  # noqa: S603, S607
    return root


def build(tmp_path: Path, files: Mapping[str, str | bytes], *, name: str = 'kb.sqlite', workers: int = 1,
          modes: Mapping[str, str] | None = None, marked: dict[str, set[str]] | None = None,
          **options) -> tuple[Path, dict]:
    root = tmp_path / 'repo'
    entries = materialise(root, files, modes)
    out = tmp_path / name
    source = builder.Source(connection='c1', branch='main', commit='a' * 40, built_at=1_700_000_000)
    summary = builder.build(root, out, source, workers=workers, entries=entries, marked=marked or {}, **options)
    return out, summary


def build_named(tmp_path: Path, repo: str, **options) -> tuple[Path, dict]:
    data = manifest(repo)
    return build(tmp_path, data['files'], modes=data.get('modes'), **options)


def rows(path: Path, sql: str, *args) -> list[tuple]:
    conn = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
    try:
        return conn.execute(sql, args).fetchall()
    finally:
        conn.close()


def dump_digest(path: Path) -> str:
    """sha256 of every table's rows, sorted, ``meta.built_at`` and ``meta.seconds`` aside: two builds of one commit
    give one digest."""
    digest = hashlib.sha256()
    tables = ('meta', 'packages', 'modules', 'files', 'symbols', 'imports', 'calls', 'tests', 'module_edges',
              'overview')
    for table in tables:
        where = " WHERE key NOT IN ('built_at', 'seconds')" if table == 'meta' else ''
        for line in sorted(repr(row) for row in rows(path, f'SELECT * FROM {table}{where}')):   # noqa: S608
            digest.update(line.encode())
    for line in sorted(repr(row) for row in rows(path, 'SELECT kind, ref, name, words, path, doc FROM search')):
        digest.update(line.encode())
    return digest.hexdigest()


class FakeClock:
    """A monotonic clock that moves ``step`` seconds each time it is read."""

    def __init__(self, step: float) -> None:
        self.now = time.monotonic()
        self.step = step

    def __call__(self) -> float:
        self.now += self.step
        return self.now
