"""The connection's packages that have a pack (the fan-out fix): ``PackStore.packages``, which the board's fan_out reads
so a map step by packages never skips a package it has knowledge of."""
from __future__ import annotations

import pytest

from engineering.board.test.table import TABLE
from engineering.knowledge.test.test_store import CONN, World, refresh
from engineering.knowledge.test.test_store import world as world  # (the moto world, as a fixture)


def test_each_package_with_any_version_is_listed_once_sorted_and_another_connections_never(world: World) -> None:
    assert world.store.packages('default', CONN) == ()
    refresh(world, 'Routes live in src/routes.', package='packages/web')
    refresh(world, 'Routes live in src/routes, still.', package='packages/web', base=0)
    refresh(world, 'The root holds the CI.', package='.')
    refresh(world, 'Tests run with pytest.', package='tests')
    assert world.store.packages('default', CONN) == ('.', 'packages/web', 'tests')
    assert world.store.packages('default', 'conn-other') == ()


def test_a_listing_that_reaches_its_row_cap_says_so(world: World, monkeypatch: pytest.MonkeyPatch,
                                                     caplog: pytest.LogCaptureFixture) -> None:
    # (review round 1: the versions' rows share the KPACK# prefix, so a long history can reach the cap; never silent)
    from engineering.knowledge import store
    monkeypatch.setattr(store, 'MAX_LISTED_ROWS', 2)
    refresh(world, 'Tests run with pytest.', package='tests')
    refresh(world, 'Routes live in src/routes.', package='packages/web')
    world.store.packages('default', CONN)
    assert [r.__dict__['cap'] for r in caplog.records if 'reached its row cap' in r.getMessage()] == [2]


def test_a_counter_row_the_store_would_never_write_is_skipped(world: World) -> None:
    refresh(world, 'Tests run with pytest.', package='tests')
    world.client.put_item(TableName=TABLE, Item={'pk': {'S': f'WS#default#REPO#{CONN}'}, 'sk': {'S': 'KPACK#..bad'}})
    assert world.store.packages('default', CONN) == ('tests',)
