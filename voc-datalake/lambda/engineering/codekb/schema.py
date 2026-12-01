"""The code knowledge base's SQLite schema, ``voc-kb/1``, and the exact-schema check every reader runs.

One file per commit. ``application_id`` is "VOKB", ``user_version`` the schema's version. A reader accepts a file
only when its ``sqlite_schema`` is this DDL's, entry for entry (no extra table, trigger, view or index, nothing
renamed), so a file built by anything else, or edited after the build, is refused before a query runs on it.
"""
from __future__ import annotations

import sqlite3

SCHEMA = 'voc-kb/1'
APPLICATION_ID = 0x564F4B42   # "VOKB"
USER_VERSION = 1
PAGE_SIZE = 4096
#: The parse states a file may have (``files.parse_status``) and the kinds it may be (``files.kind``).
PARSE_STATUSES = ('ok', 'partial', 'too_large', 'binary', 'timeout', 'error', 'no_grammar', 'not_parsed')
FILE_KINDS = ('source', 'test', 'config', 'infra', 'doc', 'generated', 'vendored', 'secret_suspect', 'skipped')
SYMBOL_KINDS = ('module', 'class', 'interface', 'struct', 'enum', 'trait', 'function', 'method', 'constant', 'type')
RESOLUTIONS = ('local', 'import', 'unique', 'ambiguous', 'unresolved')
TEST_REASONS = ('import', 'call', 'name', 'path')
OVERVIEW_SECTIONS = ('business', 'architecture', 'technology', 'deployment')


def _in(values: tuple[str, ...]) -> str:
    return ', '.join(f"'{value}'" for value in values)


TABLES = f"""
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE packages(id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, kind TEXT, owners TEXT NOT NULL,
  summary TEXT, summary_hash TEXT);
CREATE TABLE modules(id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, title TEXT, summary TEXT, details TEXT,
  files INTEGER NOT NULL, lines INTEGER NOT NULL, paths TEXT NOT NULL, summary_hash TEXT);
CREATE TABLE files(id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, blob_sha TEXT NOT NULL, language TEXT,
  kind TEXT NOT NULL CHECK(kind IN ({_in(FILE_KINDS)})), bytes INTEGER, lines INTEGER, package_id INTEGER,
  module_id INTEGER, parse_status TEXT NOT NULL CHECK(parse_status IN ({_in(PARSE_STATUSES)})),
  churn_commits INTEGER, last_changed_at INTEGER, summary TEXT, summary_cites TEXT, summary_hash TEXT);
CREATE TABLE symbols(id INTEGER PRIMARY KEY, file_id INTEGER NOT NULL, parent_id INTEGER,
  kind TEXT NOT NULL CHECK(kind IN ({_in(SYMBOL_KINDS)})), name TEXT NOT NULL, qualname TEXT NOT NULL,
  start_line INTEGER, end_line INTEGER, signature TEXT, doc TEXT, exported INTEGER NOT NULL, sig_hash TEXT,
  body_hash TEXT);
CREATE TABLE imports(id INTEGER PRIMARY KEY, file_id INTEGER NOT NULL, line INTEGER, target TEXT NOT NULL,
  resolved_file_id INTEGER);
CREATE TABLE calls(id INTEGER PRIMARY KEY, caller_id INTEGER NOT NULL, line INTEGER, callee_name TEXT NOT NULL,
  callee_id INTEGER, resolution TEXT NOT NULL CHECK(resolution IN ({_in(RESOLUTIONS)})), confidence REAL NOT NULL);
CREATE TABLE tests(test_symbol_id INTEGER, test_file_id INTEGER NOT NULL, target_symbol_id INTEGER,
  target_file_id INTEGER, reason TEXT NOT NULL CHECK(reason IN ({_in(TEST_REASONS)})));
CREATE TABLE module_edges(src INTEGER NOT NULL, dst INTEGER NOT NULL, weight REAL NOT NULL, PRIMARY KEY(src, dst));
CREATE TABLE overview(section TEXT PRIMARY KEY CHECK(section IN ({_in(OVERVIEW_SECTIONS)})), text TEXT NOT NULL,
  citations TEXT NOT NULL, model TEXT, written_at INTEGER);
CREATE VIRTUAL TABLE search USING fts5(kind UNINDEXED, ref UNINDEXED, name, words, path, doc, summary,
  tokenize="unicode61 remove_diacritics 2 tokenchars '_'", prefix='2 3');
"""
INDEXES = """
CREATE INDEX symbols_name ON symbols(name);
CREATE INDEX symbols_qualname ON symbols(qualname);
CREATE INDEX symbols_file_line ON symbols(file_id, start_line);
CREATE INDEX calls_callee ON calls(callee_id);
CREATE INDEX calls_caller ON calls(caller_id);
CREATE INDEX calls_callee_name ON calls(callee_name);
CREATE INDEX imports_file ON imports(file_id);
CREATE INDEX imports_resolved ON imports(resolved_file_id);
CREATE INDEX files_module ON files(module_id);
CREATE INDEX files_blob ON files(blob_sha);
CREATE INDEX tests_target_symbol ON tests(target_symbol_id);
CREATE INDEX tests_target_file ON tests(target_file_id);
"""
#: The statistics tables ANALYZE makes: allowed, never required (an empty KB has none), their SQL exact.
_STAT_TABLES = frozenset({'sqlite_stat1', 'sqlite_stat4'})


def create(conn: sqlite3.Connection) -> None:
    """The empty schema on a new database (the caller's connection, before anything else is written)."""
    conn.execute(f'PRAGMA page_size = {PAGE_SIZE}')
    conn.execute(f'PRAGMA application_id = {APPLICATION_ID}')
    conn.execute(f'PRAGMA user_version = {USER_VERSION}')
    conn.executescript(TABLES + INDEXES)


def entries(conn: sqlite3.Connection) -> set[tuple[str, str, str, str | None]]:
    """``sqlite_schema``'s entries (type, name, table, sql)."""
    rows = conn.execute('SELECT type, name, tbl_name, sql FROM sqlite_schema').fetchall()
    return {(str(t), str(n), str(tb), s if s is None else str(s)) for t, n, tb, s in rows}


def _expected() -> tuple[frozenset[tuple[str, str, str, str | None]], frozenset[tuple[str, str, str, str | None]]]:
    conn = sqlite3.connect(':memory:')
    try:
        create(conn)
        required = frozenset(entries(conn))
        conn.execute('ANALYZE')
        stats = frozenset(entry for entry in entries(conn) if entry[1] in _STAT_TABLES)
        return required, stats
    finally:
        conn.close()


_REQUIRED, _STATS = _expected()


def schema_problems(conn: sqlite3.Connection) -> list[str]:
    """What differs from ``voc-kb/1`` (empty when the file's schema is exactly it)."""
    found = entries(conn)
    problems = [f'missing {kind} {name}' for kind, name, _table, _sql in sorted(_REQUIRED - found)]
    problems += [f'unexpected {kind} {name}' for kind, name, _table, _sql in sorted(found - _REQUIRED - _STATS)]
    application_id = conn.execute('PRAGMA application_id').fetchone()[0]
    if application_id != APPLICATION_ID:
        problems.append(f'application_id {application_id:#x}, not {APPLICATION_ID:#x}')
    user_version = conn.execute('PRAGMA user_version').fetchone()[0]
    if user_version != USER_VERSION:
        problems.append(f'user_version {user_version}, not {USER_VERSION}')
    return problems
