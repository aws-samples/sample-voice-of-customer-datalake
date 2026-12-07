"""``scripts/workspaces/migrate_copy.py company-personas``: the deployment's company persona library
(``PROJECT#company_personas``: its ``META`` and each ``PERSONA#{id}``) copied into default's
``WS#{d}#PROJECT#company_personas``, each persona's avatar copied under ``ws/{d}/avatars/{id}/`` before its row by
P2's rules (migration_row_objects.py) and ``avatar_url`` rewritten to name the copy; a fixed container, so no
registry row and no claim (docs/multi-workspace.md, "What moves"). Against moto (DynamoDB, KMS, S3); the script is
loaded by path."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest

from shared.test.migrate_scripts import (
    RAW_BUCKET,
    copies_of,
    migrate_copy_script,
    projects_deployment,
    redone_families,
    rows_by_key,
    run_copy_step,
)

HOLDER = 'migration-m2-cp123'
STEP = 'company-personas'
FAMILY = 'company_personas'
CREATED = '2025-01-02T09:00:00+00:00'
LIBRARY = 'PROJECT#company_personas'
FOLDER_AVATAR = 'avatars/per_a/0123456789abcdef01234567.jpeg'  # a persona's own folder (shared/avatar.py)
FLAT_AVATAR = 'avatars/per_b.png'  # the legacy flat form
#: Where each avatar's copy goes under default's prefix (the flat one into its persona's folder).
TARGETS = {FOLDER_AVATAR: FOLDER_AVATAR, FLAT_AVATAR: 'avatars/per_b/per_b.png'}
META = {'pk': LIBRARY, 'sk': 'META', 'project_id': 'company_personas', 'kind': 'company_personas',
        'name': 'Company personas', 'visibility': 'private', 'owner_sub': 'system:company', 'persona_count': 3,
        'created_at': CREATED, 'updated_at': CREATED}
PERSONA_A = {'pk': LIBRARY, 'sk': 'PERSONA#per_a', 'persona_id': 'per_a', 'name': 'Pat',
             'gsi1pk': f'{LIBRARY}#PERSONAS', 'gsi1sk': CREATED, 'created_at': CREATED,
             'avatar_url': f's3://{RAW_BUCKET}/{FOLDER_AVATAR}', 'avatar_prompt': 'a friendly face',
             'copied_from': {'project_id': 'proj_1', 'copied_by': 'sub-1', 'copied_at': CREATED}}
PERSONA_B = {'pk': LIBRARY, 'sk': 'PERSONA#per_b', 'persona_id': 'per_b', 'name': 'Sam',
             'gsi1pk': f'{LIBRARY}#PERSONAS', 'gsi1sk': CREATED, 'created_at': CREATED,
             'avatar_url': f's3://{RAW_BUCKET}/{FLAT_AVATAR}'}
PERSONA_C = {'pk': LIBRARY, 'sk': 'PERSONA#per_c', 'persona_id': 'per_c', 'name': 'Kim',
             'gsi1pk': f'{LIBRARY}#PERSONAS', 'gsi1sk': CREATED, 'created_at': CREATED}  # no avatar
LIBRARY_ROWS = [META, PERSONA_A, PERSONA_B, PERSONA_C]
#: A project's rows and registry: the ``projects`` step's, never this one's.
PROJECT_ROWS = [{'pk': 'PROJECT_IDS', 'sk': 'proj_1', 'created_at': CREATED},
                {'pk': 'PROJECT#proj_1', 'sk': 'META', 'name': 'Atlas', 'gsi1pk': 'TYPE#PROJECT', 'gsi1sk': CREATED}]
#: Each avatar: its bytes and the headers a PUT gives it, the owner stamp among them (shared/avatar.py).
OBJECTS: dict[str, tuple[bytes, dict[str, Any]]] = {
    FOLDER_AVATAR: (b'\xff\xd8 an image', {'ContentType': 'image/jpeg', 'Metadata': {'project-id': FAMILY},
                                           'CacheControl': 'public, max-age=31536000, immutable'}),
    FLAT_AVATAR: (b'\x89PNG an image', {'ContentType': 'image/png', 'Metadata': {'project-id': FAMILY}}),
}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script, monkeypatch):
    """The deployment's library, a project of its own and each avatar in the raw bucket."""
    for dep in projects_deployment(script, monkeypatch, {'voc-projects': [*LIBRARY_ROWS, *PROJECT_ROWS]}):
        for key, (body, headers) in OBJECTS.items():
            dep.s3.put_object(Bucket=RAW_BUCKET, Key=key, Body=body, ServerSideEncryption='aws:kms',
                              SSEKMSKeyId=dep.cmk, **headers)
        yield dep


# jscpd:ignore-start — the moto fixtures restate the library and project-objects tests' helpers, kept per file
def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, STEP, store, HOLDER, apply=apply)


def _keys(dep) -> set[str]:
    return {item['Key'] for item in dep.s3.list_objects_v2(Bucket=RAW_BUCKET).get('Contents', [])}


def _object(dep, key: str) -> tuple[bytes, dict[str, Any]] | None:
    """An object's bytes and the headers a copy keeps; None when it is not there."""
    try:
        got = dep.s3.get_object(Bucket=RAW_BUCKET, Key=key)
    except dep.s3.exceptions.NoSuchKey:
        return None
    kept = {name: got[name] for name in ('ContentType', 'CacheControl', 'Metadata', 'SSEKMSKeyId',
                                         'ServerSideEncryption') if got.get(name)}
    return got['Body'].read(), kept
# jscpd:ignore-end of the restated helpers


def test_the_step_walks_the_library_alone_and_m1_places_it_moves_and_stepped(script):
    assert script.COPY_STEPS[STEP] == ('voc-projects', (FAMILY,))
    assert script.ROW_OBJECT_STEPS[STEP] == frozenset({FAMILY})
    assert STEP not in script.REGISTERED_STEPS | script.LINK_STEPS | script.LIBRARY_STEPS  # no registry pass
    form = script.m1.families.classify('voc-projects', LIBRARY, 'PERSONA#per_a')
    assert (form.family, form.kind, form.personal) == (FAMILY, 'moves', True)
    assert ('voc-projects', FAMILY) in script.m1.families.STEPPED
    assert not script.m1.families.awaiting_step(FAMILY, 'moves', ['voc-projects'])


def test_a_dry_run_counts_the_library_and_its_avatars_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.projects), _keys(deployment)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy', {FAMILY: 4})
    assert report['objects'] == {'would_copy': 2, 'missing': 0}
    assert (rows_by_key(deployment.projects), _keys(deployment)) == before


def test_every_row_moves_under_defaults_prefix_with_its_listing_index_and_nothing_else_changed(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert report['families'][FAMILY] == {'read': 4, 'copied': 4, 'already': 0, 'changed': 0, 'objects_copied': 2,
                                          'objects_already': 0, 'objects_changed': 0, 'objects_missing': 0,
                                          'objects_removed': 0}
    ws = deployment.ws
    copies = copies_of(deployment, deployment.projects)
    assert set(copies) == {(f'WS#{ws}#{LIBRARY}', row['sk']) for row in LIBRARY_ROWS}  # no project row, no registry
    for row in LIBRARY_ROWS:
        copy = dict(copies[f'WS#{ws}#{LIBRARY}', row['sk']])
        migrated_from, migrated_at = copy.pop('migrated_from'), copy.pop('migrated_at')
        assert migrated_from == {'pk': LIBRARY, 'sk': row['sk']}
        assert migrated_at
        expected = {**row, 'pk': f'WS#{ws}#{LIBRARY}'}
        if 'gsi1pk' in row:
            expected['gsi1pk'] = f'WS#{ws}#{LIBRARY}#PERSONAS'
        if 'avatar_url' in row:
            source = row['avatar_url'].removeprefix(f's3://{RAW_BUCKET}/')
            expected['avatar_url'] = f's3://{RAW_BUCKET}/ws/{ws}/{TARGETS[source]}'
        assert copy == expected
    assert 'gsi1pk' not in copies[f'WS#{ws}#{LIBRARY}', 'META']  # never listed among the projects
    sources = rows_by_key(deployment.projects)
    assert all(sources[row['pk'], row['sk']] == row for row in LIBRARY_ROWS)  # the deployment's as they were


def test_each_avatar_is_copied_into_its_personas_folder_with_its_metadata(script, deployment):
    before = _keys(deployment)
    _run(script, deployment.store)
    ws = deployment.ws
    assert _keys(deployment) - before == {f'ws/{ws}/{target}' for target in TARGETS.values()}
    for source, target in TARGETS.items():
        copy = _object(deployment, f'ws/{ws}/{target}')
        assert copy is not None
        assert copy == _object(deployment, source)  # its bytes and kept headers, the owner stamp and its KMS key
        assert copy[1]['Metadata'] == {'project-id': FAMILY}


# jscpd:ignore-start — the moto fixtures restate the library and project-objects tests' helpers, kept per file
def test_each_avatar_is_copied_before_the_row_that_names_it(script, deployment):
    order: list[str] = []
    real_object, real_put = deployment.store.copy_row_object, deployment.store.put_copy

    def copy_row_object(ws: str, move: Any, key: bytes, renew: Any) -> tuple[str, str]:
        order.append(f'object {move.source} {move.family}')
        return real_object(ws, move, key, renew)

    def put_copy(table: str, item: dict[str, Any]) -> bool:
        order.append(f"row {item['sk']}")
        return real_put(table, item)

    _run(script, replace(deployment.store, copy_row_object=copy_row_object, put_copy=put_copy))
    assert order.index(f'object {FOLDER_AVATAR} {FAMILY}') < order.index('row PERSONA#per_a')
    assert order.index(f'object {FLAT_AVATAR} {FAMILY}') < order.index('row PERSONA#per_b')
# jscpd:ignore-end of the restated helpers


def test_no_registry_row_and_no_claim_is_written(script, deployment):
    _run(script, deployment.store)
    keys = set(rows_by_key(deployment.projects))
    registry_or_claim = {key for key in keys if 'PROJECT_IDS' in key[0] or key[0].startswith('PROJECT_ID#')}
    assert registry_or_claim == {('PROJECT_IDS', 'proj_1')}  # the deployment's own registry row only, no claim


def test_a_redone_walk_writes_nothing_twice(script, deployment):
    families = redone_families(script, deployment, 'voc-projects', STEP, HOLDER)
    versions = deployment.s3.list_object_versions(Bucket=RAW_BUCKET, Prefix='ws/')['Versions']
    assert families[FAMILY] == {'read': 4, 'copied': 0, 'already': 4, 'changed': 0, 'objects_copied': 0,
                                'objects_already': 2, 'objects_changed': 0, 'objects_missing': 0,
                                'objects_removed': 0}
    assert len(versions) == 2  # one PUT each, by the first run


def test_another_row_at_a_copys_key_stops_the_step_and_is_kept(script, deployment):
    other = {'pk': f'WS#{deployment.ws}#{LIBRARY}', 'sk': 'PERSONA#per_a', 'name': 'Someone else'}
    deployment.projects.put_item(Item=other)
    report = _run(script, deployment.store)
    assert (report['status'], report['reason'], report['family']) == ('refused', 'family_differs', FAMILY)
    assert rows_by_key(deployment.projects)[other['pk'], other['sk']] == other


def test_another_object_at_an_avatars_copy_key_is_kept_never_overwritten(script, deployment):
    """P2's rule (migration_row_objects.py ``copy_row_object``, ``changed_ok``): nothing but the migration writes under
    a ``migrating`` default's prefix, so a copy there that differs is counted ``objects_changed`` for M3's delta and
    left as it is, never replaced."""
    target = f'ws/{deployment.ws}/{FOLDER_AVATAR}'
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=target, Body=b'other bytes', ContentType='image/jpeg')
    report = _run(script, deployment.store)
    assert report['families'][FAMILY]['objects_changed'] == 1
    assert (_object(deployment, target) or (b'',))[0] == b'other bytes'


@pytest.mark.parametrize('avatar', [
    's3://another-bucket/avatars/per_a/x.jpeg', f's3://{RAW_BUCKET}/avatars/per_z/x.jpeg',
    f's3://{RAW_BUCKET}/avatars/per_z.jpeg', f's3://{RAW_BUCKET}/projects/proj_1/x.jpeg',
    f's3://{RAW_BUCKET}/avatars/per_a/../x.jpeg'],
    ids=['another-bucket', 'another-personas-folder', 'another-personas-flat-key', 'another-prefix', 'not-plain'])
def test_an_avatar_the_copy_cannot_follow_refuses_before_any_write(script, deployment, avatar):
    deployment.projects.put_item(Item={**PERSONA_A, 'avatar_url': avatar})
    before = rows_by_key(deployment.projects), _keys(deployment)
    for apply in (False, True):
        report = _run(script, deployment.store, apply=apply)
        assert (report['status'], report['reason'], report['family']) == ('refused', 'object_elsewhere', FAMILY)
    assert (rows_by_key(deployment.projects), _keys(deployment)) == before


@pytest.mark.parametrize(('row', 'change', 'reason'), [
    # the library's own index rule (migrate_copy.py ``check_library_index``): no project list may show it
    (PERSONA_C, {'gsi1pk': 'TYPE#PROJECT'}, 'library_index_refused'),  # never among the projects
    (PERSONA_C, {'gsi1pk': 'PROJECT#proj_1#PERSONAS'}, 'library_index_refused'),  # another project's listing
    (PERSONA_C, {'gsi1pk': f'{LIBRARY}#DOCUMENTS'}, 'library_index_refused'),  # its own, but not the personas'
    (META, {'gsi1pk': 'TYPE#PROJECT', 'gsi1sk': CREATED}, 'library_index_refused'),  # META: none, on purpose
    (META, {'gsi1pk': f'{LIBRARY}#PERSONAS'}, 'library_index_refused'),
    (PERSONA_C, {'portrait': {'avatar_url': f's3://{RAW_BUCKET}/{FOLDER_AVATAR}'}}, 'object_not_moved'),  # nested
])
def test_a_row_the_rules_refuse_stops_the_step_before_any_write(script, deployment, row, change, reason):
    deployment.projects.put_item(Item={**row, **change})
    before = rows_by_key(deployment.projects)
    report = _run(script, deployment.store)
    assert (report['status'], report['reason'], report['family']) == ('refused', reason, FAMILY)
    assert rows_by_key(deployment.projects) == before


def test_a_persona_without_an_avatar_or_with_a_typed_url_is_copied_as_it_is(script, deployment):
    """A value that is no ``s3://`` URI names no object (the readers answer it as none): copied unchanged."""
    deployment.projects.put_item(Item={**PERSONA_C, 'avatar_url': 'https://images.example.com/kim.png'})
    report = _run(script, deployment.store)
    assert report['families'][FAMILY]['objects_copied'] == 2
    copies = copies_of(deployment, deployment.projects)
    assert copies[f'WS#{deployment.ws}#{LIBRARY}', 'PERSONA#per_c']['avatar_url'] == (
        'https://images.example.com/kim.png')


def test_a_missing_avatar_is_counted_and_its_row_still_names_the_copys_key(script, deployment):
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=FLAT_AVATAR)
    report = _run(script, deployment.store)
    counts = report['families'][FAMILY]
    assert (counts['objects_copied'], counts['objects_missing']) == (1, 1)
    persona = copies_of(deployment, deployment.projects)[f'WS#{deployment.ws}#{LIBRARY}', 'PERSONA#per_b']
    assert persona['avatar_url'] == f's3://{RAW_BUCKET}/ws/{deployment.ws}/avatars/per_b/per_b.png'


def test_the_projects_step_leaves_the_library_to_its_own(script, deployment):
    run_copy_step(script, 'projects', deployment.store, HOLDER)
    copies = copies_of(deployment, deployment.projects)
    assert not [key for key in copies if key[0].endswith(LIBRARY)]
    assert (f'WS#{deployment.ws}#PROJECT#proj_1', 'META') in copies
