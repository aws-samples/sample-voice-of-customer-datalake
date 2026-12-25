"""The coordinator is told which packages the board added to its map (the fan-out fix): those the connection already
has a pack for, which it posts a mapper's task for too. Its own list it is told nothing more about."""
from __future__ import annotations

from typing import Any

from engineering.runtime.test.test_engineering_coordinator import FakePlanner, _coordinator


class Adding(FakePlanner):
    """The board's answer to a fan_out that added ``tests``, the package the coordinator left out."""

    def record_step(self, *, run_id: str, step: str, action: str, shards: tuple[str, ...] = ()) -> dict[str, Any]:
        answer = super().record_step(run_id=run_id, step=step, action=action, shards=shards)
        return {**answer, 'shards': [*shards, 'tests'], 'added': ['tests']}


def test_the_coordinator_is_told_to_post_a_task_for_each_package_the_board_added(tmp_path) -> None:
    w, planner, _ = _coordinator(tmp_path)
    adding = Adding(board=planner.board, plan=planner.plan)
    w.session.context.planner = adding
    listed = w.session.tools.call('fan_out', {'step': 'map', 'shards': ['calculator']})
    assert not listed.error
    assert '["tests"]' in listed.text
    assert 'post a task for each of them too' in listed.text


def test_a_fan_out_the_board_added_nothing_to_answers_the_flow_alone(tmp_path) -> None:
    w, _planner, _ = _coordinator(tmp_path)
    listed = w.session.tools.call('fan_out', {'step': 'map', 'shards': ['calculator']})
    assert (listed.error, 'post a task for each of them too' in listed.text) == (False, False)
