"""(7.603.00) Step 7's last check (scripts/workspaces/migration_last_check.py) on the watermarks step: voc-watermarks
keyed by ``source`` alone, its directory row in voc-aggregates no copy; after M2 and M3's delta pass the sources match
what the delta recorded. Against moto, on the watermarks step's own world (test_migrate_copy_watermarks.py's)."""
from __future__ import annotations

from typing import Final

from shared.test import migration_verify_test_support as support
from shared.test import test_migrate_copy_watermarks as world
from shared.test.migrate_scripts import run_copy_step

HOLDER: Final = world.HOLDER
script = world.script   # the world's fixtures, borrowed
deployment = world.deployment
check = support.last_check_on_world   # the last check, on the world's M2 module

FREEZE: Final = 'frz-2026-12-15T11.00.00'
AT: Final = '2026-12-15T11:30:00+00:00'


def test_the_watermarks_match_the_deltas_records(script, check, deployment):
    store = support.delta_after_m2(script, 'watermarks', deployment.store, HOLDER, FREEZE)
    assert run_copy_step(script, 'watermarks', store, HOLDER).get('status') == 'ready'

    answer = check.last_check_rows(store, deployment.ws, lambda: True, at=AT,
                                   steps={'watermarks': script.COPY_STEPS['watermarks']})

    assert answer == {'status': 'ready', 'summary': {'tables_checked': 1}}
