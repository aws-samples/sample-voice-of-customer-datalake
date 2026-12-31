"""voc-retention: person_fields.py's walk of one scope, and the ballots' walk's username (VBF-2).

The erasure's own cases, end to end: test_radar_people_fields.py. Here: a field saved again between its read and its
REMOVE is left as saved, uncounted; any field naming the account's username is taken off, a scan's too; the walk's
``started`` (the job's record) is called before each change and never for a row naming nobody; a cursor carried from
before VBF-2 (no ``usernames``) still matches by ``sub``; the walk's first step carries the account's username; without
voc-radar nothing is counted.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest

from jobs.retention import board_ballots, person_fields
from jobs.retention.directory import cognito_directory
from jobs.retention.test import test_board_ballots as ballots
from jobs.retention.test.test_board_ballots import ADDRESS, PERSON, _account, _run
from jobs.retention.test.test_engineering_erasure import _UserPool
from jobs.retention.test.test_radar_people_fields import CLEARED, USERNAME, named, radar_rows, settings_pk

#: The user pool, the handler pointed at it (test_board_ballots.py's fixture).
pool = ballots.pool


class _StaleReads:
    """voc-radar whose reads answer what a row held before another save: ``get_item`` the stale row, every other
    call on the real table."""

    def __init__(self, table: Any, stale: Mapping[tuple[str, str], dict[str, Any]]) -> None:
        self._table, self._stale = table, stale

    def get_item(self, *, Key: dict[str, str], **options: Any) -> dict[str, Any]:
        stale = self._stale.get((Key['pk'], Key['sk']))
        return {'Item': stale} if stale is not None else self._table.get_item(Key=Key, **options)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._table, name)


def _eraser(directory: _UserPool, tables: Mapping[str, Any]) -> board_ballots.BoardBallotEraser:
    return board_ballots.BoardBallotEraser(_run(), tables, ADDRESS, cognito_directory(directory, _UserPool.POOL))


class _Starts:
    """The walk's ``started`` callback: how many times it was called."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> None:
        self.calls += 1


class TestOneScope:
    def test_a_field_saved_again_since_its_read_is_left_as_saved(self, aws, pool):
        avery = _account(pool, ADDRESS, username=USERNAME)
        radar_rows(aws, None, 'blake', '')   # saved again by Blake after the walk read Avery's
        stale = {(settings_pk(None), 'config'): {'pk': settings_pk(None), 'sk': 'config', 'updated_by': USERNAME}}
        run, starts = _run(), _Starts()

        person_fields.clear_scope(run, {'radar': _StaleReads(aws['radar'], stale)}, None, [avery], [USERNAME], starts)

        assert named(aws, None)['config'] == 'blake'
        assert CLEARED not in run
        assert starts.calls == 1   # the job's record before the attempt, as before a ballot's delete

    def test_a_scan_requested_under_the_username_is_taken_off_too(self, aws, pool):
        avery = _account(pool, ADDRESS, username=USERNAME)
        radar_rows(aws, None, 'blake', USERNAME)
        run, starts = _run(), _Starts()

        person_fields.clear_scope(run, {'radar': aws['radar']}, None, [avery], [USERNAME], starts)

        assert named(aws, None) == {'config': 'blake', 'brands': 'blake', 'LAST': None}
        assert (run.get(CLEARED), starts.calls) == (1, 1)

    def test_without_voc_radar_nothing_is_counted_or_started(self):
        run, starts = _run(), _Starts()

        person_fields.clear_scope(run, {}, None, [PERSON], [USERNAME], starts)

        assert CLEARED not in run
        assert starts.calls == 0

    def test_a_row_naming_nobody_starts_nothing(self, aws):
        radar_rows(aws, None, 'blake', '')
        run, starts = _run(), _Starts()

        person_fields.clear_scope(run, {'radar': aws['radar']}, None, [PERSON], [USERNAME], starts)

        assert (CLEARED in run, starts.calls) == (False, 0)


class TestTheBallotsWalk:
    def test_its_first_step_carries_the_account_s_username(self, aws, pool):
        avery = _account(pool, ADDRESS, username=USERNAME)

        cursor = _eraser(pool, {'aggregates': aws['aggregates']}).step(None)

        assert cursor is not None
        assert (cursor['people'], cursor[board_ballots.USERNAMES]) == ([avery], [USERNAME])

    def test_a_cursor_from_before_vbf_2_matches_by_sub_only(self, aws, pool):
        avery = _account(pool, ADDRESS, username=USERNAME)
        radar_rows(aws, None, USERNAME, avery)
        eraser = _eraser(pool, {'aggregates': aws['aggregates'], 'radar': aws['radar']})

        cursor: Mapping[str, Any] | None = {'resolved': True, 'people': [avery], 'labels': [USERNAME],
                                            'deployment': {}, 'ws': [], 'listing_done': False, 'at': {}}
        # Walked to its end (8.00.00, G164: the board's ballots partition is a step of its own before the Radar rows).
        for _ in range(20):
            cursor = eraser.step(cursor)
            if cursor is None:
                break
        assert cursor is None

        assert named(aws, None) == {'config': USERNAME, 'brands': USERNAME, 'LAST': None}

    # (8.00.00 review, retention-01: the cursor carries every account the address names, so two usernames are one
    # person's; past the directory's cap is not)
    @pytest.mark.parametrize('bad', [[f'u{n}' for n in range(board_ballots.MAX_USERNAMES + 1)], [7], 'avery', ['']],
                             ids=['over-the-cap', 'not-text', 'not-a-list', 'empty'])
    def test_a_carried_username_that_is_not_one_fails_the_job(self, aws, pool, bad):
        eraser = _eraser(pool, {'aggregates': aws['aggregates']})

        with pytest.raises(ValueError, match='not one'):
            eraser.step({'resolved': True, 'people': [PERSON], 'labels': [], board_ballots.USERNAMES: bad,
                         'deployment': {}, 'ws': [], 'listing_done': False, 'at': {}})
