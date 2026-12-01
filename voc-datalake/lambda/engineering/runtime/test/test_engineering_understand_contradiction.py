"""An Understand run's draft at its approval step keeps a cited claim the run contradicts (KB P2): v1's claim stays in
v2's draft and the run's claim on the same subject is flagged against it, not applied. The run's end holds no file
list, so v1's citations are not checked: it is kept, and the approver decides."""
from __future__ import annotations

import json

from engineering.knowledge.notes import Note
from engineering.runtime.test.test_engineering_understand_carry import _run_at_approval
from engineering.runtime.test.test_engineering_understand_end import ADMIN, CONN, LATER_RUN, RUN, WEB, World, world
from engineering.workspace.layout import knowledge_key

__all__ = ['world']   # (the fixture, taken from the end's tests)

ONLY_DIVIDE = Note('convention', WEB, 'Only divide() validates its input.', (f'{WEB}/src/app.ts:12',), 'validation')
NONE_VALIDATE = Note('convention', WEB, 'None of the operations validate their inputs.', (f'{WEB}/src/app.ts:3',),
                     'validation')


def test_the_approval_draft_keeps_v1s_cited_claim_and_flags_the_contradiction(world: World) -> None:
    _run_at_approval(world, RUN, ONLY_DIVIDE)
    world.store().approve('default', CONN, WEB, 1, ADMIN)
    _run_at_approval(world, LATER_RUN, NONE_VALIDATE)
    v2 = world.store().load('default', CONN, WEB, 2)
    assert v2.pack.documents['convention'] == (ONLY_DIVIDE,)
    assert [(f.claim.claim, f.edit.claim, f.since) for f in v2.pack.flagged] == [
        (NONE_VALIDATE.claim, ONLY_DIVIDE.claim, 1)]
    flagged = v2.documents['convention'].split(
        "## Flagged for review: contradicts version 1's claim, which is kept; not applied", 1)
    assert len(flagged) == 2
    assert NONE_VALIDATE.claim in flagged[1]
    pack = json.loads(world.workspace.read_text(knowledge_key('default', CONN, WEB, 2, 'pack.json')) or '')
    assert [f['since'] for f in pack['flagged']] == [1]
