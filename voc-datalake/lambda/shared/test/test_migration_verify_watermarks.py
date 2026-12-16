"""(7.603.00) M3's verify of default's rows on the watermarks step (piece 4a's review): voc-watermarks keyed by
``source`` alone, its copies listed in default's directory row in voc-aggregates (a listing row, not a copy); after M2
and M3's delta pass, default's watermarks verify clean, and one changed after the delta is named. Against moto, on the
watermarks step's own world (test_migrate_copy_watermarks.py's)."""
from __future__ import annotations

import dataclasses
from types import ModuleType
from typing import Any, Final

from shared.test import migration_verify_test_support as support
from shared.test import test_migrate_copy_watermarks as world
from shared.test.migrate_scripts import run_copy_step

HOLDER: Final = world.HOLDER
_copied = world._copied
script = world.script   # the world's fixtures, borrowed
deployment = world.deployment
verify = support.verify_on_world   # the verify, on the world's M2 module

FREEZE: Final = 'frz-2026-12-15T07.00.00'
AT: Final = '2026-12-15T07:30:00+00:00'


def _verified(script: ModuleType, verify: ModuleType, deployment: Any) -> dict[str, Any]:
    store = support.delta_after_m2(script, 'watermarks', deployment.store, HOLDER, FREEZE)
    assert run_copy_step(script, 'watermarks', store, HOLDER).get('status') == 'ready'
    return verify.verify_rows(store, deployment.ws, lambda: True, at=AT,
                              steps={'watermarks': script.COPY_STEPS['watermarks']})


def test_the_watermarks_verify_clean_after_their_delta_their_directory_row_not_a_copy(script, verify, deployment):
    answer = _verified(script, verify, deployment)
    assert answer.get('status') == 'ready', answer
    assert (answer.get('summary') or {}).get('rows_verified') == len(_copied(deployment))


def test_a_watermark_changed_after_the_delta_is_named(script, verify, deployment):
    _verified(script, verify, deployment)
    copied = _copied(deployment)
    assert copied, 'the watermarks step copied nothing'
    source, row = next(iter(copied.items()))
    deployment.watermarks.put_item(Item={**row, 'value': 'changed under the freeze'})
    store = dataclasses.replace(deployment.store, delta=FREEZE)
    answer = verify.verify_rows(store, deployment.ws, lambda: True, at=AT,
                                steps={'watermarks': script.COPY_STEPS['watermarks']})
    first = (answer.get('differences') or [{}])[0]
    assert (answer.get('reason'), first.get('missing'), first.get('extra')) == (
        'rows_differ', 1, 1)
    assert source not in str(answer)
