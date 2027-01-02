"""A learning write names a real run of its workspace, on its connection (8.00.00 review, engineering-11;
proposals/writer.py ``_require_run_on``): a skill proposal, a lesson and a scorecard row are refused, before anything
is written, for a run the workspace has no row of (a made-up ``run_id`` written as ``coach-<that id>``), or for a
connection the run did not start on, as a repository memory already was."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import replace
from typing import Any

import pytest

from engineering.board.test.table import TABLE, engineering_table
from engineering.knowledge.store import Actor
from engineering.proposals import wire
from engineering.proposals.test.fixtures import (
    CASE,
    CONN,
    LESSON,
    LINE,
    MADE,
    NO_GO,
    RUN_CONTEXT,
    SCOPE,
    WS,
    Recording,
    seed_run,
    shared_v1,
)
from engineering.proposals.writer import answer
from engineering.skills.store import SkillRef
from engineering.skills.test.fixtures import RUN, stricter

OTHER_CONN = 'conn-other'
MADE_UP = '01JD9ZZZZZZZZZZZZZZZZZZZZZ'


@pytest.fixture
def client() -> Iterator[Recording]:
    with engineering_table() as dynamo:
        seed_run(dynamo, TABLE)   # (RUN, started on CONN)
        yield Recording(dynamo)


def _skill(run_id: str = RUN, connection: str = CONN, base: SkillRef | None = None) -> dict[str, Any]:
    coach = Actor(f'coach-{run_id}', 'agent', connection=connection)
    return wire.skill_request(WS, connection, 'fixer', stricter(), proposer=coach, reason=replace(NO_GO, run_id=run_id),
                              base=base, benchmark=None, expected_case=CASE, made_with=MADE)


def _lesson(run_id: str = RUN, connection: str = CONN) -> dict[str, Any]:
    run = replace(RUN_CONTEXT, run_id=run_id, agent=Actor(f'coach-{run_id}', 'agent', connection=connection))
    return wire.lesson_request(WS, replace(SCOPE, connection=connection), LESSON, run=run, review_texts=())


def _scorecard(run_id: str = RUN, connection: str = CONN) -> dict[str, Any]:
    return {'op': wire.SCORECARD, 'ws': WS, 'line': wire.line_of(LINE),
            'run': wire.run_of(WS, run_id, connection, 'done', '2026-11-16T08:00:00Z', '2026-11-16T09:00:00Z')}


@pytest.mark.parametrize('request_of', [_skill, _lesson, _scorecard], ids=['skill', 'lesson', 'scorecard'])
@pytest.mark.parametrize(('run_id', 'connection'), [(MADE_UP, CONN), (RUN, OTHER_CONN)],
                         ids=['a-run-that-never-was', 'another-connection'])
def test_a_learning_write_for_a_run_it_is_not_is_refused_before_any_write(
        client: Recording, request_of: Callable[..., dict[str, Any]], run_id: str, connection: str) -> None:
    refused = answer(request_of(run_id, connection), client, TABLE)
    assert refused['error']['type'] == 'ProposalRefused'
    assert client.writes == []


@pytest.mark.parametrize('request_of', [_lesson, _scorecard], ids=['lesson', 'scorecard'])
def test_the_runs_own_write_goes_on(client: Recording, request_of: Callable[..., dict[str, Any]]) -> None:
    assert answer(request_of(), client, TABLE)['ok'] is True


def test_the_runs_own_proposal_on_the_shared_skill_goes_on(client: Recording) -> None:
    v1 = shared_v1(client.client, TABLE)
    assert answer(_skill(base=v1.ref), client, TABLE) == {'ok': True, 'version': 1}
