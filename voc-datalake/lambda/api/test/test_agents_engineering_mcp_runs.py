"""MCP for runs (7.53.00) at the Agents API: the routes the global MCP server's engineering tools reach, with the claims
that server sends (``voc:mcp_op`` = one operation, an ``mcp:`` subject acting for the minter, no group), on the
run workspace's world (engineering/test/run_workspace_world.py).

* each route admits the delegated call for its OWN operation only (runs list, overview, retrospective, steering), never
  for another's (``agents_run`` included), never with an old claim's name, never without the claim, never for an
  ``agent:`` principal;
* the signals, go, restart, Stop, answers, board actions and every other engineering route refuse it whatever
  operation it carries;
* its steering is the minter's ``msg.steer`` to the run's conductor, marked as sent over MCP, and logged with ``via``;
* the retrospective (also an administrator's) is Learn's record of the run: failures, scorecards, lessons, the coach;
  (8.00.00) people's reaction to the run's pull request (rejected, heavily edited) among its failures, charged to the
  fixer whose patch the committer pushed, the answer's shape otherwise as before.
"""
from __future__ import annotations

import json
import os
from typing import Any
from unittest.mock import patch

import pytest
from agents_handler_fixtures import ADMIN
from agents_handler_fixtures import call as _call
from engineering_run_workspace_fixture import Bus, Lambdas, reached

from engineering.board.model import Move
from engineering.learning.loop import CHOSEN_SK
from engineering.learning.reactions import ReactionsStore, checked
from engineering.learning.test.test_reaction_failures import CLOSED, edits
from engineering.learning.test.test_reactions import found
from engineering.test import run_workspace_world as world
from shared.agents_engineering_run_routes import CROSS_RUN_UNAVAILABLE, MCP_STEER_MARK
from shared.mcp_global_tools_engineering import ENGINEERING_TOOLS

BASE = f'/agents/engineering/{world.RUN}'
#: The engineering operations a global-MCP tool serves (each tool's one, shared/mcp_global_tools_engineering.py).
ENGINEERING_OPS = frozenset(tool.engineering_op for tool in ENGINEERING_TOOLS)
#: Each operation's route, as its tool calls it.
OWN: dict[str, tuple[str, str, Any]] = {
    'runs_list': ('GET', '/agents/engineering/runs', None),
    'run_get': ('GET', BASE, None),
    'run_analysis': ('GET', f'{BASE}/retrospective', None),
    'run_steer': ('POST', f'{BASE}/steer', {'text': 'Try ops.py first'}),
}
#: The engineering routes no tool reaches: each refuses every delegated call (403).
NEVER: tuple[tuple[str, str, Any], ...] = (
    ('POST', f'{BASE}/signals', {'signal': 'pause'}),
    ('POST', f'{BASE}/go', {}),
    ('POST', f'{BASE}/stop', {}),
    ('POST', f'{BASE}/messages', {'to': 'conductor', 'text': 'x'}),
    ('POST', f'{BASE}/restart', {'mode': 'resume', 'base': 'same', 'confirm': True}),
    ('POST', f'{BASE}/reactions', {}),
    ('GET', f'{BASE}/board', None),
    ('GET', f'{BASE}/conversation', None),
    ('GET', f'{BASE}/reports', None),
    ('GET', f'{BASE}/assertions', None),
    ('GET', f'{BASE}/agents/{world.FIXER}/thread', None),
    ('GET', f'{BASE}/agents/{world.FIXER}/changes', None),
    ('GET', '/agents/engineering/connections', None),
    ('GET', '/agents/engineering/settings', None),
    ('PUT', '/agents/engineering/settings', {'hard_cap': False}),
    ('GET', '/agents/engineering/spend', None),
    # (7.58.00: a role's model in this deployment, an administrator's acting for themselves)
    ('PUT', '/agents/engineering/registry/fixer/model', {'model': 'opus'}),
)


#: The retrospective's fields and each listed failure's: the same with people's reaction failures among them (8.00.00).
RETROSPECTIVE_FIELDS = frozenset({'run_id', 'status', 'ended', 'failure_count', 'failures', 'scorecards', 'coached',
                                  'learned', 'cross_run'})
FAILURE_FIELDS = frozenset({'key', 'task_id', 'attempt', 'role', 'agent', 'version', 'how', 'reason'})
#: The committer's task that pushed the fixer's submitted patch.
PUSH_TASK = 'task-push-paging-fix'


def mcp(op: str | None, **extra: str) -> dict[str, str]:
    """The claims the global MCP server sends for an engineering tool of ``op`` (none: a plain delegated call)."""
    claims = {'sub': 'mcp:tok_1', 'cognito:groups': '', 'email': 'mcp:tok_1', 'voc:acting_subject': 'admin-sub',
              **extra}
    if op is not None:
        claims['voc:mcp_op'] = op
    return claims


api = pytest.fixture(reached, name='api')


@pytest.mark.usefixtures('api')
@pytest.mark.parametrize('op', sorted(OWN))
def test_each_route_admits_the_mcp_tool_of_its_own_operation_only(lambda_context: Any, op: str) -> None:
    method, path, body = OWN[op]
    status, answer = _call(lambda_context, method, path, claims=mcp(op), body=body)
    assert status in (200, 202), answer
    for other in sorted(ENGINEERING_OPS - {op}):
        assert _call(lambda_context, method, path, claims=mcp(other), body=body)[0] == 403, other
    for claims in (mcp(None), mcp('agents_run'), mcp(None, **{'voc:mcp_agent_run': 'true'}),
                   mcp(None, **{'voc:mcp_engineering': op}), mcp(op, sub='agent:ag_1'),
                   mcp(op, **{'voc:acting_subject': ''}), mcp(op, **{'voc:acting_subject': 'mcp:tok_2'}),
                   mcp(f' {op}x')):
        assert _call(lambda_context, method, path, claims=claims, body=body)[0] == 403, claims


@pytest.mark.usefixtures('api')
@pytest.mark.parametrize(('method', 'path', 'body'), NEVER, ids=[f'{m} {p}' for m, p, _ in NEVER])
def test_no_signal_go_restart_stop_answer_or_other_route_is_reachable(lambda_context: Any, method: str, path: str,
                                                                    body: Any) -> None:
    for op in sorted(ENGINEERING_OPS):
        status, answer = _call(lambda_context, method, path, claims=mcp(op), body=body)
        assert status == 403, (op, answer)


def test_the_steering_is_the_minters_to_the_conductor_marked_as_sent_over_mcp(lambda_context: Any,
                                                                            api: tuple[Any, Bus, Lambdas]) -> None:
    _, bus, _ = api
    with patch('shared.agents_engineering_run_routes.logger') as logged:
        status, answer = _call(lambda_context, 'POST', f'{BASE}/steer', claims=mcp('run_steer'),
                               body={'text': '  Try ops.py first ', 'about': world.FIXER})
    assert status == 202, answer
    (entry,) = bus.entries
    sent = json.loads(entry['Detail'])
    assert (sent['type'], sent['from'], sent['to']) == ('msg.steer', {'kind': 'human', 'id': 'admin-sub'},
                                                        {'kind': 'conductor', 'id': world.RUN})
    assert sent['summary'] == f'About {world.FIXER}: {MCP_STEER_MARK}Try ops.py first'
    logged.info.assert_called_once_with('engineering: steering sent over MCP', extra={
        'run_id': world.RUN, 'via': 'mcp:tok_1', 'by': 'admin-sub', 'event_id': answer['message']['event_id']})


def test_an_administrators_steering_carries_no_mark(lambda_context: Any, api: tuple[Any, Bus, Lambdas]) -> None:
    _, bus, _ = api
    assert _call(lambda_context, 'POST', f'{BASE}/steer', claims=ADMIN, body={'text': 'Try ops.py'})[0] == 202
    assert json.loads(bus.entries[0]['Detail'])['summary'] == 'Try ops.py'


@pytest.mark.usefixtures('api')
def test_the_mark_counts_in_the_steerings_one_kilobyte(lambda_context: Any) -> None:
    text = 'x' * (1024 - len(MCP_STEER_MARK) + 1)
    assert _call(lambda_context, 'POST', f'{BASE}/steer', claims=ADMIN, body={'text': text})[0] == 202
    status, answer = _call(lambda_context, 'POST', f'{BASE}/steer', claims=mcp('run_steer'), body={'text': text})
    assert (status, 'at most 1024 bytes' in answer['error']) == (400, True)


@pytest.mark.usefixtures('api')
def test_the_retrospective_carries_the_newest_cross_run_record_of_its_flow_labelled(lambda_context: Any) -> None:
    import boto3

    from engineering.learning import cross_run
    s3 = boto3.client('s3', region_name='us-east-1')
    for week, convergence in (('2026-W45', 'older'), ('2026-W46', 'the fixes converge')):
        s3.put_object(Bucket=world.BUCKET, Key=cross_run.record_key(world.FLOW, week), Body=json.dumps({
            'schema': 'voc-cross-run/1', 'flow': world.FLOW, 'week': week, 'convergence': {'done_rate': 0.5},
            'failures': [{'index': n, 'role': 'fixer', 'kind': 'stalled'} for n in range(30)],
            'analysis': {'label': cross_run.MODEL_LABEL, 'convergence': convergence}}).encode())
    status, answer = _call(lambda_context, 'GET', f'{BASE}/retrospective', claims=mcp('run_analysis'))
    assert status == 200, answer
    summary = answer['cross_run']
    assert (summary['available'], summary['week'], summary['label']) == (True, '2026-W46', cross_run.MODEL_LABEL)
    assert (summary['analysis']['convergence'], len(summary['failures'])) == ('the fixes converge', 20)
    # (a run that follows no flow has none)
    assert CROSS_RUN_UNAVAILABLE == {'available': False, 'reason': 'the run follows no flow'}


@pytest.mark.usefixtures('api')
def test_the_retrospective_is_learns_record_of_the_run(lambda_context: Any) -> None:
    status, answer = _call(lambda_context, 'GET', f'{BASE}/retrospective', claims=ADMIN)
    assert status == 200, answer
    assert (answer['run_id'], answer['status'], answer['ended']) == (world.RUN, 'active', False)
    # (the run follows a flow with no weekly cross-run record yet)
    assert answer['cross_run'] == {'available': False, 'reason': 'no cross-run Learn record of this flow yet'}
    assert answer['coached'] is None   # (Learn has not chosen: the run is live)
    assert answer['learned'] == [{'key': f'{world.FIX_TASK}#1#stalled', 'lesson': (
        'A fixer that stalls on paging: read the helper before the tests.'), 'coach': 'proposed',
        'proposed_version': 4, 'memory_id': 'mem-paging-1', 'at': world.at(40)}]
    assert {line['role'] for line in answer['scorecards']} >= {'fixer'}
    assert all(set(line) == {'role', 'version', 'tasks_done', 'tasks_failed', 'needs_human', 'reposts',
                             'review_rounds', 'attempts', 'cost_usd', 'seconds'} for line in answer['scorecards'])
    assert answer['failure_count'] == len(answer['failures'])
    assert all(set(failure) == {'key', 'task_id', 'attempt', 'role', 'agent', 'version', 'how', 'reason'}
               for failure in answer['failures'])


def test_the_retrospective_names_the_failures_learn_took_to_the_coach(lambda_context: Any,
                                                                     api: tuple[Any, Bus, Lambdas]) -> None:
    built, _, _ = api
    built.client.put_item(TableName=world.TABLE, Item={
        'pk': {'S': f'WS#default#RUN#{world.ENDED_RUN}'}, 'sk': {'S': CHOSEN_SK},
        'keys': {'L': [{'S': 'task-x#1#failed'}]}})
    status, answer = _call(lambda_context, 'GET', f'/agents/engineering/{world.ENDED_RUN}/retrospective',
                           claims=mcp('run_analysis'))
    assert status == 200, answer
    assert (answer['status'], answer['ended'], answer['coached'], answer['learned']) == (
        'stopped', True, ['task-x#1#failed'], [])


@pytest.mark.usefixtures('api')
def test_the_retrospective_of_an_unknown_run_or_off_module_is_404(lambda_context: Any) -> None:
    assert _call(lambda_context, 'GET', '/agents/engineering/01JDZZZZZZZZZZZZZZZZZZZZZZ/retrospective',
                 claims=ADMIN)[0] == 404
    assert _call(lambda_context, 'GET', '/agents/engineering/a.b/retrospective', claims=ADMIN)[0] == 404
    # (inside the api fixture's own patch of the environment: a monkeypatch torn down after it would put the module's
    # 'on' back into os.environ, which every later test of the worker then reads)
    with patch.dict(os.environ, {'ENGINEERING_AGENTS': 'off'}):
        assert _call(lambda_context, 'GET', f'{BASE}/retrospective', claims=mcp('run_analysis'))[0] == 404


def _pushed_fixer_work(client: Any) -> None:
    """The world's run with the work its pull request carries: the fixer's task done on its second attempt (its claim
    and its done move on the board's log), and the committer's done push of that attempt's submitted patch."""
    pk = f'WS#default#RUN#{world.RUN}'
    client.update_item(TableName=world.TABLE, Key={'pk': {'S': pk}, 'sk': {'S': f'TASK#{world.FIX_TASK}'}},
                       UpdateExpression='SET #state = :done REMOVE lease_agent, lease_epoch, lease_expires',
                       ExpressionAttributeNames={'#state': 'state'}, ExpressionAttributeValues={':done': {'S': 'done'}})
    for move in (Move(world.FIX_TASK, 'claimed', world.FIXER, world.at(11), 2, 'claim'),
                 Move(world.FIX_TASK, 'done', world.FIXER, world.at(24), 2, 'move')):
        client.put_item(TableName=world.TABLE, Item=move.item('default', world.RUN))
    client.put_item(TableName=world.TABLE, Item={
        'pk': {'S': pk}, 'sk': {'S': f'TASK#{PUSH_TASK}'}, 'task_id': {'S': PUSH_TASK}, 'role': {'S': 'committer'},
        'state': {'S': 'done'}, 'title': {'S': 'Push the paging fix'}, 'attempt': {'N': '1'},
        'spec': {'S': json.dumps({'patch': world.SUBMITTED_KEY})}, 'updated_at': {'S': world.at(31)}})


def _read_reactions(client: Any, changes: dict[str, Any]) -> None:
    """A recorded reactions read of the run's pull request, as the broker answered it with ``changes``."""
    kept = checked(found(**changes))
    assert kept is not None
    ReactionsStore(client, world.TABLE).record('default', world.RUN, kept, 'schedule', read_at=world.at(60))


@pytest.mark.parametrize(('changes', 'how'), [(CLOSED, 'pr_rejected'), (edits(2, 2, 4), 'heavy_edit')],
                         ids=['closed without its merge', 'heavily edited after its merge'])
def test_the_retrospective_lists_peoples_reaction_as_the_failure_of_the_fixer_whose_patch_was_pushed(
        lambda_context: Any, api: tuple[Any, Bus, Lambdas], changes: dict[str, Any], how: str) -> None:
    built, _, _ = api
    _pushed_fixer_work(built.client)
    _read_reactions(built.client, changes)
    status, answer = _call(lambda_context, 'GET', f'{BASE}/retrospective', claims=ADMIN)
    assert status == 200, answer
    assert (set(answer), answer['failure_count']) == (RETROSPECTIVE_FIELDS, 1)
    [failure] = answer['failures']
    assert set(failure) == FAILURE_FIELDS
    assert (failure['key'], failure['how'], failure['role'], failure['agent'], failure['task_id'],
            failure['attempt']) == (f'{world.FIX_TASK}#2#{how}', how, 'fixer', world.FIXER, world.FIX_TASK, 2)


@pytest.mark.parametrize('changes', [None, edits(1, 1, 4)], ids=['no reactions read', 'lightly edited'])
def test_the_retrospective_lists_no_reaction_failure_without_a_rejection_or_a_heavy_edit(
        lambda_context: Any, api: tuple[Any, Bus, Lambdas], changes: dict[str, Any] | None) -> None:
    built, _, _ = api
    _pushed_fixer_work(built.client)
    if changes is not None:
        _read_reactions(built.client, changes)
    status, answer = _call(lambda_context, 'GET', f'{BASE}/retrospective', claims=ADMIN)
    assert status == 200, answer
    assert (set(answer), answer['failure_count'], answer['failures']) == (RETROSPECTIVE_FIELDS, 0, [])
