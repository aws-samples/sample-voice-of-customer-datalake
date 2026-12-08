"""``scripts/workspaces/migration_routes.py``, M3-4's route ``plugins`` (docs/multi-workspace.md, "The cut-over mark",
step 5: "default's plugins their ``PLUGIN#`` rows", recorded with the rows that now serve default), against moto.

M2's plugins step (migrate_copy.py ``_migrate_plugins``) already wrote each plugin's settings and then its row in
voc-workspaces (``PLUGIN#{plugin}`` / ``WS#{d}``, shared/workspace_plugin_settings.py ``plugin_key``), the one the
ingestors' fan-out and a webhook's delivery read. The route writes none: a row without its settings would run a plugin
with none. It reads each plugin M2 enabled (the runner names them, the deployment's ceiling as M2 took it), records
the rows, and stops by name on one missing. The module is loaded by path."""
from __future__ import annotations

from typing import Any

from shared.test.migrate_scripts import rows_by_key
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import MIGRATION_KEY as KEY
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    OTHER_WS,
    lost_lock_run,
    routes,
    serving_records,
    store,
    tables,
)

ROUTE = 'plugins'
ROWS: list[dict[str, Any]] = []
PLUGINS = ('webhook_survey', 'app_reviews')


def _enable(workspaces, plugin: str, ws: str = WS) -> None:
    workspaces.put_item(Item={'pk': f'PLUGIN#{plugin}', 'sk': f'WS#{ws}', 'enabled_by': 'migration',
                              'enabled_at': '2026-12-01T09:00:00+00:00'})


def _run(routes, store, plugins=PLUGINS, **options):
    return routes.route_plugins(store, WS, KEY, plugins=plugins, **options)


def test_a_dry_run_reads_each_plugin_and_writes_nothing(routes, tables, store):
    _projects, workspaces = tables
    for plugin in PLUGINS:
        _enable(workspaces, plugin)
    before = rows_by_key(workspaces)
    report = _run(routes, store, apply=False)
    assert (report.get('status'), report.get('outcome')) == ('ready', 'would_route'), report
    assert (report.get('read'), report.get('already')) == (2, 2), report
    assert rows_by_key(workspaces) == before


def test_each_plugin_m2_enabled_is_recorded_as_serving_default(routes, tables, store):
    _projects, workspaces = tables
    for plugin in PLUGINS:
        _enable(workspaces, plugin)
    _enable(workspaces, 'app_reviews', OTHER_WS)  # another workspace's row of the same plugin: never read
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('outcome'), report.get('already')) == ('ready', 'routed', 2), report
    records = serving_records(workspaces, ROUTE)
    assert records[f'MIGRATION#serving#{ROUTE}#end'].get('done') is True
    rows = rows_by_key(workspaces)
    serving = [rows[f'PLUGIN#{plugin}', f'WS#{WS}'] for plugin in PLUGINS]
    expected = sorted(routes.serving_digest(KEY, row, routes.PLUGIN_ROUTING_FIELDS) for row in serving)
    assert routes.unpacked_digests(records[f'MIGRATION#serving#{ROUTE}#000000']) == expected


def test_the_route_writes_no_plugin_row(routes, tables, store):
    """Enabling is M2's, with the plugin's settings first: a plugin whose row is missing stops the route by name,
    nothing enabled for it."""
    _projects, workspaces = tables
    _enable(workspaces, 'webhook_survey')
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'plugin_not_enabled'), report
    assert ('PLUGIN#app_reviews', f'WS#{WS}') not in rows_by_key(workspaces)


def test_no_plugin_named_is_a_ready_route_with_nothing_recorded_but_its_close(routes, tables, store):
    _projects, workspaces = tables
    report = _run(routes, store, plugins=(), apply=True)
    assert (report.get('status'), report.get('read')) == ('ready', 0), report
    records = serving_records(workspaces, ROUTE)
    assert int(records[f'MIGRATION#serving#{ROUTE}#000000'].get('count', -1)) == 0
    assert records[f'MIGRATION#serving#{ROUTE}#end'].get('done') is True


def test_a_plugin_id_not_shaped_like_one_stops_the_route(routes, store):
    report = _run(routes, store, plugins=('Not A Plugin',), apply=False)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'plugin_id_malformed'), report


def test_a_deployment_only_plugin_named_stops_the_route_by_its_own_reason(routes, tables, store):
    """A deployment-only plugin is never a workspace's (``DEPLOYMENT_ONLY_PLUGINS``): naming it is the runner's
    mistake, said as such rather than as a plugin M2 did not enable."""
    from shared.workspace_plugin_settings import DEPLOYMENT_ONLY_PLUGINS

    _projects, workspaces = tables
    _enable(workspaces, 'webhook_survey')
    report = _run(routes, store, plugins=('webhook_survey', *sorted(DEPLOYMENT_ONLY_PLUGINS)), apply=False)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'plugin_deployment_only'), report


def test_a_plugin_named_twice_is_read_and_recorded_once(routes, tables, store):
    _projects, workspaces = tables
    _enable(workspaces, 'webhook_survey')
    report = _run(routes, store, plugins=('webhook_survey', 'webhook_survey'), apply=True)
    assert (report.get('status'), report.get('read')) == ('ready', 1), report
    record = serving_records(workspaces, ROUTE)[f'MIGRATION#serving#{ROUTE}#000000']
    assert int(record.get('count', -1)) == 1


def test_the_record_digests_enabled_at_so_a_re_enabled_plugin_no_longer_matches(routes, tables, store):
    """The record digests ``enabled_at`` too: the same actor's disable and re-enable during the hold is a change."""
    _projects, workspaces = tables
    for plugin in PLUGINS:
        _enable(workspaces, plugin)
    _run(routes, store, apply=True)
    row = rows_by_key(workspaces)['PLUGIN#webhook_survey', f'WS#{WS}']
    record = serving_records(workspaces, ROUTE)[f'MIGRATION#serving#{ROUTE}#000000']
    again = {**row, 'enabled_at': '2026-12-08T02:00:00+00:00'}
    assert routes.serving_digest(KEY, row, routes.PLUGIN_ROUTING_FIELDS) in routes.unpacked_digests(record)
    assert routes.serving_digest(KEY, again, routes.PLUGIN_ROUTING_FIELDS) not in routes.unpacked_digests(record)


def test_a_lost_lock_stops_the_route_before_any_write(routes, tables, store):
    _projects, workspaces = tables
    for plugin in PLUGINS:
        _enable(workspaces, plugin)

    def run(store, ws, key, **options):
        return routes.route_plugins(store, ws, key, plugins=PLUGINS, **options)

    report, unchanged = lost_lock_run(routes, run, store, tables)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'lock_lost'), report
    assert unchanged
