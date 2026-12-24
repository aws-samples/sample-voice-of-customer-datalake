"""The switch-on projects world is seeded once and restored after (cross_workspace_switch_on_worlds.py ``_SEEDED``),
but never past ``_SEEDED_MAX_AGE``: its seeded voice sessions' connect window lapses, and a read would then end them,
a write a freshly seeded world's read never makes."""
from typing import Any

import cross_workspace_switch_on_worlds as worlds
import pytest
from cross_workspace_worlds import table_snapshot
from seed_once import Seeded, SeedOnce

from shared import voice_sessions


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The seeded world's own clock, set by the test; and no seeded world kept from another test."""
    now = [1_000.0]
    monkeypatch.setattr(worlds, '_SEEDED', SeedOnce(max_age=worlds._SEEDED_MAX_AGE, clock=lambda: now[0]))
    return now


def _seeded_after_a_world(lambda_context: Any) -> tuple[Seeded[dict[str, str]], dict[str, list[str]]]:
    with worlds.projects_world(lambda_context):
        rows = table_snapshot()
    kept = worlds._SEEDED.kept
    assert kept is not None
    return kept, rows


def test_the_age_limit_is_inside_a_voice_sessions_connect_window():
    assert worlds._SEEDED_MAX_AGE < voice_sessions.CONNECT_SECONDS + voice_sessions.CONNECT_SKEW_SECONDS
    assert worlds._SEEDED.max_age == worlds._SEEDED_MAX_AGE


def test_a_world_inside_the_age_limit_restores_the_first_seeding_row_for_row(clock, lambda_context):
    first, seeded_rows = _seeded_after_a_world(lambda_context)
    clock[0] += worlds._SEEDED_MAX_AGE - 1
    second, restored_rows = _seeded_after_a_world(lambda_context)
    assert second is first
    assert restored_rows == seeded_rows


def test_a_world_past_the_age_limit_is_seeded_again(clock, lambda_context):
    first, _ = _seeded_after_a_world(lambda_context)
    clock[0] += worlds._SEEDED_MAX_AGE + 1
    second, _ = _seeded_after_a_world(lambda_context)
    assert second is not first
    assert second.at == clock[0]
