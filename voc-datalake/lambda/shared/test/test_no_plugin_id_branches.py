"""TENETS.md tenet 5 (8.00.00): platform code never branches on a plugin's id.

What the platform does for a source is a capability its manifest declares (shared/plugin_capabilities.py, from the
generated ``plugin_capabilities.json``), so a new plugin gets the behaviour by declaring it and a renamed one keeps it.
This guard reads every Python module the platform deploys (``lambda/``, the assistant's TypeScript aside, and the
plugins' shared ``plugins/_shared/``) and fails on a string constant, docstrings aside, whose whole text is a bundled
plugin's id. Allowed: each plugin's own folder (``plugins/<id>/``, never read here) and the manifest generator
(scripts/generate-manifests.ts, which writes the tables); tests, conftests and fixtures, which name ids to pin
behaviour. lib/no-plugin-id-branches.test.ts holds the TypeScript side to the same rule. No other allowance: a finding
is fixed by a capability, never listed here.
"""
from __future__ import annotations

import ast
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
PLUGINS = ROOT / 'plugins'
#: The deployed Python: every Lambda's tree and the plugins' shared helpers.
SCOPES = (ROOT / 'lambda', PLUGINS / '_shared')
#: Not platform code: the assistant's TypeScript tree, installed packages and layers.
SKIPPED_DIRS = frozenset({'stream', 'node_modules', 'layers', 'test', 'tests', '__pycache__', '.venv'})

PLUGIN_IDS = frozenset(path.parent.name for path in PLUGINS.glob('*/manifest.json') if not path.parent.name.startswith('_'))


def _modules(scope: Path) -> Iterator[Path]:
    for path in sorted(scope.rglob('*.py')):
        rel = path.relative_to(scope).parts
        if SKIPPED_DIRS.intersection(rel[:-1]):
            continue
        name = path.name
        if name.startswith('test_') or name.endswith(('_test.py', '_fixtures.py')) or name == 'conftest.py':
            continue
        yield path


def _docstrings(tree: ast.AST) -> set[int]:
    """The ids of the docstring and bare-string-statement nodes (prose, never a value the code branches on)."""
    return {id(node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)}


def named_ids(source: str) -> list[tuple[int, str]]:
    """Each string constant of ``source`` (docstrings aside) whose text is a plugin id, as ``(line, id)``."""
    tree = ast.parse(source)
    prose = _docstrings(tree)
    return [(node.lineno, node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in prose
            and node.value in PLUGIN_IDS]


def test_the_guard_reads_the_bundled_plugins():
    assert PLUGIN_IDS
    assert all(any(_modules(scope)) for scope in SCOPES)


@pytest.mark.parametrize('scope', SCOPES, ids=lambda scope: str(scope.relative_to(ROOT)))
def test_no_string_constant_is_a_plugin_id(scope: Path):
    found = [f'{path.relative_to(ROOT)}:{line} {value}'
             for path in _modules(scope) for line, value in named_ids(path.read_text(encoding='utf-8'))]
    assert found == [], 'declare a manifest capability (shared/plugin_capabilities.py) instead of naming the plugin'


def test_it_finds_an_id_where_one_is_named_docstrings_and_longer_names_aside():
    plugin = sorted(PLUGIN_IDS)[0]
    source = f'"""{plugin}"""\nA = {plugin!r}\nB = {{{plugin!r}: 1}}\nC = {plugin + "_x"!r}\n'
    assert named_ids(source) == [(2, plugin), (3, plugin)]
