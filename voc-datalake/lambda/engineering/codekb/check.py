"""The images' KB check (``python3 -I /opt/voc/kb.py check``, each image's validate hook): every grammar loads with
this binding, its queries compile, and it parses a snippet into at least one definition; SQLite has FTS5; the versions
are printed. A grammar whose ABI drifted from the binding fails the image build here, never a run's index.
"""
from __future__ import annotations

import sqlite3

from engineering.codekb.index.grammars import GrammarError, load, versions
from engineering.codekb.index.parse import parse
from engineering.codekb.languages import LANGUAGES

#: One definition per language, the smallest each grammar parses without an ERROR node.
SNIPPETS = {
    'python': 'def f():\n    return 1\n', 'javascript': 'function f() { return 1; }\n',
    'typescript': 'export function f(): number { return 1; }\n', 'tsx': 'export function F() { return <a/>; }\n',
    'java': 'class A { void f() {} }\n', 'kotlin': 'fun f(): Int {\n    return 1\n}\n', 'go': 'package a\n\nfunc F() {}\n',
    'rust': 'pub fn f() {}\n', 'c': 'int f(void) { return 1; }\n', 'cpp': 'int f() { return 1; }\n',
    'c_sharp': 'class A { void F() {} }\n', 'ruby': 'def f\n  1\nend\n', 'php': '<?php\nfunction f() { return 1; }\n',
    'scala': 'object A {\n  def f(): Int = 1\n}\n', 'swift': 'func f() -> Int { return 1 }\n',
    'bash': 'f() {\n  echo 1\n}\n',
}


def fts5() -> bool:
    conn = sqlite3.connect(':memory:')
    try:
        conn.execute("CREATE VIRTUAL TABLE t USING fts5(a, tokenize=\"unicode61 remove_diacritics 2 tokenchars '_'\")")
        conn.execute("INSERT INTO t(a) VALUES ('snake_case name')")
        return conn.execute("SELECT count(*) FROM t WHERE t MATCH '\"snake_case\"'").fetchone()[0] == 1
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def run() -> tuple[bool, dict]:
    """(every check passed, the report printed by kb.py)."""
    problems: list[str] = []
    for language in LANGUAGES:
        try:
            grammar = load(language.name)
        except GrammarError as error:
            problems.append(str(error))
            continue
        result = parse(grammar, SNIPPETS[language.name].encode())
        if result.status != 'ok' or not result.symbols:
            problems.append(f'{language.name}: the snippet parsed {result.status} with {len(result.symbols)} '
                            'definitions')
    has_fts5 = fts5()
    if not has_fts5:
        problems.append('sqlite3 has no FTS5')
    return not problems, {'versions': versions(), 'sqlite': sqlite3.sqlite_version, 'fts5': has_fts5,
                          'languages': len(LANGUAGES), 'problems': problems}
