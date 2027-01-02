"""The board ops for the run's coordinator and the harness: the coordinate task (only the run's start writes it, only
the coordinator claims it), the claim answered again for its live holder, ``tasks``, ``launch`` (through the runtime's
launch action only, recorded once per attempt) and ``knowledge`` (the caller's own task's paths, or the root)."""
from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from itertools import count
from typing import Any

import boto3
import pytest
from botocore.exceptions import ReadTimeoutError

from engineering.board.api import (
    LAUNCH_READ_TIMEOUT_SECONDS,
    NO_START_RECORD,
    BoardApi,
    LambdaLauncher,
    launch_client_config,
    repost_task,
)
from engineering.board.inbox import Inbox
from engineering.board.model import task_key
from engineering.board.store import COORDINATE_TASK, MAX_AGENTS, BoardError, BoardStore
from engineering.board.test.table import RUN, TABLE, engineering_table
from engineering.board.test.test_progress_repost import Bus
from engineering.bus.publish import EventBridgePublisher
from engineering.connectors.identity import Caller
from engineering.knowledge.notes import Note
from engineering.knowledge.reduce import reduce_package
from engineering.knowledge.store import Actor, PackConflict, PackError, PackNotFound, PackStore, PackUnavailable
from engineering.knowledge.test.fixtures import pack_tables
from engineering.knowledge.workspaces import ROOT
from engineering.rows import run_pk
from engineering.test.run_fixture import LambdaClient

WS = 'default'
COORDINATOR = Caller('coordinator', RUN, 1)   # (coordinator-1: the run's start launches it)
FIXER = Caller('fixer', RUN, 1)
LAUNCHED = Caller('fixer', RUN, 2)   # (fixer-2: the run's first launch, numbered after coordinator-1)
AT = '2026-11-12T09:00:00+00:00'



class Launcher:
    """The runtime's launch: records each request and answers it booting."""

    def __init__(self) -> None:
        self.requests: list[Mapping[str, Any]] = []

    def launch(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        self.requests.append(request)
        return {'run_id': request['run_id'], 'agent_id': request['agent_id'], 'status': 'booting'}


@dataclass(frozen=True)
class Pack:
    version: int
    text: str


#: Packages the fake store cannot read (its own faults, not the caller's).
FAULTS: dict[str, type[PackError]] = {'gone': PackNotFound, 'changed': PackConflict, 'unreadable': PackUnavailable}


class Knowledge:
    def __init__(self) -> None:
        self.reads: list[tuple[str, str, str]] = []

    def for_agent(self, ws: str, connection: str, package: str) -> Pack | None:
        self.reads.append((ws, connection, package))
        if package == 'bad':
            raise PackError('not a valid package')
        if package in FAULTS:
            raise FAULTS[package]('the approved version cannot be read')
        return Pack(3, f'<<DATA {package}>>') if package != 'none' else None


@dataclass
class Board:
    client: Any
    store: BoardStore
    api: BoardApi
    launcher: Launcher
    knowledge: Any


def _start(client: Any, store: BoardStore) -> None:
    """The run's start: META (as the run start writes it, with its commit and connection, and agent_count 1: its
    coordinator, coordinator-1, is the run's first agent) and the coordinate task,
    put as ``RunStore.start`` puts its rows: one transaction through a resource table's client."""
    client.update_item(TableName=TABLE, Key={'pk': {'S': run_pk(WS, RUN)}, 'sk': {'S': 'META'}},
                       UpdateExpression='SET #c = :commit, #n = :connection, agent_count = :one',
                       ExpressionAttributeNames={'#c': 'commit', '#n': 'connection'},
                       ExpressionAttributeValues={':commit': {'S': 'a' * 40}, ':connection': {'S': 'repo-1'},
                                                  ':one': {'N': '1'}})
    table = boto3.resource('dynamodb', region_name='us-east-1').Table(TABLE)
    table.meta.client.transact_write_items(TransactItems=[
        {'Put': {'TableName': TABLE, 'Item': item, 'ConditionExpression': 'attribute_not_exists(pk)'}}
        for item in store.coordinate_items(WS, RUN, at=AT)])


def _board(client: Any, knowledge: Any) -> Board:
    ids = count(1)
    store = BoardStore(client, TABLE, new_id=lambda: f'task-{next(ids)}')
    _start(client, store)
    launcher = Launcher()
    api = BoardApi(store, EventBridgePublisher(Bus(), 'voc-engineering', 'voc.engineering/board'),
                   Inbox(client, TABLE), launcher=launcher, knowledge=knowledge,
                   skill=lambda role: f'{role}-skill')   # (the roles' skills, as phase 3 writes them)
    return Board(client, store, api, launcher, knowledge)


@pytest.fixture
def run() -> Iterator[Board]:
    with engineering_table() as client:
        yield _board(client, Knowledge())


def call(board: Board, caller: Caller, **body: Any) -> tuple[int, dict[str, Any]]:
    answer = board.api.handle_request(caller, json.dumps(body))
    return answer['statusCode'], json.loads(answer['body'])


def fixer_task(board: Board, paths: list[str] | None = None) -> str:
    spec: dict[str, Any] = {'issue': 1} if paths is None else {'issue': 1, 'paths': paths}
    status, body = call(board, COORDINATOR, op='post', role='fixer', title='Fix the page size', spec=spec)
    assert status == 200
    return body['task']['task_id']


def person_held_task(board: Board) -> str:
    """A fixer task a person (``PERSON``) took."""
    task_id = fixer_task(board)
    board.store.take(WS, RUN, task_id, actor=PERSON)
    return task_id


# --- the coordinate task ----------------------------------------------------------------------------------------

def test_the_run_start_writes_the_coordinate_task_for_the_coordinator_alone(run: Board) -> None:
    assert not any(isinstance(value, dict) for item in run.store.coordinate_items(WS, RUN, at=AT)
                   for value in item.values())   # (plain values: the resource client serializes them)
    task = run.store.task(WS, RUN, COORDINATE_TASK)
    assert (task.role, task.state, task.attempt, task.posted_by) == ('coordinator', 'open', 1, 'run-start')
    assert run.store.history(WS, RUN)[COORDINATE_TASK][0].op == 'start'
    status, _ = call(run, FIXER, op='claim', task_id=COORDINATE_TASK)
    assert status == 403
    status, body = call(run, COORDINATOR, op='claim', task_id=COORDINATE_TASK)
    assert (status, body['task']['lease']['agent']) == (200, 'coordinator-1')
    assert call(run, COORDINATOR, op='renew', task_id=COORDINATE_TASK, epoch=1)[0] == 200
    assert call(run, COORDINATOR, op='progress', task_id=COORDINATE_TASK, epoch=1, step='Planning')[0] == 200


def test_the_coordinate_task_records_the_coordinator_its_start_launched(run: Board) -> None:
    task = run.store.task(WS, RUN, COORDINATE_TASK)
    assert (task.launched_agent, task.launched_attempt, task.launched_paths, task.launched_language) == (
        'coordinator-1', 1, (), '')


def test_a_coordinator_dead_before_its_claim_is_reposted_and_the_runtime_launches_the_next(run: Board) -> None:
    """A person's Resume of a run whose coordinator is gone: the runtime re-posts the coordinate task at the attempt
    it judged, then records a new coordinator on it (``launch_coordinator``), never through a board op."""
    reposted = run.store.repost(WS, RUN, COORDINATE_TASK, reason='the coordinator is gone', attempt=1)
    assert (reposted.state, reposted.attempt) == ('open', 2)
    with pytest.raises(BoardError, match='attempt 2, not 1'):
        run.store.launch_coordinator(WS, RUN, attempt=1)   # (a Resume judging the attempt before: fenced)
    launched = run.store.launch_coordinator(WS, RUN, attempt=2)
    again = run.store.launch_coordinator(WS, RUN, attempt=2)   # (a retried Resume: the same coordinator)
    assert (launched.launched_agent, launched.launched_attempt, again.launched_agent) == (
        'coordinator-2', 2, 'coordinator-2')
    launches = [move for move in run.store.history(WS, RUN)[COORDINATE_TASK] if move.op == 'launch']
    assert [(move.actor, move.reason) for move in launches] == [('runtime', 'launched coordinator-2')]   # (once)
    meta = run.client.get_item(TableName=TABLE, Key={'pk': {'S': run_pk(WS, RUN)}, 'sk': {'S': 'META'}})['Item']
    assert meta['agent_count'] == {'N': '2'}   # (the retry took no number)
    # The board's own launch op still refuses the coordinator's role, even to the run's current coordinator.
    assert call(run, Caller('coordinator', RUN, 2), op='launch', task_id=COORDINATE_TASK, role='coordinator',
                language='python', paths=[])[0] == 400


def test_a_replaced_coordinator_is_refused_every_op_and_the_new_one_works(run: Board) -> None:
    """After the runtime re-posts the coordinate task and records a new coordinator, the old one's session (still
    alive, say) can no longer post, list, launch, read knowledge, read its inbox or claim the coordinate task."""
    task_id = fixer_task(run)

    def old_ones() -> list[tuple[int, bool]]:
        answers = [call(run, COORDINATOR, op='post', role='fixer', title='More', spec={'issue': 2}),
                   call(run, COORDINATOR, op='tasks'),
                   call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[]),
                   call(run, COORDINATOR, op='knowledge', package=''),
                   call(run, COORDINATOR, op='inbox', after=0),
                   call(run, COORDINATOR, op='claim', task_id=COORDINATE_TASK)]
        return [(status, 'another coordinator' in body['error']) for status, body in answers]

    run.store.repost(WS, RUN, COORDINATE_TASK, reason='the coordinator is gone', attempt=1)
    # Between the re-post and the new coordinator's record, the old one is no longer the run's either.
    assert old_ones() == [(403, True)] * 6
    run.store.launch_coordinator(WS, RUN, attempt=2)
    assert old_ones() == [(403, True)] * 6
    new = Caller('coordinator', RUN, 2)
    assert call(run, new, op='claim', task_id=COORDINATE_TASK)[0] == 200
    assert call(run, new, op='tasks')[0] == 200


def test_a_repost_names_who_made_it_the_supervisor_unless_a_person_is_given(run: Board) -> None:
    """D4: the supervisor's own re-posts, and a person's Resume that replaces a failed coordinator."""
    task_id = fixer_task(run)
    call(run, FIXER, op='claim', task_id=task_id)
    assert run.store.repost(WS, RUN, task_id, reason='crashed', attempt=1).updated_by == 'supervisor'
    task = run.store.repost(WS, RUN, COORDINATE_TASK, reason='gone', attempt=1, actor='admin-1')
    last = run.store.history(WS, RUN)[COORDINATE_TASK][-1]
    assert (task.updated_by, last.op, last.actor) == ('admin-1', 'repost', 'admin-1')
    assert run.store.history(WS, RUN)[task_id][-1].actor == 'supervisor'


def test_the_supervisors_repost_of_the_coordinate_task_publishes_nothing(run: Board) -> None:
    """No role reads a task.posted for it (the bus has no queue role coordinator): written, never published."""
    bus = Bus()
    supervisor = EventBridgePublisher(bus, 'voc-engineering', 'voc.engineering/supervisor')
    other = fixer_task(run)
    call(run, FIXER, op='claim', task_id=other)
    task = repost_task(run.store, supervisor, WS, RUN, COORDINATE_TASK, 'the coordinator kept crashing', 1)
    assert (task.state, task.attempt, bus.entries) == ('open', 2, [])
    repost_task(run.store, supervisor, WS, RUN, other, 'the lease ran out', 1)
    assert [message.type for message in bus.messages()] == ['task.posted']   # (any other task: as before)


def test_the_coordinate_tasks_claim_checks_its_coordinator_in_the_write_itself(run: Board) -> None:
    """A re-post landing between the API's check and the claim: the store's own condition refuses the old one."""
    run.store.repost(WS, RUN, COORDINATE_TASK, reason='the coordinator is gone', attempt=1)
    run.store.launch_coordinator(WS, RUN, attempt=2)
    with pytest.raises(BoardError, match='not open'):
        run.store.claim(WS, RUN, COORDINATE_TASK, role='coordinator', agent='coordinator-1')
    assert run.store.claim(WS, RUN, COORDINATE_TASK, role='coordinator', agent='coordinator-2').lease_agent == \
        'coordinator-2'


def test_a_new_coordinator_is_only_for_an_open_coordinate_task(run: Board) -> None:
    assert call(run, COORDINATOR, op='claim', task_id=COORDINATE_TASK)[0] == 200
    with pytest.raises(BoardError, match='only an open task'):
        run.store.launch_coordinator(WS, RUN, attempt=1)


def test_the_stores_own_launch_never_numbers_a_coordinator(run: Board) -> None:
    """The store's guard, below the API's role check: only ``launch_coordinator`` records one."""
    with pytest.raises(BoardError, match='comes from the run, never from a launch'):
        run.store.launch(WS, RUN, COORDINATE_TASK, role='coordinator', actor='coordinator-1')
    meta = run.client.get_item(TableName=TABLE, Key={'pk': {'S': run_pk(WS, RUN)}, 'sk': {'S': 'META'}})['Item']
    assert meta['agent_count'] == {'N': '1'}   # (no number taken)


def test_nobody_posts_a_coordinate_task_and_the_coordinator_claims_nothing_else(run: Board) -> None:
    assert call(run, COORDINATOR, op='post', role='coordinator', title='x', spec={'a': 1})[0] == 403
    with pytest.raises(BoardError):
        run.store.post(WS, RUN, role='coordinator', title='x', spec={'a': 1}, parent_task='', priority=0, actor='x')
    task_id = fixer_task(run)
    assert call(run, COORDINATOR, op='claim', task_id=task_id)[0] == 403


# --- the claim answered again for its live holder ---------------------------------------------------------------

def test_the_holder_claiming_again_reads_its_task_and_epoch_until_it_ends(run: Board) -> None:
    task_id = fixer_task(run)
    assert call(run, FIXER, op='claim', task_id=task_id)[0] == 200
    for to in ('in_progress', 'in_review'):
        assert call(run, FIXER, op='move', task_id=task_id, epoch=1, to=to)[0] == 200
        status, body = call(run, FIXER, op='claim', task_id=task_id)
        assert (status, body['task']['state'], body['task']['lease']['epoch']) == (200, to, 1)
    assert call(run, Caller('fixer', RUN, 2), op='claim', task_id=task_id)[0] == 409   # (another agent)
    assert call(run, FIXER, op='move', task_id=task_id, epoch=1, to='done')[0] == 200
    assert call(run, FIXER, op='claim', task_id=task_id)[0] == 409   # (an ended task)


def test_a_claim_answers_the_runs_issue_and_how_its_pull_request_opens_from_its_meta(run: Board) -> None:
    # (7.71.02) Its META as the run's start writes them: the issue it starts from, and its pull request's mode.
    task_id = fixer_task(run)
    status, body = call(run, FIXER, op='claim', task_id=task_id)
    assert (status, 'run' in body, body['run']) == (200, True, {})   # (a run with neither: nothing to name)
    run.client.update_item(TableName=TABLE, Key={'pk': {'S': run_pk(WS, RUN)}, 'sk': {'S': 'META'}},
                           UpdateExpression='SET issue = :issue, pull_request = :mode',
                           ExpressionAttributeValues={':issue': {'M': {'number': {'N': '7'}, 'host': {'S': 'github'}}},
                                                      ':mode': {'S': 'ready'}})
    assert call(run, FIXER, op='claim', task_id=task_id)[1]['run'] == {'issue': 7, 'pull_request': 'ready'}
    # (only a claim answers them)
    assert 'run' not in call(run, FIXER, op='renew', task_id=task_id, epoch=1)[1]


# --- the claim and the launch recorded on the task --------------------------------------------------------------

def _launch(run: Board, task_id: str) -> str:
    status, body = call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])
    assert status == 200
    return body['agent_id']


def test_a_task_launched_at_its_attempt_is_claimed_by_that_agent_alone(run: Board) -> None:
    task_id = fixer_task(run)
    assert _launch(run, task_id) == 'fixer-2'
    status, body = call(run, FIXER, op='claim', task_id=task_id)
    assert (status, 'launched for another agent' in body['error']) == (409, True)
    first = call(run, LAUNCHED, op='claim', task_id=task_id)
    again = call(run, LAUNCHED, op='claim', task_id=task_id)   # (a retry after a lost answer: the same lease)
    assert (first[0], again[0], again[1]['task']['lease']) == (200, 200, first[1]['task']['lease'])


def test_a_task_with_no_launch_at_its_attempt_is_any_agents_of_its_role(run: Board) -> None:
    task_id = fixer_task(run)
    assert call(run, FIXER, op='claim', task_id=task_id)[0] == 200   # (nothing launched for it)


def test_an_agent_launched_for_an_older_attempt_never_claims_the_task_again(run: Board) -> None:
    """Re-posted after its launched agent died before its claim: that agent's late claim at the next attempt is
    refused, whether or not the next attempt has a launch yet; another agent claims it while none is recorded."""
    task_id = fixer_task(run)
    _launch(run, task_id)
    run.store.repost(WS, RUN, task_id, reason='crashed before its claim', attempt=1)
    status, body = call(run, LAUNCHED, op='claim', task_id=task_id)
    assert (status, 'moved on past the attempt' in body['error']) == (409, True)
    with pytest.raises(BoardError, match='moved on past the attempt'):
        run.store.claim(WS, RUN, task_id, role='fixer', agent='fixer-2')
    assert _launch(run, task_id) == 'fixer-3'
    assert call(run, LAUNCHED, op='claim', task_id=task_id)[0] == 409
    assert call(run, FIXER, op='claim', task_id=task_id)[0] == 409   # (fixer-3's now)
    assert call(run, Caller('fixer', RUN, 3), op='claim', task_id=task_id)[0] == 200


def test_the_agent_launched_before_a_person_took_and_gave_back_the_task_claims_it_no_more(run: Board) -> None:
    task_id = fixer_task(run)
    _launch(run, task_id)
    run.store.take(WS, RUN, task_id, actor=PERSON)
    run.store.release(WS, RUN, task_id, actor=PERSON)   # (open again at attempt 2, the launch still attempt 1's)
    assert call(run, LAUNCHED, op='claim', task_id=task_id)[0] == 409
    assert run.store.task(WS, RUN, task_id).lease_agent == ''


def test_the_claims_launch_rule_holds_in_the_write_itself(run: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    """A launch landing between the claim's read and its write: the write's own condition refuses another agent."""
    task_id = fixer_task(run)
    before = run.store.task(WS, RUN, task_id)   # (read before the launch: nothing recorded)
    _launch(run, task_id)
    real, reads = run.store.task, count()
    monkeypatch.setattr(run.store, 'task', lambda *args: before if next(reads) == 0 else real(*args))
    with pytest.raises(BoardError, match='not open'):
        run.store.claim(WS, RUN, task_id, role='fixer', agent='fixer-1')
    monkeypatch.undo()
    assert run.store.task(WS, RUN, task_id).lease_agent == ''
    assert run.store.claim(WS, RUN, task_id, role='fixer', agent='fixer-2').lease_agent == 'fixer-2'


# --- tasks ------------------------------------------------------------------------------------------------------

def test_only_the_coordinator_lists_its_runs_tasks(run: Board) -> None:
    task_id = fixer_task(run)
    status, body = call(run, COORDINATOR, op='tasks')
    assert status == 200
    assert {(t['task_id'], t['role'], t['state'], t['attempt']) for t in body['tasks']} == {
        (COORDINATE_TASK, 'coordinator', 'open', 1), (task_id, 'fixer', 'open', 1)}
    assert call(run, FIXER, op='tasks')[0] == 403


def _agents(run: Board) -> dict[str, Any]:
    return {t['task_id']: t['agent'] for t in call(run, COORDINATOR, op='tasks')[1]['tasks']}


def test_the_coordinators_board_says_who_works_on_each_task(run: Board) -> None:
    # (7.54.00: whom its wait_for_agents waits for, and whom it steers)
    task_id = fixer_task(run)
    assert _agents(run)[task_id] is None                     # posted: no agent launched yet
    _launch(run, task_id)
    assert _agents(run)[task_id] == 'fixer-2'                # launched at its attempt, booting before its claim
    call(run, LAUNCHED, op='claim', task_id=task_id)
    assert _agents(run)[task_id] == 'fixer-2'                # its lease's holder
    run.store.take(WS, RUN, task_id, actor=PERSON)
    assert _agents(run)[task_id] == 'human'                  # a person holds it: never their subject
    run.store.release(WS, RUN, task_id, actor=PERSON)
    assert _agents(run)[task_id] is None                     # open again at its next attempt: no agent launched for it


# --- a person's actions (the store's; the Agents API's routes are tested in api/test) ----------------------------

PERSON = 'human:admin-1'


def test_a_person_who_takes_a_task_holds_it_with_no_expiry_and_its_agent_can_move_it_no_more(run: Board) -> None:
    task_id = fixer_task(run)
    call(run, FIXER, op='claim', task_id=task_id)
    taken = run.store.take(WS, RUN, task_id, actor=PERSON)
    again = run.store.take(WS, RUN, task_id, actor=PERSON)   # (a retry: the same hold)
    assert (taken.state, taken.lease_agent, taken.lease_epoch, taken.lease_expires, again == taken) == (
        'claimed', PERSON, 1, 253_402_300_799, True)
    assert call(run, FIXER, op='move', task_id=task_id, epoch=1, to='in_progress')[0] == 409
    moved = run.store.move(WS, RUN, task_id, agent=PERSON, epoch=1, to_state='in_progress', result_keys=())
    last = run.store.history(WS, RUN)[task_id][-1]
    assert (moved.state, last.actor, last.op) == ('in_progress', PERSON, 'move')


def test_a_person_blocks_or_reprioritises_a_task_that_has_not_ended(run: Board) -> None:
    task_id = fixer_task(run)
    assert run.store.reprioritise(WS, RUN, task_id, priority=-3, actor=PERSON).priority == -3
    call(run, FIXER, op='claim', task_id=task_id)
    blocked = run.store.block(WS, RUN, task_id, reason='  Wrong repository  ', actor=PERSON)
    last = run.store.history(WS, RUN)[task_id][-1]
    assert (blocked.state, blocked.lease_agent, last.op, last.reason, last.actor) == (
        'needs_human', '', 'block', 'Wrong repository', PERSON)
    # Its holder's lease is gone: it may move it no more, nor take a move of its own for the block (no 200).
    for op, extra in (('renew', {}), ('progress', {'step': 'still here'}), ('move', {'to': 'done'}),
                      ('move', {'to': 'needs_human'})):
        assert call(run, FIXER, op=op, task_id=task_id, epoch=1, **extra)[0] == 409, (op, extra)
    with pytest.raises(BoardError, match='ended'):
        run.store.reprioritise(WS, RUN, task_id, priority=1, actor=PERSON)


@pytest.mark.parametrize(('task', 'actor', 'match'), [
    (COORDINATE_TASK, PERSON, "the run coordinator's"),
    ('fixer', 'coordinator-1', 'a person acts as human:'),
])
def test_a_person_never_acts_on_the_coordinate_task_nor_as_an_agent(run: Board, task: str, actor: str,
                                                                    match: str) -> None:
    task_id = COORDINATE_TASK if task == COORDINATE_TASK else fixer_task(run)
    with pytest.raises(BoardError, match=match):
        run.store.take(WS, RUN, task_id, actor=actor)


def test_a_retried_priority_writes_nothing_and_another_block_is_the_task_having_ended(run: Board) -> None:
    task_id = fixer_task(run)
    first = run.store.reprioritise(WS, RUN, task_id, priority=5, actor=PERSON)
    rows = len(run.store.history(WS, RUN)[task_id])
    again = run.store.reprioritise(WS, RUN, task_id, priority=5, actor=PERSON)
    assert (again.updated_at, len(run.store.history(WS, RUN)[task_id])) == (first.updated_at, rows)
    run.store.block(WS, RUN, task_id, reason='Wrong repository', actor=PERSON)
    assert run.store.block(WS, RUN, task_id, reason='Wrong repository', actor=PERSON).state == 'needs_human'
    with pytest.raises(BoardError, match='ended'):   # (someone else's block: theirs is not answered as done)
        run.store.block(WS, RUN, task_id, reason='Also wrong', actor='human:admin-2')


def test_a_take_never_undoes_a_move_made_since_it_read_the_task(run: Board) -> None:
    task_id = fixer_task(run)
    call(run, FIXER, op='claim', task_id=task_id)
    read = run.store.task(WS, RUN, task_id)   # (claimed, as the person's take read it)
    call(run, FIXER, op='move', task_id=task_id, epoch=1, to='in_progress')
    with pytest.raises(BoardError, match='moved on'):
        run.store._person_write(WS, RUN, read, op='take', actor=PERSON, to_state='claimed', reason='',
                                set_expr='lease_agent = :actor', values={}, done=lambda _t: False)
    assert run.store.task(WS, RUN, task_id).state == 'in_progress'


def test_a_person_takes_over_another_persons_hold_only_when_asked(run: Board) -> None:
    task_id = person_held_task(run)
    with pytest.raises(BoardError, match='another person holds the task'):
        run.store.take(WS, RUN, task_id, actor='human:admin-2')
    taken = run.store.take(WS, RUN, task_id, actor='human:admin-2', over=True)
    assert taken.lease_agent == 'human:admin-2'
    with pytest.raises(BoardError, match='the lease is not yours'):   # (the first person's move: theirs no more)
        run.store.move(WS, RUN, task_id, agent=PERSON, epoch=1, to_state='in_progress', result_keys=())


@pytest.mark.parametrize('action', ['take', 'block'])
def test_a_take_or_block_racing_a_take_is_refused_by_the_holder_it_read(
        run: Board, monkeypatch: pytest.MonkeyPatch, action: str) -> None:
    task_id = fixer_task(run)
    call(run, FIXER, op='claim', task_id=task_id)
    stale = run.store.task(WS, RUN, task_id)   # (claimed, the fixer holding it, as admin-2 read it)
    run.store.take(WS, RUN, task_id, actor=PERSON)   # (still claimed at the same attempt: only the holder changed)
    reads = iter([stale])
    real = run.store.task
    monkeypatch.setattr(run.store, 'task', lambda *a, **k: next(reads, None) or real(*a, **k))
    late = (lambda: run.store.take(WS, RUN, task_id, actor='human:admin-2')) if action == 'take' else (
        lambda: run.store.block(WS, RUN, task_id, reason='wrong repository', actor='human:admin-2'))
    with pytest.raises(BoardError, match='moved on'):
        late()
    after = run.store.task(WS, RUN, task_id)
    assert (after.lease_agent, after.state) == (PERSON, 'claimed')


def test_the_row_says_the_op_of_a_persons_change_or_a_move_and_a_no_op_leaves_it(run: Board) -> None:
    task_id = fixer_task(run)
    assert run.store.task(WS, RUN, task_id).updated_op == ''   # (a post says none)
    taken = run.store.take(WS, RUN, task_id, actor=PERSON)
    assert taken.updated_op == 'take'
    same = run.store.reprioritise(WS, RUN, task_id, priority=taken.priority, actor=PERSON)   # (a no-op: done)
    assert (same.updated_op, same.updated_at) == ('take', taken.updated_at)
    moved = run.store.move(WS, RUN, task_id, agent=PERSON, epoch=taken.attempt, to_state='in_progress',
                           result_keys=())
    assert moved.updated_op == 'move'
    assert run.store.reprioritise(WS, RUN, task_id, priority=5, actor=PERSON).updated_op == 'priority'


def test_a_person_releases_a_task_they_took_open_again_at_the_next_attempt(run: Board) -> None:
    task_id = fixer_task(run)
    call(run, FIXER, op='claim', task_id=task_id)
    with pytest.raises(BoardError, match='only a task you hold'):
        run.store.release(WS, RUN, task_id, actor=PERSON)   # (the fixer's, not theirs)
    run.store.take(WS, RUN, task_id, actor=PERSON)
    released = run.store.release(WS, RUN, task_id, actor=PERSON)
    assert (released.state, released.attempt, released.lease_agent, released.updated_op) == ('open', 2, '', 'release')
    last = run.store.history(WS, RUN)[task_id][-1]
    assert (last.op, last.actor, last.state, last.attempt) == ('release', PERSON, 'open', 2)   # (as a re-post's)
    assert run.store.release(WS, RUN, task_id, actor=PERSON).updated_at == released.updated_at   # (a retry: as it is)
    with pytest.raises(BoardError, match='only a task you hold'):
        run.store.release(WS, RUN, task_id, actor='human:admin-2')
    # Still open for its role: an equal post is answered with it, nothing posted twice.
    again = run.store.post(WS, RUN, role='fixer', title='Again', spec={'issue': 1}, parent_task='',
                           priority=1, actor='coordinator-1')
    assert (again.created, again.task.task_id) == (False, task_id)
    # Its role claims it anew, at the new attempt (its epoch).
    status, body = call(run, FIXER, op='claim', task_id=task_id)
    assert (status, body['task']['lease']['epoch']) == (200, 2)


def test_a_claim_clears_the_op_and_a_repost_names_its_own(run: Board) -> None:
    task_id = fixer_task(run)
    run.store.reprioritise(WS, RUN, task_id, priority=4, actor=PERSON)
    call(run, FIXER, op='claim', task_id=task_id)
    assert run.store.task(WS, RUN, task_id).updated_op == ''
    call(run, FIXER, op='move', task_id=task_id, epoch=1, to='in_progress')
    run.store.repost(WS, RUN, task_id, reason='the agent stalled', attempt=1)
    task = run.store.task(WS, RUN, task_id)   # (the move's op gone: the re-post is the last change, and says so)
    assert (task.updated_by, task.updated_op) == ('supervisor', 'repost')


def test_a_block_of_another_persons_hold_is_refused_unless_asked(run: Board) -> None:
    task_id = person_held_task(run)
    with pytest.raises(BoardError, match='another person holds the task'):
        run.store.block(WS, RUN, task_id, reason='wrong repository', actor='human:admin-2')
    assert run.store.task(WS, RUN, task_id).lease_agent == PERSON
    blocked = run.store.block(WS, RUN, task_id, reason='wrong repository', actor='human:admin-2', over=True)
    assert (blocked.state, blocked.lease_agent) == ('needs_human', '')


def test_the_supervisors_repost_never_takes_a_task_from_the_person_holding_it(run: Board) -> None:
    task_id = fixer_task(run)
    call(run, FIXER, op='claim', task_id=task_id)
    run.store.take(WS, RUN, task_id, actor=PERSON)
    with pytest.raises(BoardError, match='a person holds the task'):
        run.store.repost(WS, RUN, task_id, reason='the agent stalled', attempt=1)
    assert run.store.task(WS, RUN, task_id).lease_agent == PERSON


def test_a_block_says_why_and_a_priority_is_bounded(run: Board) -> None:
    task_id = fixer_task(run)
    with pytest.raises(BoardError, match='says why'):
        run.store.block(WS, RUN, task_id, reason='  ', actor=PERSON)
    with pytest.raises(BoardError, match='whole number'):
        run.store.reprioritise(WS, RUN, task_id, priority=10**7, actor=PERSON)


# --- launch -----------------------------------------------------------------------------------------------------

def test_the_coordinator_launches_an_agent_for_an_open_task_once(run: Board) -> None:
    task_id = fixer_task(run)
    status, body = call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python',
                        paths=['services/billing'])
    assert (status, body) == (200, {'agent_id': 'fixer-2', 'status': 'booting'})
    (request,) = run.launcher.requests
    assert request == {'run_id': RUN, 'agent_id': 'fixer-2', 'role': 'fixer', 'task_id': task_id, 'attempt': 1,
                       'language': 'python', 'paths': ['services/billing'], 'commit': 'a' * 40,
                       'connection': 'repo-1', 'step': '', 'shard': ''}
    last = run.store.history(WS, RUN)[task_id][-1]
    assert (last.op, last.actor, last.reason) == ('launch', 'coordinator-1', 'launched fixer-2')
    again = call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])
    assert again[1]['agent_id'] == 'fixer-2'   # (a retry: the same agent, no second number)
    assert run.launcher.requests[-1]['paths'] == ['services/billing']   # (with the paths it was launched on)
    other = fixer_task(run, ['x'])
    assert call(run, COORDINATOR, op='launch', task_id=other, role='fixer', language='node', paths=[])[1][
        'agent_id'] == 'fixer-3'


def test_a_task_a_person_gave_back_is_launched_for_anew(run: Board) -> None:
    # The release moves the attempt on: the coordinator's next launch numbers a new agent, never reusing the one
    # launched at the attempt the person took over.
    task_id = fixer_task(run)
    assert call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python',
                paths=[])[1]['agent_id'] == 'fixer-2'
    run.store.take(WS, RUN, task_id, actor=PERSON)
    run.store.release(WS, RUN, task_id, actor=PERSON)
    status, body = call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])
    assert (status, body['agent_id'], run.launcher.requests[-1]['attempt']) == (200, 'fixer-3', 2)


def test_a_reposted_task_gets_a_new_agent_at_its_new_attempt(run: Board) -> None:
    task_id = fixer_task(run)
    launch = {'op': 'launch', 'task_id': task_id, 'role': 'fixer', 'language': 'python', 'paths': []}
    assert call(run, COORDINATOR, **launch)[1]['agent_id'] == 'fixer-2'
    assert call(run, LAUNCHED, op='claim', task_id=task_id)[0] == 200
    run.store.repost(WS, RUN, task_id, reason='the lease ran out', attempt=1)
    status, body = call(run, COORDINATOR, **launch)
    assert (status, body['agent_id']) == (200, 'fixer-3')
    assert run.launcher.requests[-1]['attempt'] == 2
    task = run.store.task(WS, RUN, task_id)
    assert (task.launched_agent, task.launched_attempt) == ('fixer-3', 2)


def test_a_launched_agent_that_never_claimed_is_reposted_and_the_next_launch_is_a_new_agent(run: Board) -> None:
    """The agent died or stalled before its claim: the task is still open at the attempt it was launched at."""
    task_id = fixer_task(run)
    launch = {'op': 'launch', 'task_id': task_id, 'role': 'fixer', 'language': 'python', 'paths': []}
    call(run, COORDINATOR, **launch)
    task = run.store.repost(WS, RUN, task_id, reason='crashed before its claim', attempt=1)
    assert (task.state, task.attempt) == ('open', 2)
    assert call(run, COORDINATOR, **launch)[1]['agent_id'] == 'fixer-3'
    never = fixer_task(run, ['other'])   # (open, no agent launched: nothing to re-post)
    with pytest.raises(BoardError):
        run.store.repost(WS, RUN, never, reason='x', attempt=1)


@pytest.mark.parametrize('missing', ['commit', 'connection'])
def test_a_launch_before_the_run_start_recorded_its_commit_and_connection_records_nothing(run: Board,
                                                                                          missing: str) -> None:
    task_id = fixer_task(run)
    run.store.client.update_item(TableName=TABLE, Key={'pk': {'S': run_pk(WS, RUN)}, 'sk': {'S': 'META'}},
                                 UpdateExpression='REMOVE #n', ExpressionAttributeNames={'#n': missing})
    status, body = call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])
    # A conflict with a plain reason: only a new run's start records them, so a retry never succeeds.
    assert (status, body['error']) == (409, NO_START_RECORD)
    assert 'start a new run' in NO_START_RECORD
    task = run.store.task(WS, RUN, task_id)
    assert (task.launched_agent, run.launcher.requests, run.store.history(WS, RUN)[task_id][-1].op) == ('', [], 'post')


def test_a_retried_launch_keeps_the_language_it_was_launched_with(run: Board) -> None:
    task_id = fixer_task(run)
    call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])
    call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='rust', paths=[])
    assert [request['language'] for request in run.launcher.requests] == ['python', 'python']
    # Its checks test what it sends: a retry naming another language or a bad path still gets through, and so does
    # one after a redeploy dropped the image or the skill it was launched with.
    run.api.images, run.api.skill = frozenset(), lambda _role: None
    status, body = call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='cobol',
                        paths=['../x'])
    assert (status, body['agent_id'], run.launcher.requests[-1]['language']) == (200, 'fixer-2', 'python')


def test_a_launch_on_a_task_no_longer_open_never_reaches_the_runtime(run: Board) -> None:
    task_id = fixer_task(run)
    launch = {'op': 'launch', 'task_id': task_id, 'role': 'fixer', 'language': 'python', 'paths': []}
    call(run, COORDINATOR, **launch)
    call(run, LAUNCHED, op='claim', task_id=task_id)
    assert call(run, LAUNCHED, op='move', task_id=task_id, epoch=1, to='in_progress')[0] == 200
    assert call(run, COORDINATOR, **launch)[0] == 409   # (an agent recorded, but the task is in progress)
    assert len(run.launcher.requests) == 1


@pytest.mark.parametrize(('caller', 'body', 'status'), [
    (FIXER, {'role': 'fixer', 'language': 'python', 'paths': []}, 403),
    (COORDINATOR, {'role': 'hunter', 'language': 'python', 'paths': []}, 400),   # (not the task's role)
    (COORDINATOR, {'role': 'coordinator', 'language': 'python', 'paths': []}, 400),
    (COORDINATOR, {'role': 'fixer', 'language': 'x' * 41, 'paths': []}, 400),
    (COORDINATOR, {'role': 'fixer', 'language': 'python', 'paths': ['/etc']}, 400),
    (COORDINATOR, {'role': 'fixer', 'language': 'python', 'paths': ['a/../b']}, 400),
    (COORDINATOR, {'role': 'fixer', 'language': 'python', 'paths': ['p'] * 51}, 400),
])
def test_a_launch_is_the_coordinators_for_a_task_of_that_role(run: Board, caller: Caller, body: dict[str, Any],
                                                              status: int) -> None:
    task_id = fixer_task(run)
    assert call(run, caller, op='launch', task_id=task_id, **body)[0] == status
    assert run.launcher.requests == []


def test_only_an_open_task_gets_an_agent_and_a_run_launches_at_most_999(run: Board) -> None:
    task_id = fixer_task(run)
    call(run, FIXER, op='claim', task_id=task_id)
    assert call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])[0] == 409
    run.client.update_item(TableName=TABLE, Key={'pk': {'S': run_pk(WS, RUN)}, 'sk': {'S': 'META'}},
                           UpdateExpression='SET agent_count = :n', ExpressionAttributeValues={':n': {'N': str(MAX_AGENTS)}})
    fresh = fixer_task(run, ['y'])
    assert call(run, COORDINATOR, op='launch', task_id=fresh, role='fixer', language='python', paths=[])[0] == 429



def test_the_lambda_launcher_reaches_the_runtimes_launch_action_only() -> None:
    client = LambdaClient({'status': 'booting'})
    assert LambdaLauncher(client, 'voc-engineering-runtime').launch({'action': 'tick', 'run_id': RUN}) == {
        'status': 'booting'}
    (request,) = client.requests
    assert (request['FunctionName'], json.loads(request['Payload'])['action']) == ('voc-engineering-runtime', 'launch')


def test_the_launch_waits_below_the_boards_limit_and_is_never_retried_by_the_client() -> None:
    """botocore retries a read timeout: the client must not start the runtime's launch a second time itself."""
    config = launch_client_config()
    assert (config.read_timeout, config.retries) == (LAUNCH_READ_TIMEOUT_SECONDS, {'total_max_attempts': 1})
    assert LAUNCH_READ_TIMEOUT_SECONDS < 120   # (the board function's timeout, engineering-bus.ts)


@pytest.mark.parametrize(('language', 'paths'), [('go', []), ('python', ['src/*.py']), ('python', ['-rf'])],
                         ids=['language', 'glob', 'flag'])
def test_a_launch_the_runtime_would_refuse_records_nothing_and_its_correction_launches(
        run: Board, language: str, paths: list[str]) -> None:
    task_id = fixer_task(run)
    launch = {'op': 'launch', 'task_id': task_id, 'role': 'fixer'}
    assert call(run, COORDINATOR, **launch, language=language, paths=paths)[0] == 400
    assert (run.launcher.requests, run.store.task(WS, RUN, task_id).launched_agent) == ([], '')
    status, body = call(run, COORDINATOR, **launch, language='python', paths=['src'])
    assert (status, body['agent_id'], run.launcher.requests[-1]['paths']) == (200, 'fixer-2', ['src'])


class _TimedOut:
    def invoke(self, **_: Any) -> Any:
        raise ReadTimeoutError(endpoint_url='https://lambda')


def test_a_launch_lambda_could_not_answer_is_the_runtimes_failure_not_the_tables(
        run: Board, caplog: pytest.LogCaptureFixture) -> None:
    run.api.launcher = LambdaLauncher(_TimedOut(), 'f')
    status, body = call(run, COORDINATOR, op='launch', task_id=fixer_task(run), role='fixer', language='python', paths=[])
    assert (status, body['error']) == (503, 'the runtime could not be reached: retry')
    assert 'table' not in caplog.text


def _runtime_error(error_type: str) -> LambdaLauncher:
    return LambdaLauncher(LambdaClient({'errorType': error_type, 'errorMessage': f'{error_type}: no'}, 'Unhandled'), 'f')


@pytest.mark.parametrize('error_type', ['RuntimeRefused', 'RunNotActive', 'RunExists', 'RunStopped', 'SessionBusy',
                                        'StaleSession'])
def test_each_runtime_refusal_is_a_conflict_with_its_message(run: Board, error_type: str) -> None:
    run.api.launcher = _runtime_error(error_type)
    status, body = call(run, COORDINATOR, op='launch', task_id=fixer_task(run), role='fixer', language='python', paths=[])
    assert (status, body['error']) == (409, f'{error_type}: no')


def test_a_language_with_no_image_in_this_deployment_is_refused_before_an_agent_is_numbered(run: Board) -> None:
    run.api.images = frozenset({'node'})
    task_id = fixer_task(run)
    for _ in range(3):
        status, body = call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])
        assert (status, body['error']) == (409, "no python image in this deployment: launch in one of ['node']")
    assert call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='node', paths=[])[1][
        'agent_id'] == 'fixer-2'
    run.api.images = frozenset()
    assert call(run, COORDINATOR, op='launch', task_id=fixer_task(run, ['y']), role='fixer', language='node',
                paths=[])[1]['error'].endswith('none yet')


def test_a_role_with_no_skill_is_refused_before_an_agent_is_numbered(run: Board) -> None:
    run.api.skill = lambda _role: None
    task_id = fixer_task(run)
    for _ in range(3):
        status, body = call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])
        assert (status, body['error']) == (409, 'no fixer agent can be launched yet: the role has no skill')
    run.api.skill = lambda _role: 'fixer-skill'
    assert call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])[1][
        'agent_id'] == 'fixer-2'   # (no number used by the refusals)


@pytest.mark.parametrize('error_type', ['RuntimeRefused', 'StaleSession'])
def test_a_launch_the_runtime_refused_is_forgotten_so_the_next_launches_a_new_agent(run: Board, error_type: str) -> None:
    task_id = fixer_task(run)
    launch = {'op': 'launch', 'task_id': task_id, 'role': 'fixer', 'paths': []}
    run.api.launcher = _runtime_error(error_type)   # (no image for that language; another task's session)
    assert call(run, COORDINATOR, **launch, language='rust')[0] == 409
    assert run.store.task(WS, RUN, task_id).launched_agent == ''
    last = run.store.history(WS, RUN)[task_id][-1]
    assert (last.op, last.actor, last.reason) == ('launch_refused', 'coordinator-1', f'fixer-2: {error_type}: no')
    run.api.launcher = Launcher()
    status, body = call(run, COORDINATOR, **launch, language='python')
    assert (status, body['agent_id'], run.api.launcher.requests[-1]['language']) == (200, 'fixer-3', 'python')


def test_a_retry_the_runtime_refuses_after_a_lost_answer_is_cleared_so_the_task_is_never_stuck(run: Board) -> None:
    """The runtime answers a repeat, and a launch still booting, before it refuses anything else (handler.py)."""
    first = {'op': 'launch', 'task_id': fixer_task(run), 'role': 'fixer', 'language': 'python', 'paths': []}
    run.api.launcher = LambdaLauncher(LambdaClient({}, 'Unhandled'), 'f')
    statuses = [call(run, COORDINATOR, **first)[0]]
    run.api.launcher = _runtime_error('RuntimeRefused')   # (a redeploy changed the skill meanwhile)
    statuses.append(call(run, COORDINATOR, **first)[0])
    assert (statuses, run.store.task(WS, RUN, first['task_id']).launched_agent) == ([503, 409], '')


def test_a_refused_launch_that_cannot_be_cleared_still_answers_the_runtimes_refusal(
        run: Board, monkeypatch: pytest.MonkeyPatch) -> None:
    def moved(*_: Any, **__: Any) -> None:
        raise BoardError('conflict', 'the task is no longer open at this attempt')

    monkeypatch.setattr(run.store, 'clear_launch', moved)
    run.api.launcher = _runtime_error('RuntimeRefused')
    status, body = call(run, COORDINATOR, op='launch', task_id=fixer_task(run), role='fixer', language='python',
                        paths=[])
    assert (status, body['error']) == (409, 'RuntimeRefused: no')


@pytest.mark.parametrize('error_type', ['SessionBusy', 'RunNotActive', 'RunStopped', 'RunExists'])
def test_a_launch_still_booting_or_of_a_run_not_active_keeps_its_record(run: Board, error_type: str) -> None:
    """A busy one is the first launch booting; a run not active may hold the first launch's agent still running."""
    task_id = fixer_task(run)
    run.api.launcher = _runtime_error(error_type)
    assert call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=[])[0] == 409
    assert run.store.task(WS, RUN, task_id).launched_agent == 'fixer-2'


@pytest.mark.parametrize('error_type', ['KeyError', 'SessionCallFailed'])
def test_the_runtime_failing_is_unavailable(run: Board, error_type: str) -> None:
    run.api.launcher = _runtime_error(error_type)
    assert call(run, COORDINATOR, op='launch', task_id=fixer_task(run), role='fixer', language='python', paths=[])[0] == 503
    run.api.launcher = None
    assert call(run, COORDINATOR, op='launch', task_id=fixer_task(run, ['z']), role='fixer', language='python',
                paths=[])[0] == 503


def test_a_retried_launch_whose_session_exists_already_gets_that_session(run: Board) -> None:
    task_id = fixer_task(run)
    launch = {'op': 'launch', 'task_id': task_id, 'role': 'fixer', 'language': 'python', 'paths': []}
    run.api.launcher = LambdaLauncher(LambdaClient({}, 'Unhandled'), 'f')   # (the answer lost: 503)
    assert call(run, COORDINATOR, **launch)[0] == 503
    # The first try's session got through: the runtime answers the repeat with it (runtime/handler.py _launched).
    run.api.launcher = LambdaLauncher(LambdaClient({'agent_id': 'fixer-2', 'status': 'running'}), 'f')
    assert call(run, COORDINATOR, **launch) == (200, {'agent_id': 'fixer-2', 'status': 'running'})


# --- knowledge --------------------------------------------------------------------------------------------------

def test_an_agent_reads_the_pack_of_its_own_tasks_paths_or_the_root(run: Board) -> None:
    task_id = fixer_task(run, ['services/billing'])
    assert call(run, FIXER, op='knowledge', task_id=task_id, package='')[0] == 403   # (no lease held yet)
    call(run, FIXER, op='claim', task_id=task_id)
    for package, read in (('', '.'), ('services/billing', 'services/billing')):   # (the root is the store's '.')
        status, body = call(run, FIXER, op='knowledge', task_id=task_id, package=package)
        assert (status, body) == (200, {'version': 3, 'text': f'<<DATA {read}>>'})
        assert run.knowledge.reads[-1] == (WS, 'repo-1', read)
    assert call(run, FIXER, op='knowledge', task_id=task_id, package='crates/ledger')[0] == 403
    assert call(run, FIXER, op='knowledge', task_id=task_id, package=7)[0] == 400
    assert call(run, FIXER, op='knowledge', package='')[0] == 400   # (it names its task)
    assert call(run, FIXER, op='knowledge', task_id='task-nope', package='')[0] == 404


def test_knowledge_reads_the_named_tasks_row_alone_never_the_runs_partition(run: Board) -> None:
    task_id = fixer_task(run, ['services/billing'])
    call(run, FIXER, op='claim', task_id=task_id)

    def whole_partition(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError('knowledge read the whole run partition')

    run.store.tasks = whole_partition   # type: ignore[method-assign]
    assert call(run, FIXER, op='knowledge', task_id=task_id, package='')[0] == 200


def test_knowledge_needs_the_callers_live_lease_on_the_task_it_names(run: Board) -> None:
    mine, theirs = fixer_task(run, ['a']), fixer_task(run, ['b'])
    call(run, FIXER, op='claim', task_id=mine)
    call(run, Caller('fixer', RUN, 2), op='claim', task_id=theirs)
    assert call(run, FIXER, op='knowledge', task_id=theirs, package='b')[0] == 403   # (another agent's lease)
    assert call(run, FIXER, op='knowledge', task_id=mine, package='a')[0] == 200
    run.store.client.update_item(TableName=TABLE, Key=task_key(WS, RUN, mine),
                                 UpdateExpression='SET lease_expires = :past',
                                 ExpressionAttributeValues={':past': {'N': '1'}})
    assert call(run, FIXER, op='knowledge', task_id=mine, package='a')[0] == 403   # (its lease ran out)


def test_an_agent_reads_the_packs_of_the_paths_it_was_launched_on(run: Board) -> None:
    task_id = fixer_task(run, ['services/billing'])
    call(run, COORDINATOR, op='launch', task_id=task_id, role='fixer', language='python', paths=['crates/ledger', 'bad'])
    call(run, LAUNCHED, op='claim', task_id=task_id)
    assert call(run, LAUNCHED, op='knowledge', task_id=task_id, package='crates/ledger')[1] == {
        'version': 3, 'text': '<<DATA crates/ledger>>'}
    assert call(run, LAUNCHED, op='knowledge', task_id=task_id, package='services/billing')[0] == 200
    status, body = call(run, LAUNCHED, op='knowledge', task_id=task_id, package='bad')   # (the store refuses it: 400)
    assert (status, 'not a valid package' in body['error']) == (400, True)


@pytest.mark.parametrize('package', sorted(FAULTS))
def test_a_pack_the_store_cannot_read_answers_503_not_the_callers_fault(run: Board, package: str) -> None:
    task_id = fixer_task(run, [package])
    call(run, FIXER, op='claim', task_id=task_id)
    status, body = call(run, FIXER, op='knowledge', task_id=task_id, package=package)
    assert (status, 'cannot be read right now' in body['error']) == (503, True)


def test_the_real_pack_store_reads_the_roots_pack_and_refuses_a_bad_package() -> None:
    long = 'p' * 301   # (a repository path, but longer than a package the store can key)
    with pack_tables() as (client, _s3, workspace):
        packs = PackStore(client, TABLE, workspace)
        root = reduce_package(ROOT, [Note('convention', ROOT, 'Two spaces.', ('a' * 40,), 'style')])
        version = packs.publish(WS, 'repo-1', root, author=Actor('understander-0', 'agent'), reason='refresh',
                                built_from='a' * 40).version
        packs.approve(WS, 'repo-1', ROOT, version, Actor('admin-1', 'person', admin=True))
        board = _board(client, packs)
        task_id = fixer_task(board, [long])
        call(board, FIXER, op='claim', task_id=task_id)
        status, body = call(board, FIXER, op='knowledge', task_id=task_id, package='')
        assert (status, body['version'], 'Two spaces.' in body['text']) == (200, version, True)
        assert call(board, FIXER, op='knowledge', task_id=task_id, package=long)[0] == 400


def test_the_coordinator_reads_the_root_and_none_approved_is_a_null_version(run: Board) -> None:
    knowledge = {'op': 'knowledge', 'task_id': COORDINATE_TASK, 'package': ''}
    assert call(run, COORDINATOR, **knowledge)[0] == 403   # (its coordinate task not claimed yet)
    call(run, COORDINATOR, op='claim', task_id=COORDINATE_TASK)
    assert call(run, COORDINATOR, **knowledge)[1] == {'version': 3, 'text': '<<DATA .>>'}
    run.api.knowledge = Knowledge()
    run.store.client.update_item(TableName=TABLE, Key={'pk': {'S': run_pk(WS, RUN)}, 'sk': {'S': 'META'}},
                                 UpdateExpression='REMOVE #n', ExpressionAttributeNames={'#n': 'connection'})
    # No connection recorded: never 'none approved', and no retry can get one (only a new run's start): 409.
    status, body = call(run, COORDINATOR, **knowledge)
    assert (status, 'started without a repository connection' in body['error']) == (409, True)
    assert run.api.knowledge.reads == []
    run.api.knowledge = None
    assert call(run, COORDINATOR, **knowledge)[0] == 503


def test_a_package_with_no_approved_pack_answers_a_null_version(run: Board) -> None:
    task_id = fixer_task(run, ['none'])
    call(run, FIXER, op='claim', task_id=task_id)
    assert call(run, FIXER, op='knowledge', task_id=task_id, package='none')[1] == {'version': None}
