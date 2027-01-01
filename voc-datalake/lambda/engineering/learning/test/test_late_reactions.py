"""People's reactions as failures the coach learns from, on moto (learning/loop.py, reaction_failures.py,
late_reactions.py, 8.00.00): a read recorded before the run's retrospective is a failure of the run's own, inside its
one ``RETRO#coach`` choice of at most three; a read after it is carried, create-only, to the next run of the role that
wrote the pull request, never changing a row of the ended run (D1). Fictional handles, files and texts throughout."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace
from typing import Any

import pytest

from engineering.agent_memory.model import Scope
from engineering.agent_memory.test.pending import pending_drafts
from engineering.board.test.table import TABLE
from engineering.coach.test.fakes import RecordedModel, answer, replying
from engineering.flow.settings import LearnSettings
from engineering.learning import late_reactions
from engineering.learning.late_reactions import TAKEN_PREFIX, LateReactions, late_pk
from engineering.learning.loop import RULE_LESSONS
from engineering.learning.reactions import ReactionsStore, Recorded, checked
from engineering.learning.test.fixtures import CONN, RUN, WS, ended_run, meta, moves
from engineering.learning.test.test_loop import ADMIN, AT, WHY, World, world
from engineering.learning.test.test_reaction_failures import CLOSED, edits, patch_of, push_item
from engineering.learning.test.test_reactions import found
from engineering.run_history import history_pk
from engineering.skills.test.test_store import shared_v1

NEXT = '01JD0000000000000000000001'
LATER = '01JD0000000000000000000002'
LATE_KEY = f'late#{RUN}#fixer#pr_rejected'
OWN_COACHED = ('t-slug#2#no_go', 't-units#1#failed', 't-feature#1#crashed')


@pytest.fixture
def pushed() -> Iterator[tuple[World, ReactionsStore]]:
    """The fictional ended run, its committer's push of fixer-3's patch, the loop reading its recorded reactions."""
    with ended_run() as (client, workspace):
        client.put_item(TableName=TABLE, Item=push_item('t-push', patch_of('fixer-3', 2)))
        store = ReactionsStore(client, TABLE, now=lambda: AT)
        found_world = world(client, workspace, RecordedModel([]))
        shared_v1(found_world.skills)
        yield replace(found_world, loop=replace(found_world.loop, latest_read=store.latest)), store


def record_read(store: ReactionsStore, run_id: str = RUN, **changes: Any) -> str:
    kept = checked(found(**changes))
    assert kept is not None
    return store.record(WS, run_id, kept, 'schedule')


def run_rows(client: Any, run_id: str = RUN) -> list[dict[str, Any]]:
    return client.query(TableName=TABLE, KeyConditionExpression='pk = :pk',
                        ExpressionAttributeValues={':pk': {'S': f'WS#{WS}#RUN#{run_id}'}})['Items']


def row_in(client: Any, run_id: str, sk: str) -> bool:
    return 'Item' in client.get_item(TableName=TABLE, Key={'pk': {'S': f'WS#{WS}#RUN#{run_id}'}, 'sk': {'S': sk}})


def late_rows(client: Any, role: str = 'fixer') -> list[dict[str, Any]]:
    return client.query(TableName=TABLE, KeyConditionExpression='pk = :pk',
                        ExpressionAttributeValues={':pk': {'S': late_pk(WS, CONN, role)}})['Items']


def next_run(client: Any, run_id: str) -> None:
    """Another ended run of the connection with the same board and agents (the run's rows copied, no learning row,
    no reaction read), so it runs the fixer role too."""
    for item in run_rows(client):
        if not item['sk']['S'].startswith(('LEARN', 'RETRO', 'REACTIONS', 'META')):
            client.put_item(TableName=TABLE, Item={**item, 'pk': {'S': f'WS#{WS}#RUN#{run_id}'}})
    # (its board's history, in the run's audit partition since 8.00.00: engineering/run_history.py)
    for item in client.query(TableName=TABLE, KeyConditionExpression='pk = :pk',
                             ExpressionAttributeValues={':pk': {'S': history_pk(WS, RUN)}})['Items']:
        client.put_item(TableName=TABLE, Item={**item, 'pk': {'S': history_pk(WS, run_id)}})
    client.put_item(TableName=TABLE, Item=meta(run_id=run_id))


def drafts(found_world: World, role: str) -> list[Any]:
    return pending_drafts(found_world.memory, WS, Scope('role', CONN, role), by=ADMIN)


# --- a read before the retrospective: the run's own failure ---------------------------------------------------------


def test_a_rejected_pull_request_is_the_fixers_failure_first_and_the_cap_of_three_holds(
        pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    record_read(store, **CLOSED)
    summary = found_world.loop.retrospective(WS, RUN)
    # The fixer's rejection, then its NO-GO and its failed task: the builder's crash is past the cap.
    assert summary.to_coach == ('t-slug#2#pr_rejected', 't-slug#2#no_go', 't-units#1#failed')
    assert summary.failure_count == 5
    assert late_rows(found_world.client) == []   # (its own choice names it: nothing carried)


def test_the_rejection_is_learned_from_once_with_a_rule_made_lesson_and_the_peoples_verdict_as_evidence(
        pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    record_read(store, **CLOSED)
    found_world.model.replies.append(replying(answer(why=WHY)).replies[0])
    learned = found_world.loop.learn_from(WS, RUN, 't-slug#2#pr_rejected')
    assert (learned.coach, learned.lesson) == ('proposed', 'drafted')
    [(_system, prompt)] = found_world.model.asked
    assert 'What people did with the pull request: People closed the pull request without merging it.' in prompt
    version = found_world.skills.version(WS, CONN, 'fixer', 1)
    assert (version.reason.run_id, version.reason.failure) == (RUN, 'pr_rejected')
    [(_memory, draft)] = drafts(found_world, 'fixer')
    assert draft.statement == RULE_LESSONS['pr_rejected'].format(role='fixer')
    assert (draft.provenance.run_id, draft.provenance.task_id) == (RUN, 't-slug')
    assert found_world.loop.learn_from(WS, RUN, 't-slug#2#pr_rejected').skipped == (
        'this failure was taken to the coach already')


def test_a_heavily_edited_pull_request_is_a_heavy_edit(pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    record_read(store, **edits(3, 3, 4))
    assert found_world.loop.retrospective(WS, RUN).to_coach[0] == 't-slug#2#heavy_edit'


def test_a_lightly_edited_pull_request_is_no_failure(pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    record_read(store, **edits(1, 1, 4))
    summary = found_world.loop.retrospective(WS, RUN)
    assert (summary.to_coach, summary.failure_count) == (OWN_COACHED, 4)
    assert found_world.loop.carry_reactions(WS, RUN) == 0


# --- a read after the retrospective: carried to the next run of the role ---------------------------------------------


def test_a_reaction_after_the_retrospective_is_carried_without_touching_the_ended_runs_rows(
        pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    assert found_world.loop.retrospective(WS, RUN).to_coach == OWN_COACHED
    assert found_world.loop.carry_reactions(WS, RUN) == 0   # (no read yet)
    before = run_rows(found_world.client)
    read_at = record_read(store, **CLOSED)
    assert found_world.loop.carry_reactions(WS, RUN) == 1
    assert found_world.loop.carry_reactions(WS, RUN) == 0   # (carried once)
    # The ended run: its choice and every row as they were, only the read's own row added.
    after = run_rows(found_world.client)
    assert [row for row in after if row['sk']['S'] != f'REACTIONS#{read_at}'] == before
    assert found_world.loop.retrospective(WS, RUN).to_coach == OWN_COACHED
    [carried] = late_rows(found_world.client)
    assert (carried['sk']['S'], carried['origin_run']['S'], carried['task_id']['S'], carried['attempt']['N'],
            carried['read_at']['S']) == (f'FAIL#{RUN}#pr_rejected', RUN, 't-slug', '2', read_at)
    assert carried['why']['S'] == 'People closed the pull request without merging it.'


def _carried(found_world: World, store: ReactionsStore) -> None:
    """``RUN``'s retrospective, then people's reaction read (closed unmerged), then its carry: the failure waits
    for the role's next run."""
    found_world.loop.retrospective(WS, RUN)
    record_read(store, **CLOSED)
    found_world.loop.carry_reactions(WS, RUN)


def test_the_next_run_of_the_role_takes_it_inside_its_own_cap_and_no_later_run_takes_it_again(
        pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    _carried(found_world, store)
    next_run(found_world.client, NEXT)
    summary = found_world.loop.retrospective(WS, NEXT)
    assert summary.to_coach[0] == LATE_KEY
    assert len(summary.to_coach) <= 3
    taken = [row for row in late_rows(found_world.client) if row['sk']['S'].startswith(TAKEN_PREFIX)]
    assert [(row['sk']['S'], row['taken_by']['S']) for row in taken] == [(f'TAKEN#{RUN}#pr_rejected', NEXT)]
    assert found_world.loop.retrospective(WS, NEXT).to_coach == summary.to_coach   # (its choice, read back)
    next_run(found_world.client, LATER)
    assert LATE_KEY not in found_world.loop.retrospective(WS, LATER).to_coach


def test_the_taking_run_learns_it_on_its_own_attempt_with_the_origin_runs_evidence(
        pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    _carried(found_world, store)
    next_run(found_world.client, NEXT)
    found_world.loop.retrospective(WS, NEXT)
    found_world.model.replies.append(replying(answer(why=WHY)).replies[0])
    learned = found_world.loop.learn_from(WS, NEXT, LATE_KEY)
    assert (learned.coach, learned.lesson) == ('proposed', 'drafted')
    [(_system, prompt)] = found_world.model.asked
    assert f'from people\'s reactions to the pull request of run {RUN}' in prompt
    assert 'People closed the pull request without merging it.' in prompt
    assert 'Fix the slug helper' in prompt   # (the origin run's writer task)
    version = found_world.skills.version(WS, CONN, 'fixer', 1)
    assert (version.reason.run_id, version.reason.failure) == (NEXT, 'pr_rejected')
    [(_memory, draft)] = drafts(found_world, 'fixer')
    assert draft.statement == RULE_LESSONS['pr_rejected'].format(role='fixer')
    assert draft.provenance.run_id == NEXT   # (an agent's provenance is its own run)
    assert row_in(found_world.client, NEXT, f'LEARNED#{LATE_KEY}')
    assert found_world.loop.learn_from(WS, NEXT, LATE_KEY).skipped == 'this failure was taken to the coach already'


def test_a_read_recorded_while_the_retrospective_chose_is_carried_by_the_retrospective_itself(
        pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    record_read(store, **CLOSED)
    seen: list[str] = []

    def racing(ws: str, run_id: str) -> Recorded | None:
        """The read is not there yet when the retrospective reads the run, and is once it has chosen."""
        seen.append(run_id)
        return None if len(seen) == 1 else store.latest(ws, run_id)

    loop = replace(found_world.loop, latest_read=racing)
    assert loop.retrospective(WS, RUN).to_coach == OWN_COACHED
    assert [row['sk']['S'] for row in late_rows(found_world.client)] == [f'FAIL#{RUN}#pr_rejected']


def test_nothing_is_carried_while_learn_is_off_or_for_a_role_its_flow_does_not_learn(
        pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    found_world.loop.retrospective(WS, RUN)
    record_read(store, **CLOSED)
    assert replace(found_world.loop, settings=lambda _run: LearnSettings(enabled=False)).carry_reactions(WS, RUN) == 0
    builder_only = replace(found_world.loop, settings=lambda _run: LearnSettings(roles=('builder',)))
    assert builder_only.carry_reactions(WS, RUN) == 0
    assert late_rows(found_world.client) == []


def test_a_carried_failure_waits_for_a_run_that_has_the_role(pushed: tuple[World, ReactionsStore]) -> None:
    found_world, store = pushed
    _carried(found_world, store)
    # A run of the connection whose only attempt is its coordinator's.
    client = found_world.client
    for item in run_rows(client):
        if item['sk']['S'] in ('TASK#coordinate', 'AGENT#coordinator-1'):
            client.put_item(TableName=TABLE, Item={**item, 'pk': {'S': f'WS#{WS}#RUN#{NEXT}'}})
    for move in moves():
        if move.task_id == 'coordinate':
            client.put_item(TableName=TABLE, Item=move.item(WS, NEXT))
    client.put_item(TableName=TABLE, Item=meta(run_id=NEXT))
    assert LATE_KEY not in found_world.loop.retrospective(WS, NEXT).to_coach
    assert not [row for row in late_rows(client) if row['sk']['S'].startswith(TAKEN_PREFIX)]


# --- the read of a role's carried failures ---------------------------------------------------------------------------


def _late_row(origin: str) -> dict[str, Any]:
    return {'pk': {'S': late_pk(WS, CONN, 'fixer')}, 'sk': {'S': f'FAIL#{origin}#pr_rejected'},
            'kind': {'S': 'late_reaction'}, 'origin_run': {'S': origin}, 'role': {'S': 'fixer'},
            'failure': {'S': 'pr_rejected'}, 'why': {'S': WHY}, 'task_id': {'S': 't-fix'}, 'attempt': {'N': '1'},
            'read_at': {'S': AT.isoformat()}, 'by': {'S': 'reactions'}, 'at': {'S': AT.isoformat()}}


def _taken_row(origin: str) -> dict[str, Any]:
    return {'pk': {'S': late_pk(WS, CONN, 'fixer')}, 'sk': {'S': f'{TAKEN_PREFIX}{origin}#pr_rejected'},
            'kind': {'S': 'late_reaction_taken'}, 'taken_by': {'S': LATER}, 'at': {'S': AT.isoformat()}}


@pytest.mark.parametrize(('taken', 'left', 'warned'), [(12, [0, 1], []), (50, [], ['fixer'])],
                         ids=['past-a-page-of-taken-rows', 'past-the-read-bound'])
def test_pending_reads_past_taken_rows_and_says_when_it_stops_at_its_bound(
        taken: int, left: list[int], warned: list[str], monkeypatch: pytest.MonkeyPatch) -> None:
    """(8.00.00 fix: engineering-10) The newest rows all taken by another run once hid every older carried failure,
    with no record; now the read goes past them, up to its bound, and one left past the bound is logged."""
    origins = [f'01JD00000000000000000001{index:02d}' for index in range(taken + 2)]
    logged: list[str] = []
    monkeypatch.setattr(late_reactions.logger, 'warning',
                        lambda _message, extra: logged.append(extra['role']))
    with ended_run() as (client, _workspace):
        for index, origin in enumerate(origins):
            client.put_item(TableName=TABLE, Item=_late_row(origin))
            if index >= 2:   # (the two oldest are untaken: every newer one a later run took)
                client.put_item(TableName=TABLE, Item=_taken_row(origin))
        found = LateReactions(client, TABLE, now=lambda: AT).pending(WS, CONN, 'fixer', NEXT)
    assert ([failure.origin for failure in found], logged) == ([origins[index] for index in left], warned)
