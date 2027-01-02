"""An Understand run's draft at its approval step (7.149.00's path) keeps the approved version's documents its
mappers did not learn again (7.186.00): v1's test-strategy, with its citation, is in v2's draft when the later run's
notes are about conventions only."""
from __future__ import annotations

from typing import Any

from engineering.board.test.table import TABLE
from engineering.knowledge.notes import Note
from engineering.runtime.test.test_engineering_understand_end import (
    ADMIN,
    API,
    API_NOTE,
    CONN,
    LATER_RUN,
    RUN,
    WEB,
    WEB_NOTE,
    World,
    _fan_out,
    _key,
    _meta,
    _notes,
    _task,
    world,
)

__all__ = ['world']   # (the fixture, taken from the end's tests)

V1_TESTS = Note('test-strategy', WEB, 'Tests sit beside the code.', (f'{WEB}/test/app.test.ts:1',), 'tests')
LATER = Note('convention', WEB, 'Routes are named by their path.', (f'{WEB}/src/routes/home.ts:1',), 'naming')


def waiting_at_approval(world: World, run_id: str) -> None:
    """Understand run ``run_id`` waiting at its flow's approval step."""
    _meta(world, run_id, status='needs_human')
    world.client.update_item(
        TableName=TABLE, Key={'pk': {'S': f'WS#default#RUN#{run_id}'}, 'sk': {'S': 'META'}},
        UpdateExpression='SET needs_human = :reason', ExpressionAttributeValues={':reason': {'S': 'flow:approval'}})


def drafted_at_approval(world: World, run_id: str) -> None:
    """Run ``run_id``'s draft at its approval step, drafted."""
    from engineering.runtime.understand_end import DRAFTED, draft_pack
    drafts = draft_pack(run_id, client=world.client, table=TABLE, workspace=world.workspace, store=world.store(),
                        at_approval=True)
    assert drafts.outcome == DRAFTED


def _run_at_approval(world: World, run_id: str, *web_notes: Note) -> None:
    """An Understand run whose mappers are done, waiting at its flow's approval step, then its draft."""
    waiting_at_approval(world, run_id)
    _fan_out(world, (WEB, API), run_id)
    keys = {}
    for task_id, package, agent in (('t-1', WEB, 'mapper-1'), ('t-2', API, 'mapper-2')):
        keys[package] = _key(package, agent, run_id=run_id)
        _task(world, task_id, package, (keys[package],), agent=agent, run_id=run_id)
    _notes(world, keys[WEB], *web_notes)
    _notes(world, keys[API], API_NOTE)
    drafted_at_approval(world, run_id)


def v2_after_a_later_run(world: World) -> Any:
    """v1 drafted at one run's approval step and approved, then a later run's draft at its own: the web package's v2."""
    _run_at_approval(world, RUN, WEB_NOTE, V1_TESTS)
    world.store().approve('default', CONN, WEB, 1, ADMIN)
    _run_at_approval(world, LATER_RUN, LATER)
    return world.store().load('default', CONN, WEB, 2)


def test_the_approval_draft_keeps_v1s_documents_the_run_did_not_learn_again(world: World) -> None:
    v2 = v2_after_a_later_run(world)
    assert (v2.version.status, v2.version.base_version) == ('draft', 1)
    assert v2.pack.documents['test-strategy'] == (V1_TESTS,)
    assert f'`{WEB}/test/app.test.ts:1`' in v2.documents['test-strategy']
    assert [n.claim for n in v2.pack.documents['convention']] == [LATER.claim]
