"""M3's delta-gone step for ``projects``: a project's rows gone from the deployment since M2. Once the project's delete
has finished (its ``META`` the ``deleted`` tombstone), each gone row's copy goes with its tombstone, its objects'
copies first (a prototype's page, a product document's files, a persona's avatars stamped as the project's), a comment
series' list row after its threads; while the delete is under way M3 stops by name (``delta_project_deleting``). Of a
live project only a child's own delete counts (a document, a revision, a persona, a product document, a thread, a
revoke's series pointer); a project's participant links go in any state; any other gone row, or a ``META`` or
registry row, stops M3 (``projects#not_a_route``). Each world's copies are M2's own (its ``projects``,
``project_links`` and ``docshares`` steps), against moto (DynamoDB, KMS and S3), through the store's real wiring."""
from __future__ import annotations

import dataclasses
from typing import Any, Final

import pytest
from botocore.exceptions import ClientError

from shared.test.delta_projects_world import (
    delta,
    gone,
    live_again,
    logging_deletes,
    met_first,
    tombstones,
)
from shared.test.delta_world import delta_tables
from shared.test.migrate_scripts import (
    RAW_BUCKET,
    copies_of,
    migrate_copy_script,
    projects_deployment,
    rows_by_key,
    run_copy_step,
)

HOLDER: Final = 'migration-m3-prj123'
FREEZE: Final = '2026-12-10T12:30:00+00:00'
CREATED: Final = '2025-01-02T09:00:00+00:00'
P: Final = 'proj_1'
SERIES: Final = 'ser_' + 'a' * 24
SHARE_ID: Final = 'shr_' + 'c' * 32
AVATAR: Final = 'avatars/per_1/0123456789abcdef01234567.jpeg'
RAW: Final = f'projects/{P}/product_docs/raw/doc_1.md'
EXTRACTED: Final = f'projects/{P}/product_docs/extracted/doc_1.txt'
PAGE: Final = f'prototypes/{P}/doc_2.html'
META: Final = {'pk': f'PROJECT#{P}', 'sk': 'META'}
PERSONA: Final = {'pk': f'PROJECT#{P}', 'sk': 'PERSONA#per_1'}
PRODUCT_DOC: Final = {'pk': f'PROJECT#{P}', 'sk': 'PRODUCT_DOC#doc_1'}
PROTOTYPE: Final = {'pk': f'PROJECT#{P}', 'sk': 'PROTOTYPE#doc_2'}
PRD: Final = {'pk': f'PROJECT#{P}', 'sk': 'PRD#doc_3'}
CONTEXT: Final = {'pk': f'PROJECT#{P}', 'sk': 'PRODUCT_CONTEXT'}
PROPOSAL: Final = {'pk': f'PROJECT#{P}', 'sk': 'PRODUCT_PROPOSAL#2026-12-01T10:00:00+00:00#a1b2c3d4'}
REVISION: Final = {'pk': f'DOCUMENT_VERSIONS#PROJECT#{P}', 'sk': 'REVISION#doc_4#000001'}
COUNTER: Final = {'pk': f'DOCUMENT_VERSIONS#PROJECT#{P}', 'sk': 'PRD#' + 'd' * 64}
SERIES_ROW: Final = {'pk': 'COMMENT_SERIES_IDS', 'sk': f'{P}#{SERIES}'}
THREAD: Final = {'pk': f'DCOMMENTS#{P}#{SERIES}', 'sk': 'C#cmt_1'}
POINTER: Final = {'pk': f'DCOMMENTS#{P}#{SERIES}', 'sk': 'SHARE'}
REGISTRY: Final = {'pk': 'PROJECT_IDS', 'sk': P}
LINK: Final = {'pk': f'DOCSHARE#{SHARE_ID}', 'sk': 'META'}
LINK_REGISTRY: Final = {'pk': 'DOCSHARE_IDS', 'sk': SHARE_ID}
#: The project's links to a list and to a person, in voc-participants.
PEOPLE: Final = {'pk': f'PROJECT#{P}', 'sk': 'LIST#lst_1'}
PERSON_LINK: Final = {'pk': f'PROJECT#{P}', 'sk': 'PERSON#prs_1'}
#: Every voc-projects row of the project but its ``META`` and registry, which a finished delete removes.
CHILDREN: Final = (PERSONA, PRODUCT_DOC, PROTOTYPE, PRD, CONTEXT, PROPOSAL, REVISION, COUNTER, SERIES_ROW, THREAD,
                   POINTER)
OBJECTS: Final = (AVATAR, RAW, EXTRACTED, PAGE)


def _rows() -> list[dict[str, Any]]:
    named = {'project_id': P, 'series_id': SERIES}
    return [{**REGISTRY, 'created_at': CREATED},
            {**META, 'name': 'Atlas', 'status': 'active', 'gsi1pk': 'TYPE#PROJECT', 'gsi1sk': CREATED},
            {**PERSONA, 'name': 'Pat', 'gsi1pk': f'PROJECT#{P}#PERSONAS',
             'avatar_url': f's3://{RAW_BUCKET}/{AVATAR}'},
            {**PRODUCT_DOC, 'status': 'ready', 's3_raw_key': RAW, 's3_extracted_key': EXTRACTED},
            {**PROTOTYPE, 'document_id': 'doc_2', 'document_type': 'prototype', 'title': 'Landing page'},
            {**PRD, 'document_id': 'doc_3', 'document_type': 'prd', 'title': 'Plan'},
            {**CONTEXT, 'summary': 'what we make'},
            {**PROPOSAL, 'summary': 'a proposed change'},
            {**REVISION, 'text': 'a first draft'},
            {**COUNTER, 'next_version': 2},
            {**SERIES_ROW, **named, 'listed_at': CREATED},
            {**THREAD, 'body': 'a question'},
            {**POINTER, 'share_id': SHARE_ID},
            {**LINK_REGISTRY, **named, 'created_at': CREATED},
            {**LINK, **named, 'share_id': SHARE_ID, 'document_id': 'doc_3', 'audience': 'anyone', 'revoked': False,
             'created_at': CREATED, 'ttl': 4_000_000_000}]


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script, monkeypatch):
    """A live project with a persona (its avatar stamped as the project's), a product document (its two files), a
    prototype (its page), a PRD, its product context and a proposal, a revision and a version counter, a comment
    series with a thread and a review link, and a link to a list of people; every table the delta walks; and M2's own
    copies of all of it into default."""
    seeded = {'voc-projects': _rows(), 'voc-participants': [{**PEOPLE, 'added_by': 'sub-ada'},
                                                            {**PERSON_LINK, 'added_by': 'sub-ada'}]}
    for dep in projects_deployment(script, monkeypatch, delta_tables(script, seeded)):
        dep.tables['voc-aggregates'] = dep.aggregates
        dep.participants = dep.tables['voc-participants']
        for key in OBJECTS:
            dep.s3.put_object(Bucket=RAW_BUCKET, Key=key, Body=b'bytes',
                              Metadata={'project-id': P} if key == AVATAR else {})
        for step in ('projects', 'project_links', 'docshares'):
            assert run_copy_step(script, step, dep.store, HOLDER)['status'] == 'ready'
        yield dep


def _copy(dep: Any, key: dict[str, str]) -> tuple[str, str]:
    """``key``'s copy's key in default (a series' list row's is its project partition's ``COMMENT_SERIES#``)."""
    if key['pk'] == 'COMMENT_SERIES_IDS':
        return f'WS#{dep.ws}#PROJECT#{P}', f'COMMENT_SERIES#{SERIES}'
    return f"WS#{dep.ws}#{key['pk']}", key['sk']


def _copies(dep: Any) -> set[tuple[str, str]]:
    return set(copies_of(dep, dep.projects))


def _objects(dep: Any) -> set[str]:
    """Default's object copies with a current version."""
    listed = dep.s3.list_objects_v2(Bucket=RAW_BUCKET, Prefix=f'ws/{dep.ws}/').get('Contents', [])
    return {str(item['Key']).removeprefix(f'ws/{dep.ws}/') for item in listed}


def _set(dep: Any, key: dict[str, str], **fields: Any) -> None:
    dep.projects.update_item(Key=key, UpdateExpression='SET ' + ', '.join(f'#{n} = :{n}' for n in fields),
                             ExpressionAttributeNames={f'#{n}': n for n in fields},
                             ExpressionAttributeValues={f':{n}': v for n, v in fields.items()})


def _applied(script, dep: Any, *keys: dict[str, str]) -> tuple[dict[str, int], dict[str, int] | None]:
    """``keys`` gone from the deployment, then the delta-gone step run and applied: what it deleted, and the object
    copies it deleted."""
    gone(dep, *keys)
    report = delta(script, dep.store, HOLDER, FREEZE)
    assert report['status'] == 'ready'
    return report['deleted'], report.get('objects_deleted')


def _deleted(dep: Any, status: str = 'deleted') -> None:
    """The project's delete in the deployment, to ``status``: its links, its rows but ``META`` and its registry, and
    (since 7.558.00) its links to people in voc-participants."""
    gone(dep, LINK, LINK_REGISTRY, *CHILDREN)
    for key in (PEOPLE, PERSON_LINK):
        dep.participants.delete_item(Key=key)
    _set(dep, META, status=status, deletion_started_at=CREATED)


def _records(dep: Any) -> list[dict[str, Any]]:
    """The delta's records of the project's object copies it deleted."""
    return [row for (pk, sk), row in rows_by_key(dep.workspaces).items()
            if pk == f'WS#{dep.ws}' and str(sk).startswith('MIGRATION#object_deleted#projects#')]


def test_a_finished_project_delete_takes_every_copy_but_its_meta_and_registry_each_with_its_tombstone(script,
                                                                                                       deployment):
    """Its rows' copies go, each with one tombstone, its objects' copies with them (each recorded), and its links to
    people (7.558.00: the deployment's delete removes them); its ``META`` (put again by the delta's copy as the
    tombstone) and its registry row (which no route deletes) stay, so default's hard delete still reaches the
    project."""
    _deleted(deployment)

    report = delta(script, deployment.store, HOLDER, FREEZE)

    assert (report['status'], report.get('outcome')) == ('ready', 'applied')
    assert (report['deleted'], report.get('objects_deleted')) == ({'docshares': 2, 'projects': len(CHILDREN) + 2},
                                                                  {'projects': len(OBJECTS)})
    assert _copies(deployment) == {_copy(deployment, META), _copy(deployment, REGISTRY)}
    assert not _objects(deployment)
    assert len(tombstones(deployment, 'projects')) == len(CHILDREN) + 2
    assert [row['state'] for row in _records(deployment)] == ['deleted'] * len(OBJECTS)
    assert not set(copies_of(deployment, deployment.participants))


def test_a_project_delete_under_way_stops_m3_by_name_and_deletes_nothing(script, deployment):
    """A delete cut short (its ``META`` fenced ``deleting``): resumed in the deployment, then a rerun."""
    before = _copies(deployment)
    _deleted(deployment, 'deleting')

    report = delta(script, deployment.store, HOLDER, FREEZE)

    assert (report['status'], report.get('reason')) == ('refused', 'delta_project_deleting')
    assert report['gone']['projects#project_deleting'] == len(CHILDREN)
    assert (_copies(deployment), _objects(deployment)) == (before, set(OBJECTS))


def test_a_live_projects_own_child_deletes_go_each_with_its_objects(script, deployment):
    """A document's, a revision's, a persona's, a product document's and a thread's own routes: each copy goes with its
    tombstone, a persona's stamped avatar, a product document's two files and a prototype's page with them; the
    project's other rows stay."""
    assert _applied(script, deployment, PERSONA, PRODUCT_DOC, PROTOTYPE, PRD, REVISION, THREAD) == (
        {'projects': 6}, {'projects': len(OBJECTS)})
    assert {_copy(deployment, key) for key in (META, CONTEXT, SERIES_ROW, POINTER, REGISTRY)} <= _copies(deployment)
    assert not {_copy(deployment, key) for key in (PERSONA, PRODUCT_DOC, PROTOTYPE, PRD, REVISION, THREAD)} & _copies(
        deployment)
    assert not _objects(deployment)


def test_a_rows_objects_go_before_the_row(script, deployment):
    """A stop between the two never leaves an object copy no row names: a persona's avatar copy, then its row."""
    store = deployment.store
    order: list[str] = []

    def delete_row_copy(ws: str, move: Any, record: Any) -> str:
        order.append(move.target)
        return store.delete_row_copy(ws, move, record)

    def delete_copy(table: str, copy: Any) -> bool:
        order.append(str(copy['sk']))
        return store.delete_copy(table, copy)

    gone(deployment, PERSONA)
    report = delta(script, dataclasses.replace(store, delete_row_copy=delete_row_copy, delete_copy=delete_copy),
                   HOLDER, FREEZE)

    assert report['status'] == 'ready'
    assert order == [f'ws/{deployment.ws}/{AVATAR}', PERSONA['sk']]


@pytest.mark.parametrize('key', [META, REGISTRY, CONTEXT, PROPOSAL, COUNTER, SERIES_ROW],
                         ids=['meta', 'registry', 'product-context', 'product-proposal', 'version-counter',
                              'series-list-row'])
def test_a_live_projects_row_no_route_deletes_stops_m3_and_deletes_nothing(script, deployment, key):
    """No route deletes these of a live project (a ``META`` or a registry row never; its product context, a proposal,
    a version counter or a series' list row only with the project): M3 stops, every copy kept."""
    before = _copies(deployment)
    gone(deployment, key)
    store = deployment.store
    reads: list[int] = []

    def read_source(table: str, read: Any) -> Any:
        reads.extend([1] if read == META else [])
        return store.read_source(table, read)

    report = delta(script, dataclasses.replace(store, read_source=read_source), HOLDER, FREEZE)

    assert (report['status'], report.get('reason'), report.get('gone')) == (
        'refused', 'delta_source_gone', {'projects#not_a_route': 1})
    assert _copies(deployment) == before
    assert bool(reads) is (key not in (META, REGISTRY))  # a META or registry row is judged with no read


@pytest.mark.parametrize('link', ['revoked', 'replaced', 'expired'])
def test_a_revokes_gone_pointer_goes_whatever_became_of_its_link(script, deployment, link):
    """On a live project only a revoke deletes the series' pointer, so a gone one goes with its tombstone whatever
    became of the link default's copy names: revoked; replaced by a new link (which overwrote the pointer) that was
    then revoked; or gone since past its ttl (its copy expired beside it)."""
    if link == 'revoked':
        _set(deployment, LINK, revoked=True)
    if link == 'expired':
        _set(deployment, {'pk': f'WS#{deployment.ws}#{LINK["pk"]}', 'sk': 'META'}, ttl=1_700_000_000)
        gone(deployment, LINK)
    gone(deployment, POINTER)

    report = delta(script, deployment.store, HOLDER, FREEZE)

    assert (report['status'], report['deleted']) == ('ready', {'projects': 1})
    assert report['expired'] == ({'docshares': 1} if link == 'expired' else {})
    assert _copy(deployment, POINTER) not in _copies(deployment)


@pytest.mark.parametrize(('link', 'status'), [(PEOPLE, 'active'), (PERSON_LINK, 'deleting'), (PERSON_LINK, 'deleted')],
                         ids=['active', 'person-deleting', 'person-deleted'])
def test_a_projects_link_to_people_goes_whatever_the_projects_state(script, deployment, link, status):
    """An unlink, a list's delete or a person's erasure removes a project's link in voc-participants, whatever the
    project's state, and the project's delete too (7.558.00): its copy goes with its tombstone."""
    _set(deployment, META, status=status)
    deployment.participants.delete_item(Key=link)

    report = delta(script, deployment.store, HOLDER, FREEZE)

    assert (report['status'], report['deleted']) == ('ready', {'projects': 1})
    assert _copy(deployment, link) not in set(copies_of(deployment, deployment.participants))


def test_a_series_list_row_goes_after_its_threads_and_only_once_the_deployments_series_is_empty(script, deployment):
    """Default's hard delete reaches a series' threads only through its list row: met first, it takes its threads'
    copies before itself, each with its tombstone; while a thread stands in the deployment, it stops M3."""
    _deleted(deployment)
    deployment.projects.put_item(Item={**THREAD, 'body': 'a question'})  # a thread still there: the series not empty
    stopped = delta(script, deployment.store, HOLDER, FREEZE)
    assert (stopped['status'], stopped.get('reason'), stopped['gone'].get('projects#not_a_route')) == (
        'refused', 'delta_source_gone', 1)
    gone(deployment, THREAD)
    store = deployment.store
    deleted: list[tuple[str, str]] = []

    series_first = met_first(store, lambda item: item.get('sk') == f'COMMENT_SERIES#{SERIES}')
    logged = logging_deletes(series_first, deleted, lambda copy: (str(copy['pk']), str(copy['sk'])))
    report = delta(script, logged, HOLDER, FREEZE)

    assert (report['status'], report['deleted']) == ('ready', {'docshares': 2, 'projects': len(CHILDREN) + 2})
    in_projects = [key for key in deleted if key not in {_copy(deployment, PEOPLE), _copy(deployment, PERSON_LINK)}]
    assert set(in_projects[:2]) == {_copy(deployment, THREAD), _copy(deployment, POINTER)}
    assert in_projects[2] == _copy(deployment, SERIES_ROW)
    assert len(tombstones(deployment, 'projects')) == len(CHILDREN) + 2


#: The projects family's refusal of a copy that is not the migration's own.
FAMILY_DIFFERS = ('refused', 'family_differs', 'projects')


def _outcome(report):
    """A delta report's status, reason and family."""
    return report['status'], report.get('reason'), report.get('family')


def _delta_series_first(script, deployment):
    """M3's delta run with the series' list row met first (its threads' copies after it)."""
    series_first = met_first(deployment.store, lambda item: item.get('sk') == f'COMMENT_SERIES#{SERIES}')
    return delta(script, series_first, HOLDER, FREEZE)


def test_a_thread_copy_that_is_not_the_migrations_stops_the_series_before_any_delete(script, deployment):
    """A series' list row deletes its threads' copies only while each is the migration's copy of a row of that
    series: a row written there otherwise stops the family (``family_differs``), nothing of the series deleted."""
    _deleted(deployment)
    stray = {'pk': f'WS#{deployment.ws}#DCOMMENTS#{P}#{SERIES}', 'sk': 'C#cmt_9', 'body': 'written by hand'}
    deployment.projects.put_item(Item=stray)

    report = _delta_series_first(script, deployment)

    assert _outcome(report) == FAMILY_DIFFERS
    assert {_copy(deployment, SERIES_ROW), _copy(deployment, THREAD), _copy(deployment, POINTER)} <= _copies(
        deployment)
    assert (stray['pk'], stray['sk']) in rows_by_key(deployment.projects)


def test_a_series_list_row_not_at_its_own_key_stops_before_any_thread_goes(script, deployment):
    """A series' list row takes the threads its source names: one whose key is not its own series' (here it names
    another series as its source, whose partition the deployment holds empty) stops the family (``family_differs``),
    every thread's copy kept."""
    _deleted(deployment)
    row = _copy(deployment, SERIES_ROW)
    other = {**SERIES_ROW, 'sk': f'{P}#ser_' + 'f' * 24}
    deployment.projects.update_item(Key={'pk': row[0], 'sk': row[1]}, UpdateExpression='SET migrated_from = :f',
                                    ExpressionAttributeValues={':f': other})

    report = _delta_series_first(script, deployment)

    assert _outcome(report) == FAMILY_DIFFERS
    assert {row, _copy(deployment, THREAD)} <= _copies(deployment)


def test_a_copy_not_at_its_sources_own_key_stops_before_its_objects(script, deployment):
    """A persona's avatar folder is named by its copy's own key: a copy whose key is not default's prefix plus its
    source's (here it names another persona as its source) would sweep another persona's folder, so it stops the
    family (``object_elsewhere``), nothing of it deleted."""
    copy = _copy(deployment, PERSONA)
    deployment.projects.update_item(Key={'pk': copy[0], 'sk': copy[1]}, UpdateExpression='SET migrated_from = :f',
                                    ExpressionAttributeValues={':f': {**PERSONA, 'sk': 'PERSONA#per_9'}})

    report = delta(script, deployment.store, HOLDER, FREEZE)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'object_elsewhere',
                                                                             'projects')
    assert (copy in _copies(deployment), AVATAR in _objects(deployment)) == (True, True)


def test_an_avatar_copy_not_stamped_as_the_projects_stays_with_the_persona_gone(script, deployment):
    """A persona id is not unique across projects: the deployment's sweep takes only the images stamped as this
    project's, and so does the delta, a copy stamped as another project's or with no stamp kept."""
    other = f'ws/{deployment.ws}/avatars/per_1/fedcba9876543210fedcba98.jpeg'
    unstamped = f'ws/{deployment.ws}/avatars/per_1/00112233445566778899aabb.jpeg'
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=other, Body=b'another', Metadata={'project-id': 'proj_2'})
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=unstamped, Body=b'no stamp')
    assert _applied(script, deployment, PERSONA) == ({'projects': 1}, {'projects': 1})
    assert AVATAR not in _objects(deployment)
    assert {other.removeprefix(f'ws/{deployment.ws}/'), unstamped.removeprefix(f'ws/{deployment.ws}/')} <= _objects(
        deployment)


def test_an_avatar_record_a_stopped_run_left_pending_is_settled_by_the_rerun(script, deployment):
    """A stop after an avatar copy's versions are deleted, before its record says so: the rerun no longer lists the
    copy, and settles its record ``deleted`` (counted), so the records and the bucket agree."""
    store = deployment.store

    def delete_row_copy(ws: str, move: Any, record: Any) -> str:
        def stopped(state: str) -> None:
            if state == 'deleted':
                raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'PutItem')
            record(state)
        return store.delete_row_copy(ws, move, stopped)

    gone(deployment, PERSONA)
    first = delta(script, dataclasses.replace(store, delete_row_copy=delete_row_copy), HOLDER, FREEZE)
    assert first['status'] == 'error'
    assert [row['state'] for row in _records(deployment)] == ['pending']

    again = delta(script, store, HOLDER, FREEZE)

    assert (again['status'], again['deleted'], again.get('objects_deleted')) == (
        'ready', {'projects': 1}, {'projects': 1})
    assert [row['state'] for row in _records(deployment)] == ['deleted']


def test_a_legacy_persona_with_no_avatar_goes_with_no_folder_read(script, deployment):
    """A persona whose id is not of the copy's shape (a legacy row, which M2 copies only with no avatar) has no folder
    of the migration's: its delete since M2 takes its copy alone, never a stop no one could clear."""
    legacy = {'pk': f'PROJECT#{P}', 'sk': 'PERSONA#legacy.1'}
    deployment.projects.put_item(Item={**legacy, 'name': 'Sam'})
    deployment.projects.put_item(Item={'pk': f'WS#{deployment.ws}#PROJECT#{P}', 'sk': legacy['sk'], 'name': 'Sam',
                                       'migrated_from': dict(legacy), 'migrated_at': CREATED})  # as M2 copies it
    assert _applied(script, deployment, legacy) == ({'projects': 1}, None)
    assert _copy(deployment, legacy) not in _copies(deployment)


def test_a_key_of_markers_alone_in_the_folder_goes_with_the_persona(script, deployment):
    """M2 writes no delete marker, so a key of markers alone in a persona's folder is what an interrupted delete of
    the delta's own left: it goes with the persona, as the library's do, and leaves no record pending."""
    left = f'ws/{deployment.ws}/avatars/per_1/aabbccddeeff00112233aabb.jpeg'
    version = deployment.s3.put_object(Bucket=RAW_BUCKET, Key=left, Body=b'old', Metadata={'project-id': P})
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=left)  # a marker on top
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=left, VersionId=version['VersionId'])  # markers alone

    assert _applied(script, deployment, PERSONA) == ({'projects': 1}, {'projects': 2})
    listed = deployment.s3.list_object_versions(Bucket=RAW_BUCKET, Prefix=left)
    assert not listed.get('Versions')
    assert not listed.get('DeleteMarkers')
    assert {row['state'] for row in _records(deployment)} == {'deleted'}


def test_a_project_the_apply_reads_otherwise_stops_the_apply_before_its_objects(script, deployment):
    """The apply judges each copy again before anything of it goes: a project the walk read as deleted whose delete
    reads as under way now stops it by name (``delta_project_deleting``, the family named), the persona's copy and its
    avatar's copy kept."""
    gone(deployment, PERSONA)
    _set(deployment, META, status='deleted')

    report = delta(script, live_again(deployment.store, META, 'deleting'), HOLDER, FREEZE)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'delta_project_deleting',
                                                                             'projects')
    assert _copy(deployment, PERSONA) in _copies(deployment)
    assert AVATAR in _objects(deployment)
    assert not tombstones(deployment, 'projects')


def test_a_deleted_projects_registry_row_gone_too_stops_m3_as_no_delete_removes_one(script, deployment):
    """A project's delete keeps its ``PROJECT_IDS`` row (how default's hard delete and export reach it): one gone is
    no route's even once the delete has finished, so M3 stops and its copy stays."""
    _deleted(deployment)
    gone(deployment, REGISTRY)

    report = delta(script, deployment.store, HOLDER, FREEZE)

    assert (report['status'], report.get('reason'), report['gone'].get('projects#not_a_route')) == (
        'refused', 'delta_source_gone', 1)
    assert _copy(deployment, REGISTRY) in _copies(deployment)
