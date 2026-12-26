"""The KB file, written once: every row in one transaction, then the search index, ANALYZE and VACUUM.

Ids are given in a fixed order (files by path, each parsed file's module symbol then its definitions in source order),
so the same commit, bundle and caps always give the same rows. The writer never reads repository text: it gets
records already masked by ``text.kb_text``.
"""
from __future__ import annotations

import json
import re
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from engineering.codekb import schema

_WORD = re.compile(r'[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+')


def words(*texts: str) -> str:
    """Names and paths split into words ("getUserName" and "get_user_name" both give "get user name")."""
    found: list[str] = []
    for text in texts:
        for part in re.split(r'[^A-Za-z0-9]+', text):
            found += [word.lower() for word in _WORD.findall(part)]
    return ' '.join(found)


@dataclass
class Summaries:
    """The rows' summaries (``summaries.summarise``): ``id -> (summary, summary_hash)`` for files and packages, ``id ->
    (title, summary, details json, summary_hash)`` for modules, and the overview's ``(section, text, citations json)``
    rows (``model`` empty: no model writes them)."""

    files: dict[int, tuple[str, str]] = field(default_factory=dict)
    modules: dict[int, tuple[str, str, str, str]] = field(default_factory=dict)
    packages: dict[int, tuple[str, str]] = field(default_factory=dict)
    overview: list[tuple[str, str, str]] = field(default_factory=list)


@dataclass
class Rows:
    """What the build hands the writer: plain rows, ids already given."""
    meta: dict[str, str] = field(default_factory=dict)
    packages: list[tuple[int, str, str, str]] = field(default_factory=list)          # id, path, kind, owners json
    modules: list[tuple[int, str, int, int, str]] = field(default_factory=list)      # id, key, files, lines, paths
    files: list[tuple] = field(default_factory=list)       # id, path, blob, language, kind, bytes, lines, pkg, module,
    #                                                        status
    symbols: list[tuple] = field(default_factory=list)     # id, file, parent, kind, name, qualname, start, end,
    #                                                        signature, doc, exported, sig_hash, body_hash
    imports: list[tuple[int, int, int, str, int | None]] = field(default_factory=list)
    calls: list[tuple[int, int, int, str, int | None, str, float]] = field(default_factory=list)
    tests: list[tuple[int | None, int, int | None, int | None, str]] = field(default_factory=list)
    module_edges: list[tuple[int, int, float]] = field(default_factory=list)
    #: The summaries made by rule from the rows above (``summaries.py``), written after them.
    summaries: Summaries = field(default_factory=Summaries)


def _search_rows(rows: Rows, paths: Mapping[int, str]) -> Iterable[tuple[str, str, str, str, str, str, str | None]]:
    made = rows.summaries
    for symbol in rows.symbols:
        symbol_id, file_id, _parent, kind, name, qualname = symbol[:6]
        if kind == 'module':
            continue
        yield 'symbol', str(symbol_id), name, words(name, qualname), paths[file_id], symbol[9] or '', None
    for file_row in rows.files:
        file_id, path = file_row[0], file_row[1]
        summary = made.files.get(file_id)
        yield ('file', str(file_id), path.rsplit('/', 1)[-1], words(path), path, '',
               summary[0] if summary else None)
    for module_id, key, _files, _lines, module_paths in rows.modules:
        module = made.modules.get(module_id)
        yield ('module', str(module_id), key, words(' '.join(json.loads(module_paths))), '', '',
               module[1] if module else None)


def _write_summaries(conn: sqlite3.Connection, rows: Rows) -> None:
    """(summaries.py) The rule-made summaries onto the rows just inserted, and the overview's sections (no model:
    ``model`` and ``written_at`` empty, the build's time being ``meta.built_at``, so one commit gives one dump)."""
    made = rows.summaries
    conn.executemany('UPDATE files SET summary = ?, summary_hash = ? WHERE id = ?',
                     [(text, digest, file_id) for file_id, (text, digest) in sorted(made.files.items())])
    conn.executemany('UPDATE modules SET title = ?, summary = ?, details = ?, summary_hash = ? WHERE id = ?',
                     [(title, text, details, digest, module_id)
                      for module_id, (title, text, details, digest) in sorted(made.modules.items())])
    conn.executemany('UPDATE packages SET summary = ?, summary_hash = ? WHERE id = ?',
                     [(text, digest, package_id) for package_id, (text, digest) in sorted(made.packages.items())])
    conn.executemany('INSERT INTO overview(section, text, citations, model, written_at) VALUES (?, ?, ?, NULL, NULL)',
                     made.overview)


def write(path: Path, rows: Rows) -> None:
    """``rows`` as a new ``voc-kb/1`` file at ``path`` (which must not exist)."""
    if path.exists():
        raise FileExistsError(path)
    conn = sqlite3.connect(path, isolation_level=None)
    try:
        conn.execute('PRAGMA journal_mode = OFF')
        conn.execute('PRAGMA synchronous = OFF')
        schema.create(conn)
        conn.execute('BEGIN')
        conn.executemany('INSERT INTO meta(key, value) VALUES (?, ?)', sorted(rows.meta.items()))
        conn.executemany('INSERT INTO packages(id, path, kind, owners) VALUES (?, ?, ?, ?)', rows.packages)
        conn.executemany('INSERT INTO modules(id, key, files, lines, paths) VALUES (?, ?, ?, ?, ?)', rows.modules)
        conn.executemany('INSERT INTO files(id, path, blob_sha, language, kind, bytes, lines, package_id, module_id, '
                         'parse_status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)', rows.files)
        conn.executemany('INSERT INTO symbols(id, file_id, parent_id, kind, name, qualname, start_line, end_line, '
                         'signature, doc, exported, sig_hash, body_hash) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)',
                         rows.symbols)
        conn.executemany('INSERT INTO imports(id, file_id, line, target, resolved_file_id) VALUES (?, ?, ?, ?, ?)',
                         rows.imports)
        conn.executemany('INSERT INTO calls(id, caller_id, line, callee_name, callee_id, resolution, confidence) '
                         'VALUES (?, ?, ?, ?, ?, ?, ?)', rows.calls)
        conn.executemany('INSERT INTO tests(test_symbol_id, test_file_id, target_symbol_id, target_file_id, reason) '
                         'VALUES (?, ?, ?, ?, ?)', rows.tests)
        conn.executemany('INSERT INTO module_edges(src, dst, weight) VALUES (?, ?, ?)', rows.module_edges)
        _write_summaries(conn, rows)
        paths = {row[0]: row[1] for row in rows.files}
        conn.executemany('INSERT INTO search(kind, ref, name, words, path, doc, summary) VALUES (?, ?, ?, ?, ?, ?, ?)',
                         _search_rows(rows, paths))
        conn.execute('COMMIT')
        conn.execute("INSERT INTO search(search) VALUES ('optimize')")
        conn.execute('ANALYZE')
        conn.execute('VACUUM')
    finally:
        conn.close()
