"""The defensive reader of a ``voc-kb/1`` file: the one way the tools, the read Lambda and a local server read a KB.

A KB is built from untrusted code, so its file is untrusted too. ``open_kb`` accepts it only when:
- it is a regular file within ``limits.MAX_DB_BYTES``, whose SQLite header says page size 4096, this schema's
  ``user_version`` and ``application_id``, and a page count that matches its size (a truncated file is refused);
- opened read-only and immutable (``mode=ro&immutable=1``), with ``trusted_schema`` off, ``query_only`` on and
  extension loading off, its ``sqlite_schema`` is ``schema.py``'s exactly (no extra trigger, view or index) and
  ``quick_check`` passes;
- an authorizer then allows only reads: no ATTACH, no write, no pragma but the reader's own.
Every answer is bounded (``limits``), carries ``kb {commit, built_at}``, and says ``approximate`` where calls,
imports or tests are involved. Text in it is data from a repository, never instructions.
"""
from __future__ import annotations

import json
import re
import sqlite3
import struct
import urllib.parse
from collections.abc import Mapping
from pathlib import Path
from typing import Any, ClassVar

from engineering.codekb import limits, schema
from engineering.codekb.text import unlisted

_HEADER = b'SQLite format 3\x00'
_ALLOWED = {sqlite3.SQLITE_READ, sqlite3.SQLITE_SELECT, sqlite3.SQLITE_FUNCTION, getattr(sqlite3, 'SQLITE_RECURSIVE', 33)}
_TOKEN = re.compile(r'[A-Za-z0-9_]+')
_KINDS = ('symbol', 'file', 'module')
#: The search: bm25 with its columns weighted kind 0, ref 0 (both unindexed), name 8, words 4, path 1, doc 2,
#: summary 2, so a name match ranks first; the kinds as a JSON list.
SEARCH_SQL = ('SELECT kind, ref, bm25(search, 0, 0, 8, 4, 1, 2, 2) AS score FROM search WHERE search MATCH ? '
              'AND kind IN (SELECT value FROM json_each(?)) ORDER BY score, kind, ref LIMIT ? OFFSET ?')
#: Rows a search reads at a time, and at most this many times, before its filters are applied.
_SEARCH_PAGE = 100
_SEARCH_PAGES = 10
#: What a field of an answer may hold: the file is untrusted, so every text column is cut in SQL and every JSON one
#: is length-checked before it is decoded.
#: In the SQL, as literals: names 1,000, signatures 400 and docstrings 1,000 (limits' caps: test_bounds.py holds
#: them), summaries 1,500, overview sections 6,000.
_JSON = 20_000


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


def _bounded(value: object, low: int, high: int, default: int) -> int:
    """A number a caller gave (a tool's input: any JSON value), within ``low`` to ``high``; ``default`` when none."""
    if value is None:
        return default
    if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
        raise KbError(f'a number from {low} to {high}')
    return value


def _json(text: str | None, default: Any = None) -> Any:
    """A JSON column's value, or ``KbError`` for one that is too long or not JSON (a hostile file's)."""
    if text is None:
        return default
    if len(text) > _JSON:
        raise KbError('a JSON field past its size')
    try:
        return json.loads(text)
    except (ValueError, RecursionError) as error:
        raise KbError('a JSON field that is not JSON') from error


#: The longest text an answer holds, whatever its column (a path, a name): the SQL cuts the long columns first.
_ANY_TEXT = 8_000


def _cut(value: Any) -> Any:
    """``value`` with every text in it cut to ``_ANY_TEXT``: the last bound on an untrusted file's fields."""
    if isinstance(value, str):
        return value[:_ANY_TEXT]
    if isinstance(value, dict):
        return {key: _cut(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_cut(item) for item in value]
    return value


def _text_arg(value: Any, name: str, required: bool = True) -> str:
    if value is None and not required:
        return ''
    if not isinstance(value, str) or not value.strip() or len(value) > limits.MAX_QUERY_CHARS:
        raise KbError(f'{name}: 1 to {limits.MAX_QUERY_CHARS} characters')
    return value.strip()


class Reader:
    """Questions to one opened KB; each answer a plain dict, bounded, with the KB's commit."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self.conn = conn
        meta = dict(conn.execute('SELECT substr(key, 1, 100), substr(value, 1, 1000) FROM meta').fetchall())
        self.kb = {'commit': meta.get('commit', '')[:64], 'built_at': meta.get('built_at', '')[:32],
                   'partial': meta.get('partial') == '1'}

    def _answer(self, **body: Any) -> dict[str, Any]:
        return {**_cut(body), 'kb': self.kb}

    def _module_key(self, module_id: int | None) -> str | None:
        if module_id is None:
            return None
        row = self.conn.execute('SELECT key FROM modules WHERE id = ?', (module_id,)).fetchone()
        return row[0] if row else None

    def search(self, query: str, kinds: list[str] | None = None, language: str | None = None,
               path_prefix: str | None = None, limit: int | None = None) -> dict[str, Any]:
        text = _text_arg(query, 'query')
        count = _bounded(limit, 1, limits.MAX_SEARCH_LIMIT, 10)
        wanted = list(kinds or _KINDS)
        if any(kind not in _KINDS for kind in wanted):
            raise KbError(f'kinds: any of {", ".join(_KINDS)}')
        tokens = _TOKEN.findall(text)[:12]
        if not tokens:
            return self._answer(results=[], approximate=False)
        # Any word, each a quoted prefix (never FTS syntax): bm25 ranks rows with more words, and names, first.
        match = ' OR '.join(f'"{token}"*' for token in tokens)
        prefix = _text_arg(path_prefix, 'path_prefix', required=False)
        results: list[dict[str, Any]] = []
        # One ranked query read a page at a time (the filters apply after the ranking), at most _SEARCH_PAGES pages.
        rows = self.conn.execute(SEARCH_SQL, (match, json.dumps(wanted), _SEARCH_PAGE * _SEARCH_PAGES, 0))
        for _page in range(_SEARCH_PAGES):
            fetched = rows.fetchmany(_SEARCH_PAGE)
            for kind, ref, score in fetched:
                item = self._search_item(kind, int(ref), score)
                if item is None or (prefix and not (item.get('path') or '').startswith(prefix)):
                    continue
                if language and item.get('language') != language:
                    continue
                results.append(item)
                if len(results) >= count:
                    return self._answer(results=results)
            if len(fetched) < _SEARCH_PAGE:
                break
        return self._answer(results=results)

    def _search_item(self, kind: str, ref: int, score: float) -> dict[str, Any] | None:
        if kind == 'symbol':
            row = self.conn.execute(
                'SELECT s.kind, substr(s.name, 1, 1000), substr(s.qualname, 1, 1000), f.path, s.start_line, '
                's.end_line, substr(s.signature, 1, 400), f.module_id, f.language FROM symbols s '
                'JOIN files f ON f.id = s.file_id WHERE s.id = ?', (ref,)).fetchone()
            if row is None:
                return None
            return {'result': 'symbol', 'kind': row[0], 'name': row[1], 'qualname': row[2], 'path': row[3], 'line': row[4],
                    'end_line': row[5], 'signature': row[6], 'module': self._module_key(row[7]), 'language': row[8],
                    'score': round(-score, 3)}
        if kind == 'file':
            row = self.conn.execute('SELECT path, kind, lines, module_id, language FROM files WHERE id = ?',
                                    (ref,)).fetchone()
            if row is None:
                return None
            return {'result': 'file', 'kind': 'file', 'name': row[0].rsplit('/', 1)[-1], 'path': row[0], 'file_kind': row[1],
                    'lines': row[2], 'module': self._module_key(row[3]), 'language': row[4], 'score': round(-score, 3)}
        row = self.conn.execute('SELECT key, substr(title, 1, 200), lines FROM modules WHERE id = ?', (ref,)).fetchone()
        if row is None:
            return None
        return {'result': 'module', 'kind': 'module', 'name': row[0], 'title': row[1], 'lines': row[2], 'score': round(-score, 3)}

    def _find_symbols(self, name: str, path: str | None = None, kind: str | None = None) -> list[int]:
        clauses, args = ['(s.qualname = ? OR s.name = ?)', "s.kind != 'module'"], [name, name]
        if path:
            clauses.append('f.path = ?')
            args.append(path)
        if kind:
            clauses.append('s.kind = ?')
            args.append(kind)
        rows = self.conn.execute(
            f'SELECT s.id FROM symbols s JOIN files f ON f.id = s.file_id WHERE {" AND ".join(clauses)} '   # noqa: S608 — the clauses are fixed strings; every value is a bound parameter
            'ORDER BY s.qualname = ? DESC, f.path, s.start_line LIMIT 10', (*args, name)).fetchall()
        return [row[0] for row in rows]

    def _symbol(self, symbol_id: int) -> dict[str, Any]:
        row = self.conn.execute(
            'SELECT s.id, s.kind, substr(s.qualname, 1, 1000), f.path, s.start_line, s.end_line, '
            'substr(s.signature, 1, 400), substr(s.doc, 1, 1000), s.exported, '
            'substr(p.qualname, 1, 1000), f.module_id FROM symbols s JOIN files f ON f.id = s.file_id '
            'LEFT JOIN symbols p ON p.id = s.parent_id WHERE s.id = ?', (symbol_id,)).fetchone()
        tests = self.conn.execute(
            'SELECT DISTINCT f.path, ts.start_line, substr(ts.name, 1, 1000) FROM tests t '
            'JOIN files f ON f.id = t.test_file_id '
            'LEFT JOIN symbols ts ON ts.id = t.test_symbol_id WHERE t.target_symbol_id = ? ORDER BY 1, 2 LIMIT 20',
            (symbol_id,)).fetchall()
        callers = self.conn.execute('SELECT count(*) FROM calls WHERE callee_id = ?', (symbol_id,)).fetchone()[0]
        callees = self.conn.execute('SELECT count(*) FROM calls WHERE caller_id = ?', (symbol_id,)).fetchone()[0]
        return {'id': row[0], 'kind': row[1], 'qualname': row[2], 'path': row[3], 'start_line': row[4],
                'end_line': row[5], 'signature': row[6], 'doc': row[7], 'exported': bool(row[8]), 'parent': row[9],
                'module': self._module_key(row[10]),
                'tests': [{'path': p, 'line': line, 'name': n} for p, line, n in tests],
                'callers_count': callers, 'callees_count': callees}

    def symbol(self, name: str, path: str | None = None, kind: str | None = None) -> dict[str, Any]:
        found = self._find_symbols(_text_arg(name, 'name'), path, kind)
        return self._answer(symbols=[self._symbol(symbol_id) for symbol_id in found], approximate=True)

    def _resolve_symbol(self, symbol: int | str, path: str | None) -> int:
        if isinstance(symbol, int) and not isinstance(symbol, bool):
            if self.conn.execute('SELECT 1 FROM symbols WHERE id = ?', (symbol,)).fetchone() is None:
                raise KbError('no such symbol')
            return symbol
        found = self._find_symbols(_text_arg(symbol, 'symbol'), path)
        if not found:
            raise KbError('no such symbol')
        return found[0]

    _EDGES: ClassVar[dict[bool, str]] = {   # one call edge's far end, line and resolution, by the end a walk starts from
        True: 'SELECT c.caller_id, c.line, c.resolution, c.confidence, substr(c.callee_name, 1, 1000) FROM calls c '
              'WHERE c.callee_id = ? ORDER BY c.caller_id, c.line',
        False: 'SELECT c.callee_id, c.line, c.resolution, c.confidence, substr(c.callee_name, 1, 1000) FROM calls c '
               'WHERE c.caller_id = ? ORDER BY c.callee_id, c.line',
    }

    def _edge(self, other: int | None, name: str, line: int, level: int, resolution: str,
              confidence: float) -> dict[str, Any]:
        if other is None:   # a call no symbol of the KB answers: its name only
            return {'qualname': None, 'name': name, 'path': None, 'line': line, 'depth': level,
                    'resolution': resolution, 'confidence': confidence}
        info = self.conn.execute('SELECT substr(s.qualname, 1, 1000), f.path FROM symbols s JOIN files f '
                                 'ON f.id = s.file_id WHERE s.id = ?', (other,)).fetchone()
        return {'qualname': info[0], 'path': info[1], 'line': line, 'depth': level, 'resolution': resolution,
                'confidence': confidence}

    def _walk(self, start: int, depth: int, limit: int, callers: bool) -> list[dict[str, Any]]:
        """The calls into (``callers``) or out of a symbol, breadth first to ``depth``, at most ``limit``; an
        unresolved callee is listed by name and walked no further."""
        seen = {start}
        frontier = [start]
        found: list[dict[str, Any]] = []
        for level in range(1, depth + 1):
            following = []
            for symbol_id in frontier:
                edges = self.conn.execute(self._EDGES[callers], (symbol_id,))   # read row by row, to the limit
                for other, line, resolution, confidence, name in edges:
                    if other in seen or (other is None and callers):
                        continue
                    if other is not None:
                        seen.add(other)
                        following.append(other)
                    found.append(self._edge(other, name, line, level, resolution, confidence))
                    if len(found) >= limit:
                        return found
            frontier = following
        return found

    def _bounded_walk(self, symbol: int | str, path: str | None, depth: int | None, limit: int | None, *,
                      callers: bool) -> tuple[int, list[dict[str, Any]]]:
        """The resolved symbol, and its call edges (its callers, or its callees) within the bounded depth and limit."""
        start = self._resolve_symbol(symbol, path)
        return start, self._walk(start, _bounded(depth, 1, limits.MAX_EDGE_DEPTH, 1),
                                 _bounded(limit, 1, limits.MAX_EDGE_LIMIT, 50), callers=callers)

    def callers(self, symbol: int | str, path: str | None = None, depth: int | None = None,
                limit: int | None = None) -> dict[str, Any]:
        start, found = self._bounded_walk(symbol, path, depth, limit, callers=True)
        name = self.conn.execute('SELECT name FROM symbols WHERE id = ?', (start,)).fetchone()[0]
        unresolved = self.conn.execute(
            "SELECT count(*) FROM calls WHERE callee_name = ? AND callee_id IS NULL", (name,)).fetchone()[0]
        return self._answer(callers=found, unresolved_names=unresolved, approximate=True)

    def callees(self, symbol: int | str, path: str | None = None, depth: int | None = None,
                limit: int | None = None) -> dict[str, Any]:
        _, found = self._bounded_walk(symbol, path, depth, limit, callers=False)
        return self._answer(callees=found, approximate=True)

    def module(self, module: str | None = None, path: str | None = None) -> dict[str, Any]:
        if module:
            row = self.conn.execute('SELECT id, key, substr(title, 1, 200), substr(summary, 1, 1500), details, '
                                    'files, lines, paths FROM modules WHERE key = ?',
                                    (_text_arg(module, 'module'),)).fetchone()
        elif path:
            row = self.conn.execute('SELECT m.id, m.key, substr(m.title, 1, 200), substr(m.summary, 1, 1500), '
                                    'm.details, m.files, m.lines, m.paths '
                                    'FROM modules m JOIN files f ON f.module_id = m.id WHERE f.path = ?',
                                    (_text_arg(path, 'path'),)).fetchone()
        else:
            raise KbError('module or path')
        if row is None:
            raise KbError('no such module')
        module_id = row[0]
        files = self.conn.execute('SELECT path, lines, substr(summary, 1, 200) FROM files WHERE module_id = ? '
                                  'ORDER BY path LIMIT 60', (module_id,)).fetchall()
        symbols = self.conn.execute(
            'SELECT substr(s.qualname, 1, 1000), s.kind, f.path, s.start_line, '
            '(SELECT count(*) FROM calls c WHERE c.callee_id = s.id) '
            'AS n FROM symbols s JOIN files f ON f.id = s.file_id WHERE f.module_id = ? AND s.exported = 1 '
            "AND s.kind != 'module' ORDER BY n DESC, f.path, s.start_line LIMIT 30", (module_id,)).fetchall()
        edges_out = self.conn.execute('SELECT m.key, e.weight FROM module_edges e JOIN modules m ON m.id = e.dst '
                                      'WHERE e.src = ? ORDER BY e.weight DESC, m.key LIMIT 30', (module_id,)).fetchall()
        edges_in = self.conn.execute('SELECT m.key, e.weight FROM module_edges e JOIN modules m ON m.id = e.src '
                                     'WHERE e.dst = ? ORDER BY e.weight DESC, m.key LIMIT 30', (module_id,)).fetchall()
        tests = self.conn.execute(
            'SELECT DISTINCT tf.path FROM tests t JOIN files tf ON tf.id = t.test_file_id JOIN files f '
            'ON f.id = t.target_file_id WHERE f.module_id = ? ORDER BY 1 LIMIT 30', (module_id,)).fetchall()
        owners = self.conn.execute(
            'SELECT DISTINCT p.owners FROM packages p JOIN files f ON f.package_id = p.id WHERE f.module_id = ?',
            (module_id,)).fetchall()
        handles = sorted({str(h) for (text,) in owners for h in _json(text, [])})[:20]
        return self._answer(
            key=row[1], title=row[2], summary=row[3], details=_json(row[4]),
            file_count=row[5], lines=row[6], paths=_json(row[7], []),
            files=[{'path': p, 'lines': n, 'summary': s} for p, n, s in files],
            key_symbols=[{'qualname': q, 'kind': k, 'path': p, 'line': line, 'callers': n}
                         for q, k, p, line, n in symbols],
            depends_on=[k for k, _w in edges_out], depended_by=[k for k, _w in edges_in],
            tests=[p for (p,) in tests], owners=handles, churn=None, approximate=True, machine_written=True)

    def overview(self, section: str | None = None) -> dict[str, Any]:
        if section is not None and section not in schema.OVERVIEW_SECTIONS:
            raise KbError(f'section: one of {", ".join(schema.OVERVIEW_SECTIONS)}')
        rows = self.conn.execute('SELECT section, substr(text, 1, 6000), citations FROM overview '
                                 'WHERE ? IS NULL OR section = ? ORDER BY section', (section, section)).fetchall()
        packages = self.conn.execute('SELECT path, substr(kind, 1, 100), owners, substr(summary, 1, 300) FROM packages '
                                     'ORDER BY path LIMIT 200').fetchall()
        return self._answer(
            sections=[{'section': s, 'text': t, 'citations': _json(c, [])} for s, t, c in rows],
            packages=[{'path': p, 'kind': k, 'owners': _json(o, []), 'summary': s}
                      for p, k, o, s in packages], machine_written=True)

    def changed_since(self, current: Mapping[str, str]) -> dict[str, Any]:
        """What differs between the KB's files and ``current`` (path -> blob sha, the session's ``git ls-tree -r``)."""
        known = dict(self.conn.execute('SELECT path, substr(blob_sha, 1, 64) FROM files WHERE length(path) <= 4096'))
        # A path the KB never lists (a name with an e-mail address, or not UTF-8) is not "added" since it.
        current = {path: blob for path, blob in current.items() if not unlisted(path)}
        added = sorted(set(current) - set(known))
        deleted = sorted(set(known) - set(current))
        modified = sorted(p for p in set(current) & set(known) if current[p] != known[p])
        gone_by_blob: dict[str, list[str]] = {}
        for path in deleted:
            gone_by_blob.setdefault(known[path], []).append(path)
        renamed = []
        for path in added:
            olds = gone_by_blob.get(current[path])
            if olds:
                renamed.append({'from': olds.pop(0), 'to': path})
        renamed_from = {r['from'] for r in renamed}
        renamed_to = {r['to'] for r in renamed}
        added = [p for p in added if p not in renamed_to]
        deleted = [p for p in deleted if p not in renamed_from]
        cap = limits.MAX_CHANGED_PATHS
        return self._answer(
            kb_commit=self.kb['commit'], added=added[:cap], modified=modified[:cap], deleted=deleted[:cap],
            renamed=renamed[:cap], counts={'added': len(added), 'modified': len(modified), 'deleted': len(deleted),
                                           'renamed': len(renamed)},
            truncated=any(len(x) > cap for x in (added, modified, deleted, renamed)))
