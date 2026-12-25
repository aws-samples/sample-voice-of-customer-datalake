"""A map step by packages covers every package its connection already has a pack for (the fan-out fix, the Mac's b-
check of 7.218.00, run 01M8TR1E: the coordinator listed `calculator` only, the connection's `tests` pack got no
mapper, and the notes about tests/ were dropped).

The board, not the model, adds them: ``FlowGuard.step``'s fan_out takes the coordinator's shards, then each packaged
package it left out, in order, up to the step's ``shard_cap``; the row records which were added, and the answer
names them.
"""
from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from engineering.board.flow_guard import FlowGuard
from engineering.board.test.table import RUN, TABLE
from engineering.board.test.test_board_ops import call
from engineering.board.test.test_flow_ops import COORDINATOR, WS, _board, board_on
from engineering.flow.record import ADDED
from engineering.rows import run_rows


class Packs:
    """The connection's packages with a pack, as ``PackStore.packages`` answers them; the connections asked."""

    def __init__(self, *packages: str) -> None:
        self.listed = packages
        self.asked: list[str] = []

    def packages(self, ws: str, connection: str) -> tuple[str, ...]:
        assert ws == WS
        self.asked.append(connection)
        return self.listed

    def for_agent(self, _ws: str, _connection: str, _package: str) -> Any:
        return None


def _fan_out(knowledge: Packs | None, shards: list[str]) -> tuple[int, dict[str, Any], Any]:
    board = _board('understand-repository')
    if knowledge is not None:
        board = board_on(board.client, knowledge=knowledge)
    status, answer = call(board, COORDINATOR, op='step', step='map', action='fan_out', shards=shards)
    return status, answer, board


def _row(board: Any) -> dict[str, Any]:
    return next(r for r in run_rows(board.client, TABLE, WS, RUN, 'STEP#') if r['record']['S'] == 'fan_out')


def test_a_package_with_a_pack_the_coordinator_left_out_is_fanned_out_too() -> None:
    with mock_aws():
        packs = Packs('calculator', 'tests')
        status, answer, board = _fan_out(packs, ['calculator'])
        mapper = next(item for item in answer['flow']['steps'] if item['step'] == 'mapper')
        assert (status, answer['shards'], answer['added'], mapper['shards_left']) == (
            200, ['calculator', 'tests'], ['tests'], ['calculator', 'tests'])
        row = _row(board)
        assert ([s['S'] for s in row['shards']['L']], json.loads(row[ADDED]['S'])) == (['calculator', 'tests'],
                                                                                       ['tests'])
        assert packs.asked == ['repo-1']


def test_the_coordinators_list_stands_when_it_covers_every_packaged_package_or_none_is_known() -> None:
    with mock_aws():
        status, answer, board = _fan_out(Packs('calculator', 'tests'), ['tests', 'calculator'])
        assert (status, answer['shards'], answer['added'], ADDED in _row(board)) == (
            200, ['tests', 'calculator'], [], False)
    with mock_aws():
        status, answer, _ = _fan_out(None, ['calculator'])   # (no knowledge store: nothing to add)
        assert (status, answer['shards'], answer['added']) == (200, ['calculator'], [])


def test_a_map_by_anything_but_packages_gets_no_package_added() -> None:
    # (a pull request's pages, a history's windows: only packages have packs)
    store = SimpleNamespace(client=None, table=TABLE)
    guard = FlowGuard(store, packaged=lambda _run: ('calculator', 'tests'))  # pyright: ignore[reportArgumentType]
    for shard_by, expected in (('pr_pages', (['page-1'], [])), ('history', (['page-1'], [])),
                               ('packages', (['page-1', 'calculator', 'tests'], ['calculator', 'tests']))):
        plan = SimpleNamespace(flow=SimpleNamespace(steps={'map': SimpleNamespace(
            params={'shard_by': shard_by, 'shard_cap': 50})}))
        assert guard._with_packaged(RUN, plan, 'map', ['page-1']) == expected, shard_by  # pyright: ignore[reportArgumentType]


def test_the_added_packages_stop_at_the_steps_shard_cap_and_those_left_out_are_logged(
        caplog: pytest.LogCaptureFixture) -> None:
    with mock_aws():
        many = Packs(*(f'pkg-{n:03d}' for n in range(250)))
        status, answer, _ = _fan_out(many, ['calculator'])
        assert (status, len(answer['shards']), answer['added'][:2], len(answer['added'])) == (
            200, 200, ['pkg-000', 'pkg-001'], 199)   # (the understand flow's map: shard_cap 200)
        left = [r for r in caplog.records if 'shard cap left packages' in r.getMessage()]
        assert [r.__dict__['left_out'] for r in left] == [51]


def test_a_package_listed_by_another_spelling_of_its_path_is_its_one_package() -> None:
    # (the commit review's must-fix: `./calculator` listed is the package `calculator` whose pack it is, recorded in its
    # one normal form, never a second package that would draft nothing)
    with mock_aws():
        status, answer, board = _fan_out(Packs('calculator'), ['./calculator'])
        assert (status, answer['shards'], answer['added']) == (200, ['calculator'], [])
        assert [s['S'] for s in _row(board)['shards']['L']] == ['calculator']


def test_a_stored_package_the_shard_rule_refuses_is_never_added() -> None:
    # (its mapper's task could never be posted, and the map would wait for it for ever)
    with mock_aws():
        status, answer, _ = _fan_out(Packs('calculator', 'has space', '-rf', 'tests'), ['calculator'])
        assert (status, answer['added']) == (200, ['tests'])


class Unreadable(Packs):
    def packages(self, ws: str, connection: str) -> tuple[str, ...]:
        del ws, connection
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'busy'}}, 'Query')


def test_a_pack_listing_that_fails_fails_the_fan_out_before_any_row_so_a_retry_can_list_again() -> None:
    # (failing closed: a map that cannot know its packages records nothing; the step stays ready for a retry)
    with mock_aws():
        status, _answer, board = _fan_out(Unreadable(), ['calculator'])
        assert status >= 500
        assert [r for r in run_rows(board.client, TABLE, WS, RUN, 'STEP#') if r['record']['S'] == 'fan_out'] == []
