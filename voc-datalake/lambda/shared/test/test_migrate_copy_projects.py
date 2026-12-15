"""``scripts/workspaces/migrate_copy.py projects`` and ``project_links``: the voc-projects wave's P1, the deployment's
projects, their document versions, comment threads and registries copied into default (docs/multi-workspace.md, the
row families' "Projects" and "Comment threads"), and a project's links in voc-participants, against moto (DynamoDB
and KMS).

Default's hard delete reaches a project's partitions only through its registry row (``WS#{d}#PROJECT_IDS`` / ``{id}``)
and a series' threads only through its list row in the project's partition (``COMMENT_SERIES#{series}``), so each is
put before any row it names, made from the deployment's own registries; a project's registry row goes in one
transaction with its id's claim naming default. The deployment's series registry becomes those list rows. A row its
registries do not name, a malformed id, an unknown listing index or a claim naming another workspace refuses the
step. The script is loaded by path."""
from __future__ import annotations

import os
from dataclasses import replace
from typing import Any

import pytest

from shared.migration_writes import MIGRATED_AT
from shared.project_keys import comments_pk, project_partitions, project_registry_pk
from shared.test.migrate_scripts import (
    copies_of,
    migrate_copy_script,
    projects_deployment,
    rows_by_key,
    run_copy_step,
)
from shared.ws_repo import WorkspaceScope

HOLDER = 'migration-m2-prj123'
SERIES = 'ser_' + 'a' * 24
CREATED = '2025-01-02T09:00:00+00:00'
LISTED_AT = '2025-01-05T10:00:00+00:00'
REGISTRY = {'pk': 'PROJECT_IDS', 'sk': 'proj_1', 'created_at': CREATED}
SERIES_ROW = {'pk': 'COMMENT_SERIES_IDS', 'sk': f'proj_1#{SERIES}', 'project_id': 'proj_1', 'series_id': SERIES,
              'listed_at': LISTED_AT}
ROWS = [
    REGISTRY,
    {'pk': 'PROJECT#proj_1', 'sk': 'META', 'name': 'Atlas', 'gsi1pk': 'TYPE#PROJECT', 'gsi1sk': CREATED},
    {'pk': 'PROJECT#proj_1', 'sk': 'PERSONA#per_1', 'name': 'Pat', 'gsi1pk': 'PROJECT#proj_1#PERSONAS'},
    {'pk': 'DOCUMENT_VERSIONS#PROJECT#proj_1', 'sk': 'REVISION#doc_1#000001', 'text': 'a first draft'},
    SERIES_ROW,
    {'pk': f'DCOMMENTS#proj_1#{SERIES}', 'sk': 'THREAD#thr_1', 'body': 'a question'},
]
#: Another family's rows on the same table: never this step's.
KEPT = [{'pk': 'PROJECTS_SWITCH', 'sk': 'STATE', 'on': False}]
LINK = {'pk': 'PROJECT#proj_1', 'sk': 'LIST#lst_1', 'added_by': 'sub-ada'}
OTHER_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
#: The projects step's object counts when no row names an object (P2's own tests copy them).
NO_OBJECTS = {'objects_copied': 0, 'objects_already': 0, 'objects_changed': 0, 'objects_missing': 0,
              'objects_removed': 0}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script, monkeypatch):
    for dep in projects_deployment(script, monkeypatch, {'voc-projects': [*ROWS, *KEPT], 'voc-participants': [LINK]}):
        dep.participants = dep.tables['voc-participants']
        yield dep


def _run(script, store, step: str = 'projects', *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, step, store, HOLDER, apply=apply)


def _claim(dep) -> dict[str, Any] | None:
    return rows_by_key(dep.projects).get(('PROJECT_ID#proj_1', 'CLAIM'))


def _claimed_by(dep) -> str | None:
    """The workspace id proj_1's claim names, or None with no claim."""
    claim = _claim(dep)
    return None if claim is None else claim['workspace_id']


def _recording(store) -> tuple[Any, list[tuple[str, str]]]:
    """``store`` with every write to default recorded in order: its copies, and each registry row put with a claim."""
    written: list[tuple[str, str]] = []

    def put_copy(table: str, item: dict[str, Any]) -> bool:
        written.append((str(item['pk']), str(item['sk'])))
        return store.put_copy(table, item)

    def put_registered(item: dict[str, Any], project: str, ws: str, at: str) -> bool:
        written.append((str(item['pk']), str(item['sk'])))
        return store.put_registered(item, project, ws, at)

    return replace(store, put_copy=put_copy, put_registered=put_registered), written


def test_a_dry_run_counts_the_family_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.projects)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report.get('outcome'), report.get('families')) == ('ready', 'would_copy', {'projects': 6})
    assert rows_by_key(deployment.projects) == before  # no copy, no registry row, no claim


def test_every_row_moves_under_defaults_keys_and_the_registries_first(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    # The two registry rows are put before the page (listed); the Scan finds them there (already).
    assert report['families']['projects'] == {'read': 6, 'copied': 4, 'already': 2, 'changed': 0,
                                              'listed': 2, 'listed_already': 0, **NO_OBJECTS}
    ws = deployment.ws
    copies = copies_of(deployment, deployment.projects)
    moved = [row for row in ROWS if row['pk'] != 'COMMENT_SERIES_IDS']
    series_key = (f'WS#{ws}#PROJECT#proj_1', f'COMMENT_SERIES#{SERIES}')
    assert set(copies) == {(f'WS#{ws}#{row["pk"]}', row['sk']) for row in moved} | {series_key}
    assert copies[f'WS#{ws}#PROJECT#proj_1', 'META']['gsi1pk'] == f'WS#{ws}#TYPE#PROJECT'
    assert copies[f'WS#{ws}#PROJECT#proj_1', 'PERSONA#per_1']['gsi1pk'] == f'WS#{ws}#PROJECT#proj_1#PERSONAS'
    registry = copies[project_registry_pk(workspace=WorkspaceScope(ws)), 'proj_1']
    assert (registry['created_at'], registry['migrated_from']) == (CREATED, {'pk': 'PROJECT_IDS', 'sk': 'proj_1'})
    sources = rows_by_key(deployment.projects)
    assert all((row['pk'], row['sk']) in sources for row in [*ROWS, *KEPT])  # nothing deleted, M2's rule
    assert not any(pk.startswith(f'WS#{ws}#PROJECTS_SWITCH') for pk, _sk in copies)


def test_a_voice_sessions_pointer_moves_with_its_project_and_its_session_row_stays(script, deployment):
    """The voice sessions (docs/multi-workspace.md, placed in 7.343.00): a project's pointer ``VOICE#{session}`` moves
    with its project, and the session's own row (``VOICE#{session}`` / ``SESSION``, the relay's partition by IAM, its
    own family ``voice_sessions``, kept) is neither copied nor changed: a row naming no workspace is decided by its
    pointer alone (shared/voice_sessions.py ``session_row``), and M3 stamps default's id on it after the mark, so
    default's hard delete reaches it from then (until M3, nothing of it is default's)."""
    pointer = {'pk': 'PROJECT#proj_1', 'sk': 'VOICE#vs_1', 'persona_id': 'per_1', 'created_at': CREATED}
    session = {'pk': 'VOICE#vs_1', 'sk': 'SESSION', 'project_id': 'proj_1', 'persona_id': 'per_1', 'status': 'ended'}
    for row in (pointer, session):
        deployment.projects.put_item(Item=row)
    report = _run(script, deployment.store)
    assert report.get('outcome') == 'copied', report  # a refusal (the session row in a moving family) fails here
    ws = deployment.ws
    copies = copies_of(deployment, deployment.projects)
    assert (f'WS#{ws}#PROJECT#proj_1', 'VOICE#vs_1') in copies
    assert not any(pk.endswith('VOICE#vs_1') for pk, _sk in copies)
    assert rows_by_key(deployment.projects)['VOICE#vs_1', 'SESSION'] == session  # no workspace_id until M3


def test_the_series_registry_becomes_the_projects_list_of_its_series(script, deployment):
    """A workspace lists a commented series in its project's partition (shared/project_keys.py
    ``comment_series_item``); a copy under ``WS#{d}#COMMENT_SERIES_IDS`` would be a partition the delete never reads."""
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    ws = deployment.ws
    copies = copies_of(deployment, deployment.projects)
    listed = copies[f'WS#{ws}#PROJECT#proj_1', f'COMMENT_SERIES#{SERIES}']
    assert {name: value for name, value in listed.items() if name != MIGRATED_AT} == {
        'pk': f'WS#{ws}#PROJECT#proj_1', 'sk': f'COMMENT_SERIES#{SERIES}', 'series_id': SERIES,
        'listed_at': LISTED_AT, 'migrated_from': {'pk': 'COMMENT_SERIES_IDS', 'sk': f'proj_1#{SERIES}'}}
    assert not any(pk == f'WS#{ws}#COMMENT_SERIES_IDS' for pk, _sk in copies)


def test_each_projects_id_is_claimed_for_default_with_its_registry_row(script, deployment):
    _run(script, deployment.store)
    claim = _claim(deployment)
    assert claim is not None
    assert (claim['workspace_id'], claim['claimed_at']) == (deployment.ws, CREATED)


def test_default_s_hard_delete_reaches_every_copied_row(script, deployment):
    """Every copy is in a partition the delete walks: the registry, a registered project's partitions
    (``project_partitions``), or a series its project's partition lists (``comments_pk``)."""
    _run(script, deployment.store)
    _run(script, deployment.store, 'project_links')
    scope = WorkspaceScope(deployment.ws)
    copies = {**copies_of(deployment, deployment.projects), **copies_of(deployment, deployment.participants)}
    registered = [sk for pk, sk in copies if pk == project_registry_pk(workspace=scope)]
    reached = {project_registry_pk(workspace=scope)}
    for project in registered:
        own = f'{scope.prefix}PROJECT#{project}'
        reached |= {part.partition for part in project_partitions(project, workspace=scope)}
        reached |= {comments_pk(project, sk.removeprefix('COMMENT_SERIES#'), workspace=scope)
                    for pk, sk in copies if pk == own and sk.startswith('COMMENT_SERIES#')}
    assert registered == ['proj_1']
    assert {pk for pk, _sk in copies} <= reached


def test_a_projects_registry_row_and_series_list_are_put_before_any_row_they_name(script, deployment):
    store, written = _recording(deployment.store)
    report = _run(script, store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    ws = deployment.ws
    registry = written.index((f'WS#{ws}#PROJECT_IDS', 'proj_1'))
    series = written.index((f'WS#{ws}#PROJECT#proj_1', f'COMMENT_SERIES#{SERIES}'))
    named = [index for index, (pk, _sk) in enumerate(written)
             if pk.startswith((f'WS#{ws}#PROJECT#', f'WS#{ws}#DOCUMENT_VERSIONS#', f'WS#{ws}#DCOMMENTS#'))
             and index != series]
    assert registry < series < min(named)
    assert written.index((f'WS#{ws}#DCOMMENTS#proj_1#{SERIES}', 'THREAD#thr_1')) > series


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'PROJECT#proj_2', 'sk': 'META', 'name': 'Unlisted'}, 'unregistered_partition'),
    ({'pk': 'DOCUMENT_VERSIONS#PROJECT#proj_2', 'sk': 'REVISION#doc_2#000001'}, 'unregistered_partition'),
    ({'pk': f'DCOMMENTS#proj_1#ser_{"b" * 24}', 'sk': 'THREAD#thr_2'}, 'unregistered_partition'),
    ({'pk': 'COMMENT_SERIES_IDS', 'sk': f'proj_2#ser_{"c" * 24}', 'project_id': 'proj_2',
      'series_id': f'ser_{"c" * 24}', 'listed_at': LISTED_AT}, 'orphan_comment_series'),  # its project is not
    ({'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_9', 'gsi1pk': 'PROJECT#proj_2#DOCUMENTS'}, 'unknown_listing_index'),
    ({'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_9', 'gsi1pk': 'ASKS'}, 'unknown_listing_index'),
    ({'pk': 'PROJECT_IDS', 'sk': 'proj#3', 'created_at': CREATED}, 'malformed_id'),
    ({'pk': 'COMMENT_SERIES_IDS', 'sk': 'proj_1#series-9', 'series_id': 'series-9'}, 'malformed_id'),
    ({'pk': 'PROJECT_IDS', 'sk': 'proj_4'}, 'malformed_registry'),  # no created_at: the claim has no time
    ({**SERIES_ROW, 'listed_at': ''}, 'malformed_registry'),
    ({**SERIES_ROW, 'series_id': f'ser_{"d" * 24}'}, 'malformed_registry'),  # its field names another series
    ({**SERIES_ROW, 'project_id': 'proj_9'}, 'malformed_registry'),  # its field names another project
    ({'pk': 'PROJECT#proj_1', 'sk': 'PERSONA#per_2', 'gsi1pk': 'TYPE#PROJECT'}, 'unknown_listing_index'),
    ({'pk': 'DOCUMENT_VERSIONS#PROJECT#proj_1', 'sk': 'REVISION#doc_1#000002', 'gsi1pk': 'TYPE#PROJECT'},
     'unknown_listing_index'),  # the projects' list names a project's META only
    # The three references the copy follows (P2, migration_objects.py) refuse only when it cannot follow them.
    ({'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_3', 'document_type': 'prototype', 'document_id': 'drafts/job_1'},
     'object_elsewhere'),  # an id not shaped like one would name another object
    ({'pk': 'PROJECT#proj_1', 'sk': 'PERSONA#per_3', 'avatar_url': 's3://another-bucket/avatars/per_3.png'},
     'object_elsewhere'),
    ({'pk': 'PROJECT#proj_1', 'sk': 'SOURCE#src_1', 's3_raw_key': 'projects/proj_1/x'}, 'object_elsewhere'),
    ({'pk': 'PROJECT#proj_1', 'sk': 'RESEARCH#r_1', 'report_uri': 's3://raw/research/r_1.md'}, 'object_not_moved'),
    ({'pk': 'PROJECT#proj_1', 'sk': 'PERSONA#per_4', 'avatar_url': {'s3': 'avatars/per_4/x.jpeg'}},
     'object_elsewhere'),  # an avatar that is not a URI the copy can read is refused
    ({'pk': 'PROJECT#proj_1', 'sk': 'SOURCE#src_2', 's3_extracted_key': 'projects/proj_2/product_docs/y.txt'},
     'object_elsewhere'),  # another project's folder
    ({'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_5', 'versions': [{'snapshot': {'html_key': 's3://raw/p/x.html'}}]},
     'object_not_moved'),  # at any depth
    ({'pk': 'PROJECT#proj_1', 'sk': 'DOC#doc_6', 'prototype_url': 's3://raw/prototypes/proj_1/doc_6.html'},
     'object_not_moved'),  # a prototype's attribute on a row that is not one is not the copy's to drop
    ({'pk': 'DOCUMENT_VERSIONS#PROJECT#proj_1', 'sk': 'META', 'gsi1pk': 'TYPE#PROJECT'}, 'unknown_listing_index'),
    ({'pk': 'PROJECT#proj_vf_' + 'e' * 24, 'sk': 'META', 'name': 'Fixture'}, 'verification_fixture_project'),
    ({'pk': 'COMMENT_SERIES_IDS', 'sk': f'proj_vf_{"e" * 24}#ser_{"f" * 24}', 'series_id': f'ser_{"f" * 24}',
      'listed_at': LISTED_AT}, 'verification_fixture_project'),  # a fixture's threads by the fixture's reason too
], ids=['a-project', 'its-versions', 'a-series', 'a-series-of-an-unregistered-project', 'another-projects-index',
        'an-unknown-index', 'a-malformed-project-id', 'a-malformed-series-id', 'a-registry-row-without-its-time',
        'a-series-row-without-its-time', 'a-series-row-naming-another-series', 'a-series-row-naming-another-project',
        'the-projects-list-on-a-persona', 'the-projects-list-on-a-version', 'a-prototype-id-not-shaped-like-one',
        'an-avatar-in-another-bucket', 'a-key-outside-its-documents-folder', 'an-s3-uri', 'an-avatar-not-a-uri',
        'another-projects-key', 'a-nested-key', 'a-prototype-attribute-on-another-row',
        'the-projects-list-on-a-versions-meta', 'a-verification-fixture', 'a-fixtures-series'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_row_default_s_delete_could_not_reach_refuses_the_step(script, deployment, apply, row, reason):
    deployment.projects.put_item(Item=row)
    before = rows_by_key(deployment.projects)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'projects')
    assert rows_by_key(deployment.projects) == before  # nothing written: no registry row, no claim, no copy


@pytest.mark.parametrize('apply', [True, False])
def test_a_claim_naming_another_workspace_stops_the_step_and_is_never_overwritten(script, deployment, apply):
    """The page's claims are read before anything of it is written, in the dry run too: a page holding a project
    claimed elsewhere (proj_2, sorted after proj_1) leaves no project of it registered."""
    for row in ({'pk': 'PROJECT_IDS', 'sk': 'proj_2', 'created_at': CREATED},
                {'pk': 'PROJECT#proj_2', 'sk': 'META', 'name': 'Elsewhere', 'gsi1pk': 'TYPE#PROJECT'},
                {'pk': 'PROJECT_ID#proj_2', 'sk': 'CLAIM', 'workspace_id': OTHER_WS, 'claimed_at': CREATED}):
        deployment.projects.put_item(Item=row)
    before = rows_by_key(deployment.projects)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == (
        'refused', 'claimed_elsewhere', 'projects')
    assert rows_by_key(deployment.projects) == before  # proj_1's registry row and claim not written either


def test_a_series_whose_listing_time_moved_since_is_counted_changed_never_a_stop(script, deployment):
    """A review link's create rewrites the deployment's series row (its ``listed_at``, unconditioned): a rerun finds
    default's list row the migration's own earlier copy, so it registers it as there and the Scan counts it changed,
    left for M3's delta."""
    _run(script, deployment.store)
    deployment.projects.put_item(Item={**SERIES_ROW, 'listed_at': '2025-02-01T00:00:00+00:00'})
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#projects'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    assert (report['families']['projects']['changed'], report['families']['projects']['listed_already']) == (1, 2)


def test_a_rerun_after_a_stop_finds_its_registry_rows_and_claims_and_writes_none_again(script, deployment):
    first = _run(script, deployment.store)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#projects'})
    again = _run(script, deployment.store)
    assert (first['status'], first.get('reason'), first.get('outcome')) == ('ready', None, 'copied'), first
    assert (again['status'], again.get('reason'), again.get('outcome')) == ('ready', None, 'copied'), again
    assert again['families']['projects'] == {'read': 6, 'copied': 0, 'already': 6, 'changed': 0,
                                             'listed': 0, 'listed_already': 2, **NO_OBJECTS}
    assert _claimed_by(deployment) == deployment.ws


@pytest.mark.parametrize('missing', ['claim', 'registry'])
def test_a_registry_row_or_claim_missing_alone_is_put_alone(script, deployment, missing):
    _run(script, deployment.store)
    ws = deployment.ws
    key = ({'pk': 'PROJECT_ID#proj_1', 'sk': 'CLAIM'} if missing == 'claim'
           else {'pk': f'WS#{ws}#PROJECT_IDS', 'sk': 'proj_1'})
    deployment.projects.delete_item(Key=key)
    deployment.workspaces.delete_item(Key={'pk': f'WS#{ws}', 'sk': 'MIGRATION#voc-projects#projects'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    assert report['families']['projects']['listed'] == 1
    assert _claimed_by(deployment) == ws
    assert (f'WS#{ws}#PROJECT_IDS', 'proj_1') in rows_by_key(deployment.projects)


def test_a_projects_links_move_with_its_registry_even_before_the_projects_step(script, deployment):
    report = _run(script, deployment.store, 'project_links')
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied'), report
    assert report['families']['projects'] == {'read': 1, 'copied': 1, 'already': 0, 'changed': 0,
                                              'listed': 1, 'listed_already': 0}
    ws = deployment.ws
    link = copies_of(deployment, deployment.participants)[f'WS#{ws}#PROJECT#proj_1', 'LIST#lst_1']
    assert (link['added_by'], link['migrated_from']) == ('sub-ada', {'pk': 'PROJECT#proj_1', 'sk': 'LIST#lst_1'})
    assert (f'WS#{ws}#PROJECT_IDS', 'proj_1') in rows_by_key(deployment.projects)
    assert _claimed_by(deployment) == ws


@pytest.mark.parametrize('named', [
    {'avatar_url': 's3://raw/avatars/per_1/x.jpeg'},
    {'s3_raw_key': 'projects/proj_1/product_docs/raw/doc_1.md'},
    {'document_type': 'prototype', 'prototype_url': 'https://cdn.example.com/p.html'},
], ids=['an-avatar', 'a-document-key', 'a-prototypes-object-attribute'])
def test_a_link_naming_an_object_refuses_as_no_copy_of_its_is_made(script, deployment, named):
    """``project_links`` copies no objects (migrate_copy.py ``ROW_OBJECT_STEPS``): a row of it naming one is refused, never
    copied naming a copy nobody made."""
    deployment.participants.put_item(Item={**LINK, **named})
    before = (rows_by_key(deployment.projects), rows_by_key(deployment.participants))
    report = _run(script, deployment.store, 'project_links')
    assert (report['status'], report.get('reason')) == ('refused', 'object_not_moved')
    assert (rows_by_key(deployment.projects), rows_by_key(deployment.participants)) == before


def test_a_link_of_an_unregistered_project_refuses(script, deployment):
    deployment.participants.put_item(Item={'pk': 'PROJECT#proj_2', 'sk': 'LIST#lst_2'})
    before = (rows_by_key(deployment.projects), rows_by_key(deployment.participants))
    report = _run(script, deployment.store, 'project_links')
    assert (report['status'], report.get('reason')) == ('refused', 'unregistered_partition')
    assert (rows_by_key(deployment.projects), rows_by_key(deployment.participants)) == before


@pytest.mark.parametrize('registry', ['PROJECT_IDS', 'COMMENT_SERIES_IDS'])
@pytest.mark.parametrize('apply', [True, False])
def test_a_registry_row_written_after_the_registries_read_refuses_named(script, deployment, apply, registry):
    """The deployment keeps serving: a registry row the Scan finds but the page's registry read did not (written
    between the two) is refused by name (a rerun reads it), never a KeyError."""
    real = deployment.store.query_partition

    def without(table: str, pk: str) -> list[dict[str, Any]]:
        return [] if pk == registry else real(table, pk)

    before = rows_by_key(deployment.projects)
    report = _run(script, replace(deployment.store, query_partition=without), apply=apply)
    # Without the project registry, its project's rows and its series' rows are both unnamed (which the Scan meets
    # first is its order): each refusal names what it found.
    expected = {'unregistered_partition', 'orphan_comment_series'} if registry == 'PROJECT_IDS' else {
        'unregistered_partition'}
    assert (report['status'], report.get('family')) == ('refused', 'projects')
    assert report.get('reason') in expected, report
    assert rows_by_key(deployment.projects) == before


def test_a_registry_past_the_page_cap_refuses_never_judged_on_part(script, deployment):
    def too_long(_table: str, _pk: str) -> list[dict[str, Any]]:
        raise script.m1.PageCapReached('more than 1 pages of the partition PROJECT_IDS: raise --max-pages')

    store = replace(deployment.store, query_partition=too_long)
    for apply in (False, True):
        report = _run(script, store, apply=apply)
        assert (report['status'], report.get('reason')) == ('refused', 'page_cap'), report
    assert _claim(deployment) is None


def test_the_registries_are_read_whole_over_every_page(script, deployment):
    for index in range(5):
        deployment.projects.put_item(Item={'pk': 'PROJECT_IDS', 'sk': f'proj_x{index}', 'created_at': CREATED})
    every = ['proj_1', *(f'proj_x{index}' for index in range(5))]
    assert sorted(row['sk'] for row in script.query_partition(deployment.projects, 'PROJECT_IDS', 100)) == every
    # One row a page: six pages read in turn from each page's cursor, every row kept (never only the last page's).
    paged = script.query_partition(_paged(deployment.projects), 'PROJECT_IDS', 6)  # exactly its six pages
    assert sorted(row['sk'] for row in paged) == every
    with pytest.raises(script.m1.PageCapReached):
        script.query_partition(_paged(deployment.projects), 'PROJECT_IDS', 5)


def test_peoples_text_is_never_read_for_an_object(script, deployment):
    """An attribute is judged by its name: a comment that starts like a bucket address is someone's words, copied."""
    deployment.projects.put_item(Item={'pk': f'DCOMMENTS#proj_1#{SERIES}', 'sk': 'THREAD#thr_3',
                                       'body': 's3://raw/where-is-this', 'website_url': 'https://example.com'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'copied')


def test_a_dry_run_reads_the_registries_with_each_page(script, deployment):
    """As --apply does: a long dry run judges each page on registries read with it, never on its first page's."""
    reads: list[str] = []
    real_query, real_scan = deployment.store.query_partition, deployment.store.scan_page

    def query(table: str, pk: str) -> list[dict[str, Any]]:
        reads.append(pk)
        return real_query(table, pk)

    def two_pages(table: str, cursor: Any) -> tuple[list[dict[str, Any]], Any]:
        items, _after = real_scan(table, None)
        return (items[:3], {'page': 2}) if cursor is None else (items[3:], None)

    report = _run(script, replace(deployment.store, query_partition=query, scan_page=two_pages), apply=False)
    assert (report['status'], report.get('reason'), report.get('outcome')) == ('ready', None, 'would_copy'), report
    assert report['families'] == {'projects': 6}
    assert reads == ['PROJECT_IDS', 'COMMENT_SERIES_IDS'] * 2


def _paged(table: Any) -> Any:
    """``table`` answering one row a page (moto has no partition large enough to page by size)."""
    class Paged:
        def query(self, **request: Any) -> dict[str, Any]:
            return table.query(**request, Limit=1)
    return Paged()


def test_the_claims_reader_names_a_claim_naming_no_workspace_as_none_of_defaults(script, deployment):
    deployment.projects.put_item(Item={'pk': 'PROJECT_ID#proj_1', 'sk': 'CLAIM', 'claimed_at': CREATED})
    assert script.claim_workspace(deployment.projects, 'proj_1') == ''
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason')) == ('refused', 'claimed_elsewhere')


def test_the_projects_table_setting_is_left_as_it_was(script, deployment, monkeypatch):
    _run(script, deployment.store)
    assert 'PROJECTS_TABLE' not in os.environ
    monkeypatch.setenv('PROJECTS_TABLE', 'another-table')
    deployment.workspaces.delete_item(Key={'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#voc-projects#projects'})
    deployment.projects.delete_item(Key={'pk': 'PROJECT_ID#proj_1', 'sk': 'CLAIM'})
    with pytest.raises(script.m1.SetupError):
        _run(script, deployment.store)


def _writes(script, **changed: Any) -> Any:
    """migration_projects.py's ``RegistryWrites`` as stubs: nothing there yet unless ``changed`` says otherwise."""
    stubs = {'put_together': lambda _item, _project, _at: False, 'claim_of': lambda _project: None,
             'put_claim': lambda _project, _at: True, 'put_new': lambda _item: True,
             'existing': lambda _item: None, 'same': lambda there, copy: there == copy}
    return script.project_rules.RegistryWrites(**{**stubs, **changed})


def _answers(*found: str | None) -> Any:
    """A ``claim_of`` stub answering ``found`` in turn, one per read."""
    answers = iter(found)
    return lambda _project: next(answers)


COPY = {'pk': 'WS#ws_x#PROJECT_IDS', 'sk': 'proj_1', 'created_at': CREATED}
WS_ID = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'


@pytest.mark.parametrize(('changed', 'wrote'), [
    ({'put_together': lambda _item, _project, _at: True}, True),
    ({'claim_of': lambda _project: WS_ID, 'existing': lambda _item: COPY}, False),
    ({'claim_of': lambda _project: WS_ID}, True),  # the registry row alone
    ({'existing': lambda _item: COPY}, True),  # the claim alone
    ({'existing': lambda _item: COPY, 'put_claim': lambda _project, _at: False,
      'claim_of': _answers(None, WS_ID)}, False),  # claimed meanwhile, by default: this run wrote nothing
], ids=['both-new', 'both-there', 'registry-missing', 'claim-missing', 'claimed-meanwhile-by-default'])
def test_a_projects_registration_writes_only_what_is_missing(script, changed, wrote):
    assert script.project_rules.register_project(COPY, 'proj_1', WS_ID, CREATED, _writes(script, **changed)) is wrote


@pytest.mark.parametrize(('changed', 'reason'), [
    ({'claim_of': lambda _project: OTHER_WS}, 'claimed_elsewhere'),
    ({'claim_of': lambda _project: ''}, 'claimed_elsewhere'),  # a claim naming no workspace
    ({'existing': lambda _item: {**COPY, 'created_at': 'another time'}}, 'registry_differs'),
    ({'existing': lambda _item: COPY, 'put_claim': lambda _project, _at: False,
      'claim_of': _answers(None, OTHER_WS)}, 'claimed_elsewhere'),  # claimed meanwhile, by another
    ({'claim_of': lambda _project: WS_ID, 'put_new': lambda _item: False}, 'registry_differs'),  # written meanwhile
], ids=['another-workspace', 'no-workspace', 'another-registry-row', 'claimed-meanwhile', 'written-meanwhile'])
def test_a_projects_registration_never_overwrites_what_another_holds(script, changed, reason):
    with pytest.raises(script.project_rules.Refused) as refused:
        script.project_rules.register_project(COPY, 'proj_1', WS_ID, CREATED, _writes(script, **changed))
    assert (refused.value.reason, refused.value.family) == (reason, 'projects')


@pytest.mark.parametrize(('changed', 'outcome'), [
    ({}, True),
    ({'put_new': lambda _item: False, 'existing': lambda _item: COPY}, False),
    ({'put_new': lambda _item: False}, 'registry_differs'),  # taken, then gone: never read as ours
    ({'put_new': lambda _item: False, 'existing': lambda _item: {**COPY, 'listed_at': 'x'}}, 'registry_differs'),
], ids=['new', 'there', 'taken-and-gone', 'another-row'])
def test_a_series_list_row_is_put_once_and_never_over_another(script, changed, outcome):
    writes = _writes(script, **changed)
    if isinstance(outcome, bool):
        assert script.project_rules.register_series(COPY, writes) is outcome
        return
    with pytest.raises(script.project_rules.Refused, match=outcome):
        script.project_rules.register_series(COPY, writes)



@pytest.mark.parametrize('apply', [True, False])
@pytest.mark.parametrize('step', ['projects', 'project_links'])
def test_a_registered_step_without_its_guard_fails_closed_and_writes_nothing(script, deployment, monkeypatch, step,
                                                                              apply):
    """The registration keys on the step, never the guard's type: a registered step whose page guard read no
    registries (another guard put in its place) refuses by name before any write, never copies a row unregistered."""
    monkeypatch.setattr(script, 'page_guard', lambda _store, _step, _ws, **_options: script._no_guard)
    before = rows_by_key(deployment.projects), rows_by_key(deployment.participants)
    report = _run(script, deployment.store, step, apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'registries_unread')
    assert (rows_by_key(deployment.projects), rows_by_key(deployment.participants)) == before


def test_the_guard_reads_no_registry_for_a_page_without_the_family(script, deployment):
    """A page holding none of the step's rows (``project_links``' pages of people and lists) is judged without the
    two registry reads."""
    reads: list[str] = []
    real = deployment.store.query_partition

    def query(table: str, pk: str) -> list[dict[str, Any]]:
        reads.append(pk)
        return real(table, pk)

    deployment.participants.delete_item(Key={'pk': LINK['pk'], 'sk': LINK['sk']})
    deployment.participants.put_item(Item={'pk': 'PERSON#p1', 'sk': 'META', 'name': 'Pat'})
    report = _run(script, replace(deployment.store, query_partition=query), 'project_links')
    assert (report['status'], reads) == ('ready', [])
