"""``scripts/workspaces/migration_routes.py`` ``drop_saved_links``: the review links' saved rows deleted by M3-5 before
it releases the lock (voc-lead, 2026-12-08 03:09, R4's (b)), against moto DynamoDB.

R4 (``route_review_links``) saves each deployment link row it overwrites to default's control partition
(voc-workspaces ``WS#{d}`` / ``MIGRATION#docshare#{id}``), for the hold's rollback. They hold a link's secret and its
reviewers' addresses, and no erasure by email reaches them: once writes open no rollback can use them, and no erasure
of the deployment's scope runs while M3 holds the lock, so M3-5 deletes them first. The module is loaded by path."""
from __future__ import annotations

from typing import Any

from shared.test.migrate_scripts import rows_by_key
from shared.test.routes_fixtures import DEFAULT_WS as WS
from shared.test.routes_fixtures import (  # noqa: F401  (fixtures, taken by name)
    OTHER_WS,
    routes,
    routes_store,
    store,
    tables,
)

ROWS: list[dict[str, Any]] = []
SAVED = [{'pk': f'WS#{WS}', 'sk': f'MIGRATION#docshare#shr_{digit * 32}',
          'link': {'secret_hash': f'h-{digit}', 'audience': {'emails': ['reviewer@example.com']}}} for digit in 'abc']
KEPT = [
    {'pk': f'WS#{WS}', 'sk': 'META', 'status': 'active'},
    {'pk': f'WS#{WS}', 'sk': 'MIGRATION#serving#review-links#000000', 'count': 2},
    {'pk': f'WS#{WS}', 'sk': 'MIGRATION#key', 'wrapped': 'k'},
    {'pk': f'WS#{OTHER_WS}', 'sk': f'MIGRATION#docshare#shr_{"d" * 32}', 'link': {}},  # another workspace's: never
]


def _seed(workspaces) -> None:
    for row in (*SAVED, *KEPT):
        workspaces.put_item(Item=dict(row))


def _saved(workspaces) -> set[tuple[str, str]]:
    return {key for key in rows_by_key(workspaces) if key[1].startswith('MIGRATION#docshare#')}


def test_a_dry_run_counts_the_saved_rows_and_deletes_nothing(routes, tables, store):
    _projects, workspaces = tables
    _seed(workspaces)
    before = rows_by_key(workspaces)
    report = routes.drop_saved_links(store, WS, apply=False)
    assert (report.get('status'), report.get('outcome'), report.get('read'), report.get('dropped')) \
        == ('ready', 'would_drop', 3, 0), report
    assert rows_by_key(workspaces) == before


def test_each_saved_link_row_of_default_is_deleted_and_nothing_else(routes, tables, store):
    _projects, workspaces = tables
    _seed(workspaces)
    report = routes.drop_saved_links(store, WS, apply=True)
    assert (report.get('status'), report.get('outcome'), report.get('dropped')) == ('ready', 'dropped', 3), report
    assert _saved(workspaces) == {(f'WS#{OTHER_WS}', f'MIGRATION#docshare#shr_{"d" * 32}')}
    assert {key for key in rows_by_key(workspaces) if not key[1].startswith('MIGRATION#docshare#')} \
        == {(row['pk'], row['sk']) for row in KEPT if row['pk'] == f'WS#{WS}'}


def test_a_row_under_the_prefix_holding_no_link_is_kept(routes, tables, store):
    """Only a saved link row (one holding its ``link``) is deleted: any other row that ever shared the prefix stays."""
    _projects, workspaces = tables
    stray = {'pk': f'WS#{WS}', 'sk': 'MIGRATION#docshare#notes', 'count': 1}
    workspaces.put_item(Item=dict(stray))
    report = routes.drop_saved_links(store, WS, apply=True)
    assert (report.get('read'), report.get('dropped')) == (1, 0), report
    assert (stray['pk'], stray['sk']) in rows_by_key(workspaces)


def test_a_rerun_deletes_nothing_more(routes, tables, store):
    _projects, workspaces = tables
    _seed(workspaces)
    routes.drop_saved_links(store, WS, apply=True)
    again = routes.drop_saved_links(store, WS, apply=True)
    assert (again.get('status'), again.get('read'), again.get('dropped')) == ('ready', 0, 0), again


def test_one_row_a_page_deletes_every_page(routes, tables):
    _projects, workspaces = tables
    _seed(workspaces)
    report = routes.drop_saved_links(routes_store(routes, tables, page_rows=1), WS, apply=True)
    assert (report.get('status'), report.get('dropped')) == ('ready', 3), report
    assert _saved(workspaces) == {(f'WS#{OTHER_WS}', f'MIGRATION#docshare#shr_{"d" * 32}')}


def test_a_lost_lock_stops_it_before_any_delete(routes, tables, store):
    _projects, workspaces = tables
    _seed(workspaces)
    before = rows_by_key(workspaces)

    def lost() -> None:
        raise routes.RouteStopped('lock_lost')

    report = routes.drop_saved_links(store, WS, apply=True, guard=lost)
    assert (report.get('status'), report.get('reason')) == ('stopped', 'lock_lost'), report
    assert rows_by_key(workspaces) == before


def test_a_lock_lost_between_pages_stops_it_and_keeps_the_rest(routes, tables):
    """The guard runs before each page, not only the first: a lock lost after the first page keeps the rest."""
    _projects, workspaces = tables
    _seed(workspaces)
    calls: list[int] = []

    def guard() -> None:
        calls.append(1)
        if len(calls) > 1:
            raise routes.RouteStopped('lock_lost')

    report = routes.drop_saved_links(routes_store(routes, tables, page_rows=1), WS, apply=True, guard=guard)
    assert (report.get('status'), report.get('reason'), report.get('dropped')) == ('stopped', 'lock_lost', 1), report
    assert len(_saved(workspaces)) == 3  # two of default's and the other workspace's


def test_its_report_never_holds_a_saved_links_secret_or_address(routes, tables, store):
    _projects, workspaces = tables
    _seed(workspaces)
    text = repr(routes.drop_saved_links(store, WS, apply=True))
    assert 'reviewer@example.com' not in text
    assert 'h-a' not in text


def test_more_pages_than_the_cap_stop_it_and_keep_what_it_did_not_reach(routes, tables):
    _projects, workspaces = tables
    _seed(workspaces)
    report = routes.drop_saved_links(routes_store(routes, tables, page_rows=1), WS, apply=True, max_pages=2)
    assert (report.get('status'), report.get('reason'), report.get('dropped')) == ('stopped', 'page_cap_reached', 2)
    assert len(_saved(workspaces)) == 2  # the third and the other workspace's
