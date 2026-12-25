"""The two pytest shards CI runs (shared/test/pytest_shard.py) split the suite's test modules without a gap or an overlap.

Walks the tree pytest.ini's ``testpaths`` name (its ``norecursedirs`` and ``--ignore`` folders left out) and checks that
every test module is in exactly one shard, that a planted tree collects that way through the real hook, and that no
``xdist_group`` group would be split between the two shards (a group runs on one worker only inside one run).
"""
from __future__ import annotations

import ast
import configparser
import os
import subprocess
import sys
from fnmatch import fnmatch
from functools import cache
from pathlib import Path

import pytest

from shared.test.pytest_shard import (
    ENV,
    SHARD_ONE,
    SHARD_TWO_INSIDE,
    is_test_module,
    leaves_out,
    selected_shard,
    shard_of,
)

LAMBDA = Path(__file__).resolve().parents[2]
ROOTDIR = LAMBDA.parent   # voc-datalake/, where pytest.ini sets the rootdir
SHARDS = (1, 2)


@cache
def _ini() -> configparser.SectionProxy:
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(ROOTDIR / 'pytest.ini', encoding='utf-8')
    return parser['pytest']


@cache
def _ignored_folders() -> frozenset[str]:
    return frozenset(opt.removeprefix('--ignore=') for opt in _ini()['addopts'].split() if opt.startswith('--ignore='))


def _skipped_folder(path: Path) -> bool:
    return (any(fnmatch(path.name, pattern) for pattern in _ini()['norecursedirs'].split())
            or path.relative_to(ROOTDIR).as_posix() in _ignored_folders())


@cache
def _python_files() -> tuple[Path, ...]:
    """Every .py file under the testpaths, outside the folders pytest does not walk."""
    found: list[Path] = []
    for testpath in _ini()['testpaths'].split():
        for folder, subfolders, files in os.walk(ROOTDIR / testpath):
            subfolders[:] = sorted(name for name in subfolders if not _skipped_folder(Path(folder) / name))
            found.extend(Path(folder) / name for name in sorted(files) if name.endswith('.py'))
    return tuple(found)


def _test_modules() -> list[str]:
    patterns = _ini()['python_files'].split()
    return [path.relative_to(ROOTDIR).as_posix() for path in _python_files() if is_test_module(path, patterns)]


def test_every_test_module_of_the_testpaths_is_in_exactly_one_shard():
    modules = _test_modules()
    kept_by = {module: [shard for shard in SHARDS if not leaves_out(module, shard)] for module in modules}
    assert [module for module, shards in kept_by.items() if len(shards) != 1] == []
    assert len(modules) > 1000   # the walk found the suite, not an empty folder
    assert {shard: sum(shard_of(module) == shard for module in modules) > 100 for shard in SHARDS} == {1: True, 2: True}
    # A renamed folder would move its files to the other shard unnoticed: each folder the rule names still holds tests,
    # and each of shard 2's folders inside shard 1's is inside one of them.
    named = SHARD_ONE + SHARD_TWO_INSIDE
    assert {prefix: any(module.startswith(prefix) for module in modules) for prefix in named} == dict.fromkeys(named, True)
    assert [prefix for prefix in SHARD_TWO_INSIDE if not prefix.startswith(SHARD_ONE)] == []


def test_without_a_shard_nothing_is_left_out():
    assert [module for module in _test_modules() if leaves_out(module, None)] == []


def test_the_variable_names_shard_one_or_two_of_two_and_nothing_else():
    assert [selected_shard(value) for value in (None, '', '1/2', '2/2', ' 2/2 ')] == [None, None, 1, 2, 2]
    for value in ('3/2', '1/3', '0/2', '1', 'one'):
        with pytest.raises(pytest.UsageError, match='must be 1/2 or 2/2'):
            selected_shard(value)


_PLANTED = {
    'lambda/api/test/test_a.py': 'def test_a():\n    assert True\n',
    'lambda/jobs/workspace_export/test/test_b.py': 'def test_b():\n    assert True\n',
    'lambda/jobs/retention/test/test_f.py': 'def test_f():\n    assert True\n',   # shard 2's folder inside shard 1's
    'lambda/jobs/retentions/test_g.py': 'def test_g():\n    assert True\n',   # a prefix of a name, not that folder
    'lambda/shared/test/test_c.py': 'def test_c():\n    assert True\n',
    'plugins/web/d_test.py': 'def test_d():\n    assert True\n',
    'lambda/apis/test_e.py': 'def test_e():\n    assert True\n',   # a prefix of a name, not shard 1's folder
    # Every conftest loads in both shards, as in one run: this one records that it did.
    'lambda/api/test/conftest.py': ("import os, pathlib\n"
                                    "pathlib.Path(os.environ['SHARD_CONFTEST_MARK']).write_text('loaded')\n"),
}


def _collect(tmp_path: Path, shard: str | None) -> tuple[int, list[str], bool]:
    """Exit code, collected test ids and whether the api conftest loaded, of ``--collect-only`` on the planted tree."""
    tree = tmp_path / f'tree-{shard or "all"}'.replace('/', '-')
    tree.mkdir()
    (tree / 'pytest.ini').write_text('[pytest]\ntestpaths = lambda plugins\npython_files = test_*.py *_test.py\n',
                                     encoding='utf-8')
    for relpath, source in _PLANTED.items():
        (tree / relpath).parent.mkdir(parents=True, exist_ok=True)
        (tree / relpath).write_text(source, encoding='utf-8')
    mark = tree / 'conftest-loaded'
    env = {k: v for k, v in os.environ.items() if k not in ('PYTEST_PLUGINS', 'PYTEST_ADDOPTS', 'PYTEST_XDIST_WORKER', ENV)}
    env.update({'PYTHONPATH': str(LAMBDA), 'PYTHONDONTWRITEBYTECODE': '1', 'SHARD_CONFTEST_MARK': str(mark)})
    if shard is not None:
        env[ENV] = shard
    run = subprocess.run(
        [sys.executable, '-B', '-m', 'pytest', '--collect-only', '-q', '-p', 'no:cacheprovider', '-p', 'no:xdist',
         '-p', 'no:cov', '-p', 'shared.test.pytest_shard'],
        cwd=tree, env=env, capture_output=True, text=True, timeout=120, check=False)
    ids = sorted(line.split('::')[0] for line in run.stdout.splitlines() if '::' in line)
    return run.returncode, ids, mark.is_file()


def test_the_hook_collects_each_planted_test_module_in_exactly_one_shard(tmp_path):
    every = sorted(path for path in _PLANTED if not path.endswith('conftest.py'))
    one, two, unset = (_collect(tmp_path, shard) for shard in ('1/2', '2/2', None))
    assert one == (0, ['lambda/api/test/test_a.py', 'lambda/jobs/retentions/test_g.py',
                       'lambda/jobs/workspace_export/test/test_b.py'], True)
    assert two == (0, ['lambda/apis/test_e.py', 'lambda/jobs/retention/test/test_f.py', 'lambda/shared/test/test_c.py',
                       'plugins/web/d_test.py'], True)
    assert unset == (0, every, True)
    assert sorted(one[1] + two[1]) == every


def test_a_malformed_shard_stops_the_run_before_collecting(tmp_path):
    code, ids, _ = _collect(tmp_path, '3/2')
    assert (code, ids) == (4, [])


def _group_calls(path: Path) -> list[ast.Call]:
    source = path.read_text(encoding='utf-8')
    if 'xdist_group' not in source:
        return []
    return [node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute) and node.func.attr == 'xdist_group']


def test_no_xdist_group_spans_both_shards():
    """A group is one module's (``__name__``) or a literal name used in one shard only; a group named any other way, or
    declared outside a test module (a conftest marking tests of several files), cannot be checked and is refused."""
    patterns = _ini()['python_files'].split()
    shards_of_name: dict[str, set[int]] = {}
    unreadable: list[str] = []
    for path in _python_files():
        relpath = path.relative_to(ROOTDIR).as_posix()
        for call in _group_calls(path):
            arg = call.args[0] if call.args else next((kw.value for kw in call.keywords if kw.arg == 'name'), None)
            if not is_test_module(path, patterns):
                unreadable.append(f'{relpath}:{call.lineno} (outside a test module)')
            elif isinstance(arg, ast.Name) and arg.id == '__name__':
                continue
            elif isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                shards_of_name.setdefault(arg.value, set()).add(shard_of(relpath))
            else:
                unreadable.append(f'{relpath}:{call.lineno} (name it __name__ or a string)')
    assert unreadable == []
    assert {name: shards for name, shards in shards_of_name.items() if len(shards) > 1} == {}
