"""``scripts/workspaces/migration_routes.py``, M3-4's route ``deleted-projects`` (docs/multi-workspace.md, "The
cut-over mark", step 5: "Each deleted deployment project's registry row in default gets its ``deleted_at``"), against
moto DynamoDB.

M2's projects step copies each deployment project's registry row into default's (``WS#{d}#PROJECT_IDS`` /
``{id}``) without its ``deleted_at`` (P1, 7.408.00): without it the export and the adoption roll-up would read a
deleted project as live once default is active. The route marks each one whose deployment ``META`` is a tombstone
(shared/project_writes.py ``is_project_tombstone``) or gone, with the ``META``'s delete start, as a workspace's delete
marks it (api/projects.py ``_mark_registry_row_deleted``). The module is loaded by path."""
from __future__ import annotations

from datetime import UTC, datetime

from shared.test.migrate_scripts import rows_by_key
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import MIGRATION_KEY as KEY
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    lost_lock_run,
    routes,
    routes_store,
    serving_records,
    store,
    tables,
)

ROUTE = 'deleted-projects'
REGISTRY = f'WS#{WS}#PROJECT_IDS'
NOW = datetime(2026, 12, 8, 1, 0, tzinfo=UTC)
STARTED, MARKED = '2026-11-20T10:00:00+00:00', '2026-11-01T09:00:00+00:00'
ROWS = [
    {'pk': REGISTRY, 'sk': 'proj_live', 'created_at': '2026-10-01T09:00:00+00:00'},
    {'pk': REGISTRY, 'sk': 'proj_gone', 'created_at': '2026-10-02T09:00:00+00:00'},
    {'pk': REGISTRY, 'sk': 'proj_deleted', 'created_at': '2026-10-03T09:00:00+00:00'},
    {'pk': REGISTRY, 'sk': 'proj_nometa', 'created_at': '2026-10-04T09:00:00+00:00'},
    {'pk': REGISTRY, 'sk': 'proj_marked', 'created_at': '2026-10-05T09:00:00+00:00', 'deleted_at': MARKED},
    {'pk': REGISTRY, 'sk': 'company_personas', 'created_at': '2026-10-06T09:00:00+00:00'},  # the library's reserved id
    {'pk': 'PROJECT#proj_live', 'sk': 'META', 'status': 'active', 'name': 'a live project'},
    {'pk': 'PROJECT#proj_gone', 'sk': 'META', 'status': 'active', 'deletion_started_at': STARTED},
    {'pk': 'PROJECT#proj_deleted', 'sk': 'META', 'status': 'deleted'},  # a terminal status with no delete start
    {'pk': 'PROJECT#proj_marked', 'sk': 'META', 'deletion_started_at': '2026-10-30T09:00:00+00:00'},
    {'pk': f'WS#{WS}#PROJECT#proj_live', 'sk': 'META', 'status': 'active'},  # default's copy: not what decides
]


def _run(routes, store, **options):
    return routes.route_deleted_projects(store, WS, KEY, now=lambda: NOW, **options)


def _registry(projects) -> dict[str, dict]:
    return {sk: row for (pk, sk), row in rows_by_key(projects).items() if pk == REGISTRY}


def test_a_dry_run_counts_what_it_would_mark_and_writes_nothing(routes, tables, store):
    projects, workspaces = tables
    before = rows_by_key(projects)
    report = _run(routes, store, apply=False)
    assert (report.get('status'), report.get('outcome')) == ('ready', 'would_route'), report
    assert (report.get('read'), report.get('routed'), report.get('already'), report.get('live')) == (5, 3, 1, 1)
    assert rows_by_key(projects) == before
    assert rows_by_key(workspaces) == {}


def test_each_deleted_deployment_project_is_marked_with_its_delete_start(routes, tables, store):
    """A tombstone's ``deletion_started_at``; a terminal status with none, or a META gone, the run's time; a row
    marked already keeps its mark (``if_not_exists``, as a workspace's delete writes it)."""
    projects, _workspaces = tables
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('outcome'), report.get('routed')) == ('ready', 'routed', 3), report
    registry = _registry(projects)
    assert registry['proj_gone'].get('deleted_at') == STARTED
    assert registry['proj_deleted'].get('deleted_at') == NOW.isoformat()
    assert registry['proj_nometa'].get('deleted_at') == NOW.isoformat()
    assert registry['proj_marked'].get('deleted_at') == MARKED
    assert 'deleted_at' not in registry['proj_live']
    assert 'deleted_at' not in registry['company_personas']


def test_defaults_registry_reads_only_its_live_project_as_live_after(routes, tables, store):
    """What the export and the adoption roll-up read (shared/project_walk.py ``registry_page``'s ``live``)."""
    from shared.project_walk import registry_page
    from shared.ws_repo import WorkspaceScope, ws_table

    projects, _workspaces = tables
    scope = WorkspaceScope(WS)
    before = registry_page(ws_table(scope, projects), scope, None)
    _run(routes, store, apply=True)
    after = registry_page(ws_table(scope, projects), scope, None)
    assert set(before.live) == {'proj_live', 'proj_gone', 'proj_deleted', 'proj_nometa'}
    assert after.live == ['proj_live']


def test_a_rerun_marks_nothing_twice(routes, store):
    _run(routes, store, apply=True)
    again = _run(routes, store, apply=True)
    assert (again.get('routed'), again.get('already'), again.get('live')) == (0, 4, 1)


def test_every_marked_row_is_recorded_and_the_record_closed(routes, tables, store):
    """The rows the route changes are default's own: the hold's rollback compares default's items, so each marked
    registry row is recorded by its routing fields (its keys and ``deleted_at``), as the serving rows are."""
    projects, workspaces = tables
    _run(routes, store, apply=True)
    records = serving_records(workspaces, ROUTE)
    assert records[f'MIGRATION#serving#{ROUTE}#end'].get('done') is True
    marked = [row for row in _registry(projects).values() if 'deleted_at' in row]
    expected = sorted(routes.serving_digest(KEY, row, routes.REGISTRY_ROUTING_FIELDS) for row in marked)
    assert routes.unpacked_digests(records[f'MIGRATION#serving#{ROUTE}#000000']) == expected


def test_two_projects_a_page_record_each_page_and_close_by_their_count(routes, tables):
    _projects, workspaces = tables
    report = _run(routes, routes_store(routes, tables, page_rows=2), apply=True)
    assert (report.get('status'), report.get('routed'), report.get('already')) == ('ready', 3, 1), report
    assert int(serving_records(workspaces, ROUTE)[f'MIGRATION#serving#{ROUTE}#end'].get('pages', -1)) == 3


def test_a_row_marked_between_the_read_and_the_write_keeps_its_mark_and_stops_the_route(routes, tables, store):
    from dataclasses import replace

    projects, _workspaces = tables
    real = store.set_if_absent

    def racing(table: str, key: dict[str, str], attribute: str, value: str, **expect: str) -> bool:
        projects.update_item(Key=key, UpdateExpression='SET deleted_at = :at',
                             ExpressionAttributeValues={':at': MARKED})
        return real(table, key, attribute, value, **expect)

    report = _run(routes, replace(store, set_if_absent=racing), apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'registry_changed'), report
    assert _registry(projects)['proj_deleted'].get('deleted_at') == MARKED


def test_a_registry_row_not_shaped_like_a_project_id_stops_the_route(routes, tables, store):
    """``registry_page`` leaves such a row out as malformed; the route names it rather than mark or skip it."""
    projects, _workspaces = tables
    projects.put_item(Item={'pk': REGISTRY, 'sk': 'not a project id'})
    report = _run(routes, store, apply=False)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'registry_row_malformed'), report


def test_a_live_projects_row_marked_deleted_in_default_stops_the_route(routes, tables, store):
    """Default reading as deleted a project the deployment holds live would hide it from default's export: the route
    stops by name for the operator, never leaving it so."""
    projects, _workspaces = tables
    projects.update_item(Key={'pk': REGISTRY, 'sk': 'proj_live'}, UpdateExpression='SET deleted_at = :at',
                         ExpressionAttributeValues={':at': MARKED})
    report = _run(routes, store, apply=False)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'live_project_marked'), report


def test_a_lost_lock_stops_the_route_before_any_write(routes, tables, store):
    def run(store, ws, key, **options):
        return routes.route_deleted_projects(store, ws, key, now=lambda: NOW, **options)

    report, unchanged = lost_lock_run(routes, run, store, tables)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'lock_lost'), report
    assert unchanged
