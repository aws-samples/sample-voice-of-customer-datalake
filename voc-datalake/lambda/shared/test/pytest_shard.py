"""A pytest plugin that runs one of the suite's two shards: half of the test files, by path (8.00.00).

CI runs the traced suite in two jobs at once, ``validate (py1)`` and ``validate (py2)``, and a third,
``validate (pycov)``, combines their coverage data and runs the per-file coverage gate on it (scripts/pytest-suite.sh,
docs/coverage-gate.md). Each shard job loads this plugin (``-p shared.test.pytest_shard``, the lambda folder on
``PYTHONPATH``) with ``VALIDATE_PYTEST_SHARD=1/2`` or ``2/2``; with the variable unset the plugin leaves every file in,
and the full gate's one pytest step does not load it.

The rule is path prefixes, so it never goes stale: shard 1 takes the test modules under ``SHARD_ONE`` (the API's and
the jobs' tests) but those under ``SHARD_TWO_INSIDE`` (two jobs' folders), shard 2 every other test module, a new folder
included (a new jobs folder in shard 1). Balanced by measured time (8.00.00): CI run 51624684662 took 1,310 s for shard 1
and 934 s for shard 2 (its timing tests included); the hard delete's and the retention worker's tests, about 200 s of
shard 1's wall there, move to shard 2, for about 1,110 s and 1,135 s.
Only test modules (pytest.ini ``python_files``) are left out of a shard; every folder is still walked, so every
``conftest.py`` loads in both shards, as in one run. A ``@pytest.mark.xdist_group`` group stays on one worker only
inside one shard: every group in the suite is one module's (``xdist_group(__name__)``) or a literal name, and
test_pytest_shard.py checks that no literal name is used in both shards and that the two shards together collect every
test module, each once. A file named on the command line is always collected: pytest asks the hook only about the
files it finds under a folder (the shards run with no path, on pytest.ini's testpaths).
"""
from __future__ import annotations

import os
import re
from fnmatch import fnmatch
from pathlib import Path

import pytest

#: The environment variable naming the shard to run: ``1/2`` or ``2/2`` (unset or empty = every test module).
ENV = 'VALIDATE_PYTEST_SHARD'
#: Shard 1's folders, relative to voc-datalake/ (pytest's rootdir); shard 2 is every other test module.
SHARD_ONE = ('lambda/api/', 'lambda/jobs/')
#: Folders inside ``SHARD_ONE`` whose test modules shard 2 takes (the balance above).
SHARD_TWO_INSIDE = ('lambda/jobs/retention/', 'lambda/jobs/workspace_delete/')
#: The shard this run takes, read once at configure time (None: every test module).
_SHARD = pytest.StashKey[int | None]()


def shard_of(relpath: str) -> int:
    """The shard (1 or 2) of a test module at ``relpath`` (posix, relative to voc-datalake/)."""
    return 1 if relpath.startswith(SHARD_ONE) and not relpath.startswith(SHARD_TWO_INSIDE) else 2


def selected_shard(value: str | None) -> int | None:
    """The shard ``value`` names (``1/2`` -> 1, ``2/2`` -> 2), None for none; any other value is a usage error."""
    if not value:
        return None
    match = re.fullmatch(r'([12])/2', value.strip())
    if match is None:
        raise pytest.UsageError(f'{ENV} must be 1/2 or 2/2 (got {value!r})')
    return int(match.group(1))


def is_test_module(path: Path, patterns: list[str]) -> bool:
    """Whether pytest would collect ``path`` as a test module (``python_files``: ``test_*.py``, ``*_test.py``)."""
    return path.suffix == '.py' and any(fnmatch(path.name, pattern) for pattern in patterns)


def leaves_out(relpath: str, shard: int | None) -> bool:
    """Whether a run of ``shard`` leaves the test module at ``relpath`` out (never without a shard)."""
    return shard is not None and shard_of(relpath) != shard


def pytest_configure(config: pytest.Config) -> None:
    # A malformed value stops the run before anything is collected.
    config.stash[_SHARD] = selected_shard(os.environ.get(ENV))


@pytest.hookimpl   # pytest calls it by its name
def pytest_ignore_collect(collection_path: Path, config: pytest.Config) -> bool | None:
    shard = config.stash.get(_SHARD, None)
    if shard is None or not is_test_module(collection_path, config.getini('python_files')):
        return None
    try:
        relpath = collection_path.relative_to(config.rootpath).as_posix()
    except ValueError:
        return None
    return True if leaves_out(relpath, shard) else None
