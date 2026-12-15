"""(7.603.00) Step 7's last check (scripts/workspaces/migration_last_check.py) on the Radar reviews' step, whose rule
rewrites each review's object links to default's copies as the feedback items' does: digested with the dry run's rule
and no object looked at (migrate_copy.py ``copy_transforms``), each source matches what the delta recorded and no HEAD
or listing is asked; a review edited since is a stop. Against moto, on the step's own world
(test_migrate_copy_radar_reviews.py's)."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType
from typing import Any, Final

import pytest

from shared.test import test_migrate_copy_radar_reviews as world
from shared.test.migrate_scripts import loaded_script
from shared.test.repo_paths import repo_root

script = world.script   # the world's fixtures, borrowed
deployment = world.deployment

FREEZE: Final = 'frz-2026-12-15T12.00.00'
AT: Final = '2026-12-15T12:30:00+00:00'
_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_last_check.py'


@pytest.fixture(scope='module')
def check(script: ModuleType) -> Iterator[ModuleType]:  # noqa: ARG001 - loaded after the world's M2 module
    """The last check, on the same M2 module the world's store was built from."""
    yield from loaded_script('migration_last_check', _SCRIPT, ('migration_last_check', 'migration_verify',
                                                               'migration_routes'))


def _delta(script: ModuleType, deployment: Any) -> Any:
    assert world._run(script, deployment.store).get('status') == 'ready'
    deployment.workspaces.put_item(Item={'pk': f'WS#{deployment.ws}', 'sk': f'MIGRATION#raw-bucket#objects#delta#{FREEZE}',
                                         'done': True, 'pages': 1, 'families': {}})   # the objects' delta walk, first
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    assert world._run(script, store).get('status') == 'ready'
    return store


def _rows(script: ModuleType, check: ModuleType, store: Any, ws: str) -> dict[str, Any]:
    return check.last_check_rows(store, ws, lambda: True, at=AT, steps={world.STEP: script.COPY_STEPS[world.STEP]})


def test_the_radar_reviews_match_the_deltas_records_with_no_object_looked_at(script, check, deployment):
    store = _delta(script, deployment)
    asked: list[str] = []
    watched = dataclasses.replace(store, object_copied=lambda key: asked.append(key) or True,
                                  object_listed=asked.append)

    answer = _rows(script, check, watched, deployment.ws)

    assert answer == {'status': 'ready', 'summary': {'tables_checked': 1}}
    assert asked == []


def test_a_radar_review_edited_after_the_delta_stops(script, check, deployment):
    store = _delta(script, deployment)
    deployment.radar.put_item(Item={**world.REVIEW, 'text': 'Edited after the delta'})

    answer = _rows(script, check, store, deployment.ws)

    assert (answer.get('status'), answer.get('reason')) == ('refused', 'last_check_differs')
    assert (answer.get('differences') or [{}])[0].get('changed') == 1
