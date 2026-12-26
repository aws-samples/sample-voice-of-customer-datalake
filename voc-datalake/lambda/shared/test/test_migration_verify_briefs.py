"""(8.00.00) M3's verify (scripts/workspaces/migration_verify.py ``verify_rows``) of the morning brief's copies
(migrate_copy.py ``briefs``): default's ``WS#{d}#BRIEF`` rows read back under the freeze are exactly what the delta
pass recorded; a brief, a subscription or a preferences row missing from default refuses, named by family and count.
Against moto, on M2's briefs step and its delta pass."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType
from typing import Any, Final

import pytest

from shared.test import migration_verify_test_support as support
from shared.test.migrate_scripts import copy_deployment, run_copy_step

HOLDER: Final = 'migration-m3-brf123'
FREEZE: Final = 'frz-2026-12-21T03.00.00'
STEP: Final = 'briefs'
AT: Final = '2026-12-21T03:30:00+00:00'   # the verify's clock: after the delta
ROWS: Final = (
    {'pk': 'BRIEF#sub-ada', 'sk': '2026-12-20', 'status': 'ready', 'headline': 'Example Air: delays up'},
    {'pk': 'BRIEFSUB', 'sk': 'USER#sub-ada', 'hour': 7},
    {'pk': 'USERCTX#sub-ada', 'sk': 'briefing', 'language': 'es'},
    # voc-retention's backfill of the briefs' citation index, done (the step waits for it: 8.00.00 W7b)
    {'pk': 'BRIEFINDEX', 'sk': 'CITATIONS', 'done': True},
)

verify = support.verify   # the verify's fixture, borrowed


@pytest.fixture
def deployment(verify: ModuleType) -> Iterator[Any]:
    """M2's briefs walk, then M3's delta pass of the step under the freeze."""
    for found in copy_deployment(verify.m2, ROWS):
        run_copy_step(verify.m2, STEP, found.store, HOLDER)
        found.store = dataclasses.replace(found.store, delta=FREEZE)
        run_copy_step(verify.m2, STEP, found.store, HOLDER)
        yield found


def _verify(verify: ModuleType, deployment: Any) -> dict[str, Any]:
    return verify.verify_rows(deployment.store, deployment.ws, lambda: True, at=AT,
                              steps={STEP: verify.m2.COPY_STEPS[STEP]})


def test_defaults_brief_copies_verify_as_the_delta_recorded_them(verify, deployment):
    assert _verify(verify, deployment) == {'status': 'ready', 'summary': {'rows_verified': 3, 'tables_verified': 1}}


@pytest.mark.parametrize(('sk', 'family'), [
    ('USER#sub-ada#2026-12-20', 'briefs'), ('SUB#sub-ada', 'brief_subscribers'), ('PREF#sub-ada', 'brief_preferences')])
def test_a_brief_copy_missing_from_default_refuses_named_by_its_family(verify, deployment, sk, family):
    deployment.aggregates.delete_item(Key={'pk': f'WS#{deployment.ws}#BRIEF', 'sk': sk})
    answer = _verify(verify, deployment)
    assert (answer.get('status'), answer.get('reason')) == ('refused', 'rows_differ')
    assert answer.get('differences') == [{'table': 'voc-aggregates', 'family': family, 'missing': 1, 'extra': 0}]
    assert 'sub-ada' not in str(answer)
