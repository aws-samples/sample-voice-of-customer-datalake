"""voc-workspace-delete and its projects' voice sessions (7.295.00's Open; the CHANGELOG's entry after 7.299.00), on
moto: a session row (``VOICE#{session}`` / ``SESSION``, shared/voice_sessions.py) is deployment-wide, and the one
thing that finds it is its pointer in its project's own partition (``WS#{ws}#PROJECT#{id}`` / ``VOICE#{session}``).
The projects entry deletes each row a pointer names before the pointer, only while the row names the workspace and
the project (sweeps.py ``_release_sessions``); the deployment's row, another workspace's and another project's stay."""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import patch

import pytest
from botocore.exceptions import ClientError

from jobs.workspace_delete import handler, sweeps
from jobs.workspace_delete.test.conftest import (
    BUCKET,
    OTHER,
    WS,
    Budget,
    World,
    now,
    project_id_of,
    request_job,
    run_to_the_end,
    seed_deployment,
    seed_project,
    seed_workspace,
)
from shared import workspace_deletes
from shared.project_keys import project_pk
from shared.voice_sessions import (
    SCRATCH_TAGGING,
    SESSION_PREFIX,
    evidence_key,
    pointer_key,
    scratch_prefix,
    session_key,
    transcript_key,
)
from shared.ws_repo import OutOfScopeError, WorkspaceScope

SCOPE: Final = WorkspaceScope(WS)
#: The deleted workspace's second project (its first is conftest's ``project_id_of(WS)``).
SECOND: Final = 'proj_second'
#: The deployment's project (conftest ``seed_deployment``).
DEPLOYMENT_PROJECT: Final = 'proj_d'


def _session(world: World, ws: str | None, project_id: str, session_id: str, status: str) -> dict[str, str]:
    """A session row as a start writes it (shared/voice_sessions.py ``_write_scratch_and_rows``: ids, state and meter,
    never text), naming ``ws`` (no ``workspace_id`` for the deployment's), and its project's pointer to it; the row's
    key."""
    scope = WorkspaceScope(ws) if ws is not None else None
    world.projects.put_item(Item={
        **session_key(session_id), 'session_id': session_id, 'project_id': project_id, 'status': status,
        'kind': 'persona_interview', 'persona_id': 'persona_1', 'starter_sub': 'sub-ada', 'seconds': 42,
        **({'workspace_id': ws} if ws is not None else {})})
    world.projects.put_item(Item={**pointer_key(project_id, session_id, workspace=scope), 'session_id': session_id,
                                  'kind': 'persona_interview', 'persona_id': 'persona_1', 'starter_sub': 'sub-ada',
                                  'created_at': '2026-12-04T00:00:00+00:00'})
    return session_key(session_id)


def _row(world: World, key: dict[str, str]) -> dict[str, Any] | None:
    return world.projects.get_item(Key=key, ConsistentRead=True).get('Item')


def _pointers(world: World, partition: str) -> list[dict[str, Any]]:
    """The voice pointers of one project partition."""
    return world.projects.query(KeyConditionExpression='pk = :pk AND begins_with(sk, :voice)', ConsistentRead=True,
                                ExpressionAttributeValues={':pk': partition, ':voice': SESSION_PREFIX})['Items']


def _counts(world: World) -> tuple[int, int]:
    """The job's released and not released session rows (its row's counts)."""
    counts = world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item'].get('counts') or {}
    return int(counts.get('voice_sessions_released', 0)), int(counts.get('voice_sessions_not_released', 0))


def _projects_sweep(world: World) -> dict[str, int]:
    """The projects entry alone, to its end in one invocation; its counts."""
    row = world.workspaces.get_item(Key={'pk': 'WSDELETE', 'sk': WS})['Item']
    delete = handler.DeleteRun(SCOPE, row, handler.RunState(phase='projects'), Budget())
    delete._sweep(next(sweep for sweep in sweeps.SWEEPS if sweep.name == 'projects'))
    return delete.ctx.counts


@pytest.fixture
def sessions(world: World) -> dict[str, Any]:
    """conftest's two workspaces and the deployment; the deleted workspace with a second project; a live and an ended
    session in each of its two projects, a live one in the other workspace's project and one in the deployment's."""
    seed_workspace(world, WS, status='deleting')
    seed_workspace(world, OTHER, status='active')
    seed_deployment(world)
    seed_project(world, WS, SECOND)
    mine = [_session(world, WS, project, f'vs_{project}_{status}', status)
            for project in (project_id_of(WS), SECOND) for status in ('live', 'ended')]
    kept = [_session(world, OTHER, project_id_of(OTHER), 'vs_other_live', 'live'),
            _session(world, None, DEPLOYMENT_PROJECT, 'vs_deployment_live', 'live')]
    return {'event': request_job(world), 'mine': mine, 'kept': kept}


def test_the_delete_removes_every_session_row_of_its_projects_and_no_other(world, sessions):
    kept_before = [_row(world, key) for key in sessions['kept']]
    assert all(kept_before)

    assert run_to_the_end(world, sessions['event'])[-1] == {'status': 'completed', 'workspace_id': WS}

    assert [_row(world, key) for key in sessions['mine']] == [None] * 4
    assert [_row(world, key) for key in sessions['kept']] == kept_before
    assert [_pointers(world, project_pk(project, workspace=SCOPE)) for project in (project_id_of(WS), SECOND)] \
        == [[], []]
    # Another workspace's pointer and the deployment's are theirs, untouched.
    assert len(_pointers(world, project_pk(project_id_of(OTHER), workspace=WorkspaceScope(OTHER)))) == 1
    assert len(_pointers(world, project_pk(DEPLOYMENT_PROJECT, workspace=None))) == 1
    assert _counts(world) == (4, 0)


def _scratch(world: World, ws: str | None, session_id: str) -> list[str]:
    """A session's scratch as its start and its relay write it (its evidence and a transcript part, each written twice:
    two versions, tagged), at the place the start names (shared/voice_sessions.py ``scratch_prefix``); its keys."""
    prefix = scratch_prefix(session_id, workspace=WorkspaceScope(ws) if ws is not None else None)
    keys = [evidence_key(prefix), transcript_key(prefix, 1)]
    for key in keys:
        for body in (b'one', b'two'):
            world.s3.put_object(Bucket=BUCKET, Key=key, Body=body, Tagging=SCRATCH_TAGGING)
    return keys


def _versions(world: World, key: str) -> int:
    """Every version and delete marker of exactly ``key``."""
    page = world.s3.list_object_versions(Bucket=BUCKET, Prefix=key)
    return sum(1 for entry in page.get('Versions', []) + page.get('DeleteMarkers', []) if entry['Key'] == key)


def test_the_delete_removes_its_sessions_scratch_every_version_and_no_other(world, sessions):
    """The owner's "Fix it first" (12-13): a workspace's session keeps its evidence and transcript under
    ``ws/{ws}/scratch/voice/<session>/``, so its hard delete takes them, every version; the other workspace's and the
    deployment's (``scratch/voice/<session>/``) stay. Red before: the scratch was the deployment's for every session,
    outside ``ws/{ws}/``, and outlived the delete until its 2 days."""
    mine = [key for project in (project_id_of(WS), SECOND) for status in ('live', 'ended')
            for key in _scratch(world, WS, f'vs_{project}_{status}')]
    kept = _scratch(world, OTHER, 'vs_other_live') + _scratch(world, None, 'vs_deployment_live')
    assert all(key.startswith(f'ws/{WS}/scratch/voice/') for key in mine)
    assert kept[2].startswith('scratch/voice/vs_deployment_live/')

    assert run_to_the_end(world, sessions['event'])[-1] == {'status': 'completed', 'workspace_id': WS}

    assert [_versions(world, key) for key in mine] == [0] * len(mine)
    assert [_versions(world, key) for key in kept] == [2] * len(kept)


def test_a_delete_stopped_after_the_session_rows_before_their_pointers_resumes_and_finishes(world, sessions):
    """The batch delete of the first page that holds pointers fails (not a throttle: it fails the job). Its session rows
    went first, so they are gone and the pointers stay; a platform admin's resume reads the page again from the
    checkpoint, and the job completes with every row and pointer gone."""
    kept_before = [_row(world, key) for key in sessions['kept']]
    fault = ClientError({'Error': {'Code': 'ValidationException', 'Message': 'x'}}, 'BatchWriteItem')
    real, stopped = sweeps._remove, []

    def stop_at_the_pointers(table_view, keys):
        listed = list(keys)
        if not stopped and any(str(key.get('sk', '')).startswith(SESSION_PREFIX) for key in listed):
            stopped.extend(key for key in listed if str(key.get('sk', '')).startswith(SESSION_PREFIX))
            raise fault
        return real(table_view, listed)

    with patch.object(sweeps, '_remove', stop_at_the_pointers):
        assert run_to_the_end(world, sessions['event'])[-1]['status'] == 'failed'
    [partition] = {str(key['pk']) for key in stopped}
    named = [session_key(str(key['sk']).removeprefix(SESSION_PREFIX)) for key in stopped]
    assert len(named) == 2
    assert [_row(world, key) for key in named] == [None, None]
    assert len(_pointers(world, partition)) == 2

    world.invoke.reset_mock()
    workspace_deletes.resume_delete(world.workspaces, WS, 'sub-pat', world.invoke, now())
    assert run_to_the_end(world, world.invoke.call_args.args[0])[-1]['status'] == 'completed'
    assert [_row(world, key) for key in sessions['mine']] == [None] * 4
    assert _pointers(world, partition) == []
    assert [_row(world, key) for key in sessions['kept']] == kept_before
    # The stopped page's two rows, released before the stop, are refused on the resume (gone already): counted as not
    # released, beside the four released, with nothing tampered with.
    assert _counts(world) == (4, 2)


@pytest.mark.parametrize('owner', ['another_workspace', 'the_deployment', 'another_project'])
def test_a_pointer_naming_a_row_not_of_its_workspace_and_project_leaves_that_row(world, sessions, owner):
    """A pointer in the deleted workspace's project that names another workspace's session row, the deployment's or
    one of another project of the same workspace (one its registry does not list, so nothing else deletes it): the
    row stays as it was, never read, and is counted; the project's own rows go."""
    if owner == 'another_project':
        seed_project(world, WS, 'proj_unlisted', registered=False)
        stray = _session(world, WS, 'proj_unlisted', 'vs_unlisted_live', 'live')
    else:
        stray = sessions['kept'][0 if owner == 'another_workspace' else 1]
    session_id = stray['pk'].removeprefix(SESSION_PREFIX)
    world.projects.put_item(Item={**pointer_key(project_id_of(WS), session_id, workspace=SCOPE),
                                  'session_id': session_id, 'starter_sub': 'sub-ada'})
    before = _row(world, stray)
    assert before is not None

    counts = _projects_sweep(world)

    assert ([_row(world, key) for key in sessions['mine']], _row(world, stray)) == ([None] * 4, before)
    assert (counts.get('voice_sessions_released', 0), counts.get('voice_sessions_not_released', 0)) == (4, 1)
    assert _pointers(world, project_pk(project_id_of(WS), workspace=SCOPE)) == []


def test_a_session_row_is_released_only_by_its_key_and_only_in_a_workspace(world, sessions):
    """shared/voice_sessions.py ``release_workspace_session``: a key that is not a session row's, or the deployment's
    scope, is refused before any call, and nothing is deleted."""
    from shared.voice_sessions import release_workspace_session  # (new with the entry after 7.299.00)

    claim = {'pk': f'PROJECT_ID#{project_id_of(WS)}', 'sk': 'CLAIM'}
    [mine, *_rest] = sessions['mine']
    project = project_id_of(WS)
    for refused in (claim, {**mine, 'sk': 'META'}, {**mine, 'pk': 'VOICEUSE#LIVE'}, {**mine, 'extra': 'x'}):
        with pytest.raises(ValueError, match='not a voice session row key'):
            release_workspace_session(world.projects, refused, project, workspace=SCOPE)
    with pytest.raises(OutOfScopeError):
        release_workspace_session(world.projects, mine, project, workspace=None)  # pyright: ignore[reportArgumentType]
    assert (_row(world, claim) is not None, _row(world, mine) is not None) == (True, True)
    assert release_workspace_session(world.projects, mine, project, workspace=SCOPE) is True
    assert release_workspace_session(world.projects, mine, project, workspace=SCOPE) is False
    assert _row(world, mine) is None
