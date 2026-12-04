"""Persona generation runs in its job's workspace (3h-S8, the second half of part 5).

A workspace's generation (its event's ``workspace_id``, api/projects_handler.py ``_job_event``) reads that workspace's
feedback and labels, the names to avoid and the personas to keep from that workspace's project, replaces (or adds to)
that project's personas only, records each persona it removes as that workspace's delete, sets that project's persona
count, and records the job's progress and outcome on that workspace's job row. Its personas' avatars are made in the
workspace (3h-S6: the image generator is handed its scope, so each image is under ``ws/{ws}/avatars/``). It never
reads the feedback boards' requests (the deployment's one table), even when its filters ask. Its grounding is the
workspace's own company context with no memory recalled. Without a workspace every call names the deployment, as
before.

The projects table is moto's, holding the project's partition in the workspace and the deployment's partition of the
same project id, each with a persona of its own; the model is persona_fakes' ``FakePersonaModel``; the feedback read,
the labels, the image generator, the project's writable check before the avatars, the avatar sweeps (of the replaced
personas, and of the unsaved ones after a failed save) and the job row's calls are recorded (each call's
``workspace`` is what is pinned).
"""
from __future__ import annotations

from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from typing import Any, ClassVar, Final
from unittest.mock import MagicMock, patch

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from moto import mock_aws

from api import projects as P
from api.test.moto_helpers import pk_sk_table
from api.test.persona_fakes import PERSONA_STEP, FakePersonaModel
from jobs.persona_generator import handler as H
from jobs.test.workspace_stores import (
    BOARD_REQUEST_LINE,
    JOB,
    PROJECT,
    WS,
    JobStores,
    board_requests,
    recorded_memory_recall,
)
from jobs.test.workspace_stores import project_partition as _pk
from jobs.test.workspace_stores import scope_of as _scope
from shared import job_knowledge, persona_knowledge, persona_save
from shared.prompt_labels import PromptLabels

BUCKET: Final = 'test-raw-data-bucket'
NEW_NAMES: Final = ['Ada Moreno', 'Grace Okafor']
#: Each partition's own persona, by scope: what the names to avoid, the kept personas and the replace name.
OLD: Final[dict[str | None, tuple[str, str]]] = {WS: ('a-old', 'Alder Old'), None: ('d-old', 'Deployment Old')}
REVIEWS: Final = [{'feedback_id': f'fb-{n}', 'source_platform': 'web', 'original_text': f'Refunds are slow {n}',
                   'sentiment_label': 'negative', 'category': 'delivery'} for n in range(3)]
KEPT_HEADING: Final = '## PERSONAS THIS PROJECT KEEPS'


@dataclass(kw_only=True)
class Stores(JobStores):
    """The generation's recorded calls, the moto projects table and the fake model."""

    SCOPED: ClassVar[tuple[str, ...]] = ('feedback', 'labels', 'avatar', 'writable', 'sweep')

    projects: Any
    feedback: MagicMock = field(default_factory=lambda: MagicMock(return_value=list(REVIEWS)))
    labels: MagicMock = field(default_factory=lambda: MagicMock(return_value=PromptLabels()))
    avatar: MagicMock = field(default_factory=lambda: MagicMock(return_value={'avatar_url': 's3://b/avatars/x.jpeg',
                                                                              'avatar_prompt': 'p'}))
    model: FakePersonaModel = field(default_factory=lambda: FakePersonaModel(list(NEW_NAMES)))
    #: The real writable check before the avatars and the real avatar sweep, recorded.
    writable: MagicMock = field(default_factory=lambda: MagicMock(wraps=persona_save.require_writable_project))
    sweep: MagicMock = field(default_factory=lambda: MagicMock(wraps=P._sweep_removed_persona_avatars))

    def partition(self, ws: str | None) -> list[dict]:
        return self.projects.query(KeyConditionExpression=Key('pk').eq(_pk(ws)), ConsistentRead=True)['Items']

    def personas(self, ws: str | None) -> dict[str, dict]:
        return {row['name']: row for row in self.partition(ws) if row['sk'].startswith('PERSONA#')}

    def meta(self, ws: str | None) -> dict:
        [meta] = [row for row in self.partition(ws) if row['sk'] == 'META']
        return meta

    def audits(self) -> list[dict]:
        return self.projects.query(KeyConditionExpression=Key('pk').eq('AUDIT#delete'), ConsistentRead=True)['Items']


def _seed(table: Any) -> None:
    """The project's META and one persona in the workspace's partition and in the deployment's of the same id."""
    for ws, (persona_id, name) in OLD.items():
        table.put_item(Item={'pk': _pk(ws), 'sk': 'META', 'project_id': PROJECT, 'persona_count': 1})
        table.put_item(Item={'pk': _pk(ws), 'sk': f'PERSONA#{persona_id}', 'persona_id': persona_id, 'name': name,
                             'tagline': f'The reviewed {name}'})


@contextmanager
def _stores() -> Generator[Stores, None, None]:
    with mock_aws():
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        table = pk_sk_table('projects')
        _seed(table)
        stores = Stores(projects=table)
        on_projects: dict[str, Any] = {
            'projects_table': table, 'get_s3_client': MagicMock(return_value=s3),
            'get_feedback_context': stores.feedback, 'load_prompt_labels': stores.labels,
            'converse_detailed': stores.model, '_generate_persona_avatar': stores.avatar, 'AVATAR_MAX_CONCURRENCY': 1,
            '_sweep_removed_persona_avatars': stores.sweep}
        with ExitStack() as stack:
            for name, value in on_projects.items():
                stack.enter_context(patch.object(P, name, value))
            stack.enter_context(patch.object(persona_save, 'require_writable_project', stores.writable))
            stack.enter_context(patch.dict('os.environ', {'RAW_DATA_BUCKET': BUCKET}))
            stack.enter_context(patch('shared.jobs.update_job_status', stores.status))
            stack.enter_context(patch('shared.jobs.notify_project_job', stores.notice))
            yield stores


def _generate(ws: str | None, **filters: Any) -> dict:
    event: dict[str, Any] = {'project_id': PROJECT, 'job_id': JOB, 'filters': {'persona_count': 2, **filters}}
    if ws is not None:
        event['workspace_id'] = ws
    return H.handle_job(event)


def _other(ws: str | None) -> str | None:
    return None if ws is not None else WS


# ── The rows: the job's scope's project only ───────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('ws', [WS, None])
def test_a_generation_replaces_its_own_scopes_personas_and_leaves_the_other_partition(ws):
    with _stores() as stores:
        other_before = stores.partition(_other(ws))
        assert _generate(ws)['success'] is True
        assert sorted(stores.personas(ws)) == NEW_NAMES
        assert stores.meta(ws)['persona_count'] == len(NEW_NAMES)
        assert {row['gsi1pk'] for row in stores.personas(ws).values()} == {f'{_pk(ws)}#PERSONAS'}
        assert stores.partition(_other(ws)) == other_before
    assert stores.status.call_args.args[2] == 'completed'


@pytest.mark.parametrize('ws', [WS, None])
def test_every_store_the_generation_calls_is_handed_the_jobs_scope(ws):
    """The feedback read, the labels, the image generator, the writable check, the replaced personas' avatar sweep and
    the job row are the scope's (a workspace's avatars too, 3h-S6)."""
    with _stores() as stores:
        _generate(ws)
    scope = {_scope(ws)}
    assert stores.scopes() == {'feedback': scope, 'labels': scope, 'avatar': scope, 'writable': scope, 'sweep': scope,
                               'status': scope, 'notice': scope}


def test_the_names_to_avoid_are_the_workspaces_own_personas():
    with _stores() as stores:
        _generate(WS)
    text = '\n'.join(stores.model.prompts(PERSONA_STEP))
    assert [name for _, name in OLD.values() if name in text] == ['Alder Old']


def test_adding_keeps_the_workspaces_personas_and_describes_them_only():
    with _stores() as stores:
        _generate(WS, keep_existing_personas=True)
        assert sorted(stores.personas(WS)) == sorted(['Alder Old', *NEW_NAMES])
        assert sorted(stores.personas(None)) == ['Deployment Old']
    kept = [prompt for prompt in stores.model.prompts(PERSONA_STEP) if KEPT_HEADING in prompt]
    assert kept
    assert all('Alder Old' in prompt and 'Deployment Old' not in prompt for prompt in kept)


def test_a_replaced_persona_is_recorded_as_the_workspaces_delete():
    """The record stays in the deployment's ``AUDIT#delete`` partition and names the workspace (shared/delete_audit.py
    ``delete_target``)."""
    with _stores() as stores:
        _generate(WS)
        audits = stores.audits()
    assert [(row['kind'], row['target']) for row in audits] == [
        ('persona_replaced', {'project_id': PROJECT, 'persona_id': OLD[WS][0], 'workspace': WS})]


def test_a_workspaces_personas_get_their_avatars_made_in_the_workspace():
    """Each new persona's image is asked for with the workspace's scope (3h-S6), and each saved row names its own."""
    with _stores() as stores:
        _generate(WS, generate_avatars=True)
        saved = stores.personas(WS)
    assert [c.kwargs['workspace'] for c in stores.avatar.call_args_list] == [_scope(WS)] * len(NEW_NAMES)
    assert {name: saved[name].get('avatar_url') for name in NEW_NAMES} == dict.fromkeys(NEW_NAMES,
                                                                                      's3://b/avatars/x.jpeg')


def test_a_workspaces_avatar_step_asks_for_each_avatar_in_the_workspace_and_reports_it():
    """The avatar step runs in a workspace as for the deployment (the skip before 3h-S6 is gone): each persona's
    avatar is asked for in the workspace and the job reports the avatar step."""
    progress = MagicMock(name='progress')
    items = [('pe_1', {'name': 'Pat'}, {'persona_id': 'pe_1'}), ('pe_2', {'name': 'Sam'}, {'persona_id': 'pe_2'})]
    made = {'avatar_url': f's3://b/ws/{WS}/avatars/pe/x.jpeg', 'avatar_prompt': 'p'}
    with patch.object(P, '_avatar_for', return_value=made) as avatar_for:
        P._attach_avatars(PROJECT, items, progress, workspace=_scope(WS))
    assert sorted((c.args[1], c.kwargs['workspace']) for c in avatar_for.call_args_list) == [
        ('pe_1', _scope(WS)), ('pe_2', _scope(WS))]
    assert [item['avatar_url'] for _, _, item in items] == [made['avatar_url']] * 2
    progress.assert_called_once_with(85, 'generating_avatars')


# ── The workspace's project deleted while the model writes: not writable, though the deployment's twin is ─────────

@pytest.mark.parametrize('avatars', [True, False])
def test_a_workspace_project_deleted_during_the_model_calls_ends_not_writable_and_writes_no_persona(avatars):
    """The workspace's META goes during the model calls; the deployment's META of the same project id stays. With
    avatars the writable check refuses before them; without, the save does and the unsaved personas' avatars are
    swept: both are the workspace's, so the job ends in the project-gone outcome and no persona is written anywhere."""
    with _stores() as stores:
        deployment_before = stores.partition(None)

        def converse_then_delete_the_workspace_project(**kwargs: Any) -> Any:
            stores.projects.delete_item(Key={'pk': _pk(WS), 'sk': 'META'})
            return stores.model(**kwargs)

        with patch.object(P, 'converse_detailed', converse_then_delete_the_workspace_project):
            result = _generate(WS, generate_avatars=avatars)
        assert [name for name in NEW_NAMES if name in stores.personas(WS)] == []
        assert stores.partition(None) == deployment_before
    assert result == {'success': False,
                      'error': f'Persona generation failed: {persona_save.PROJECT_GONE_MESSAGE}'}
    assert stores.status.call_args.args[2] == 'failed'
    scope = {_scope(WS)}
    assert {name: stores.scopes().get(name) for name in ('writable', 'sweep')} == {
        'writable': scope if avatars else None, 'sweep': scope}
    assert stores.sweep.call_count == (1 if avatars else 2)


# ── The feedback boards' requests: the deployment's table, never read in a workspace ──────────────────────────────

def test_a_workspaces_generation_never_reads_the_boards_even_when_asked():
    """The route refuses the flag in a workspace (api/test/test_persona_research_routes_workspace.py); a job that
    carries it anyway is generated without the requests."""
    with _stores() as stores, board_requests(read=False) as loader:
        result = _generate(WS, include_feature_requests=True)
        saved = stores.personas(WS)
    loader.assert_not_called()
    assert 'FR:' not in '\n'.join(stores.model.prompts(PERSONA_STEP))
    assert (result['metadata']['feature_requests_used'], [row.get('input_feature_request_ids') for row in
                                                          saved.values()]) == (0, [None, None])


def test_the_deployments_generation_reads_the_boards_as_before():
    with _stores() as stores, board_requests(read=True) as loader:
        result = _generate(None, include_feature_requests=True)
    loader.assert_called_once()
    assert BOARD_REQUEST_LINE in '\n'.join(stores.model.prompts(PERSONA_STEP))
    assert result['metadata']['feature_requests_used'] == 1


# ── The grounding: the workspace's own company context, no memory ──────────────────────────────────────────────────

@pytest.mark.parametrize('ws', [WS, None])
def test_the_job_asks_for_its_scopes_grounding(ws, no_company_knowledge):
    with _stores():
        _generate(ws)
    assert no_company_knowledge.call_args.kwargs['workspace'] == _scope(ws)


@pytest.mark.parametrize('ws', [WS, None])
def test_the_persona_grounding_recalls_memories_for_the_deployment_only(ws, monkeypatch):
    """``persona_grounding`` hands its scope to the shared grounding, which recalls no memory in a workspace (the
    memory store has no workspace path yet, shared/grounding.py)."""
    retrieve = recorded_memory_recall(monkeypatch)
    with patch.object(persona_knowledge, 'shared_grounding', wraps=job_knowledge.shared_grounding) as grounding:
        persona_knowledge.persona_grounding({'custom_instructions': 'clinic staff'}, workspace=_scope(ws))
    assert (grounding.call_args.kwargs['workspace'], retrieve.called) == (_scope(ws), ws is None)
