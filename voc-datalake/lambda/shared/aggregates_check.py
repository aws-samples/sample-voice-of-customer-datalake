"""The daily aggregates reconciliation's result rows and its metric (8.00.00, G134; docs/processing-pipeline.md "The
daily aggregates reconciliation"; the job: jobs/aggregates_check/handler.py).

Each day the job recounts, for the deployment and every active workspace, yesterday's counters from yesterday's stored
items (shared/aggregates_recount.py) and compares them with the stored ones. It never rewrites a counter. It writes one
result row per scope and day in voc-aggregates, in the scope's own partition:

* ``AGGREGATES_CHECK`` / ``{day}`` for the deployment, ``WS#{ws}#AGGREGATES_CHECK`` / ``{day}`` for a workspace (the
  workspace's hard delete sweeps it with its settings; an operational row, never exported), kept ``RESULT_TTL_DAYS``;
* ``status``: ``match``, ``mismatch``, ``unsettled`` (an item of the day was processed within ``SETTLE_MINUTES`` of the
  check: its stream record may not be counted yet, so no verdict) or ``too_large`` (the day holds more than
  ``MAX_DAY_ITEMS`` items: not checked, so the run stays bounded);
* the counts (``items``, ``rows_checked``, ``mismatched_rows``), the first ``MAX_LISTED`` mismatches (a counter's key
  in the deployment's spelling, the field, both numbers: never an item or its text) and the repair (``repair``).

The metric ``AggregatesMismatch`` (namespace ``VoC``, by ``service``) carries how many counters disagreed in the
invocation, 0 included; its alarm exists only while alerting is on (shared/ops_alerts.py).
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Final

from shared.aggregates_recount import Mismatch
from shared.dynamo_values import as_count
from shared.ingest_tables import table_view
from shared.model_pick import DEPLOYMENT_DIMENSION, deployment_of
from shared.ops_alerts import AGGREGATES_CHECK_METRICS_NAMESPACE, AGGREGATES_MISMATCH_METRIC
from shared.ws_repo import WorkspaceScope

#: The deployment's partition of the results, and a workspace's family (``WS#{ws}#AGGREGATES_CHECK``).
CHECK_FAMILY: Final = 'AGGREGATES_CHECK'
DEPLOYMENT_CHECK_PARTITION: Final = CHECK_FAMILY
SCHEMA: Final = 1
RESULT_TTL_DAYS: Final = 90
#: An item processed this recently may not be counted yet (the aggregator reads the stream within seconds; an hour
#: leaves its retries and a bisected batch the time they take).
SETTLE_MINUTES: Final = 60
#: The most items of one scope and day the check reads; a day with more is ``too_large``.
MAX_DAY_ITEMS: Final = 20_000
#: The mismatches a row lists (all are counted).
MAX_LISTED: Final = 25

MATCH: Final = 'match'
MISMATCH: Final = 'mismatch'
UNSETTLED: Final = 'unsettled'
TOO_LARGE: Final = 'too_large'
STATUSES: Final = (MATCH, MISMATCH, UNSETTLED, TOO_LARGE)


def check_partition(scope: WorkspaceScope | None) -> str:
    """``AGGREGATES_CHECK``, or ``WS#{ws}#AGGREGATES_CHECK`` in a workspace."""
    return DEPLOYMENT_CHECK_PARTITION if scope is None else scope.key(CHECK_FAMILY)


def result_key(scope: WorkspaceScope | None, day: str) -> dict[str, str]:
    """The scope's result row of ``day``."""
    return {'pk': check_partition(scope), 'sk': day}


def repair_hint(scope: WorkspaceScope | None, day: str) -> str:
    """What fixes a mismatch of ``scope`` on ``day``, in words an operator or an admin can act on."""
    workspace = '' if scope is None else f' --workspace {scope.ws}'
    return (f'Rebuild the counters of {day}: Administration (Taxonomy, Rebuild the counters) for this scope, or '
            f'scripts/retention/rebuild_aggregates.py --from {day} --to {day}{workspace} --apply. If '
            'voc-aggregator-stream-failures holds messages, run scripts/retention/replay_stream_failures.py first.')


def result_item(scope: WorkspaceScope | None, day: str, now: datetime, status: str, *, items: int,
                rows_checked: int = 0, found: list[Mismatch] | None = None) -> dict[str, Any]:
    """The row written for ``scope`` and ``day``."""
    listed = found or []
    item: dict[str, Any] = {
        **result_key(scope, day), 'schema': SCHEMA, 'day': day, 'checked_at': now.isoformat(), 'status': status,
        'items': items, 'rows_checked': rows_checked, 'mismatched_rows': len(listed),
        'ttl': int((now + timedelta(days=RESULT_TTL_DAYS)).timestamp()),
    }
    if listed:
        item['mismatches'] = [mismatch.view() for mismatch in listed[:MAX_LISTED]]
        item['repair'] = repair_hint(scope, day)
    return item


def write_result(aggregates: Any, scope: WorkspaceScope | None, item: dict[str, Any]) -> None:
    """Put the scope's row (a rerun of the day replaces it whole)."""
    table_view(scope, aggregates).put_item(item)


def already_checked(aggregates: Any, scope: WorkspaceScope | None, day: str) -> bool:
    """Whether the scope's row of ``day`` is there (a hand-over's next invocation skips that scope)."""
    found = table_view(scope, aggregates).get_item(result_key(scope, day), ConsistentRead=True,
                                                   ProjectionExpression='#pk', ExpressionAttributeNames={'#pk': 'pk'})
    return bool(found.get('Item'))


def latest_result(aggregates: Any, scope: WorkspaceScope | None) -> dict[str, Any] | None:
    """The scope's newest result row (the rebuild panel shows it), or None."""
    page = table_view(scope, aggregates).query('pk', check_partition(scope), ScanIndexForward=False, Limit=1)
    rows = page.get('Items') or []
    return rows[0] if rows else None


def _figure(value: object) -> float:
    return float(value) if isinstance(value, Decimal | int) and not isinstance(value, bool) else 0.0


def _mismatch_view(entry: object) -> dict[str, Any] | None:
    if not isinstance(entry, dict):
        return None
    return {'pk': str(entry.get('pk', '')), 'day': str(entry.get('day', '')), 'field': str(entry.get('field', '')),
            'stored': _figure(entry.get('stored')), 'expected': _figure(entry.get('expected'))}


def result_view(item: dict[str, Any] | None) -> dict[str, Any] | None:
    """What the API answers of a result row (its key and ttl left out; numbers as JSON numbers). A status this
    release does not know reads as a mismatch, so it is looked at rather than taken as a match."""
    if not item:
        return None
    status = item.get('status')
    listed = (_mismatch_view(entry) for entry in item.get('mismatches') or [])
    return {
        'day': item.get('day'), 'checked_at': item.get('checked_at'),
        'status': status if status in STATUSES else MISMATCH,
        'items': as_count(item.get('items')), 'rows_checked': as_count(item.get('rows_checked')),
        'mismatched_rows': as_count(item.get('mismatched_rows')),
        'mismatches': [entry for entry in listed if entry is not None],
        'repair': item.get('repair') if isinstance(item.get('repair'), str) else None,
    }


def emit_mismatches(service: str, count: int) -> None:
    """One EMF line: ``AggregatesMismatch`` = ``count`` by this deployment and ``service`` (the alarm's dimensions;
    8.00.00 review: two deployments in one account and region never page each other)."""
    metric = {'Namespace': AGGREGATES_CHECK_METRICS_NAMESPACE, 'Dimensions': [[DEPLOYMENT_DIMENSION, 'service']],
              'Metrics': [{'Name': AGGREGATES_MISMATCH_METRIC, 'Unit': 'Count'}]}
    sys.stdout.write(json.dumps({'_aws': {'Timestamp': int(time.time() * 1000), 'CloudWatchMetrics': [metric]},
                                 DEPLOYMENT_DIMENSION: deployment_of(), 'service': service,
                                 AGGREGATES_MISMATCH_METRIC: count}) + '\n')
    sys.stdout.flush()
