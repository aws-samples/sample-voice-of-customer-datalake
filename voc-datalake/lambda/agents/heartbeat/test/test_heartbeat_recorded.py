"""The agents' heartbeat's run, recorded for the migration (3h-M1 item 6, shared/scheduled_runs.py; docs/
multi-workspace.md "Quiescence"): the tick writes its running row in voc-aggregates before ``run_heartbeat`` (which
reads the freeze first), keeps it while the tick runs and ends it after, whatever happened. On moto."""
from __future__ import annotations

from unittest.mock import patch

import pytest

from agents.heartbeat import handler as hb
from shared.test.scheduled_run_support import (
    AGGREGATES,
    REQUEST_ID,
    Observed,
    lambda_context,
    moto_aggregates,
    run_rows,
    shown,
)

EMPTY = {'evaluated': 0, 'started': 0, 'outcomes': {}}
ROW = f'agent_heartbeat#{REQUEST_ID}'


@pytest.fixture
def deployment():
    """voc-aggregates on moto, named as the handler reads it; ``run_heartbeat`` records the run rows it saw."""
    with moto_aggregates() as (resource, aggregates):
        tick = Observed(aggregates, lambda: EMPTY)
        with patch.object(hb, 'AGGREGATES_TABLE', AGGREGATES), \
                patch.object(hb, 'get_dynamodb_resource', return_value=resource), \
                patch.object(hb, 'run_heartbeat', side_effect=tick):
            yield aggregates, tick


def test_the_tick_is_recorded_live_while_it_runs(deployment):
    _aggregates, tick = deployment
    assert hb.lambda_handler({'source': 'aws.events'}, lambda_context()) == EMPTY

    assert tick.seen == [[(ROW, False)]]


def test_the_ticks_row_is_ended_after_it(deployment):
    aggregates, _tick = deployment
    hb.lambda_handler({'source': 'aws.events'}, lambda_context())

    assert shown(run_rows(aggregates)) == [(ROW, True)]


def test_a_failing_tick_ends_its_row_and_fails(deployment):
    aggregates, _tick = deployment
    with patch.object(hb, 'run_heartbeat', side_effect=RuntimeError('the tick failed')), \
            pytest.raises(RuntimeError, match='tick failed'):
        hb.lambda_handler({'source': 'aws.events'}, lambda_context())

    assert shown(run_rows(aggregates)) == [(ROW, True)]


def test_without_the_aggregates_table_the_tick_fails_before_it_runs(deployment):
    _aggregates, tick = deployment
    with patch.object(hb, 'AGGREGATES_TABLE', ''), pytest.raises(RuntimeError, match='AGGREGATES_TABLE'):
        hb.lambda_handler({'source': 'aws.events'}, lambda_context())

    assert tick.seen == []
