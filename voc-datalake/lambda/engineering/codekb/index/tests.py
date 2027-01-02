"""Tests mapped to the code they exercise, by four conventions, each row naming its reason.

- ``import``: a test file imports a (non-test) file.
- ``call``: a test's call resolves to a symbol of a non-test file.
- ``name``: a test function's name, without its test prefix or suffix (for example
  "test_divide", "testDivide", "TestDivide" or "divide_test" for a function divide), is the name of exactly one non-test function, method or class.
- ``path``: a test file's stem, without its test marks (``test_calc.py``, ``calc_test.go``, ``calc.test.ts``,
  ``CalcTest.java``), is a source file's stem: the one in the same directory, else the only one.
Rows are unique and in a stable order.
"""
from __future__ import annotations

import posixpath
import re
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

_NAME_MARKS = re.compile(r'^(?:test_?|Test_?|should_?)|(?:_?test|_?Test|Tests|Spec|IT)\Z')
_STEM_MARKS = re.compile(r'^(?:test_)|(?:_test|_spec|\.test|\.spec|Test|Tests|Spec|IT)\Z')
#: The file kinds that hold code a test exercises (a source file with a credential in it is still code).
CODE_KINDS = frozenset({'source', 'secret_suspect'})
_TARGET_KINDS = frozenset({'function', 'method', 'class', 'struct', 'interface', 'trait', 'enum'})


@dataclass(frozen=True, order=True)
class TestLink:
    test_file: str
    test_symbol: int | None   # the test symbol's index in its file, or None (the whole file)
    target_file: str | None
    target_symbol: int | None
    reason: str


def _stem(path: str) -> str:
    base = posixpath.basename(path)
    return base.split('.', 1)[0] if not base.startswith('.') else base


def _bare_stem(path: str) -> str:
    base = posixpath.basename(path)
    stem = base.rsplit('.', 1)[0]
    stem = re.sub(r'\.(?:test|spec)\Z', '', stem)
    return _STEM_MARKS.sub('', stem)


def _by_name_and_stem(kinds: Mapping[str, str], symbols: Mapping[str, Sequence[tuple[str, str]]]
                      ) -> tuple[dict[str, list[tuple[str, int]]], dict[str, list[str]]]:
    """The code files' functions and classes by lowercase name, and the code files by lowercase stem."""
    by_name: dict[str, list[tuple[str, int]]] = defaultdict(list)
    by_stem: dict[str, list[str]] = defaultdict(list)
    for path in sorted(symbols):
        if kinds.get(path) not in CODE_KINDS:
            continue
        by_stem[_stem(path).lower()].append(path)
        for index, (kind, name) in enumerate(symbols[path]):
            if kind in _TARGET_KINDS:
                by_name[name.lower()].append((path, index))
    return by_name, by_stem


def _by_test_name(test: str, own: Sequence[tuple[str, str]],
                  by_name: Mapping[str, list[tuple[str, int]]]) -> Iterable[TestLink]:
    for index, (kind, name) in enumerate(own):
        bare = _NAME_MARKS.sub('', name).strip('_') if kind in {'function', 'method'} else ''
        matches = by_name.get(bare.lower(), []) if bare and bare != name else []
        if len(matches) == 1:
            yield TestLink(test, index, matches[0][0], matches[0][1], 'name')


def _by_path(test: str, by_stem: Mapping[str, list[str]]) -> TestLink | None:
    stem = _bare_stem(test).lower()
    marked = stem != posixpath.basename(test).rsplit('.', 1)[0].lower()   # the name carried a test mark
    candidates = by_stem.get(stem, []) if stem and marked else []
    same_dir = [c for c in candidates if posixpath.dirname(c) == posixpath.dirname(test)]
    chosen = same_dir[0] if same_dir else (candidates[0] if len(candidates) == 1 else None)
    return TestLink(test, None, chosen, None, 'path') if chosen else None


def link(tests: Sequence[str], kinds: Mapping[str, str],
         symbols: Mapping[str, Sequence[tuple[str, str]]],
         imports: Mapping[str, Iterable[str]],
         calls: Mapping[str, Iterable[tuple[int | None, str, int]]]) -> list[TestLink]:
    """The links of every test file in ``tests``.

    ``kinds``: path -> file kind; ``symbols``: path -> [(kind, name)] in index order; ``imports``: path -> the files
    it imports (resolved); ``calls``: path -> [(caller index, callee path, callee index)] of its resolved calls.
    """
    by_name, by_stem = _by_name_and_stem(kinds, symbols)
    found: set[TestLink] = set()
    for test in tests:
        found |= {TestLink(test, None, target, None, 'import') for target in imports.get(test, ())
                  if kinds.get(target) in CODE_KINDS}
        found |= {TestLink(test, caller, path, index, 'call') for caller, path, index in calls.get(test, ())
                  if kinds.get(path) in CODE_KINDS}
        found |= set(_by_test_name(test, symbols.get(test, ()), by_name))
        by_path = _by_path(test, by_stem)
        if by_path:
            found.add(by_path)
    return sorted(found, key=lambda t: (t.test_file, t.reason, t.test_symbol if t.test_symbol is not None else -1,
                                        t.target_file or '', t.target_symbol if t.target_symbol is not None else -1))
