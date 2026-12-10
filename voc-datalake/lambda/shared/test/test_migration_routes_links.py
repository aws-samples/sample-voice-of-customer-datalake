"""``scripts/workspaces/migration_routes.py``, M3-4's route ``review-links`` (docs/multi-workspace.md, "The cut-over
mark", step 5: "each ``DOCSHARE#{id}`` row becomes default's routing row … The deployment's link rows these overwrite
are kept, for a rollback before writes open, in default's control partition (``WS#{d}`` /
``MIGRATION#docshare#{id}``)"), against moto DynamoDB.

M2's docshares step copied each deployment link to default (``WS#{d}#DOCSHARE#{id}`` / ``META``) and listed it in
default's link registry (``WS#{d}#DOCSHARE_IDS`` / ``{id}``); the deployment's row (``DOCSHARE#{id}`` / ``META``)
still serves the reviewers. The route saves it whole to default's control partition, then overwrites it with
default's routing row (``workspace_id``, ``routed_at``, the link's ``ttl``), so a reviewer's request reaches default's
copy (shared/ws_repo.py ``read_share_route``). The module is loaded by path."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest

from shared.test.migrate_scripts import rows_by_key
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import MIGRATION_KEY as KEY
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    OTHER_WS,
    lost_lock_run,
    routes,
    routes_store,
    serving_records,
    store,
    tables,
)

ROUTE = 'review-links'
REGISTRY = f'WS#{WS}#DOCSHARE_IDS'
ROUTED, ALREADY, ELSEWHERE, GONE = ('shr_' + digit * 32 for digit in 'abcd')  # SHARE_ID_RE's shape
TTL = 1798761600
NOW = datetime(2026, 12, 8, 1, 30, tzinfo=UTC)


def _link(share: str, **extra: Any) -> dict[str, Any]:
    return {'pk': f'DOCSHARE#{share}', 'sk': 'META', 'share_id': share, 'secret_hash': 'h-' + share[-4:],
            'audience': {'emails': ['reviewer@example.com']}, 'ttl': TTL, **extra}


def _copy(share: str) -> dict[str, Any]:
    return {**_link(share), 'pk': f'WS#{WS}#DOCSHARE#{share}'}


ROWS = [
    *({'pk': REGISTRY, 'sk': share} for share in (ROUTED, ALREADY, ELSEWHERE, GONE)),
    _link(ROUTED), _copy(ROUTED),
    {'pk': f'DOCSHARE#{ALREADY}', 'sk': 'META', 'workspace_id': WS, 'routed_at': '2026-12-08T00:00:00+00:00',
     'ttl': TTL}, _copy(ALREADY),
    {'pk': f'DOCSHARE#{ELSEWHERE}', 'sk': 'META', 'workspace_id': OTHER_WS, 'routed_at': 'x', 'ttl': TTL},
    _copy(ELSEWHERE),
    _copy(GONE),  # its deployment row expired and went (TTL): nothing to route
]


def _run(routes, store, **options):
    return routes.route_review_links(store, WS, KEY, now=lambda: NOW, **options)


def _without(projects, *keys: tuple[str, str]) -> None:
    for pk, sk in keys:
        projects.delete_item(Key={'pk': pk, 'sk': sk})


def test_a_dry_run_counts_what_it_would_route_and_writes_nothing(routes, tables, store):
    projects, workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    before = rows_by_key(projects)
    report = _run(routes, store, apply=False)
    assert (report.get('status'), report.get('outcome')) == ('ready', 'would_route'), report
    assert (report.get('read'), report.get('routed'), report.get('already'), report.get('missing')) == (4, 1, 1, 2)
    assert rows_by_key(projects) == before
    assert rows_by_key(workspaces) == {}


def test_a_deployment_link_is_saved_then_routed_to_defaults_copy(routes, tables, store):
    """After the route a reviewer's request reads default's routing row and default's own copy of the link
    (``read_share_route``); the deployment's row is kept whole in default's control partition."""
    from shared.ws_repo import read_share_route

    projects, workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('outcome'), report.get('routed')) == ('ready', 'routed', 1), report
    routing = rows_by_key(projects)[f'DOCSHARE#{ROUTED}', 'META']
    assert routing == {'pk': f'DOCSHARE#{ROUTED}', 'sk': 'META', 'workspace_id': WS,
                       'routed_at': NOW.isoformat(), 'ttl': TTL}
    route = read_share_route(projects, ROUTED)
    assert route.share is None
    assert route.scope is not None
    assert route.scope.ws == WS
    saved = rows_by_key(workspaces)[f'WS#{WS}', f'MIGRATION#docshare#{ROUTED}']
    assert saved.get('link') == _link(ROUTED)


def test_a_link_routed_to_another_workspace_stops_the_route_and_is_kept(routes, tables, store):
    projects, _workspaces = tables
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'link_routed_elsewhere'), report
    assert rows_by_key(projects)[f'DOCSHARE#{ELSEWHERE}', 'META'].get('workspace_id') == OTHER_WS


def test_a_link_default_holds_no_copy_of_stops_the_route_unrouted(routes, tables, store):
    """Routing a reviewer to a workspace without the link would answer them a 404: the route stops by name."""
    projects, _workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'), (f'WS#{WS}#DOCSHARE#{ROUTED}', 'META'))
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'link_not_copied'), report
    assert 'workspace_id' not in rows_by_key(projects)[f'DOCSHARE#{ROUTED}', 'META']


def test_a_link_past_its_ttl_whose_copy_the_ttl_swept_first_is_counted_missing(routes, tables, store):
    """voc-projects' TTL sweeps a link and default's copy of it on their own days: a deployment link past its ttl
    whose copy is already gone is an expiry, counted ``missing`` as one swept first is, the route never stopped."""
    projects, _workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'), (f'WS#{WS}#DOCSHARE#{ROUTED}', 'META'))
    projects.put_item(Item=_link(ROUTED, ttl=int(NOW.timestamp())))  # its ttl reached at the run's time
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('routed'), report.get('missing')) == ('ready', 0, 3), report
    assert 'workspace_id' not in rows_by_key(projects)[f'DOCSHARE#{ROUTED}', 'META']


@pytest.mark.parametrize('ttl', [0, int(NOW.timestamp()) - 5 * 365 * 86_400 - 1, int(NOW.timestamp()) + 1],
                         ids=['zero', 'more-than-five-years-past', 'a-second-after-the-runs-time'])
def test_a_link_whose_ttl_the_sweep_never_takes_still_stops_when_its_copy_is_gone(routes, tables, store, ttl):
    """DynamoDB never sweeps a ttl of zero or one more than five years past, and has not reached one after the run's
    time (the route's own clock, never the wall clock): its copy gone is no expiry, so the route still stops by
    name."""
    projects, _workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'), (f'WS#{WS}#DOCSHARE#{ROUTED}', 'META'))
    projects.put_item(Item=_link(ROUTED, ttl=ttl))
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'link_not_copied'), report


def test_a_rerun_routes_nothing_twice(routes, tables, store):
    projects, _workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    _run(routes, store, apply=True)
    again = _run(routes, store, apply=True)
    assert (again.get('routed'), again.get('already'), again.get('missing')) == (0, 2, 2), again


def test_a_run_cut_short_after_its_save_finishes_on_the_next(routes, tables, store):
    """The save and the overwrite are two writes: a run stopped between them leaves the saved row and the
    deployment's link as they were; the next run finds its own save equal and routes."""
    from dataclasses import replace

    projects, workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))

    def cut(*_write: Any) -> bool:  # the run interrupted between the save and the overwrite
        raise routes.RouteStopped('lock_lost')

    stopped = _run(routes, replace(store, put_over=cut), apply=True)
    assert (stopped.get('status'), stopped.get('reason')) == ('stopped', 'lock_lost'), stopped
    assert (f'WS#{WS}', f'MIGRATION#docshare#{ROUTED}') in rows_by_key(workspaces)
    again = _run(routes, store, apply=True)
    assert (again.get('status'), again.get('routed')) == ('ready', 1), again
    assert rows_by_key(projects)[f'DOCSHARE#{ROUTED}', 'META'].get('workspace_id') == WS


def test_a_saved_row_that_differs_from_the_link_stops_the_route(routes, tables, store):
    """A saved row not equal to the deployment's link is never taken for this run's own: the route stops."""
    projects, workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    workspaces.put_item(Item={'pk': f'WS#{WS}', 'sk': f'MIGRATION#docshare#{ROUTED}',
                              'link': {**_link(ROUTED), 'audience': {'emails': []}}})
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'saved_link_differs'), report
    assert 'workspace_id' not in rows_by_key(projects)[f'DOCSHARE#{ROUTED}', 'META']


def test_a_link_routed_between_the_read_and_the_write_is_never_overwritten(routes, tables, store):
    from dataclasses import replace

    projects, _workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    real = store.put_over

    def racing(table: str, item: dict[str, Any], absent: str) -> bool:
        projects.update_item(Key={'pk': item['pk'], 'sk': item['sk']}, UpdateExpression='SET workspace_id = :w',
                             ExpressionAttributeValues={':w': OTHER_WS})
        return real(table, item, absent)

    report = _run(routes, replace(store, put_over=racing), apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'link_changed'), report
    assert rows_by_key(projects)[f'DOCSHARE#{ROUTED}', 'META'].get('workspace_id') == OTHER_WS


def test_a_link_whose_copy_in_default_differs_stops_the_route_unrouted(routes, tables, store):
    """A link revoked or re-shared after M2 copied it would be served as M2 copied it: the route stops by name
    rather than route a reviewer to a copy that is not the link as the deployment holds it."""
    projects, _workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    projects.update_item(Key={'pk': f'DOCSHARE#{ROUTED}', 'sk': 'META'}, UpdateExpression='SET revoked = :r',
                         ExpressionAttributeValues={':r': True})
    report = _run(routes, store, apply=True)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'link_copy_differs'), report
    assert 'workspace_id' not in rows_by_key(projects)[f'DOCSHARE#{ROUTED}', 'META']


def test_a_link_whose_ttl_is_not_a_whole_epoch_second_stops_the_route(routes, tables, store):
    from decimal import Decimal

    projects, _workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    for pk in (f'DOCSHARE#{ROUTED}', f'WS#{WS}#DOCSHARE#{ROUTED}'):
        projects.update_item(Key={'pk': pk, 'sk': 'META'}, UpdateExpression='SET #t = :t',
                             ExpressionAttributeNames={'#t': 'ttl'}, ExpressionAttributeValues={':t': Decimal('1.5')})
    report = _run(routes, store, apply=False)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'link_ttl_malformed'), report


def test_a_link_whose_workspace_is_stored_null_stops_as_routed_elsewhere(routes, tables, store):
    """``routing_of`` reads a row holding the field at all as a route (never the deployment's link): a null one
    routes nowhere, and the route names it so rather than meet its own condition."""
    projects, _workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    projects.update_item(Key={'pk': f'DOCSHARE#{ROUTED}', 'sk': 'META'}, UpdateExpression='SET workspace_id = :n',
                         ExpressionAttributeValues={':n': None})
    report = _run(routes, store, apply=False)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'link_routed_elsewhere'), report


def test_every_routing_row_that_serves_default_is_recorded(routes, tables, store):
    projects, workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    _run(routes, store, apply=True)
    records = serving_records(workspaces, ROUTE)
    assert records[f'MIGRATION#serving#{ROUTE}#end'].get('done') is True
    rows = rows_by_key(projects)
    serving = [rows[f'DOCSHARE#{share}', 'META'] for share in (ROUTED, ALREADY)]
    expected = sorted(routes.serving_digest(KEY, row, routes.LINK_ROUTING_FIELDS) for row in serving)
    assert routes.unpacked_digests(records[f'MIGRATION#serving#{ROUTE}#000000']) == expected


def test_the_record_and_the_report_never_hold_a_links_secret_or_address(routes, tables, store):
    """The saved link is the one place they stay (for the rollback), never printed: the report holds counts only."""
    projects, workspaces = tables
    _without(projects, (f'DOCSHARE#{ELSEWHERE}', 'META'))
    report = _run(routes, store, apply=True)
    text = repr(report) + repr(serving_records(workspaces, ROUTE))
    assert 'reviewer@example.com' not in text
    assert 'h-' + ROUTED[-4:] not in text


def test_a_lost_lock_stops_the_route_before_any_write(routes, tables, store):
    def run(store, ws, key, **options):
        return routes.route_review_links(store, ws, key, now=lambda: NOW, **options)

    report, unchanged = lost_lock_run(routes, run, store, tables)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'lock_lost'), report
    assert unchanged
