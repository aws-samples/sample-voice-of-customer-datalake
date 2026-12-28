"""A workspace's hard delete reaches both keys the feedback re-key left (8.00.00, G22/G23; TENETS.md D5;
shared/feedback_rekey.py): the copy, found on the date index, and its moved original, which holds no index key and is
found through its copy's ``rekey_of``; the workspace's re-key mark goes with its other rows. Another workspace's
original stays."""
from __future__ import annotations

from jobs.workspace_delete.test.conftest import (
    OTHER,
    WS,
    World,
    day,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_workspace,
)
from shared.feedback_rekey import REKEY_OF, REKEYED_TO, mark_key
from shared.ws_repo import WorkspaceScope, date_pk


def _copied(world: World, ws: str, feedback_id: str) -> tuple[dict, dict]:
    """A copy on the date index and its moved original under a brand partition; their keys."""
    scope = WorkspaceScope(ws)
    copy = {'pk': scope.key('SOURCE', 'webscraper'), 'sk': f'FEEDBACK#{feedback_id}'}
    original = {'pk': scope.key('SOURCE', 'Example Air'), 'sk': copy['sk']}
    fields = {'feedback_id': feedback_id, 'source_platform': 'webscraper', 'date': day(0)}
    world.feedback.put_item(Item={**copy, **fields, 'gsi1pk': date_pk(scope, day(0)),
                                  'gsi1sk': f'{day(0)}#{feedback_id}', REKEY_OF: original})
    world.feedback.put_item(Item={**original, **fields, REKEYED_TO: copy})
    return copy, original


def _there(world: World, key: dict) -> bool:
    return 'Item' in world.feedback.get_item(Key=key)


def test_the_copy_its_original_and_the_mark_go(world):
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    event = request_job(world)
    ours = _copied(world, WS, 'rk-1')
    theirs = _copied(world, OTHER, 'rk-2')
    mark = mark_key(WorkspaceScope(WS))
    world.aggregates.put_item(Item={**mark, 'at': day(0)})

    assert run_to_the_end(world, event)[-1]['status'] == 'completed'

    assert not any(_there(world, key) for key in ours)
    assert all(_there(world, key) for key in theirs)
    assert 'Item' not in world.aggregates.get_item(Key=mark)
