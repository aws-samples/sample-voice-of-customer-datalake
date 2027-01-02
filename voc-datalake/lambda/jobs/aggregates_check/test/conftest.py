"""The counters' workers' moto world (8.00.00, G134/G135): voc-feedback with its day index, voc-aggregates with its
counter indexes, voc-workspaces with the listing, and stored items of the deployment and two workspaces whose
counters are written by the shared recount itself (shared/aggregate_rebuild.py: the operator script's test holds it
equal to the live aggregator's), so a test drifts a counter on purpose; and voc-agents holding the deployment counters'
backfill mark (an upgraded deployment whose layout backfill ran: shared/plans_store.py
``DEPLOYMENT_COUNTERS_BACKFILL_MARK``)."""
from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from moto import mock_aws

from jobs.aggregates_check import rebuild
from shared import plans_store
from shared.aggregate_rebuild import write_rows
from shared.aggregates_recount import recount_day
from shared.test.moto_tables import (
    create_aggregates_table_with_metric_index,
    create_feedback_table_by_date_and_id,
    create_pk_sk_table,
)
from shared.ws_repo import WorkspaceScope

ACME = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
BIRCH = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
GONE = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA'
DAY = '2026-12-09'
NOW = datetime(2026, 12, 10, 4, 20, tzinfo=UTC)
OLD = '2026-12-09T12:00:00+00:00'


def item(scope: str | None, n: int, day: str = DAY, **fields: Any) -> dict[str, Any]:
    """A stored review of ``scope`` (None: the deployment's) dated ``day``, on its gsi1 day partition."""
    prefix = '' if scope is None else f'WS#{scope}#'
    return {'pk': f'{prefix}SOURCE#web', 'sk': f'FEEDBACK#{n}', 'feedback_id': f'f{n}', 'date': day,
            'gsi1pk': f'{prefix}DATE#{day}', 'gsi1sk': f'{day}T10:00:00#{n}', 'source_platform': 'web',
            'category': 'delivery', 'sentiment_label': 'negative', 'sentiment_score': Decimal('-0.5'),
            'processed_at': OLD, **fields}


def counted(aggregates: Any, items: list[dict[str, Any]], scope: str | None, day: str = DAY) -> None:
    """Write ``scope``'s counters of ``day`` exactly as the recount makes them (what a healthy aggregator holds)."""
    view = None if scope is None else WorkspaceScope(scope)
    plan = recount_day(items, view, day, '9999')
    write_rows(aggregates, plan, '2026-12-09T13:00:00+00:00', apply=True)


def counter_rows(aggregates: Any) -> dict[tuple[str, str], dict[str, Any]]:
    """Every counter row (no result, job or watermark row), by key."""
    return {(row['pk'], row['sk']): row for row in aggregates.scan()['Items']
            if '#METRIC#' in f"#{row['pk']}" and not str(row['pk']).endswith('METRIC#meta')}


@pytest.fixture
def world() -> Iterator[dict[str, Any]]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        made = {'feedback': create_feedback_table_by_date_and_id('feedback', resource),
                'aggregates': create_aggregates_table_with_metric_index('aggregates', resource),
                'workspaces': create_pk_sk_table('workspaces', resource),
                'agents': create_pk_sk_table('agents', resource)}
        made['agents'].put_item(Item={**plans_store.DEPLOYMENT_COUNTERS_BACKFILL_MARK, 'by': 'voc-retention'})
        for ws, status in ((ACME, 'active'), (BIRCH, 'active'), (GONE, 'deleting')):
            made['workspaces'].put_item(Item={'pk': 'WORKSPACES', 'sk': f'Example#{ws}', 'workspace_id': ws,
                                              'status': status})
            made['workspaces'].put_item(Item={'pk': f'WS#{ws}', 'sk': 'META', 'status': status})
        stored = {None: [item(None, 1), item(None, 2, category='pricing')],
                  ACME: [item(ACME, 3), item(ACME, 4, urgency='high')],
                  BIRCH: [item(BIRCH, 5)]}
        for scope, rows in stored.items():
            for row in rows:
                made['feedback'].put_item(Item=row)
            counted(made['aggregates'], rows, scope)
        made['stored'] = stored
        yield made


@pytest.fixture
def context() -> MagicMock:
    worker = MagicMock()
    worker.function_name = 'voc-aggregates-rebuild'
    worker.get_remaining_time_in_millis.return_value = 900_000
    return worker


@pytest.fixture
def run(world: dict[str, Any], context: MagicMock) -> Iterator[Any]:
    """``run_job`` against the world, every workspace active and time enough unless a test says otherwise."""
    with patch.object(rebuild, '_tables', return_value=(world['feedback'], world['aggregates'])), \
            patch.object(rebuild, 'workspace_active', return_value=True), \
            patch.object(rebuild, 'env_tables', side_effect=lambda envs: dict.fromkeys(envs, world['agents'])), \
            patch.object(rebuild, 'invoke_lambda_async') as invoke:
        world['invoke'] = invoke
        yield lambda event: rebuild.run_job(event, context)
