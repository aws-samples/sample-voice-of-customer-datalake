"""The source scans' shared trees (shared/test/source_trees.py): a tree is reused only while its file is unchanged."""
from __future__ import annotations

import ast
import os

import pytest

from shared.test.source_trees import FileScan, SourceTrees


def _names(tree: ast.Module) -> list[str]:
    return [node.name for node in tree.body if isinstance(node, ast.FunctionDef)]


@pytest.fixture
def module(tmp_path):
    path = tmp_path / 'module.py'
    path.write_text('def a(): ...\n', encoding='utf-8')
    return path


def test_an_unchanged_file_is_parsed_once(module):
    path = module
    trees = SourceTrees()
    first = trees.parse(path)
    assert trees.parse(path) is first
    assert _names(first) == ['a']


def test_an_edited_file_is_parsed_again(module):
    path = module
    trees = SourceTrees()
    trees.parse(path)
    path.write_text('def a(): ...\ndef b(): ...\n', encoding='utf-8')
    assert _names(trees.parse(path)) == ['a', 'b']


def test_an_edit_of_the_same_size_is_seen_by_its_modification_time(module):
    path = module
    trees = SourceTrees()
    trees.parse(path)
    stat = path.stat()
    path.write_text('def b(): ...\n', encoding='utf-8')
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000))
    assert _names(trees.parse(path)) == ['b']


def test_cleared_trees_are_parsed_again(module):
    path = module
    trees = SourceTrees()
    first = trees.parse(path)
    trees.clear()
    again = trees.parse(path)
    assert again is not first
    assert _names(again) == ['a']


def test_a_derived_value_is_computed_once_per_tree_and_again_after_an_edit(module):
    trees = SourceTrees()
    computed: list[ast.Module] = []

    def names(tree: ast.Module) -> list[str]:
        computed.append(tree)
        return _names(tree)

    derived = trees.derive(names)
    assert derived(module) == ['a']
    assert derived(module) == ['a']
    assert len(computed) == 1
    module.write_text('def a(): ...\ndef b(): ...\n', encoding='utf-8')
    assert derived(module) == ['a', 'b']
    trees.clear()
    assert derived(module) == ['a', 'b']
    assert len(computed) == 3


def test_a_file_scan_computes_once_per_version_of_the_file(module):
    computed: list[str] = []

    def names(path, source: str) -> list[str]:
        computed.append(path.name)
        return _names(ast.parse(source))

    scan = FileScan(names)
    assert scan(module) == ['a']
    assert scan(module) == ['a']
    assert computed == ['module.py']
    module.write_text('def b(): ...\n', encoding='utf-8')
    os.utime(module, ns=(0, module.stat().st_mtime_ns + 1_000_000))
    assert scan(module) == ['b']
    assert computed == ['module.py', 'module.py']
