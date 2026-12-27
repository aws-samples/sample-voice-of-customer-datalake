"""The cost and adoption rollups' runs, recorded for the migration (3h-M1 item 6, shared/scheduled_runs.py; docs/
multi-workspace.md "Quiescence"): each run writes its running row in voc-aggregates before ``handle_event`` reads the
freeze, keeps it while it rolls up and ends it after, whatever happened. On moto."""
from __future__ import annotations

import threading
from collections.abc import Generator
from contextlib import contextmanager
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from jobs.adoption_rollup import handler as adoption
from jobs.cost_rollup import handler as cost
from shared.test.scheduled_run_support import (
    AGGREGATES,
    REQUEST_ID,
    Observed,
    lambda_context,
    moto_aggregates,
    run_rows,
    shown,
)

DONE = {'written': 1}
ADOPTION_TABLES = ('projects', 'workspaces', 'conversations', 'agents')


class _ReadAsTheTest(Observed):
    """``Observed``, its read of the run rows made on a thread of its own: on the handler's stack it would be judged as
    the adoption rollup's role (shared/test/strict_iam.py), which reads no voc-aggregates row (it only puts them)."""

    def __call__(self, *_args: Any, **_kwargs: Any) -> Any:
        seen: list[list[tuple[str, bool]]] = []
        reader = threading.Thread(target=lambda: seen.append(shown(run_rows(self.aggregates))))
        reader.start()
        reader.join()
        assert seen, 'the run rows could not be read'
        self.seen.append(seen[0])
        return self.answer()


@contextmanager
def _cost(aggregates_name: str = AGGREGATES) -> Generator[tuple[Any, Observed]]:
    """The cost rollup over moto's voc-aggregates, its ``handle_event`` recording the run rows it saw."""
    with moto_aggregates() as (_resource, aggregates):
        rolled = Observed(aggregates, lambda: DONE)
        with patch.object(cost, 'AGGREGATES_TABLE', aggregates_name), \
                patch.object(cost, '_rollup', return_value=MagicMock(aggregates=aggregates)), \
                patch.object(cost, 'handle_event', side_effect=rolled):
            yield aggregates, rolled


@contextmanager
def _adoption(monkeypatch) -> Generator[tuple[Any, Observed]]:
    """The adoption rollup over moto's tables (voc-aggregates among them), its ``handle_event`` recording them."""
    monkeypatch.setenv('AGGREGATES_TABLE', AGGREGATES)
    for name in ADOPTION_TABLES:
        monkeypatch.setenv(f'{name.upper()}_TABLE', name)
    with moto_aggregates(*ADOPTION_TABLES) as (resource, aggregates):
        rolled = _ReadAsTheTest(aggregates, lambda: DONE)
        with patch.object(adoption, 'get_dynamodb_resource', return_value=resource), \
                patch.object(adoption, 'handle_event', side_effect=rolled):
            yield aggregates, rolled


def test_a_cost_rollup_is_recorded_live_while_it_rolls_up_and_ended_after():
    with _cost() as (aggregates, rolled):
        assert cost.lambda_handler({}, lambda_context()) == DONE
        row = f'cost_rollup#{REQUEST_ID}'
        assert (rolled.seen, shown(run_rows(aggregates))) == ([[(row, False)]], [(row, True)])


def test_an_incomplete_cost_rollup_ends_its_row_and_fails():
    with _cost() as (aggregates, _rolled), \
            patch.object(cost, 'handle_event', side_effect=cost.RollupIncomplete('days not written: x')):
        with pytest.raises(cost.RollupIncomplete):
            cost.lambda_handler({}, lambda_context())
        assert shown(run_rows(aggregates)) == [(f'cost_rollup#{REQUEST_ID}', True)]


def test_without_the_aggregates_table_a_cost_rollup_fails_before_it_runs():
    with _cost(aggregates_name='') as (_aggregates, rolled), pytest.raises(RuntimeError, match='AGGREGATES_TABLE'):
        cost.lambda_handler({}, lambda_context())
    assert rolled.seen == []


def test_an_adoption_rollup_is_recorded_live_while_it_rolls_up_and_ended_after(monkeypatch):
    with _adoption(monkeypatch) as (aggregates, rolled):
        assert adoption.lambda_handler({'mode': 'scheduled'}, lambda_context()) == DONE
        row = f'adoption_rollup#{REQUEST_ID}'
        assert (rolled.seen, shown(run_rows(aggregates))) == ([[(row, False)]], [(row, True)])


def test_an_incomplete_adoption_rollup_ends_its_row_and_fails(monkeypatch):
    incomplete = adoption.RollupIncomplete({'deployment': 'ThrottlingException'})
    with _adoption(monkeypatch) as (aggregates, _rolled), patch.object(adoption, 'handle_event', side_effect=incomplete):
        with pytest.raises(adoption.RollupIncomplete):
            adoption.lambda_handler({'mode': 'scheduled'}, lambda_context())
        assert shown(run_rows(aggregates)) == [(f'adoption_rollup#{REQUEST_ID}', True)]
