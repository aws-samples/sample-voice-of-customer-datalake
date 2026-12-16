"""(7.603.00) Step 7's last check (scripts/workspaces/migration_last_check.py) on the feedback step, whose rule rewrites
each object link to default's copy: digested with the dry run's rule and no object looked at (migrate_copy.py
``copy_transforms``), each source matches what the delta recorded, and no HEAD or listing is asked; an item edited
since is a stop. Against moto, on the feedback step's own world (test_migrate_copy_feedback.py's)."""
from __future__ import annotations

import dataclasses
from types import ModuleType
from typing import Any, Final

from shared.test import migration_verify_test_support as support
from shared.test import test_migrate_copy_feedback as world
from shared.test.migrate_scripts import run_copy_step

HOLDER: Final = world.HOLDER
script = world.script   # the world's fixtures, borrowed
deployment = world.deployment
check = support.last_check_on_world   # the last check, on the world's M2 module

FREEZE: Final = 'frz-2026-12-15T10.00.00'
AT: Final = '2026-12-15T10:30:00+00:00'


def _delta(script: ModuleType, deployment: Any) -> Any:
    assert run_copy_step(script, 'feedback', deployment.store, HOLDER).get('status') == 'ready'
    support.objects_delta_done(deployment, FREEZE)   # the objects' delta walk, first
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    assert run_copy_step(script, 'feedback', store, HOLDER).get('status') == 'ready'
    return store


def test_the_feedback_items_match_the_deltas_records_with_no_object_looked_at(script, check, deployment):
    store = _delta(script, deployment)

    answer, asked = support.watched_step_rows(check, script, store, deployment.ws, step='feedback', at=AT)

    assert answer == {'status': 'ready', 'summary': {'tables_checked': 1}}
    assert asked == []


def test_a_feedback_item_edited_after_the_delta_stops(script, check, deployment):
    store = _delta(script, deployment)
    deployment.tables['voc-feedback'].put_item(Item={**world.ITEMS[0], 'text': 'Edited after the delta'})

    answer = support.step_rows(check, script, store, deployment.ws, step='feedback', at=AT)
    assert (answer.get('differences') or [{}])[0].get('changed') == 1
