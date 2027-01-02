"""A mapper's listing of its package (8.00.00, runtime/listing.py and harness/listing_tools.py): every plain file of
the package with its size and its lines, never a link or ``.git``, bounded and said so; read back strictly; written
once a session beside the first notes, and never in the way of the notes."""
from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from engineering.runtime import listing
from engineering.runtime.harness.listing_tools import listing_key, write_listing
from engineering.runtime.listing import LISTING_FILE, Listing, list_package, listing_body, read_listing

NOTES_KEY = ('ws/default/runs/01JD0000000000000000000000/mapper-1/commits/' + 'a' * 40
             + '/packages=2Fweb/attempt-1/s1.jsonl')


def _tree(root: Path) -> None:
    (root / 'packages' / 'web' / 'src').mkdir(parents=True)
    (root / 'packages' / 'web' / 'src' / 'app.ts').write_text('a\nb\nc\n')
    (root / 'packages' / 'web' / 'README.md').write_text('one line')
    (root / 'packages' / 'api').mkdir()
    (root / 'packages' / 'api' / 'server.ts').write_text('x\n')
    (root / 'packages' / 'web' / '.git').mkdir()
    (root / 'packages' / 'web' / '.git' / 'HEAD').write_text('ref\n')
    os.symlink(root / 'packages' / 'api' / 'server.ts', root / 'packages' / 'web' / 'linked.ts')


def test_the_listing_names_the_packages_plain_files_with_their_lines(tmp_path: Path) -> None:
    _tree(tmp_path)
    found = list_package(str(tmp_path), 'packages/web')
    assert found == Listing(files={'packages/web/README.md': (8, 1), 'packages/web/src/app.ts': (6, 3)},
                            complete=True)   # (no link, no .git, nothing of another package)
    root = list_package(str(tmp_path), '.')
    assert set(root.files) == {'packages/web/README.md', 'packages/web/src/app.ts', 'packages/api/server.ts'}


def test_the_listing_is_cut_at_its_bounds_and_says_so(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _tree(tmp_path)
    monkeypatch.setattr(listing, 'MAX_LISTED_FILES', 1)
    assert list_package(str(tmp_path), 'packages/web').complete is False
    monkeypatch.setattr(listing, 'MAX_LISTED_FILES', 10)
    monkeypatch.setattr(listing, 'MAX_COUNTED_BYTES', 7)
    counted = list_package(str(tmp_path), 'packages/web')
    assert counted.complete is True
    assert counted.files['packages/web/README.md'] == (8, None)   # (past the bytes in all: listed, not counted)


def test_a_package_path_outside_the_checkout_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='not a package path'):
        list_package(str(tmp_path), '../elsewhere')


@pytest.mark.parametrize('package', ['pkg', 'pkg/inner', 'deep/via/inner'])
def test_a_package_reached_through_a_link_is_refused(tmp_path: Path, package: str) -> None:
    """(8.00.00 review, engineering-14) A repository's ``pkg -> <outside>`` (the package or a component of its path)
    never has the walk list files outside the checkout as the package's."""
    outside = tmp_path / 'outside'
    (outside / 'inner').mkdir(parents=True)
    (outside / 'inner' / 'secret.txt').write_text('sandbox file\n')
    root = tmp_path / 'checkout'
    (root / 'deep').mkdir(parents=True)
    os.symlink(outside, root / 'pkg')
    os.symlink(outside, root / 'deep' / 'via')
    with pytest.raises(ValueError, match='not a package path'):
        list_package(str(root), package)


def test_a_listing_reads_back_as_it_was_written_and_nothing_else_does() -> None:
    written = Listing(files={'packages/web/a.ts': (10, 2), 'packages/web/b.png': (99, None)}, complete=False)
    assert read_listing(listing_body(written)) == written
    for body in (b'not json', b'[]', b'{"schema": "voc-listing/1", "complete": true}',
                 b'{"schema": "voc-listing/1", "complete": "yes", "files": []}',
                 b'{"schema": "voc-listing/1", "complete": true, "files": [["a b.ts", 1, 1]]}',
                 b'{"schema": "voc-listing/1", "complete": true, "files": [["a.ts", -1, 1]]}',
                 b'{"schema": "voc-listing/1", "complete": true, "files": [["a.ts", 1, true]]}',
                 b'{"schema": "voc-listing/1", "complete": true, "files": [["a.ts", 1, 1], ["a.ts", 2, 2]]}'):
        assert read_listing(body) is None, body


def _context(root: Path) -> Any:
    """The harness context write_listing reads: its checkout, its recorded keys, its progress."""
    said: list[str] = []
    return SimpleNamespace(workspace=SimpleNamespace(root=str(root)), result_keys=[], progress=said.append, said=said)


def test_the_listing_is_written_once_beside_the_first_notes(tmp_path: Path) -> None:
    _tree(tmp_path)
    context = _context(tmp_path)
    written: dict[str, bytes] = {}

    def record(key: str, body: bytes, _what: str) -> None:
        written[key] = body
        context.result_keys.append(key)

    write_listing(context, 'packages/web', NOTES_KEY, record)
    write_listing(context, 'packages/web', NOTES_KEY, record)   # (a second shard's notes: recorded already)
    key = listing_key(NOTES_KEY)
    assert key == NOTES_KEY.rsplit('/', 1)[0] + '/' + LISTING_FILE
    assert list(written) == [key]
    found = read_listing(written[key])
    assert found is not None
    assert set(found.files) == {'packages/web/README.md', 'packages/web/src/app.ts'}


def test_a_listing_that_cannot_be_written_never_fails_the_notes(tmp_path: Path) -> None:
    _tree(tmp_path)
    context = _context(tmp_path)

    def record(_key: str, _body: bytes, _what: str) -> None:
        raise OSError('the bucket refused it')

    write_listing(context, 'packages/web', NOTES_KEY, record)   # (never raises)
    assert context.said == ['no listing of the package written (OSError)']
    assert context.result_keys == []


def test_no_step_assertion_reads_a_mappers_listing() -> None:
    # (the board's role has no grant on it: the run's end alone reads it, flow/assertion_record.py skips it)
    from engineering.board.model import Task
    from engineering.flow.assertion_record import recorded
    notes, listed = NOTES_KEY, listing_key(NOTES_KEY)
    task = Task(task_id='t-1', role='mapper', state='done', title='map', spec='', spec_hash='', depth=0, priority=0,
                attempt=1, result_keys=(notes, listed), flow_step='map')
    asked: list[str] = []

    def read(key: str, _limit: int) -> bytes:
        asked.append(key)
        return b''

    recorded('map', [task], read, [], issue=None, pr_setting='')
    assert asked == [notes]
