"""The gate runner's reader of the dependency caches (8.00.00, runtime/harness/deps_cache.py): a lock file of the
checkout to its usable entry's store in the session's read-only cache mount, by the sha256 of its bytes."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from engineering.connectors.cache_layout import deps_manifest
from engineering.runtime.harness.deps_cache import entry_reader, usable_store

NOW = 1_800_000_000.0
DAY = 86_400
LOCK = b'{"lockfileVersion": 3, "packages": {}}'
DIGEST = hashlib.sha256(LOCK).hexdigest()


def _entry(mount: Path, generation: int, written_at: float, kind: str = 'npm', digest: str = DIGEST) -> Path:
    entry = mount / 'deps' / digest / f'g{generation}'
    (entry / 'store').mkdir(parents=True)
    (entry / 'READY').write_bytes(deps_manifest('conn-1', digest, generation, kind, [], written_at))
    return entry


def _checkout(tmp_path: Path, name: str = 'package-lock.json', body: bytes = LOCK) -> Path:
    root = tmp_path / 'repo'
    target = root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)
    return root


def test_a_lock_file_reads_the_newest_usable_generation_of_its_hash(tmp_path: Path) -> None:
    mount = tmp_path / 'mount'
    _entry(mount, 1487, NOW - 20 * DAY)
    newest = _entry(mount, 1488, NOW - DAY)
    read = entry_reader(_checkout(tmp_path), str(mount), clock=lambda: NOW)
    assert read('package-lock.json') == str(newest / 'store')


def test_an_entry_past_its_usable_time_or_of_another_kind_is_passed_over(tmp_path: Path) -> None:
    mount = tmp_path / 'mount'
    older = _entry(mount, 1486, NOW - 10 * DAY)
    _entry(mount, 1487, NOW - 30 * DAY)
    _entry(mount, 1488, NOW, kind='cargo')
    assert usable_store(mount, DIGEST, 'npm', NOW) == str(older / 'store')
    assert usable_store(mount, DIGEST, 'npm', NOW + 20 * DAY) is None


def test_a_lock_file_changed_by_the_task_has_another_hash_and_no_entry(tmp_path: Path) -> None:
    mount = tmp_path / 'mount'
    _entry(mount, 1488, NOW)
    root = _checkout(tmp_path, body=LOCK + b'\n')
    assert entry_reader(root, str(mount), clock=lambda: NOW)('package-lock.json') is None


def test_no_mount_no_lock_file_or_a_file_that_is_not_one_answers_none(tmp_path: Path) -> None:
    root = _checkout(tmp_path)
    (root / 'package.json').write_text('{}')
    assert entry_reader(root, str(tmp_path / 'absent'), clock=lambda: NOW)('package-lock.json') is None
    mount = tmp_path / 'mount'
    _entry(mount, 1488, NOW)
    read = entry_reader(root, str(mount), clock=lambda: NOW)
    assert read('package.json') is None
    assert read('web/package-lock.json') is None


def test_a_lock_file_that_is_a_link_out_of_the_checkout_is_never_read(tmp_path: Path) -> None:
    mount = tmp_path / 'mount'
    _entry(mount, 1488, NOW)
    outside = tmp_path / 'outside.json'
    outside.write_bytes(LOCK)
    root = tmp_path / 'repo'
    root.mkdir()
    os.symlink(outside, root / 'package-lock.json')
    assert entry_reader(root, str(mount), clock=lambda: NOW)('package-lock.json') is None


def test_a_ready_that_does_not_read_is_no_entry(tmp_path: Path) -> None:
    mount = tmp_path / 'mount'
    entry = _entry(mount, 1488, NOW)
    (entry / 'READY').write_bytes(b'not json')
    assert usable_store(mount, DIGEST, 'npm', NOW) is None
