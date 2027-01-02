"""M3's delta-gone step for ``company_personas`` (7.531.00): a company persona deleted in
the deployment since M2 (its row and the library's count in one transaction, then its avatars swept, each image of
its folder stamped as the library's: api/projects.py ``delete_persona``) has its copies deleted as the deployment
deletes its own: every copy in its folder ``ws/{d}/avatars/{id}/`` stamped as the library's (every version, each
recorded contentless), then its row. One stamped as another project's, or with no stamp, is kept, as the deployment
keeps it; a refused owner read stops M3 (``avatar_owner_refused``). The deployment's objects are never read or touched
by this step. A gone library row that is not a
well-formed persona's (``META``) stops M3 (``delta_source_gone``). Against moto, the copies made by M2's own
``company-personas`` step."""
from __future__ import annotations

import dataclasses
from typing import Any, Final

import pytest
from botocore.exceptions import ClientError

from shared.test.delta_world import delta_tables
from shared.test.migrate_scripts import RAW_BUCKET, READY_DRY_RUN, projects_deployment, rows_by_key, run_copy_step

HOLDER: Final = 'migration-m3-per123'
FREEZE: Final = '2026-12-09T21:00:00+00:00'
LIBRARY: Final = 'PROJECT#company_personas'
OWNER: Final = {'project-id': 'company_personas'}
#: Each persona's avatar in the deployment and its copy under default's prefix (a legacy flat one's into the
#: persona's folder, migration_row_objects.py ``avatar_target``).
AVATARS: Final = {'per_a': ('avatars/per_a/0123456789abcdef01234567.jpeg', 'avatars/per_a/0123456789abcdef01234567.jpeg'),
                  'per_b': ('avatars/per_b.png', 'avatars/per_b/per_b.png')}
#: A copy of an earlier image of ``per_a`` (regenerated since its first copy: no row names it any more).
EARLIER: Final = 'avatars/per_a/fedcba9876543210fedcba98.jpeg'
META: Final = {'pk': LIBRARY, 'sk': 'META', 'project_id': 'company_personas', 'name': 'Company personas',
               'persona_count': 3}


def _persona(persona: str, **fields: Any) -> dict[str, Any]:
    return {'pk': LIBRARY, 'sk': f'PERSONA#{persona}', 'persona_id': persona, 'name': persona.title(),
            'gsi1pk': f'{LIBRARY}#PERSONAS', 'gsi1sk': '2026-12-01', **fields}


ROWS: Final = [META, *(_persona(persona, avatar_url=f's3://{RAW_BUCKET}/{source}')
                       for persona, (source, _copy) in AVATARS.items()), _persona('per_c')]


@pytest.fixture(scope='module')
def script():
    from shared.test.migrate_scripts import migrate_copy_script
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script, monkeypatch):
    """The deployment's library (a folder avatar, a legacy flat one, none), each avatar stamped as the library's, every
    table the delta walks; M2's own copy into default; then a second version of per_a's copy and a copy of an earlier
    image of it, stamped as the library's too."""
    tables = delta_tables(script, {'voc-projects': ROWS})
    for dep in projects_deployment(script, monkeypatch, tables):
        dep.tables['voc-aggregates'] = dep.aggregates
        for source, _copy in AVATARS.values():
            dep.s3.put_object(Bucket=RAW_BUCKET, Key=source, Body=b'an image', Metadata=OWNER)
        assert run_copy_step(script, 'company-personas', dep.store, HOLDER)['status'] == 'ready'
        for key in (AVATARS['per_a'][1], EARLIER):
            dep.s3.put_object(Bucket=RAW_BUCKET, Key=f'ws/{dep.ws}/{key}', Body=b'another image', Metadata=OWNER)
        yield dep


def _versions(dep: Any, key: str) -> int:
    page = dep.s3.list_object_versions(Bucket=RAW_BUCKET, Prefix=key)
    return sum(1 for entry in (*page.get('Versions', []), *page.get('DeleteMarkers', [])) if entry['Key'] == key)


def _in_default(dep: Any, key: str) -> int:
    return _versions(dep, f'ws/{dep.ws}/{key}')


def _deleted_in_the_deployment(dep: Any, persona: str, *, sweep: bool = True) -> None:
    """The deployment's delete of one persona: its row, then (``sweep``) every version of its avatar."""
    dep.projects.delete_item(Key={'pk': LIBRARY, 'sk': f'PERSONA#{persona}'})
    if sweep and persona in AVATARS:
        source = AVATARS[persona][0]
        page = dep.s3.list_object_versions(Bucket=RAW_BUCKET, Prefix=source)
        for entry in (*page.get('Versions', []), *page.get('DeleteMarkers', [])):
            dep.s3.delete_object(Bucket=RAW_BUCKET, Key=entry['Key'], VersionId=entry['VersionId'])


def _apply(script, store: Any) -> dict[str, Any]:
    """M3's delta-gone step applied in this freeze's pass."""
    return script.STEP_RUNS['delta-gone'](dataclasses.replace(store, delta=FREEZE), lambda: READY_DRY_RUN,
                                          holder=HOLDER, apply=True, now=script.m1.utc_now)


def _persona_copies(dep: Any) -> set[str]:
    return {str(sk) for (pk, sk) in rows_by_key(dep.projects) if pk == f'WS#{dep.ws}#{LIBRARY}'}


def _records(dep: Any) -> list[str]:
    return [str(row['state']) for (pk, sk), row in rows_by_key(dep.workspaces).items()
            if pk == f'WS#{dep.ws}' and str(sk).startswith('MIGRATION#object_deleted#company_personas#')]


def test_a_deleted_persona_goes_with_every_copy_in_its_folder_every_version_recorded(script, deployment):
    """Each deleted persona's row copy goes, and every copy in its folder stamped as the library's (the one its row
    names, with both its versions, an earlier image no row names, the flat one's in its folder), one record each; the
    library's META copy stays (a changed row)."""
    for persona in ('per_a', 'per_b', 'per_c'):
        _deleted_in_the_deployment(deployment, persona)

    report = _apply(script, deployment.store)

    assert (report['status'], report.get('outcome'), report['deleted'], report['objects_deleted']) == (
        'ready', 'applied', {'company_personas': 3}, {'company_personas': 3})
    assert _persona_copies(deployment) == {'META'}
    assert [_in_default(deployment, key) for key in (AVATARS['per_a'][1], EARLIER, AVATARS['per_b'][1])] == [0, 0, 0]
    assert _records(deployment) == ['deleted'] * 3


@pytest.mark.parametrize('persona', ['per_a', 'per_b'], ids=['folder', 'legacy-flat'])
def test_an_avatar_the_deployments_sweep_left_neither_stops_m3_nor_is_touched(script, deployment, persona):
    """The sweep runs after the row's delete, best effort: an avatar it left at its source is no reason to keep
    default's copy, which goes; the deployment's object is never touched."""
    _deleted_in_the_deployment(deployment, persona, sweep=False)

    report = _apply(script, deployment.store)

    assert (report['status'], report['deleted']) == ('ready', {'company_personas': 1})
    assert f'PERSONA#{persona}' not in _persona_copies(deployment)
    assert (_in_default(deployment, AVATARS[persona][1]), _versions(deployment, AVATARS[persona][0])) == (0, 1)


@pytest.mark.parametrize('stamp', [{'project-id': 'proj_other'}, {}], ids=['another-project', 'no-stamp'])
def test_a_copy_stamped_as_another_projects_or_with_none_is_kept_and_the_row_still_goes(script, deployment, stamp):
    """Persona ids are not unique across projects: an image another project's persona names keeps that project's
    stamp, and one with no stamp cannot be told the library's; the deployment's delete keeps both, so default's copy
    stays too."""
    kept = f'ws/{deployment.ws}/{EARLIER}'
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=kept, Body=b'not the library\'s', Metadata=stamp)
    _deleted_in_the_deployment(deployment, 'per_a')

    report = _apply(script, deployment.store)

    assert (report['status'], report['objects_deleted']) == ('ready', {'company_personas': 1})
    assert 'PERSONA#per_a' not in _persona_copies(deployment)
    assert (_in_default(deployment, AVATARS['per_a'][1]), _versions(deployment, kept)) == (0, 2)


class _HeadRefused:
    """The bucket's client, every HEAD refused (a role without ``s3:GetObjectVersion`` on default's prefix)."""

    def __init__(self, s3: Any) -> None:
        self._s3, self.heads = s3, 0

    def __getattr__(self, name: str) -> Any:
        return getattr(self._s3, name)

    def head_object(self, **_request: Any) -> dict[str, Any]:
        self.heads += 1
        raise ClientError({'Error': {'Code': '403', 'Message': 'Forbidden'}}, 'HeadObject')  # as a HEAD answers


def test_a_refused_owner_read_stops_m3_by_its_name_and_nothing_goes(script, deployment):
    _deleted_in_the_deployment(deployment, 'per_a')
    s3 = _HeadRefused(deployment.s3)

    def copies(ws: str, persona: str) -> Any:
        return script.row_objects.persona_avatar_copies(s3, RAW_BUCKET, ws, persona, 'company_personas')

    report = _apply(script, dataclasses.replace(deployment.store, persona_avatar_copies=copies))

    assert (report['status'], report.get('reason'), report.get('family')) == (
        'refused', 'avatar_owner_refused', 'company_personas')
    assert 'PERSONA#per_a' in _persona_copies(deployment)
    assert (_in_default(deployment, AVATARS['per_a'][1]), _records(deployment)) == (2, [])


def test_a_key_of_markers_alone_goes_and_one_whose_latest_is_a_marker_is_judged_by_its_bytes(script, deployment):
    """A key holding only delete markers keeps no bytes, so it goes; one whose latest entry is a marker over a
    version stamped as another project's is that project's, kept."""
    markers = f'ws/{deployment.ws}/avatars/per_a/markers.png'
    put = deployment.s3.put_object(Bucket=RAW_BUCKET, Key=markers, Body=b'gone', Metadata=OWNER)
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=markers)
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=markers, VersionId=put['VersionId'])
    theirs = f'ws/{deployment.ws}/avatars/per_a/theirs.png'
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=theirs, Body=b'theirs', Metadata={'project-id': 'proj_other'})
    deployment.s3.delete_object(Bucket=RAW_BUCKET, Key=theirs)
    _deleted_in_the_deployment(deployment, 'per_a')

    report = _apply(script, deployment.store)

    assert (report['status'], report['objects_deleted']) == ('ready', {'company_personas': 3})
    assert (_versions(deployment, markers), _versions(deployment, theirs)) == (0, 2)


def test_a_stop_after_a_delete_before_its_record_said_so_is_settled_by_the_next_run(script, deployment):
    """The copy's versions gone and its record still ``pending``: no longer in the folder, so the next run settles
    the record by its persona and counts it once."""
    _deleted_in_the_deployment(deployment, 'per_a')
    store = deployment.store

    def deleted_unrecorded(ws: str, move: Any, record: Any) -> str:
        store.delete_row_copy(ws, move, lambda state: None if state == 'deleted' else record(state))
        raise ClientError({'Error': {'Code': 'ThrottlingException'}}, 'ListObjectVersions')

    assert _apply(script, dataclasses.replace(store, delete_row_copy=deleted_unrecorded))['status'] == 'error'
    assert _records(deployment) == ['pending']

    again = _apply(script, store)

    assert (again['status'], again['objects_deleted']) == ('ready', {'company_personas': 2})
    assert _records(deployment) == ['deleted', 'deleted']


def test_a_copy_row_whose_key_is_not_its_sources_is_refused_before_any_delete(script, deployment):
    """A copy at ``PERSONA#per_a`` naming ``PERSONA#per_b`` as its source (a hand edit): per_b gone, the folder
    the row's key names is per_a's, live, so nothing is deleted."""
    deployment.projects.update_item(Key={'pk': f'WS#{deployment.ws}#{LIBRARY}', 'sk': 'PERSONA#per_a'},
                                    UpdateExpression='SET migrated_from = :m',
                                    ExpressionAttributeValues={':m': {'pk': LIBRARY, 'sk': 'PERSONA#per_x'}})
    deployment.projects.put_item(Item=_persona('per_x'))
    deployment.projects.delete_item(Key={'pk': LIBRARY, 'sk': 'PERSONA#per_x'})

    report = _apply(script, deployment.store)

    assert (report['status'], report.get('reason')) == ('refused', 'object_elsewhere')
    assert (_in_default(deployment, AVATARS['per_a'][1]), _in_default(deployment, EARLIER)) == (2, 1)


def test_a_run_stopped_between_two_avatars_is_finished_by_the_next_counting_each_once(script, deployment):
    """The row goes last, so a stop after the first avatar's delete leaves it and the second avatar: the next run
    deletes the second and the row, each counted (the first by the stopped run's checkpoint) and recorded once."""
    _deleted_in_the_deployment(deployment, 'per_a')
    store = deployment.store
    calls: list[str] = []

    def stopping(ws: str, move: Any, record: Any) -> str:
        if calls:
            raise ClientError({'Error': {'Code': 'ThrottlingException'}}, 'DeleteObjects')
        calls.append(move.target)
        return store.delete_row_copy(ws, move, record)

    first = _apply(script, dataclasses.replace(store, delete_row_copy=stopping))
    assert first['status'] == 'error'
    assert 'PERSONA#per_a' in _persona_copies(deployment)

    again = _apply(script, store)

    assert (again['status'], again['objects_deleted']) == ('ready', {'company_personas': 2})
    assert 'PERSONA#per_a' not in _persona_copies(deployment)
    assert _records(deployment) == ['deleted', 'deleted']


def test_a_persona_copy_changed_since_the_walk_stops_the_family_before_any_delete(script, deployment):
    _deleted_in_the_deployment(deployment, 'per_a')
    store = deployment.store

    def read_copy(table: str, item: Any) -> Any:
        there = store.read_copy(table, item)
        return {**there, 'migrated_at': 'another time'} if there and str(item['sk']) == 'PERSONA#per_a' else there

    report = _apply(script, dataclasses.replace(store, read_copy=read_copy))

    assert (report['status'], report.get('reason'), report.get('family')) == (
        'refused', 'family_differs', 'company_personas')
    assert (_in_default(deployment, AVATARS['per_a'][1]), _in_default(deployment, EARLIER)) == (2, 1)


@pytest.mark.parametrize('gone', [{'sk': 'META'}, {'sk': 'PERSONA#per.c'}], ids=['meta', 'malformed-id'])
def test_a_gone_library_row_that_is_no_well_formed_persona_stops_m3_and_deletes_nothing(script, deployment, gone):
    if gone['sk'] != 'META':  # a persona row whose id the copy's rule does not take (no avatar: copied as it is)
        source = {**_persona('per_c'), 'sk': gone['sk']}
        deployment.projects.put_item(Item=source)
        deployment.projects.put_item(Item={**source, 'pk': f'WS#{deployment.ws}#{LIBRARY}',
                                           'migrated_from': {'pk': LIBRARY, 'sk': gone['sk']},
                                           'migrated_at': '2026-12-01T10:00:00+00:00'})
    deployment.projects.delete_item(Key={'pk': LIBRARY, **gone})

    report = _apply(script, deployment.store)

    assert (report['status'], report.get('reason'), report.get('gone')) == (
        'refused', 'delta_source_gone', {'company_personas#not_a_persona': 1})
    assert {'META', 'PERSONA#per_a', 'PERSONA#per_b', 'PERSONA#per_c'} <= _persona_copies(deployment)


def test_an_avatar_copy_named_outside_its_personas_folder_is_refused_not_deleted(script, deployment):
    """The copy step only ever names a persona's own folder under default's prefix: a copy naming another key (written
    since, by hand) is not the migration's to delete."""
    elsewhere = f's3://{RAW_BUCKET}/ws/{deployment.ws}/avatars/per_b/per_b.png'
    deployment.projects.update_item(Key={'pk': f'WS#{deployment.ws}#{LIBRARY}', 'sk': 'PERSONA#per_a'},
                                    UpdateExpression='SET avatar_url = :u', ExpressionAttributeValues={':u': elsewhere})
    _deleted_in_the_deployment(deployment, 'per_a')

    report = _apply(script, deployment.store)

    assert (report['status'], report.get('reason')) == ('refused', 'object_elsewhere')
    assert 'PERSONA#per_a' in _persona_copies(deployment)
    assert (_in_default(deployment, 'avatars/per_b/per_b.png'), _in_default(deployment, EARLIER)) == (1, 1)


@pytest.mark.parametrize('row', [
    {'sk': 'META', 'avatar_url': 's3://{bucket}/ws/{ws}/avatars/META/x.png'},  # not a persona's row
    {'sk': 'PERSONA#per.a', 'avatar_url': 's3://{bucket}/ws/{ws}/avatars/per.a/x.png'},  # an id of no copy's shape
    {'sk': 'PERSONA#per_a', 'avatar_url': 's3://{bucket}/avatars/per_a/x.png'},  # the deployment's own key
    {'sk': 'PERSONA#per_a', 'avatar_url': 's3://{bucket}/ws/ws_01JD2Q8ZK6V7W9X2Y4A5B6C7D9/avatars/per_a/x.png'},
    {'sk': 'PERSONA#per_a', 'avatar_url': 's3://{bucket}/ws/{ws}/avatars/per_a/../per_b/x.png'},  # a dot segment
    {'sk': 'PERSONA#per_a', 'avatar_url': 's3://another-bucket/ws/{ws}/avatars/per_a/x.png'},
    {'sk': 'PERSONA#per_a', 'avatar_url': 's3://{bucket}/ws/{ws}/avatars/per_a/'},  # the folder itself
], ids=['not-a-persona', 'malformed-id', 'deployments-key', 'other-workspace', 'dot-segment', 'other-bucket',
        'folder-only'])
def test_a_copied_avatar_anywhere_but_its_own_folder_under_default_is_refused(script, deployment, row):
    copy = {key: value.format(bucket=RAW_BUCKET, ws=deployment.ws) for key, value in row.items()}

    with pytest.raises(script.objects.ObjectRefused) as refused:
        script.row_objects.copied_avatar_key(copy, deployment.ws, RAW_BUCKET, 'company_personas')
    assert refused.value.reason == 'object_elsewhere'


def test_a_folder_past_the_cap_is_refused_before_any_owner_is_read(script, deployment, monkeypatch):
    monkeypatch.setattr(script.row_objects, 'MAX_AVATAR_COPIES', 1)
    s3 = _HeadRefused(deployment.s3)

    with pytest.raises(script.objects.ObjectRefused) as refused:
        script.row_objects.persona_avatar_copies(s3, RAW_BUCKET, deployment.ws, 'per_a', 'company_personas')
    assert (refused.value.reason, s3.heads) == ('too_many_avatars', 0)


def test_a_key_in_the_folder_that_is_not_plain_is_refused_not_skipped(script, deployment):
    deployment.s3.put_object(Bucket=RAW_BUCKET, Key=f'ws/{deployment.ws}/avatars/per_a/x%2e.png', Body=b'x')

    with pytest.raises(script.objects.ObjectRefused) as refused:
        script.row_objects.persona_avatar_copies(deployment.s3, RAW_BUCKET, deployment.ws, 'per_a',
                                                 'company_personas')
    assert refused.value.reason == 'object_elsewhere'


def test_the_personas_are_applied_and_a_gone_meta_is_a_kept_familys_stop(script):
    assert 'company_personas' in script.GONE_APPLIED
    assert script.gone_verdict({'company_personas#not_a_persona': 1, 'library#chunks_kept': 1})['reason'] == (
        'delta_source_gone')
    assert script.gone_verdict({'company_personas': 2}) == {}
