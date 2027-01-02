"""An Understand run's draft at its approval step marks what it kept and dropped (7.210.00): v1's test-strategy, kept,
names version 1 and its commit; the convention document, learned again, lists v1's claim it did not find again. The
run's end holds no file list, so no citation is checked (none marked stale)."""
from __future__ import annotations

import json

from engineering.runtime.test.test_engineering_understand_carry import LATER, v2_after_a_later_run
from engineering.runtime.test.test_engineering_understand_end import (
    CONN,
    SHA,
    WEB,
    WEB_NOTE,
    World,
    world,
)
from engineering.workspace.layout import knowledge_key

__all__ = ['world']   # (the fixture, taken from the end's tests)


def test_the_approval_draft_marks_what_it_kept_and_dropped(world: World) -> None:
    v2 = v2_after_a_later_run(world)
    assert f'Kept from version 1 (built from commit `{SHA[:12]}`)' in v2.documents['test-strategy']
    convention = v2.documents['convention'].split('## Dropped since version 1: not found again by this refresh', 1)
    assert len(convention) == 2
    assert WEB_NOTE.claim in convention[1]
    assert LATER.claim in convention[0]
    pack = json.loads(world.workspace.read_text(knowledge_key('default', CONN, WEB, 2, 'pack.json')) or '')
    assert (set(pack['kept']), 'stale' in pack) == ({'test-strategy'}, False)
