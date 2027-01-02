"""3h-M3, the cut-over's real steps built on boto3 for its command line (7.603.00, piece 5d-3a): what
``migrate_cutover.py``'s ``run --apply --hold`` and ``resume --apply`` hand ``run_step`` and ``resume_step``
(``applied_run``). Nothing here runs a step: each function
builds one, from the stacks as M1 read them (``m1.Deployment``) and the run's own holder and clock.

- **The plugins the ``plugins`` route records** (``enabled_plugins``): every plugin a plugins step enabled for
  default, never today's ceiling (migration_routes.py's docstring): the union of ``enabled`` over every ready run
  record of the ``plugins`` step naming default (voc-aggregates ``MIGRATION#runs``: M2's own, and each M3 delta
  pass's, which re-runs the step and records it), read strongly consistent, a page at a time, when the route runs
  (``plugins_for``: after this run's own delta, so a plugin the delta enabled is recorded too); None when there is
  none, or any record's list is not a list of plugin ids (the route's stop then, ``plugins_not_recorded``), and
  ``RouteStopped`` ``plugin_page_cap_reached`` when the records run past the read's page cap (7.610.00: not read
  whole); 5d-3c asks it before the run too, so either refuses before any lock.
- **The participant tokens' page cap** (``scan_pages``): step 5's ``participant-tokens`` route and M4's undo of it
  read voc-participants by a Scan whose ``Limit`` counts every row of the table before the filter, a page also ending
  at 1 MB read, and the route adds one index row a token. So the cap is the largest of M1's ``--max-pages``, twice
  the table's items over ``PAGE_ROWS`` and twice its bytes over a MiB (DescribeTable's ``ItemCount`` and
  ``TableSizeBytes``, which DynamoDB updates about every six hours: the stale part is what changed before the
  freeze), plus ``SCAN_MARGIN`` pages. (8.00.00) The ``plans`` route and its undo Scan voc-agents the same way, so
  the cap is sized from both tables' items and bytes summed (``scanned_size``). The other routes keep M1's
  ``--max-pages``.
- **The opening's steps** (``opening_steps_for``): the cut-over's store, the open-writes store (whose routes' store
  the routes use), default's migration key (unwrapped once a run), the plugins, the clock, the counters' rebuild
  (migration_counters.py ``counters_for``, the aggregator's environment set first), step 7's last check
  (migration_m3_checks.py ``last_check_all`` over ``last_check_parts``, at the time it runs) and the participants'
  re-read (``reread_participants``, at the time it runs).
- **The verify** (``verify_for``): migration_m3_checks.py ``verify_all`` at the time it runs.
"""
from __future__ import annotations

import math
import os
import sys
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))   # this folder

import migrate_copy as m2  # this folder: M2's steps, their store, the migration key
import migrate_cutover as cutover  # this folder: the cut-over's store
import migrate_open_writes as writes  # this folder: the open-writes store, whose routes' store the routes use
import migrate_opening as opening  # this folder: OpeningSteps
import migration_counters as counters_rebuild  # this folder: default's counters' rebuild
import migration_m3_checks as checks  # this folder: the verify, the last check, the re-read
import migration_routes as routes  # this folder: the routes' tables and page size

from shared.plugin_identity import is_valid_plugin_identifier

m1 = m2.m1

#: The plugins route's stop, and the run's refusal before any lock (migrate_cutover.py ``applied_run``), when no
#: plugins step left a record of its list for default: the opening's own name.
PLUGINS_NOT_RECORDED: Final = opening.PLUGINS_NOT_RECORDED
#: (7.610.00) The same stop and refusal when the run records pass ``RUN_PAGES``: their own name, never read as none.
PLUGIN_PAGE_CAP_REACHED: Final = 'plugin_page_cap_reached'
#: M2's plugins step's name in its run records (``RUN_FIELDS``' ``step``), and the list it keeps (``enabled``).
PLUGINS_STEP: Final = 'plugins'
#: Pages past twice the table's items: DescribeTable's count is up to six hours old.
SCAN_MARGIN: Final = 10
#: A Scan page's read limit (DynamoDB's), in bytes.
PAGE_BYTES: Final = 1024 * 1024
#: The run records read at most (a page is DynamoDB's 1 MB): far more than M2's and M3's runs ever write.
RUN_PAGES: Final = 50
#: The family tables the opening's stores reach (the routes', the open-writes' agents).
OPENING_TABLES: Final = (routes.PROJECTS_TABLE, routes.AGGREGATES_TABLE, routes.PARTICIPANTS_TABLE,
                         writes.AGENTS_TABLE)


def enabled_plugins(aggregates: Any, default: str, *, max_pages: int = RUN_PAGES) -> list[str] | None:
    """The module docstring's plugins: the union of ``enabled`` over every ready ``plugins`` run record naming
    default, sorted; None with none or a list that is not plugin ids. (7.610.00) More pages than ``max_pages``
    stops by its own name, ``routes.RouteStopped`` ``PLUGIN_PAGE_CAP_REACHED``, never read as none recorded."""
    found: set[str] = set()
    seen = False
    start: Mapping[str, Any] | None = None
    for _page in range(max_pages):
        request: dict[str, Any] = {'KeyConditionExpression': '#pk = :pk', 'ExpressionAttributeNames': {'#pk': 'pk'},
                                   'ExpressionAttributeValues': {':pk': m2.MIGRATION_RUNS_PARTITION},
                                   'ConsistentRead': True}
        if start:
            request['ExclusiveStartKey'] = dict(start)
        response = aggregates.query(**request)
        for record in response.get('Items', []):
            if (record.get('step'), record.get('status'), record.get('workspace_id')) == (PLUGINS_STEP, m1.READY,
                                                                                          default):
                listed = _plugin_list(record.get('enabled'))
                if listed is None:
                    return None
                found.update(listed)
                seen = True
        start = response.get('LastEvaluatedKey')
        if not start:
            return sorted(found) if seen else None
    raise routes.RouteStopped(PLUGIN_PAGE_CAP_REACHED)


def plugins_for(aggregates: Any) -> Callable[[str], list[str] | None]:
    """``OpeningSteps.plugins``: default's plugins (``enabled_plugins``), read when the route runs."""
    return lambda default: enabled_plugins(aggregates, default)


def _plugin_list(enabled: object) -> list[str] | None:
    """A record's ``enabled`` as plugin ids, or None when it is anything else (never a partial list)."""
    if not isinstance(enabled, list) or not all(isinstance(plugin, str) and is_valid_plugin_identifier(plugin)
                                                for plugin in enabled):
        return None
    return list(enabled)


def scan_pages(item_count: int, size_bytes: int = 0, *, floor: int = routes.MAX_PAGES,
               page_rows: int = routes.PAGE_ROWS) -> int:
    """The module docstring's page cap for the participant tokens' Scan: the largest of ``floor`` (M1's), twice the
    items over ``page_rows`` and twice the bytes over a page's read, plus ``SCAN_MARGIN``."""
    by_items = math.ceil(2 * max(item_count, 0) / page_rows)
    by_bytes = math.ceil(2 * max(size_bytes, 0) / PAGE_BYTES)
    return max(floor, by_items, by_bytes) + SCAN_MARGIN


def participants_size(aws: Any, table_name: str) -> tuple[int, int]:
    """voc-participants' item count and bytes as DescribeTable gives them (0 for one it gives none of)."""
    table = aws.client('dynamodb').describe_table(TableName=table_name).get('Table', {})
    return _count(table.get('ItemCount')), _count(table.get('TableSizeBytes'))


def scanned_size(aws: Any, *table_names: str) -> tuple[int, int]:
    """(8.00.00) The item count and bytes of every table a table-wide route Scans (the participant tokens' in
    voc-participants, the plans' in voc-agents), summed, so the one ``scan_pages`` cap covers each Scan."""
    sizes = [participants_size(aws, name) for name in table_names]
    return sum(items for items, _bytes in sizes), sum(size for _items, size in sizes)


def _count(value: object) -> int:
    return int(value) if isinstance(value, int) and not isinstance(value, bool) else 0


def key_for(aws: Any, deployment: m1.Deployment) -> Callable[[str], bytes]:
    """Default's migration key, unwrapped once a run (one KMS call), never created here."""
    control = aws.resource('dynamodb').Table(deployment.tables['workspaces'])
    unwrapped: dict[str, bytes] = {}

    def key(ws: str) -> bytes:
        if ws not in unwrapped:
            unwrapped[ws] = m2.migration_key(control, aws.client('kms'), m1.kms_key(deployment.resources), ws, False)
        return unwrapped[ws]
    return key


def opening_steps_for(aws: Any, deployment: m1.Deployment, *, holder: str, now: Callable[[], datetime],
                      max_pages: int, scan: int, store: Any | None = None) -> opening.OpeningSteps:
    """The module docstring's opening steps on boto3, the run's ``holder`` and clock ``now`` (the agents' writes
    too); the session's region set for the aggregator's module, which reads it at import. ``store``: the run's own
    cut-over store (migrate_cutover.py ``applied_run``: the freeze check the hold disarms is the one its renewals
    push), else one built here."""
    resource = aws.resource('dynamodb')
    tables = {name: deployment.family_tables[name] for name in OPENING_TABLES}
    writes_store = writes.dynamodb_store(resource, tables, deployment.tables['workspaces'], clock=now)
    key = key_for(aws, deployment)
    counters_rebuild.aggregator_environment(aggregates_table=tables[routes.AGGREGATES_TABLE],
                                            workspaces_table=deployment.tables['workspaces'])
    if isinstance(getattr(aws, 'region_name', None), str):
        os.environ['AWS_DEFAULT_REGION'] = aws.region_name
    feedback = resource.Table(deployment.family_tables['voc-feedback'])
    aggregates = resource.Table(tables[routes.AGGREGATES_TABLE])

    def last_check(held: Any, run_holder: str, default: str) -> Mapping[str, Any]:
        parts = checks.last_check_parts(writes_store.routes, key, at=now().isoformat(), max_pages=max_pages)
        return checks.last_check_all(held, run_holder, default, parts=parts)

    def reread(held: Any, run_holder: str, default: str) -> Mapping[str, Any]:
        return checks.reread_participants(held, run_holder, default, at=now().isoformat())

    return opening.OpeningSteps(
        store=store if store is not None else cutover.store_for(aws, deployment), writes_store=writes_store, key=key,
        plugins=plugins_for(aggregates),
        now=now,
        counters=counters_rebuild.counters_for(aws, deployment.resources, feedback, aggregates, holder, now),
        last_check=last_check, reread=reread, max_pages=max_pages, scan_pages=scan)


def verify_for(now: Callable[[], datetime]) -> Callable[[m2.Store, str, str], Mapping[str, Any]]:
    """``run_step``'s ``verify``: migration_m3_checks.py ``verify_all`` at the time it runs."""
    def verify(held: m2.Store, holder: str, default: str) -> Mapping[str, Any]:
        return checks.verify_all(held, holder, default, at=now().isoformat())
    return verify
