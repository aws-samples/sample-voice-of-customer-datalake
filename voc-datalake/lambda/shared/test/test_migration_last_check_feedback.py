"""(7.603.00) Step 7's last check (scripts/workspaces/migration_last_check.py) on the feedback step, whose rule rewrites
each object link to default's copy: digested with the dry run's rule and no object looked at (migrate_copy.py
``copy_transforms``), each source matches what the delta recorded, and no HEAD or listing is asked; an item edited
since is a stop. Against moto, on the feedback step's own world (test_migrate_copy_feedback.py's)."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType
from typing import Any, Final

import pytest

from shared.test import test_migrate_copy_feedback as world
from shared.test.migrate_scripts import loaded_script, run_copy_step
from shared.test.repo_paths import repo_root

HOLDER: Final = world.HOLDER
script = world.script   # the world's fixtures, borrowed
deployment = world.deployment

FREEZE: Final = 'frz-2026-12-15T10.00.00'
AT: Final = '2026-12-15T10:30:00+00:00'
_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_last_check.py'


@pytest.fixture(scope='module')
def check(script: ModuleType) -> Iterator[ModuleType]:  # noqa: ARG001 - loaded after the world's M2 module
    """The last check, on the same M2 module the world's store was built from."""
    yield from loaded_script('migration_last_check', _SCRIPT, ('migration_last_check', 'migration_verify',
                                                               'migration_routes'))


def _delta(script: ModuleType, deployment: Any) -> Any:
    assert run_copy_step(script, 'feedback', deployment.store, HOLDER).get('status') == 'ready'
    deployment.workspaces.put_item(Item={'pk': f'WS#{deployment.ws}', 'sk': f'MIGRATION#raw-bucket#objects#delta#{FREEZE}',
                                         'done': True, 'pages': 1, 'families': {}})   # the objects' delta walk, first
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    assert run_copy_step(script, 'feedback', store, HOLDER).get('status') == 'ready'
    return store


def _rows(script: ModuleType, check: ModuleType, store: Any, ws: str) -> dict[str, Any]:
    return check.last_check_rows(store, ws, lambda: True, at=AT, steps={'feedback': script.COPY_STEPS['feedback']})


def test_the_feedback_items_match_the_deltas_records_with_no_object_looked_at(script, check, deployment):
    store = _delta(script, deployment)
    asked: list[str] = []
    watched = dataclasses.replace(store, object_copied=lambda key: asked.append(key) or True,
                                  object_listed=asked.append)

    answer = _rows(script, check, watched, deployment.ws)

    assert answer == {'status': 'ready', 'summary': {'tables_checked': 1}}
    assert asked == []


def test_a_feedback_item_edited_after_the_delta_stops(script, check, deployment):
    store = _delta(script, deployment)
    deployment.tables['voc-feedback'].put_item(Item={**world.ITEMS[0], 'text': 'Edited after the delta'})

    assert (_rows(script, check, store, deployment.ws).get('differences') or [{}])[0].get('changed') == 1
