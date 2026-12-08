"""``scripts/workspaces/migration_routes.py``, M3-4's route ``forms`` (docs/multi-workspace.md, "The cut-over mark",
step 5: "each form gets its lookup row"), against moto DynamoDB.

M2's forms step copies each deployment form to default's partition (voc-aggregates ``WS#{d}#FEEDBACK_FORM`` /
``FORM#{id}``, its id kept). A public submission finds its workspace by the form's lookup row in voc-workspaces
(``FORM#{id}`` / ``META``, shared/workspace_routing.py ``route_public_id``) for an id the public routes route
(``ff_`` and 32 hex: M1 refuses while any enabled form has another, migration_people.py ``ROUTABLE_FORM_ID``); with no
row the id is the deployment's. The route writes one lookup naming default per such form; the module is loaded by
path."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from shared.test.migrate_scripts import rows_by_key
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import MIGRATION_KEY as KEY
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    OTHER_WS,
    aggregates,
    lost_lock_run,
    routes,
    routes_store,
    serving_records,
    store,
    tables,
)

ROUTE = 'forms'
FORMS = f'WS#{WS}#FEEDBACK_FORM'
ROUTED, ALREADY, DISABLED_FD = 'ff_' + 'a' * 32, 'ff_' + 'b' * 32, 'fd_' + 'c' * 32
OLD, PIN = 'f1234567', 'pf_' + 'd' * 16
ROWS: list[dict[str, Any]] = []
AGGREGATE_ROWS = [
    {'pk': FORMS, 'sk': f'FORM#{ROUTED}', 'name': 'Exit survey', 'enabled': True},
    {'pk': FORMS, 'sk': f'FORM#{ALREADY}', 'name': 'NPS', 'enabled': True},
    {'pk': FORMS, 'sk': f'FORM#{DISABLED_FD}', 'name': 'An old deployment form', 'enabled': False},
    {'pk': FORMS, 'sk': f'FORM#{OLD}', 'name': 'An older one', 'enabled': False},
    {'pk': FORMS, 'sk': f'FORM#{PIN}', 'name': 'A prototype page pin form', 'enabled': False},
    {'pk': 'FEEDBACK_FORM', 'sk': f'FORM#{ROUTED}', 'name': 'Exit survey'},  # the deployment's: never read
]


def _at(hour: int):
    return lambda: datetime(2026, 12, 8, hour, 0, tzinfo=UTC)


def _lookups(workspaces) -> dict[str, dict[str, Any]]:
    return {pk: row for (pk, sk), row in rows_by_key(workspaces).items() if pk.startswith('FORM#') and sk == 'META'}


def _with_already(workspaces) -> None:
    workspaces.put_item(Item={'pk': f'FORM#{ALREADY}', 'sk': 'META', 'workspace_id': WS,
                              'created_at': '2026-12-08T00:30:00+00:00'})


def test_a_dry_run_counts_what_it_would_route_and_writes_nothing(routes, tables, store):
    _projects, workspaces = tables
    _with_already(workspaces)
    before = rows_by_key(workspaces)
    report = routes.route_forms(store, WS, KEY, apply=False, now=_at(1))
    assert (report.get('status'), report.get('outcome')) == ('ready', 'would_route'), report
    assert (report.get('read'), report.get('routed'), report.get('already'), report.get('unroutable'),
            report.get('pin_forms')) == (5, 1, 1, 2, 1)
    assert rows_by_key(workspaces) == before


def test_each_routable_form_gets_its_lookup_naming_default_and_routes_there(routes, tables, store):
    """The lookup is what a public submission reads (``route_public_id``): it answers default once default is
    active, and None (the deployment's) for a form id with no lookup."""
    from shared.workspace_routing import route_public_id

    _projects, workspaces = tables
    workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': 'META', 'workspace_id': WS, 'status': 'active'})
    report = routes.route_forms(store, WS, KEY, apply=True, now=_at(1))
    assert (report.get('status'), report.get('routed'), report.get('already')) == ('ready', 2, 0), report
    lookups = _lookups(workspaces)
    assert lookups[f'FORM#{ROUTED}'] == {'pk': f'FORM#{ROUTED}', 'sk': 'META', 'workspace_id': WS,
                                         'created_at': '2026-12-08T01:00:00+00:00'}
    routed = route_public_id(workspaces, ROUTED)
    assert routed is not None
    assert routed.ws == WS
    assert route_public_id(workspaces, DISABLED_FD) is None


def test_a_form_whose_id_the_public_routes_never_route_gets_no_lookup(routes, tables, store):
    _projects, workspaces = tables
    routes.route_forms(store, WS, KEY, apply=True, now=_at(1))
    assert set(_lookups(workspaces)) == {f'FORM#{ROUTED}', f'FORM#{ALREADY}'}  # never the fd_, older or pf_ one


def test_a_rerun_routes_nothing_twice(routes, store):
    routes.route_forms(store, WS, KEY, apply=True, now=_at(1))
    again = routes.route_forms(store, WS, KEY, apply=True, now=_at(2))
    assert (again.get('routed'), again.get('already'), again.get('unroutable'), again.get('pin_forms')) \
        == (0, 2, 2, 1), again


def test_every_lookup_that_serves_default_is_recorded_and_the_record_closed(routes, tables, store):
    _projects, workspaces = tables
    routes.route_forms(store, WS, KEY, apply=True, now=_at(1))
    records = serving_records(workspaces, ROUTE)
    assert records[f'MIGRATION#serving#{ROUTE}#end'].get('done') is True
    expected = sorted(routes.serving_digest(KEY, row, routes.LOOKUP_ROUTING_FIELDS)
                      for row in _lookups(workspaces).values())
    assert routes.unpacked_digests(records[f'MIGRATION#serving#{ROUTE}#000000']) == expected


def test_a_lookup_naming_another_workspace_stops_the_route_and_is_kept(routes, tables, store):
    """A form id is unique across the deployment (128 random bits): another workspace's lookup for it is never
    overwritten; the route stops by name for the operator."""
    _projects, workspaces = tables
    workspaces.put_item(Item={'pk': f'FORM#{ROUTED}', 'sk': 'META', 'workspace_id': OTHER_WS})
    report = routes.route_forms(store, WS, KEY, apply=True, now=_at(1))
    assert (report.get('status'), report.get('reason')) == ('stopped', 'form_routed_elsewhere'), report
    assert _lookups(workspaces)[f'FORM#{ROUTED}'].get('workspace_id') == OTHER_WS


def test_a_lookup_put_between_the_read_and_the_write_is_never_overwritten(routes, tables, store):
    from dataclasses import replace

    _projects, workspaces = tables
    real = store.put_control

    def racing(item: dict[str, Any]) -> bool:
        workspaces.put_item(Item={**{key: item[key] for key in ('pk', 'sk')}, 'workspace_id': OTHER_WS})
        return real(item)

    report = routes.route_forms(replace(store, put_control=racing), WS, KEY, apply=True,
                                now=_at(1))
    assert (report.get('status'), report.get('reason')) == ('stopped', 'lookup_changed'), report
    assert _lookups(workspaces)[f'FORM#{ROUTED}'].get('workspace_id') == OTHER_WS


def test_one_form_a_page_records_each_page_and_closes_by_their_count(routes, tables):
    _projects, workspaces = tables
    report = routes.route_forms(routes_store(routes, tables, page_rows=1), WS, KEY, apply=True,
                                now=_at(1))
    assert (report.get('status'), report.get('routed')) == ('ready', 2), report
    records = serving_records(workspaces, ROUTE)
    pages = int(records[f'MIGRATION#serving#{ROUTE}#end'].get('pages', 0))
    # one page a form of default's (the deployment's row is not read); moto answers the last page with no
    # LastEvaluatedKey, where DynamoDB may add an empty one (the runner's max_pages plus one, 7.441.00)
    assert pages == len(AGGREGATE_ROWS) - 1
    counts = [int(records[f'MIGRATION#serving#{ROUTE}#{page:06d}'].get('count', -1)) for page in range(pages)]
    assert counts == [0, 0, 1, 1, 0]  # by sort key: f1234567, fd_, the two ff_ (each serving default), pf_


def test_a_lost_lock_stops_the_route_before_any_write(routes, tables, store, aggregates):
    def run(store, ws, key, **options):
        return routes.route_forms(store, ws, key, now=_at(1), **options)

    before = rows_by_key(aggregates)
    report, unchanged = lost_lock_run(routes, run, store, tables)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'lock_lost'), report
    assert unchanged
    assert rows_by_key(aggregates) == before
