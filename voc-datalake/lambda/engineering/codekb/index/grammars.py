"""The tree-sitter binding and the grammars, loaded once per process: the one module that imports them.

In an image they come from ``/opt/voc/kb/site`` (``kb.py`` puts it first on ``sys.path``); in the dev venv and CI from
``requirements-dev.txt``'s pins. A grammar that does not load is reported by ``kb.py check``, never at a build's
first file: ``load`` raises ``GrammarError`` and the build lists the language's files ``no_grammar``.
"""
from __future__ import annotations

import functools
import importlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from engineering.codekb.languages import BY_NAME, Language

QUERIES = Path(__file__).resolve().parent.parent / 'queries'


class GrammarError(RuntimeError):
    """A grammar or one of its queries that does not load with this binding."""


@dataclass(frozen=True)
class Grammar:
    language: Language
    parser: Any
    tags: Any
    imports: Any


def binding() -> Any:
    import tree_sitter
    return tree_sitter


@functools.cache
def load(name: str) -> Grammar:
    """The parser and the two queries for language ``name`` (``languages.BY_NAME``)."""
    language = BY_NAME[name]
    try:
        ts = binding()
        # imports no store: a tree-sitter grammar package (languages.py names each), never a module of this repo
        pointer = getattr(importlib.import_module(language.module), language.function)()
        grammar = ts.Language(pointer)
        tags = ts.Query(grammar, (QUERIES / language.query_dir / 'tags.scm').read_text())
        imports = ts.Query(grammar, (QUERIES / language.query_dir / 'imports.scm').read_text())
        return Grammar(language, ts.Parser(grammar), tags, imports)
    except Exception as error:   # an ABI mismatch, a missing wheel, a query this grammar refuses
        raise GrammarError(f'{name}: {type(error).__name__}: {error}') from error


def versions() -> dict[str, str]:
    """The binding's and every grammar wheel's installed version (``kb.py check`` prints them)."""
    from importlib import metadata

    from engineering.codekb.languages import PACKAGES
    found = {}
    for package in ('tree-sitter', *PACKAGES):
        try:
            found[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            found[package] = 'missing'
    return found
