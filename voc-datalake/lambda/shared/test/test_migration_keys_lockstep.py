"""LOCKSTEP: the move into default writes the morning brief's and the default agent's seed marker's rows with the keys
the code reads there (8.00.00).

scripts/workspaces/migration_briefs.py spells shared/briefing_store.py's workspace keys itself (an operator script
loaded by path, run against a deployment), and scripts/workspaces/migration_agents.py spells shared/agent_seed.py's
deployment marker and its workspace registry row; a drift would copy the rows where no reader looks. This test holds
each copy equal to the code's constant.
"""
from __future__ import annotations

import sys
from collections.abc import Iterator
from types import ModuleType

import pytest

from shared import agent_seed, briefing_store
from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

SCRIPTS = repo_root() / 'scripts' / 'workspaces'
#: What loading the two scripts brings in by name (removed again after this module).
BRINGS = ('migration_briefs', 'migration_agents', 'migration_copy')


def _script(name: str) -> Iterator[ModuleType]:
    """``name`` loaded by path, with scripts/workspaces on ``sys.path`` for its own ``import migration_copy`` (taken
    off again after: loaded_script restores the path it saw, which already holds this entry)."""
    saved = list(sys.path)
    sys.path.insert(0, str(SCRIPTS))
    try:
        yield from loaded_script(name, SCRIPTS / f'{name}.py', BRINGS)
    finally:
        sys.path[:] = saved


@pytest.fixture(scope='module')
def briefs() -> Iterator[ModuleType]:
    yield from _script('migration_briefs')


@pytest.fixture(scope='module')
def agents() -> Iterator[ModuleType]:
    yield from _script('migration_agents')


@pytest.mark.parametrize('name', ['WORKSPACE_PART', 'READER_SK_PREFIX', 'WORKSPACE_SUBSCRIBER_SK_PREFIX',
                                  'PREFERENCES_SK_PREFIX', 'BRIEF_PK_PREFIX', 'SUBSCRIBER_SK_PREFIX'])
def test_the_brief_rows_are_copied_under_the_keys_the_brief_reads(briefs: ModuleType, name: str) -> None:
    assert getattr(briefs, name) == getattr(briefing_store, name)


def test_the_seed_marker_is_copied_where_a_workspace_reads_it(agents: ModuleType) -> None:
    assert agents.WORKSPACE_SEED_SK == agent_seed.WORKSPACE_SEED_SK
    assert dict(agents.DEPLOYMENT_SEED_KEY) == dict(agent_seed.DEFAULT_SEED.key)
