"""(7.603.00) Step 7's last check (scripts/workspaces/migration_last_check.py) on the Radar reviews' step, whose rule
rewrites each review's object links to default's copies as the feedback items' does: digested with the dry run's rule
and no object looked at (migrate_copy.py ``copy_transforms``), each source matches what the delta recorded and no HEAD
or listing is asked; a review edited since is a stop. Against moto, on the step's own world
(test_migrate_copy_radar_reviews.py's)."""
from __future__ import annotations

import dataclasses
from types import ModuleType
from typing import Any, Final

from shared.test import migration_verify_test_support as support
from shared.test import test_migrate_copy_radar_reviews as world

script = world.script   # the world's fixtures, borrowed
deployment = world.deployment
check = support.last_check_on_world   # the last check, on the world's M2 module

FREEZE: Final = 'frz-2026-12-15T12.00.00'
AT: Final = '2026-12-15T12:30:00+00:00'


def _delta(script: ModuleType, deployment: Any) -> Any:
    assert world._run(script, deployment.store).get('status') == 'ready'
    support.objects_delta_done(deployment, FREEZE)   # the objects' delta walk, first
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    assert world._run(script, store).get('status') == 'ready'
    return store


def test_the_radar_reviews_match_the_deltas_records_with_no_object_looked_at(script, check, deployment):
    store = _delta(script, deployment)

    answer, asked = support.watched_step_rows(check, script, store, deployment.ws, step=world.STEP, at=AT)

    assert answer == {'status': 'ready', 'summary': {'tables_checked': 1}}
    assert asked == []


def test_a_radar_review_edited_after_the_delta_stops(script, check, deployment):
    store = _delta(script, deployment)
    deployment.radar.put_item(Item={**world.REVIEW, 'text': 'Edited after the delta'})

    answer = support.step_rows(check, script, store, deployment.ws, step=world.STEP, at=AT)

    assert (answer.get('status'), answer.get('reason')) == ('refused', 'last_check_differs')
    assert (answer.get('differences') or [{}])[0].get('changed') == 1
