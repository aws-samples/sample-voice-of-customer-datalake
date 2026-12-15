"""``scripts/workspaces/migrate_copy.py docshares``, P3 of the voc-projects wave: the deployment's review links copied
into default (docs/multi-workspace.md, the row families' "Review links"), against moto (DynamoDB and KMS).

Default's hard delete reaches a link only through its workspace's registry (``WS#{d}#DOCSHARE_IDS``), so each link's
registry row is put in default before the link, copied from the deployment's own registry. A link the registry does not
hold, an id not shaped like one, a link of a project the project registry does not hold, a link of a project the
deployment deleted (``deleted_project_link``), a row of a link's partition other than its META or naming another
project or series (``unknown_link_row``), a listing index, or a registry row at default's key that differs
(``registry_differs``) refuses the step. The backfill's marker and a workspace's routing rows are not this step's;
routing to default is M3's. The script is loaded by path."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from shared.project_keys import review_link_key, review_link_registry_pk
from shared.test.migrate_scripts import (
    copies_of,
    migrate_copy_script,
    one_row_a_page,
    projects_deployment,
    rows_by_key,
    run_copy_step,
)
from shared.ws_repo import WorkspaceScope

HOLDER = 'migration-m2-lnk123'
CREATED = '2025-01-02T09:00:00+00:00'
SHARE = 'shr_' + 'a' * 32
SERIES = 'ser_' + 'b' * 24
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
REGISTRY = {'pk': 'DOCSHARE_IDS', 'sk': SHARE, 'created_at': CREATED, 'project_id': 'proj_1', 'series_id': SERIES}
LINK = {'pk': f'DOCSHARE#{SHARE}', 'sk': 'META', 'share_id': SHARE, 'project_id': 'proj_1', 'series_id': SERIES,
        'document_id': 'doc_1', 'audience': 'anyone', 'revoked': False, 'created_at': CREATED,
        'created_by_name': 'Pat', 'expires_at_epoch': 2_000_000_000, 'ttl': 2_000_086_400}
MARKER = {'pk': 'DOCSHARE_IDS', 'sk': 'MIGRATION#review-registries', 'complete': True}
#: Another workspace's link routing row: that workspace's, never the deployment's.
ROUTE = {'pk': 'DOCSHARE#shr_' + 'c' * 32, 'sk': 'META', 'workspace_id': OTHER_WS, 'routed_at': CREATED}
#: The links' project, live (its META no tombstone). Not this step's family: the projects step copies it.
PROJECT = [{'pk': 'PROJECT_IDS', 'sk': 'proj_1', 'created_at': CREATED},
           {'pk': 'PROJECT#proj_1', 'sk': 'META', 'name': 'Atlas', 'status': 'active'}]
ROWS = [*PROJECT, REGISTRY, LINK, MARKER, ROUTE]


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'docshares', store, HOLDER, apply=apply)


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script, monkeypatch):
    """The deployment of ``ROWS``: a project, its link and registry row, the backfill's marker, another's route."""
    yield from projects_deployment(script, monkeypatch, {'voc-projects': ROWS})


def test_a_dry_run_counts_the_links_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.projects)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report.get('outcome'), report.get('families')) == (
        'ready', 'would_copy', {'docshares': 2})
    assert rows_by_key(deployment.projects) == before


def test_each_link_and_its_registry_row_move_under_defaults_keys(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    # The registry row is put before the page (listed); the Scan finds it there (already).
    assert report['families']['docshares'] == {'read': 2, 'copied': 1, 'already': 1, 'changed': 0, 'listed': 1,
                                               'listed_already': 0}
    scope = WorkspaceScope(deployment.ws)
    copies = copies_of(deployment, deployment.projects)
    link_key = review_link_key(SHARE, workspace=scope)
    assert set(copies) == {(link_key['pk'], link_key['sk']), (review_link_registry_pk(workspace=scope), SHARE)}
    link = copies[link_key['pk'], link_key['sk']]
    assert {name: link[name] for name in LINK if name not in ('pk', 'sk')} == {
        name: value for name, value in LINK.items() if name not in ('pk', 'sk')}  # its ttl and audience kept
    registry = copies[review_link_registry_pk(workspace=scope), SHARE]
    assert (registry['project_id'], registry['series_id'], registry['created_at']) == ('proj_1', SERIES, CREATED)


def test_the_marker_and_another_workspaces_route_are_not_this_steps_and_no_route_is_written(script, deployment):
    """Routing a link to default is M3's: the deployment's link row keeps serving, untouched, until the mark."""
    before = rows_by_key(deployment.projects)
    _run(script, deployment.store)
    after = rows_by_key(deployment.projects)
    assert all(after[key] == row for key, row in before.items())  # the deployment's rows and the route as they were
    assert not any(sk == 'MIGRATION#review-registries' for pk, sk in copies_of(deployment, deployment.projects))
    assert not any(pk.endswith(ROUTE['pk']) for pk, _sk in copies_of(deployment, deployment.projects))


def test_default_s_hard_delete_reaches_every_copy_through_the_registry(script, deployment):
    _run(script, deployment.store)
    scope = WorkspaceScope(deployment.ws)
    copies = copies_of(deployment, deployment.projects)
    registered = [sk for pk, sk in copies if pk == review_link_registry_pk(workspace=scope)]
    reached = {(review_link_registry_pk(workspace=scope), sk) for sk in registered}
    reached |= {(review_link_key(sk, workspace=scope)['pk'], 'META') for sk in registered}
    assert set(copies) <= reached


def test_a_links_registry_row_is_put_before_the_link(script, deployment):
    written: list[tuple[str, str]] = []
    real = deployment.store.put_copy

    def recording(table: str, item: dict[str, Any]) -> bool:
        written.append((str(item['pk']), str(item['sk'])))
        return real(table, item)

    report = _run(script, replace(deployment.store, put_copy=recording))
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    scope = WorkspaceScope(deployment.ws)
    link_key = review_link_key(SHARE, workspace=scope)
    assert written.index((review_link_registry_pk(workspace=scope), SHARE)) < written.index(
        (link_key['pk'], link_key['sk']))


def test_a_rerun_finds_its_rows_and_writes_none_again(script, deployment):
    _run(script, deployment.store)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#docshares'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    assert report['families']['docshares'] == {'read': 2, 'copied': 0, 'already': 2, 'changed': 0, 'listed': 0,
                                               'listed_already': 1}


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'DOCSHARE#shr_' + 'd' * 32, 'sk': 'META', 'project_id': 'proj_1'}, 'unregistered_link'),
    ({'pk': 'DOCSHARE#not-a-link-id', 'sk': 'META'}, 'malformed_id'),
    ({'pk': 'DOCSHARE_IDS', 'sk': 'not-a-link-id'}, 'malformed_id'),
    ({**REGISTRY, 'sk': 'shr_' + 'e' * 32, 'project_id': 'proj_gone'}, 'orphan_review_link'),
    ({**LINK, 'gsi1pk': 'TYPE#PROJECT'}, 'unknown_listing_index'),
], ids=['a-link-the-registry-does-not-hold', 'a-link-id-not-shaped-like-one', 'a-registry-id-not-shaped-like-one',
        'a-link-of-a-project-never-registered', 'a-listing-index'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_link_default_s_delete_could_not_reach_refuses_the_step(script, deployment, apply, row, reason):
    deployment.projects.put_item(Item=row)
    before = rows_by_key(deployment.projects)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'docshares')
    assert rows_by_key(deployment.projects) == before


def test_a_registry_row_another_wrote_at_defaults_key_refuses_and_is_never_overwritten(script, deployment):
    scope = WorkspaceScope(deployment.ws)
    there = {'pk': review_link_registry_pk(workspace=scope), 'sk': SHARE, 'project_id': 'proj_9'}
    deployment.projects.put_item(Item=there)
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason')) == ('refused', 'registry_differs')
    assert rows_by_key(deployment.projects)[there['pk'], SHARE] == there


@pytest.mark.parametrize('meta', [{'status': 'deleted'}, {'deletion_started_at': CREATED}, None],
                         ids=['a-deleted-status', 'a-delete-begun', 'its-meta-gone'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_link_of_a_project_the_deployment_deleted_refuses(script, deployment, meta, apply):
    """A deleted project's links (its id stays registered) are never copied into default, where M3 would route their
    ids: the step refuses until scripts/projects/sweep_deleted_project_reviews.py has removed them."""
    key = {'pk': 'PROJECT#proj_1', 'sk': 'META'}
    if meta is None:
        deployment.projects.delete_item(Key=key)
    else:
        deployment.projects.put_item(Item={**key, 'name': 'Atlas', **meta})
    before = rows_by_key(deployment.projects)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == (
        'refused', 'deleted_project_link', 'docshares'), report
    assert rows_by_key(deployment.projects) == before


@pytest.mark.parametrize('row', [
    {**LINK, 'sk': 'NOTE#1'},  # a row of the link's partition that is not its META
    {**LINK, 'project_id': 'proj_9'},  # a link naming another project than its registry row
    {**LINK, 'series_id': 'ser_' + 'f' * 24},  # or another series
], ids=['not-its-meta', 'another-project', 'another-series'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_link_row_its_registry_does_not_describe_refuses(script, deployment, row, apply):
    deployment.projects.put_item(Item=row)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'unknown_link_row'), report


def test_the_backfills_progress_row_is_not_a_link(script, deployment):
    """A stopped backfill's progress row sits in the registry beside its marker: neither is a link, neither refuses."""
    deployment.projects.put_item(Item={'pk': 'DOCSHARE_IDS', 'sk': 'MIGRATION#review-registries#progress',
                                       'cursor': 'x'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    assert report['families']['docshares']['copied'] == 1


def test_a_registry_row_changed_since_its_copy_is_the_migrations_own_and_counted_changed(script, deployment):
    """A rerun after the deployment's registry row changed finds default's the migration's own copy: registered as
    there, and the Scan counts it changed (M3's delta), never a stop."""
    _run(script, deployment.store)
    deployment.projects.put_item(Item={**REGISTRY, 'created_at': '2025-02-01T00:00:00+00:00'})
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#docshares'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    counts = report['families']['docshares']
    assert (counts['changed'], counts['listed_already']) == (1, 1)


def test_a_registry_key_taken_and_gone_again_refuses(script):
    """A put refused, then nothing there when read back: never taken for the migration's own row."""
    with pytest.raises(script.link_rules.Refused, match='registry_differs'):
        script.link_rules.register_links([LINK], {SHARE: REGISTRY}, dict, put_new=lambda _item: False,
                                         existing=lambda _item: None)


def test_a_link_and_its_registry_row_on_different_pages_copy_alike(script, deployment):
    """One row a page: the link's registry row is put with whichever of the two the Scan meets first."""
    report = _run(script, replace(deployment.store, scan_page=one_row_a_page(deployment.store.scan_page)))
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    assert report['families']['docshares'] == {'read': 2, 'copied': 1, 'already': 1, 'changed': 0, 'listed': 1,
                                               'listed_already': 1}


@pytest.mark.parametrize('apply', [True, False])
def test_the_link_step_without_its_guard_fails_closed_and_writes_nothing(script, deployment, monkeypatch, apply):
    """The registration keys on the step, never the guard's type: a link step whose guard read no registry (another
    guard put in its place) refuses by name before any write, never copies a link unregistered."""
    monkeypatch.setattr(script, 'page_guard', lambda _store, _step, _ws, **_options: script._no_guard)
    before = rows_by_key(deployment.projects)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'registries_unread')
    assert rows_by_key(deployment.projects) == before


def test_the_guard_reads_nothing_for_a_page_without_a_link(script, deployment):
    """One row a page: a page holding none of the step's rows (a project's, the backfill's marker) is judged without
    the registry reads and the META reads."""
    reads: list[str] = []
    real_query, real_source = deployment.store.query_partition, deployment.store.read_source

    def query(table: str, pk: str) -> list[dict[str, Any]]:
        reads.append(pk)
        return real_query(table, pk)

    def source(table: str, key: Any) -> Any:
        reads.append(str(key['pk']))
        return real_source(table, key)

    pages = one_row_a_page(deployment.store.scan_page)
    report = _run(script, replace(deployment.store, query_partition=query, read_source=source, scan_page=pages))
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    link_pages = 2  # the link and its registry row, each a page; the other four rows read nothing
    assert len(reads) == link_pages * 3  # the two registries and the linked project's META, per such page


#: A second link, of another registered project the deployment deleted.
OTHER_SHARE = 'shr_' + '9' * 32
OTHER_REGISTRY = {**REGISTRY, 'sk': OTHER_SHARE, 'project_id': 'proj_2', 'series_id': 'ser_' + '9' * 24}
OTHER_LINK = {**LINK, 'pk': f'DOCSHARE#{OTHER_SHARE}', 'share_id': OTHER_SHARE, 'project_id': 'proj_2',
              'series_id': OTHER_REGISTRY['series_id']}


def _with_another_deleted_project(deployment) -> None:
    deployment.projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': 'proj_2', 'created_at': CREATED})
    deployment.projects.put_item(Item={'pk': 'PROJECT#proj_2', 'sk': 'META', 'name': 'Bramble', 'status': 'deleted'})
    deployment.projects.put_item(Item=OTHER_REGISTRY)


def test_a_page_reads_the_meta_of_its_own_links_projects_only(script, deployment):
    """The guard reads a project's META only for the projects its page's links name (a row is judged by its own
    link's project alone): with the registry holding a link of a deleted project too, a page of proj_1's link reads
    proj_1's META only, and passes."""
    _with_another_deleted_project(deployment)
    metas: list[str] = []
    real = deployment.store.read_source

    def source(table: str, key: Any) -> Any:
        metas.append(str(key['pk']))
        return real(table, key)

    guard = script.LinkRegistries(replace(deployment.store, read_source=source))
    guard({'docshares': [LINK, REGISTRY]})
    assert (metas, guard.state is not None) == (['PROJECT#proj_1'], True)


@pytest.mark.parametrize('apply', [True, False])
def test_a_deleted_projects_link_on_its_own_page_is_refused(script, deployment, apply):
    """One row a page: the deleted project's link refuses when its own page is judged (its project's META read for
    that page), before anything of that page is written."""
    _with_another_deleted_project(deployment)
    deployment.projects.put_item(Item=OTHER_LINK)
    report = _run(script, replace(deployment.store, scan_page=one_row_a_page(deployment.store.scan_page)), apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'deleted_project_link'), report
    assert not any(pk.endswith(f'DOCSHARE#{OTHER_SHARE}') or sk == OTHER_SHARE
                   for pk, sk in copies_of(deployment, deployment.projects))
