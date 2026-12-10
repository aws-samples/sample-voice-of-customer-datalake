"""M3's delta-gone step for ``docshares``, the review links: a link's ``META`` gone past its copy's ``ttl``
expires, with no tombstone; a link gone before it, or its registry row, goes with its tombstone only when its
project's delete has finished in the deployment (its ``META`` a ``deleted`` tombstone), the registry row after its
link's copy; any other gone link row stops M3 (``delta_source_gone``, counted ``docshares#not_a_route``). Each world's
copies are M2's own (its ``docshares`` step), against moto (DynamoDB, KMS and S3), through the store's real wiring."""
from __future__ import annotations

import dataclasses
import json
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, Final

import pytest

from shared.test.delta_world import delta_tables
from shared.test.migrate_scripts import copies_of, migrate_copy_script, projects_deployment, rows_by_key, run_copy_step

HOLDER: Final = 'migration-m3-dsh123'
FREEZE: Final = '2026-12-10T09:30:00+00:00'
CREATED: Final = '2026-11-02T09:00:00+00:00'
PROJECT: Final = 'proj_0123456789ab'
SHARE_ID: Final = 'shr_0123456789abcdef0123456789abcdef'
SERIES: Final = 'ser_' + 'b' * 24
#: A ttl long past (the link expired and its 30 days with it), and one far ahead.
PASSED: Final = int(datetime(2026, 1, 1, tzinfo=UTC).timestamp())
AHEAD: Final = int(datetime(2099, 1, 1, tzinfo=UTC).timestamp())
LINK: Final = {'pk': f'DOCSHARE#{SHARE_ID}', 'sk': 'META'}
REGISTRY: Final = {'pk': 'DOCSHARE_IDS', 'sk': SHARE_ID}
META: Final = {'pk': f'PROJECT#{PROJECT}', 'sk': 'META'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script, monkeypatch, request):
    """A live project, its review link (its ``ttl`` the test's ``deployment`` parameter, else ``AHEAD``) and the link's
    registry row, every table the delta walks, and M2's own copy of the link and its registry row into default."""
    named = {'project_id': PROJECT, 'series_id': SERIES}
    rows = [{'pk': 'PROJECT_IDS', 'sk': PROJECT, 'created_at': CREATED},
            {**META, 'name': 'Launch', 'status': 'active'},
            {**REGISTRY, **named, 'created_at': CREATED},
            {**LINK, **named, 'share_id': SHARE_ID, 'document_id': 'doc_1', 'audience': 'anyone', 'revoked': False,
             'created_at': CREATED, 'ttl': getattr(request, 'param', AHEAD)}]
    for dep in projects_deployment(script, monkeypatch, delta_tables(script, {'voc-projects': rows})):
        dep.tables['voc-aggregates'] = dep.aggregates
        assert run_copy_step(script, 'docshares', dep.store, HOLDER)['status'] == 'ready'
        assert len(_copies(dep)) == 2
        yield dep


def _copies(dep: Any) -> set[tuple[str, str]]:
    return set(copies_of(dep, dep.projects))


def _project(dep: Any, status: str | None) -> None:
    """``PROJECT``'s ``META`` in the deployment set to ``status`` (None: removed)."""
    if status is None:
        dep.projects.delete_item(Key=META)
    else:
        dep.projects.update_item(Key=META, UpdateExpression='SET #s = :s', ExpressionAttributeNames={'#s': 'status'},
                                 ExpressionAttributeValues={':s': status})


def _gone(dep: Any, *keys: dict[str, str]) -> None:
    for key in keys:
        dep.projects.delete_item(Key=key)


def _delta(script, store: Any) -> dict[str, Any]:
    return run_copy_step(script, 'delta-gone', dataclasses.replace(store, delta=FREEZE), HOLDER)


def _tombstones(dep: Any) -> list[dict[str, Any]]:
    return [row for (pk, sk), row in rows_by_key(dep.workspaces).items()
            if (pk, str(sk).rsplit('#', 1)[0]) == (f'WS#{dep.ws}', 'MIGRATION#tombstone#docshares')]


def _stops_m3_keeping_both(script, dep: Any, rows: int, *, reason: str = 'delta_source_gone',
                           counted: str = 'not_a_route') -> None:
    """The delta-gone step run, refused by ``reason`` on ``rows`` link rows counted ``docshares#{counted}``, both
    copies kept."""
    report = _delta(script, dep.store)
    assert (report['status'], report.get('reason'), report.get('gone')) == (
        'refused', reason, {f'docshares#{counted}': rows})
    assert len(_copies(dep)) == 2


@pytest.mark.parametrize('deployment', [AHEAD, PASSED], indirect=True, ids=['before-ttl', 'past-ttl'])
def test_a_deleted_projects_link_and_its_registry_row_go_each_with_its_tombstone(script, deployment):
    """The project's delete removed the link and its registry row, and kept its ``META`` as the ``deleted``
    tombstone: both copies go, each with one contentless tombstone naming no id, a link past its ttl too (its
    project's delete took it, as the deployment's own record says)."""
    _project(deployment, 'deleted')
    _gone(deployment, LINK, REGISTRY)

    report = _delta(script, deployment.store)

    assert (report['status'], report.get('outcome'), report['deleted'], report['expired']) == (
        'ready', 'applied', {'docshares': 2}, {})
    assert not _copies(deployment)
    tombstones = _tombstones(deployment)
    assert [row['state'] for row in tombstones] == ['deleted', 'deleted']
    assert SHARE_ID not in json.dumps(tombstones)


@pytest.mark.parametrize('deployment', [PASSED], indirect=True, ids=['expired'])
def test_a_link_gone_past_its_ttl_expires_with_no_tombstone_and_its_registry_row_stays(script, deployment):
    """An expiry: DynamoDB swept the link 30 days past its expiry; the registry row, which has no ttl, stays in the
    deployment and so in default. The project is live."""
    _gone(deployment, LINK)

    report = _delta(script, deployment.store)

    assert (report['status'], report['expired'], report['deleted']) == ('ready', {'docshares': 1}, {})
    assert [sk for _pk, sk in _copies(deployment)] == [SHARE_ID]  # the registry row's copy alone
    assert not _tombstones(deployment)


@pytest.mark.parametrize(('status', 'reason', 'counted'), [
    ('active', 'delta_source_gone', 'not_a_route'),
    ('deleting', 'delta_project_deleting', 'project_deleting'),  # a delete cut short: resumed there, then a rerun
    (None, 'delta_source_gone', 'not_a_route'),
], ids=['live', 'delete-under-way', 'no-meta'])
def test_a_link_gone_before_its_ttl_of_a_project_not_deleted_stops_m3_and_deletes_nothing(script, deployment,
                                                                                         status, reason, counted):
    """No route deletes a link before its ttl but a finished project delete (a revoke only marks it): M3 stops, both
    copies kept; by name while the project's delete is under way."""
    _project(deployment, status)
    _gone(deployment, LINK)

    _stops_m3_keeping_both(script, deployment, 1, reason=reason, counted=counted)


@pytest.mark.parametrize('link_left', [True, False], ids=['link-still-there', 'link-gone-too'])
def test_a_registry_row_gone_is_deleted_only_with_its_link_under_a_finished_delete(script, deployment, link_left):
    """A registry row goes last in the deployment's delete, so one gone while its link stands, or of a live
    project, is no route's: M3 stops, nothing deleted."""
    _project(deployment, 'deleted' if link_left else 'active')
    _gone(deployment, REGISTRY, *(() if link_left else (LINK,)))

    _stops_m3_keeping_both(script, deployment, 1 if link_left else 2)


@pytest.mark.parametrize('deployment', [AHEAD, PASSED], indirect=True, ids=['before-ttl', 'past-ttl'])
def test_a_registry_row_met_first_takes_its_links_copy_before_its_own(script, deployment):
    """Default's hard delete finds a link only through its registry row: a page that meets the registry row first
    deletes the link's copy first, with its tombstone (past its ttl too: its project's delete took it), then the
    row, and never meets the link's copy again."""
    _project(deployment, 'deleted')
    _gone(deployment, LINK, REGISTRY)
    store = deployment.store
    deleted: list[str] = []

    def scan_default(table: str, ws: str, cursor: Any) -> Any:
        items, after = store.scan_default(table, ws, cursor)
        return sorted(items, key=lambda item: 'DOCSHARE_IDS' not in str(item['pk'])), after

    def delete_copy(table: str, copy: Any) -> bool:
        deleted.append(str(copy['pk']).rsplit('#', 1)[-1])
        return store.delete_copy(table, copy)

    report = _delta(script, dataclasses.replace(store, scan_default=scan_default, delete_copy=delete_copy))

    assert (report['status'], report['deleted'], report['expired']) == ('ready', {'docshares': 2}, {})
    assert deleted == [SHARE_ID, 'DOCSHARE_IDS']  # the link's partition, then the registry's
    assert len(_tombstones(deployment)) == 2


@pytest.mark.parametrize('foreign', [{'migrated_at': None}, {'project_id': 'proj_another'}],
                         ids=['not-the-migrations', 'another-project'])
def test_a_row_at_the_links_key_that_is_not_its_copy_stops_the_registry_rows_delete(script, deployment, foreign):
    """A registry row's link copy goes first only while it is the migration's copy of that link, naming the
    registry row's project: a row written there otherwise (by hand, or naming another project) stops the family
    (``family_differs``), both rows kept."""
    _project(deployment, 'deleted')
    _gone(deployment, LINK, REGISTRY)
    link = {'pk': f'WS#{deployment.ws}#{LINK["pk"]}', 'sk': 'META'}
    row = {**dict(deployment.projects.get_item(Key=link)['Item']), **foreign}
    deployment.projects.put_item(Item={name: value for name, value in row.items() if value is not None})
    if 'project_id' in foreign:  # deleted too, so the walk passes it and only the apply's check is left
        deployment.projects.put_item(Item={'pk': 'PROJECT#proj_another', 'sk': 'META', 'status': 'deleted'})
    store = deployment.store

    def scan_default(table: str, ws: str, cursor: Any) -> Any:  # the registry row met first
        items, after = store.scan_default(table, ws, cursor)
        return sorted(items, key=lambda item: 'DOCSHARE_IDS' not in str(item['pk'])), after

    report = _delta(script, dataclasses.replace(store, scan_default=scan_default))

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs',
                                                                             'docshares')
    assert len(_copies(deployment)) == 2  # the registry row's copy and the row at the link's key
    assert not _tombstones(deployment)


def test_a_project_no_longer_deleted_when_the_apply_reads_it_again_stops_the_apply_by_name(script, deployment):
    """The apply judges each copy again before its delete: a project the walk read as deleted that reads otherwise
    now (a restore by hand) stops it (``delta_source_gone``, the family named), the copy and no tombstone kept."""
    _project(deployment, 'deleted')
    _gone(deployment, LINK)
    store = deployment.store
    reads: list[int] = []

    def read_source(table: str, key: Any) -> Any:
        row = store.read_source(table, key)
        if key == META:
            reads.append(1)
            return row if len(reads) == 1 else {**dict(row or {}), 'status': 'active'}  # the walk's read, then not
        return row

    report = _delta(script, dataclasses.replace(store, read_source=read_source))

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'delta_source_gone',
                                                                             'docshares')
    assert len(_copies(deployment)) == 2
    assert not _tombstones(deployment)


def test_the_rule_reads_the_project_and_the_links_source_as_the_deployment_holds_them(script):
    """``_docshare_gone`` on its own, its store answering every key with a project in ``status`` (a delete under
    way: its deletion mark): no project named, or a row the step never copies, is no route's whatever is read."""
    at = '2026-12-10T10:00:00+00:00'

    def outcome(status: str, source: dict[str, str], **fields: Any) -> str:
        project = {**META, 'status': status, **({'deletion_started_at': at} if status == 'deleting' else {})}
        store = SimpleNamespace(read_source=lambda _table, _key: project,
                                source_exists=lambda _table, _key: False)  # the two reads the rule makes
        return script._docshare_gone(store, {'migrated_from': source, **fields}, at)

    assert outcome('deleted', LINK, project_id=PROJECT, ttl=AHEAD) == 'deleted'
    assert outcome('deleted', LINK, project_id=PROJECT, ttl=PASSED) == 'deleted'
    assert outcome('active', LINK, project_id=PROJECT, ttl=PASSED) == 'expired'
    assert outcome('active', LINK, project_id=PROJECT, ttl=AHEAD) == '#not_a_route'
    assert outcome('deleting', LINK, project_id=PROJECT, ttl=AHEAD) == '#project_deleting'
    assert outcome('deleting', REGISTRY, project_id=PROJECT) == '#project_deleting'
    assert outcome('deleted', REGISTRY, project_id=PROJECT) == 'deleted'
    assert outcome('deleted', LINK, ttl=AHEAD) == '#not_a_route'
    assert outcome('deleted', LINK, project_id='', ttl=AHEAD) == '#not_a_route'
    assert outcome('deleted', {'pk': f'DOCSHARE#{SHARE_ID}', 'sk': 'OTHER'}, project_id=PROJECT) == '#not_a_route'
