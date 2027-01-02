"""A mapper's listing of its package at the run's commit (8.00.00, ``voc-listing/1``): what an Understand run's end
checks the kept citations against.

The run's end (runtime/understand_end.py) has no checkout: it drafts each package's pack from its mappers' notes on
the latest approved version, and a claim kept from that version (its people's edits included) cites the commit that
version was built from. The mapper's harness has the checkout, so the first time its session writes notes
(``write_notes``, runtime/harness/role_tools.py and listing_tools.py) it also writes this listing beside the shard's
notes, ``listing.json`` under the same ``<package>/attempt-<n>/``, recorded on its task like any output: every
regular file of the package (never a link, a ``.git`` entry or a file with more than one link, and only a path a
citation can name, ``outputs.is_cited_path``), its size and its line count as the mapper numbers lines
(``outputs.lines_of``). At most ``MAX_LISTED_FILES`` files, and ``MAX_COUNTED_BYTES`` read in all: past the files the
listing says it is not ``complete`` (a path it does not name is then not known gone), and a file past the bytes, or
over ``MAX_COUNTED_FILE_BYTES``, has no line count (its lines are not known).

The end reads it back strictly (``read_listing``: what a session wrote is data, never trusted as code) and hands it to
``knowledge/understand.py`` ``citation_check``, so a kept ``path:line`` whose file the package no longer holds, or
whose line is past the file's end, is marked stale on the draft for its approver.

Pure: the standard library and ``outputs`` only, so the agents' images ship it beside the harness.
"""
from __future__ import annotations

import json
import os
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final

from engineering.runtime.outputs import is_cited_path, lines_of

LISTING_SCHEMA: Final = 'voc-listing/1'
#: The listing's object name, beside the shard's notes (``<shard>.jsonl``, so never one of them).
LISTING_FILE: Final = 'listing.json'
MAX_LISTED_FILES: Final = 5_000
MAX_COUNTED_FILE_BYTES: Final = 2 * 1024 * 1024
MAX_COUNTED_BYTES: Final = 32 * 1024 * 1024
#: The largest listing the end reads (``MAX_LISTED_FILES`` paths of at most 300 characters, their numbers).
MAX_LISTING_BYTES: Final = 2 * 1024 * 1024
MAX_LINE_COUNT: Final = 10**9
#: The largest size a listed row may name (S3's own object bound is far below it).
MAX_FILE_SIZE: Final = 2**63
GIT_NAME: Final = '.git'


@dataclass(frozen=True)
class Listing:
    """The package's files: path -> (size in bytes, line count or None when not counted), and whether that is all."""

    files: Mapping[str, tuple[int, int | None]]
    complete: bool


def _line_count(path: str, size: int) -> int | None:
    """``path``'s lines as the mapper numbers them, None when it cannot be read as a plain file of one link."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        with os.fdopen(fd, 'rb') as stream:
            held = os.fstat(stream.fileno())
            if not stat.S_ISREG(held.st_mode) or held.st_nlink > 1:
                return None
            data = stream.read(size + 1)
    except OSError:
        return None
    if len(data) > size:
        return None   # (it grew since the look: not the file the listing names)
    return len(lines_of(data.decode('utf-8', errors='replace')))


def _base(root: str, package: str) -> str:
    """The package's directory under the checkout's ``root`` (the root itself for ``.``), refused when a component of
    it is a link (8.00.00 review: a repository's ``pkg -> /`` would have the walk list the sandbox's own files as the
    package's) or it resolves outside the root."""
    parts = [part for part in package.split('/') if part not in ('', '.')]
    if any(part in ('..', GIT_NAME) for part in parts):
        raise ValueError(f'{package!r} is not a package path of the checkout')
    path = root
    for part in parts:
        path = os.path.join(path, part)
        if os.path.islink(path):
            raise ValueError(f'{package!r} is not a package path of the checkout (a link)')
    real_root = os.path.realpath(root)
    real = os.path.realpath(path)
    if real != real_root and not real.startswith(real_root + os.sep):
        raise ValueError(f'{package!r} is not a package path of the checkout')
    return path


def list_package(root: str, package: str) -> Listing:
    """``package``'s files in the checkout at ``root`` (the module's doc), walked in a fixed order, never through a
    link."""
    files: dict[str, tuple[int, int | None]] = {}
    spent = 0
    complete = True
    for directory, names, file_names in os.walk(_base(root, package), followlinks=False):
        names[:] = sorted(name for name in names if name.lower() != GIT_NAME)
        for name in sorted(file_names):
            full = os.path.join(directory, name)
            try:
                held = os.lstat(full)
            except OSError:
                continue   # (gone since the walk listed it)
            relative = os.path.relpath(full, root).replace(os.sep, '/')
            if not stat.S_ISREG(held.st_mode) or held.st_nlink > 1 or not is_cited_path(relative):
                continue
            if len(files) >= MAX_LISTED_FILES:
                complete = False
                break
            size = held.st_size
            counted = size <= MAX_COUNTED_FILE_BYTES and spent + size <= MAX_COUNTED_BYTES
            spent += size if counted else 0
            files[relative] = (size, _line_count(full, size) if counted else None)
        if not complete:
            break
    return Listing(files=files, complete=complete)


def listing_body(listing: Listing) -> bytes:
    """The listing as its object holds it: ``{schema, complete, files: [[path, size, lines|null], ...]}``, sorted."""
    rows = [[path, size, lines] for path, (size, lines) in sorted(listing.files.items())]
    return json.dumps({'schema': LISTING_SCHEMA, 'complete': listing.complete, 'files': rows},
                      separators=(',', ':')).encode('utf-8')


def _whole(value: object, high: int) -> bool:
    return type(value) is int and 0 <= value <= high


def _row(raw: object) -> tuple[str, int, int | None] | None:
    if not isinstance(raw, list) or len(raw) != 3:
        return None
    path, size, lines = raw
    if not isinstance(path, str) or not is_cited_path(path) or not _whole(size, MAX_FILE_SIZE):
        return None
    if lines is not None and not _whole(lines, MAX_LINE_COUNT):
        return None
    return path, size, lines


def read_listing(body: bytes) -> Listing | None:
    """A listing read back strictly: None for anything off its shape (too large, not JSON, another schema, a row off
    its shape, a path twice, more than ``MAX_LISTED_FILES`` files)."""
    if len(body) > MAX_LISTING_BYTES:
        return None
    try:
        data = json.loads(body.decode('utf-8'))
    except (UnicodeDecodeError, ValueError):
        return None
    if not isinstance(data, dict) or set(data) != {'schema', 'complete', 'files'} or data['schema'] != LISTING_SCHEMA:
        return None
    raw_rows, complete = data['files'], data['complete']
    if not isinstance(complete, bool) or not isinstance(raw_rows, list) or len(raw_rows) > MAX_LISTED_FILES:
        return None
    files: dict[str, tuple[int, int | None]] = {}
    for raw in raw_rows:
        row = _row(raw)
        if row is None or row[0] in files:
            return None
        files[row[0]] = (row[1], row[2])
    return Listing(files=files, complete=complete)
