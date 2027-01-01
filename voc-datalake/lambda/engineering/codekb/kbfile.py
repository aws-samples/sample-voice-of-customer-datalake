"""The opening of a ``voc-kb/1`` file: the checks a KB passes before ``query.Reader`` reads a row of it.

A KB is built from untrusted code, so its file is untrusted too. ``open_kb`` accepts it only when:
- it is a regular file within ``limits.MAX_DB_BYTES``, whose SQLite header says page size 4096, this schema's
  ``user_version`` and ``application_id``, and a page count that matches its size (a truncated file is refused);
- opened read-only and immutable (``mode=ro&immutable=1``), with ``trusted_schema`` off, ``query_only`` on and
  extension loading off, its ``sqlite_schema`` is ``schema.py``'s exactly (no extra trigger, view or index) and
  ``quick_check`` passes;
- an authorizer then allows only reads: no ATTACH, no write, no pragma but the reader's own.
"""
from __future__ import annotations

import sqlite3
import struct
import urllib.parse
from pathlib import Path
from typing import Any

from engineering.codekb import limits, schema

_HEADER = b'SQLite format 3\x00'
_ALLOWED = {sqlite3.SQLITE_READ, sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION, getattr(sqlite3, 'SQLITE_RECURSIVE', 33)}


class KbError(ValueError):
    """A file that is not a KB this reader accepts, or a question it does not answer."""


def _header_problems(path: Path) -> list[str]:
    try:
        info = path.lstat()
    except OSError:
        return ['not readable']
    if not path.is_file() or path.is_symlink():
        return ['not a regular file']
    if info.st_size < 100 or info.st_size > limits.MAX_DB_BYTES:
        return [f'size {info.st_size} out of bounds']
    with path.open('rb') as handle:
        head = handle.read(100)
    if head[:16] != _HEADER:
        return ['not an SQLite file']
    page_size = struct.unpack('>H', head[16:18])[0]
    pages = struct.unpack('>I', head[28:32])[0]
    user_version = struct.unpack('>I', head[60:64])[0]
    application_id = struct.unpack('>I', head[68:72])[0]
    problems = []
    if page_size != schema.PAGE_SIZE:
        problems.append(f'page size {page_size}')
    if application_id != schema.APPLICATION_ID:
        problems.append(f'application_id {application_id:#x}')
    if user_version != schema.USER_VERSION:
        problems.append(f'user_version {user_version}')
    if pages * page_size != info.st_size:
        problems.append('truncated or padded (page count and size differ)')
    return problems


#: The one pragma a read runs once the file is checked: FTS5 reads ``data_version`` itself on each query.
_READ_PRAGMAS = frozenset({'data_version'})


def _authorizer(action: int, first: str | None = None, second: str | None = None, *_rest: Any) -> int:
    if action in _ALLOWED or (action == sqlite3.SQLITE_PRAGMA and first in _READ_PRAGMAS and second is None):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def open_kb(path: Path) -> sqlite3.Connection:
    """``path`` opened for reading, or ``KbError`` naming why it is refused."""
    problems = _header_problems(path)
    if problems:
        raise KbError('; '.join(problems))
    uri = f'file:{urllib.parse.quote(str(path.resolve()))}?mode=ro&immutable=1'
    conn = sqlite3.connect(uri, uri=True, isolation_level=None, check_same_thread=False)
    try:
        problem = _opened_problem(conn)
    except sqlite3.DatabaseError as error:
        problem = f'not readable: {type(error).__name__}'
    if problem:
        conn.close()
        raise KbError(problem)
    conn.set_authorizer(_authorizer)
    return conn


def _opened_problem(conn: sqlite3.Connection) -> str:
    """Why an opened file is not a KB this reader accepts ('' when it is)."""
    if hasattr(conn, 'enable_load_extension'):
        conn.enable_load_extension(False)
    conn.execute('PRAGMA trusted_schema = OFF')
    conn.execute('PRAGMA query_only = 1')
    problems = schema.schema_problems(conn)
    if problems:
        return 'schema differs: ' + '; '.join(problems[:5])
    if conn.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
        return 'quick_check failed'
    return ''
