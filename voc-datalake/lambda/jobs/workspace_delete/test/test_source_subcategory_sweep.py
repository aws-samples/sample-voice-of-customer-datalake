"""The hard delete's counters sweep takes a workspace's per-source subcategory counters (8.00.00, the owner's decision
of 2026-12-27; ``WS#{ws}#METRIC#daily_source_subcategory#<source>#<category>#<subcategory>``): its items list them
through the aggregator's own ``counter_dimensions``, and its counters index lists one whose items were erased first;
another workspace's and the deployment's rows of the same name stay."""
from __future__ import annotations

import pytest

from jobs.workspace_delete import sweeps
from jobs.workspace_delete.test.conftest import OTHER, WS, World, day, feedback_item, request_job, seed_workspace
from jobs.workspace_delete.test.test_sweeps import _partition, _written_by_the_aggregator, run
from shared.ws_repo import WorkspaceScope

FAMILY = 'METRIC#daily_source_subcategory#webscraper#delivery#'


def test_an_items_per_source_subcategory_counter_is_listed_for_its_workspace():
    item = {**feedback_item(WS, 1, day(1)), 'subcategory': 'late'}
    assert f'WS#{WS}#{FAMILY}late' in sweeps._counter_partitions(WorkspaceScope(WS), item)


def test_the_counters_sweep_takes_the_workspaces_rows_and_no_other(world: World, monkeypatch: pytest.MonkeyPatch):
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    request_job(world)
    item = {**feedback_item(WS, 901, day(1)), 'subcategory': 'late'}
    world.feedback.put_item(Item=item)
    listed = _written_by_the_aggregator(world, monkeypatch, f'{FAMILY}late', day(1))
    # Its items erased before the delete: only the workspace's counters index names this one.
    orphan = _written_by_the_aggregator(world, monkeypatch, f'{FAMILY}parcel_lost', day(2))
    others = f'WS#{OTHER}#{FAMILY}late'
    world.aggregates.put_item(Item={'pk': others, 'sk': day(1), 'count': 1, 'ws_counter': f'WS#{OTHER}#COUNTERS'})
    world.aggregates.put_item(Item={'pk': f'{FAMILY}late', 'sk': day(1), 'count': 1})

    run(world, 'feedback', 'counters')

    assert (_partition(world.aggregates, listed), _partition(world.aggregates, orphan)) == ([], [])
    assert (len(_partition(world.aggregates, others)), len(_partition(world.aggregates, f'{FAMILY}late'))) == (1, 1)
