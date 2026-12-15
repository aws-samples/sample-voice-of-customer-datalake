"""(7.603.00) Step 7's last check (scripts/workspaces/migration_last_check.py) on the watermarks step: voc-watermarks
keyed by ``source`` alone, its directory row in voc-aggregates no copy; after M2 and M3's delta pass the sources match
what the delta recorded. Against moto, on the watermarks step's own world (test_migrate_copy_watermarks.py's)."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType
from typing import Final

import pytest

from shared.test import test_migrate_copy_watermarks as world
from shared.test.migrate_scripts import loaded_script, run_copy_step
from shared.test.repo_paths import repo_root

HOLDER: Final = world.HOLDER
script = world.script   # the world's fixtures, borrowed
deployment = world.deployment

FREEZE: Final = 'frz-2026-12-15T11.00.00'
AT: Final = '2026-12-15T11:30:00+00:00'
_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_last_check.py'


@pytest.fixture(scope='module')
def check(script: ModuleType) -> Iterator[ModuleType]:  # noqa: ARG001 - loaded after the world's M2 module
    """The last check, on the same M2 module the world's store was built from."""
    yield from loaded_script('migration_last_check', _SCRIPT, ('migration_last_check', 'migration_verify',
                                                               'migration_routes'))


def test_the_watermarks_match_the_deltas_records(script, check, deployment):
    run_copy_step(script, 'watermarks', deployment.store, HOLDER)
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    assert run_copy_step(script, 'watermarks', store, HOLDER).get('status') == 'ready'

    answer = check.last_check_rows(store, deployment.ws, lambda: True, at=AT,
                                   steps={'watermarks': script.COPY_STEPS['watermarks']})

    assert answer == {'status': 'ready', 'summary': {'tables_checked': 1}}
