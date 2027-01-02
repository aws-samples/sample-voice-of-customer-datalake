"""(8.00.00) A flow's learning step (``learning_loop``, a memory write) on moto: the run's Learn at that point, within
the run's one choice of at most three failures shared with its end, each lesson drafted once, wherever first."""
from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import replace
from typing import Any

import pytest

from engineering.agent_memory.store import AgentMemoryStore
from engineering.board.test.table import TABLE
from engineering.coach.test.fakes import RecordedModel
from engineering.flow.settings import LearnSettings
from engineering.learning.steps import STEP_SK_PREFIX, StepChoice, read_choices, write_choice
from engineering.learning.test.fixtures import RUN, WS, ended_run, meta
from engineering.learning.test.test_loop import AT, World, drafts, row, world
from engineering.skills.test.test_store import shared_v1

#: The fixture run's failures, most severe first: the fixer's NO-GO, the fixer's failed task, the builder's crash,
#: and the fixer's stalled first attempt (a fourth, past the three).
NO_GO, FAILED, CRASHED, TIMED_OUT = 't-slug#2#no_go', 't-units#1#failed', 't-feature#1#crashed', 't-slug#1#timed_out'


def _world(client: Any, workspace: Any) -> World:
    found = world(client, workspace, RecordedModel([]))
    shared_v1(found.skills)
    return found


def _end(found: World) -> None:
    """The run ends (its META done), as its end's retrospective finds it."""
    found.client.put_item(TableName=TABLE, Item=meta('done'))


def test_a_learning_step_takes_the_runs_failures_so_far_and_drafts_each_lesson_before_it_is_recorded() -> None:
    with ended_run(status='active') as (client, workspace):
        found = _world(client, workspace)
        learned = found.loop.learn_at_step(WS, RUN, 'learn')
        assert (learned.skipped, learned.keys) == ('', (NO_GO, FAILED, CRASHED))
        assert [(lesson.key, lesson.role, lesson.outcome) for lesson in learned.lessons] == [
            (NO_GO, 'fixer', 'drafted'), (FAILED, 'fixer', 'drafted'), (CRASHED, 'builder', 'drafted')]
        assert {memory.memory_id for memory, _ in drafts(found, 'builder')} == {learned.lessons[2].memory_id}
        # The step's choice and lessons are its rows, create-only: a second run of the step takes the same.
        assert found.loop.learn_at_step(WS, RUN, 'learn').keys == learned.keys
        assert row(client, f'{STEP_SK_PREFIX}learn') is not None
        assert row(client, f'LESSON#{CRASHED}') is not None
        # Nothing of the run's end is written mid-run: no RETRO#coach, no scorecard.
        assert row(client, 'RETRO#coach') is None


@contextmanager
def _after_its_learn_step() -> Generator[tuple[Any, Any, Any]]:
    """A run still under way whose learning step has run: its table's client, its world and the step's outcome."""
    with ended_run(status='active') as (client, workspace):
        found = _world(client, workspace)
        yield client, found, found.loop.learn_at_step(WS, RUN, 'learn')


def test_a_step_chosen_failures_coach_call_runs_while_the_run_is_under_way_and_drafts_no_second_lesson(
        monkeypatch: pytest.MonkeyPatch) -> None:
    with _after_its_learn_step() as (client, found, step):
        learns: list[str] = []
        monkeypatch.setattr(AgentMemoryStore, 'learn_agent_memory', lambda *_a, **_k: learns.append('learn'))
        learned = found.loop.learn_from(WS, RUN, CRASHED)
        assert learned.skipped == ''   # (a step's key: taken while the run is under way)
        assert (learned.memory_id, learned.lesson, learns) == (step.lessons[2].memory_id, 'drafted', [])
        outcome = row(client, f'LEARNED#{CRASHED}')
        assert outcome is not None
        assert outcome['memory_id']['S'] == step.lessons[2].memory_id
        # A key no step chose is still the end's: refused while the run is under way.
        assert found.loop.learn_from(WS, RUN, TIMED_OUT).skipped == 'the run has not ended'


def test_the_runs_end_shares_the_steps_three_and_weighs_only_the_failures_no_step_weighed() -> None:
    with ended_run(status='active') as (client, workspace):
        found = _world(client, workspace)
        # An earlier learning step that weighed the builder's crash and the fixer's NO-GO, and took the crash.
        write_choice(client, TABLE, WS, RUN,
                     StepChoice('learn', (CRASHED,), (('builder', 'error'),), (CRASHED, NO_GO)), at=AT.isoformat())
        assert read_choices(client, TABLE, WS, RUN).room == 2
        _end(found)
        summary = found.loop.retrospective(WS, RUN)
        # The step's first, then what the end weighed that the step had not (the NO-GO it had weighed is not
        # taken again), within the three; never the builder's error twice.
        assert summary.to_coach == (CRASHED, FAILED, TIMED_OUT)
        stored = row(client, 'RETRO#coach')
        assert stored is not None
        assert [value['S'] for value in stored['keys']['L']] == [CRASHED, FAILED, TIMED_OUT]


def test_a_step_that_took_the_three_leaves_the_end_nothing_to_take_and_no_lesson_is_learned_twice(
        monkeypatch: pytest.MonkeyPatch) -> None:
    with _after_its_learn_step() as (_client, found, step):
        assert len(step.keys) == 3
        _end(found)
        summary = found.loop.retrospective(WS, RUN)
        assert summary.to_coach == step.keys   # (the run's one choice: the step's, at most three)
        learns: list[str] = []
        monkeypatch.setattr(AgentMemoryStore, 'learn_agent_memory', lambda *_a, **_k: learns.append('learn'))
        for key in summary.to_coach:
            found.loop.learn_from(WS, RUN, key)
        assert learns == []   # (every lesson was drafted at the step: none again)
        # A second step after the run's end chose takes nothing.
        assert found.loop.learn_at_step(WS, RUN, 'later').skipped.startswith("the run's Learn has chosen")


def test_learn_off_drafts_nothing_at_a_step() -> None:
    with ended_run(status='active') as (client, workspace):
        found = _world(client, workspace)
        off = replace(found.loop, settings=lambda _run: LearnSettings(enabled=False))
        learned = off.learn_at_step(WS, RUN, 'learn')
        assert (learned.keys, learned.lessons, learned.skipped) == (
            (), (), "Learn is off for this run's flow: no lesson is drafted here")
        assert row(client, f'{STEP_SK_PREFIX}learn') is None
        assert drafts(found, 'fixer') == []


def test_a_step_of_a_run_with_no_connection_drafts_nothing() -> None:
    with ended_run(status='active', connection='') as (client, workspace):
        learned = _world(client, workspace).loop.learn_at_step(WS, RUN, 'learn')
        assert learned.skipped == 'the run has no connection (it launched no agent)'
        assert row(client, f'{STEP_SK_PREFIX}learn') is None
