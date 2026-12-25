"""A mapper's sparse checkout holds the repository's CI folders (the .github release's must-fix, voc-lead 13:35: the
tests mapper's checkout was ``sparse-checkout set -- tests``, so it held tests/ and the top-level files only; the CI
files its opening names, that write_notes checks a claim of absence against, and that a citation may name were never
in it, and the b- run's claim "No CI configuration file is present" would have been written again).

``checkout.checkout_paths`` adds ``REPOSITORY_FOLDERS`` to a mapper's sparse paths, and the supervisor boots its
checkout with them; every other role's checkout, and a task with no paths (the whole tree), is as before.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from engineering.runtime.checkout import (
    CHECKOUT_DIR,
    MAX_SPARSE_PATHS,
    REPOSITORY_FOLDERS,
    checkout_commands,
    checkout_paths,
)
from engineering.runtime.harness.role_tools import ci_files
from engineering.runtime.harness.workspace import Workspace
from engineering.runtime.interface import AgentSpec
from engineering.runtime.test.local_runtime import LocalAgentRuntime
from engineering.runtime.test.test_engineering_checkout import _run, _run_command

SPEC = AgentSpec(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='mapper-2', role='mapper', task_id='task-2',
                 language='python', egress=(), connection='repo-1')
#: The b- run's repository, in short: calculator/, tests/, a top-level pyproject and the workflow that runs the tests.
SETUP = '''
import pathlib
for path, text in (("calculator/ops.py", "def add(a, b):\\n    return a + b\\n"),
                   ("tests/test_ops.py", "def test_add():\\n    assert True\\n"),
                   ("pyproject.toml", "[tool.pytest.ini_options]\\n"),
                   (".github/workflows/test.yml", "name: test\\njobs:\\n  test:\\n    steps:\\n      - run: pytest\\n")):
    pathlib.Path("origin", path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path("origin", path).write_text(text)
'''


def _mapper_checkout(paths: list[str]) -> Path:
    """The b- run's repository checked out for the tests mapper with ``paths`` as its sparse paths: the working tree."""
    runtime = LocalAgentRuntime()
    vm = runtime.run(SPEC)
    # (the repository written, committed once, and cloned bare as the cache the checkout reads)
    git = ('git', '-c', 'user.name=Example', '-c', 'user.email=dev@example.org', '-c', 'init.defaultBranch=main')
    for step in ((sys.executable, '-c', SETUP), (*git, 'init', '--quiet', 'origin'), (*git, '-C', 'origin', 'add', '.'),
                 (*git, '-C', 'origin', 'commit', '--quiet', '-m', 'first'),
                 (*git, 'clone', '--quiet', '--bare', 'origin', 'cache.git')):
        _run(runtime, vm, *step)
    commit = _run(runtime, vm, 'git', '-C', 'origin', 'rev-parse', 'HEAD').stdout_tail.strip()
    for command in checkout_commands(commit, paths, 0, source=f'file://{vm.endpoint}/cache.git'):
        _run_command(runtime, vm, command)
    return Path(vm.endpoint) / CHECKOUT_DIR


def test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow() -> None:
    tree = _mapper_checkout(checkout_paths('mapper', ['tests']))
    assert (tree / '.github' / 'workflows' / 'test.yml').is_file()
    assert (tree / 'tests' / 'test_ops.py').is_file()
    assert not (tree / 'calculator').exists()   # (another shard's code stays out)
    assert ci_files(Workspace(str(tree)).list) == ['.github/workflows/test.yml']


def test_the_shard_alone_holds_no_ci_file() -> None:
    # (the checkout before the fix: what the mapper saw in the b- run)
    tree = _mapper_checkout(['tests'])
    assert not (tree / '.github').exists()
    assert ci_files(Workspace(str(tree)).list) == []


@pytest.mark.parametrize(('role', 'paths', 'expected'), [
    ('mapper', ['tests'], ['tests', *REPOSITORY_FOLDERS]),
    ('mapper', ['tests', '.github/'], ['tests', '.github/', '.circleci', '.buildkite']),
    ('mapper', [], []),
    ('fixer', ['src'], ['src']),
    ('understander', ['tests'], ['tests']),
], ids=['a-mappers-shard', 'a-folder-it-names', 'the-whole-tree', 'a-fixer', 'another-role'])
def test_only_a_mappers_checkout_adds_the_ci_folders(role: str, paths: list[str], expected: list[str]) -> None:
    assert checkout_paths(role, paths) == expected


def test_a_mappers_paths_stay_within_the_sparse_paths_bound() -> None:
    shards = [f'p{n}' for n in range(MAX_SPARSE_PATHS)]
    assert checkout_paths('mapper', shards) == shards
    assert len(checkout_paths('mapper', shards[:-1])) == MAX_SPARSE_PATHS


def test_the_supervisor_boots_a_mappers_checkout_with_the_ci_folders() -> None:
    from engineering.runtime.supervisor import AgentSession, Supervisor
    seen: list[list[str]] = []
    supervisor = Supervisor.__new__(Supervisor)
    object.__setattr__(supervisor, 'checkout', lambda _commit, paths, _generation: seen.append(list(paths)) or [])
    session = AgentSession.__new__(AgentSession)
    for role in ('mapper', 'fixer'):
        object.__setattr__(session, 'role', role)
        object.__setattr__(session, 'paths', ('tests',))
        object.__setattr__(session, 'commit', 'c' * 40)
        object.__setattr__(session, 'cache_generation', 0)
        object.__setattr__(session, 'harness', ('harness',))
        supervisor._boot_commands(session)
    assert seen == [['tests', *REPOSITORY_FOLDERS], ['tests']]
