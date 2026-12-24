"""Parsed source files shared by the source scans of ONE test module.

A scan test that walks every production module used to parse the whole tree again (about 1,000 files, 4 s of CPU) in
each of its tests. A module keeps one ``SourceTrees`` and hands out its ``release`` fixture, so its tests parse each
file once and the trees (about 450 MB for the whole tree) are dropped when the module's tests end, never kept for the
rest of an xdist worker's session. ``derive`` keeps what a scan computes from a tree (an index of its calls) with it.
``FileScan`` is for a scan too big to hold (every test module: about 800 MB of trees): it keeps only each file's
result, computed once from the file's text (its tree parsed and dropped inside the computation).

A module whose scans share these caches marks itself ``pytestmark = pytest.mark.xdist_group(__name__)``: xdist would
otherwise hand its tests to several workers (``--dist loadgroup`` spreads ungrouped tests one by one), and each would
parse the tree again.

A tree, and what was derived from it, is reused only while its file's modification time and size are unchanged (a
file a test writes or edits is parsed again), and the scans only read the trees they are given: none changes a node.
"""
from __future__ import annotations

import ast
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from weakref import WeakKeyDictionary

import pytest


@dataclass(eq=False)
class Held:
    """One file's tree at one version (hashed by identity: a re-parse is a new one)."""

    version: tuple[int, int]
    tree: ast.Module


def _version(path: Path) -> tuple[int, int]:
    stat = path.stat()
    return stat.st_mtime_ns, stat.st_size


class SourceTrees:
    """``parse(path)``: the file's tree, parsed once while the file is unchanged."""

    def __init__(self) -> None:
        self._held: dict[Path, Held] = {}

    def current(self, path: Path) -> Held:
        version = _version(path)
        held = self._held.get(path)
        if held is None or held.version != version:
            held = Held(version, ast.parse(path.read_text(encoding='utf-8')))
            self._held[path] = held
        return held

    def parse(self, path: Path) -> ast.Module:
        return self.current(path).tree

    def derive[T](self, compute: Callable[[ast.Module], T]) -> Derived[T]:
        """``derived(path)``: ``compute(tree)`` of the file's current tree, computed once per tree."""
        return Derived(self, compute)

    def clear(self) -> None:
        self._held.clear()

    def release(self) -> object:
        """A module-scoped autouse fixture that drops the trees once the module's tests end (assign it to a name in
        the test module: ``_release_trees = TREES.release()``)."""

        @pytest.fixture(autouse=True, scope='module')
        def _release() -> Iterator[None]:
            yield
            self.clear()

        return _release


class Derived[T]:
    """What one scan computes from each tree, kept while that tree is held (a re-parse or a ``clear`` drops it)."""

    def __init__(self, trees: SourceTrees, compute: Callable[[ast.Module], T]) -> None:
        self._trees = trees
        self._compute = compute
        self._values: WeakKeyDictionary[Held, T] = WeakKeyDictionary()

    def __call__(self, path: Path) -> T:
        held = self._trees.current(path)
        if held not in self._values:
            self._values[held] = self._compute(held.tree)
        return self._values[held]


class FileScan[T]:
    """``scan(path)``: ``compute(path, source)`` of the file's text, computed once while the file is unchanged; only
    the result is kept."""

    def __init__(self, compute: Callable[[Path, str], T]) -> None:
        self._compute = compute
        self._results: dict[Path, tuple[tuple[int, int], T]] = {}

    def __call__(self, path: Path) -> T:
        version = _version(path)
        held = self._results.get(path)
        if held is None or held[0] != version:
            held = (version, self._compute(path, path.read_text(encoding='utf-8')))
            self._results[path] = held
        return held[1]
