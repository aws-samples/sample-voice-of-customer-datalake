"""The persona import runs in its job's workspace (3h-S8, part 5).

A workspace's import (its event's ``workspace_id``, api/projects_handler.py ``_job_event``) writes the persona in that
workspace's project (its keys and its listing, the project's persona count), and records the job's progress and
outcome on that workspace's job row. Its persona's avatar is made in the workspace (3h-S6: api/projects.py
``generate_persona_avatar`` hands the image generator its scope, so the image is under ``ws/{ws}/avatars/``,
api/test/test_workspace_avatar_skip.py) and the persona row names it. Without a workspace every call names the
deployment, as before.

The stores are patched on the handler module and in shared/jobs.py (each call's ``workspace`` is what is pinned); the
last case patches only the inner generator, so the scope is checked through the importer's real wrapper.
"""
from __future__ import annotations

import json
import sys
from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from typing import Any, ClassVar, Final
from unittest.mock import MagicMock, patch

import pytest

from jobs.persona_importer import handler as H
from jobs.test.workspace_stores import JOB, PROJECT, WS, JobStores
from jobs.test.workspace_stores import project_partition as _pk
from jobs.test.workspace_stores import scope_of as _scope
from shared.test.deployment_tables import empty_deployment_tables  # noqa: F401 - a fixture, by its name
from shared.ws_repo import WorkspaceScope

pytestmark = pytest.mark.usefixtures('empty_deployment_tables')

CONFIG: Final = {'input_type': 'text', 'content': 'Pat, a night-shift nurse who hates slow refunds', 'media_type': ''}
PERSONA: Final = {'name': 'Pat', 'tagline': 'Nurse', 'confidence': 'high'}


@dataclass
class Stores(JobStores):
    """The import's store calls, recorded."""

    SCOPED: ClassVar[tuple[str, ...]] = ('avatar', 'write')

    model: MagicMock = field(default_factory=lambda: MagicMock(return_value={
        'output': {'message': {'content': [{'text': json.dumps(PERSONA)}]}}}))
    avatar: MagicMock = field(default_factory=lambda: MagicMock(return_value={'avatar_url': 's3://b/k.jpeg',
                                                                              'avatar_prompt': 'p'}))
    write: MagicMock = field(default_factory=MagicMock)


@contextmanager
def _stores(*, inner_avatar: bool = False) -> Generator[Stores, None, None]:
    """The stores patched; ``inner_avatar``: the importer keeps its real ``generate_persona_avatar`` (api/projects.py)
    and only the generator behind it, ``_generate_persona_avatar``, is ``stores.avatar``."""
    stores = Stores()
    patched: dict[str, Any] = {'get_dynamodb_resource': MagicMock(), 'converse_blocks': stores.model,
                               'get_bedrock_client': MagicMock(), 'put_project_item_and_increment': stores.write}
    if not inner_avatar:
        patched['generate_persona_avatar'] = stores.avatar
    with ExitStack() as stack:
        for name, mock in patched.items():
            stack.enter_context(patch.object(H, name, mock))
        if inner_avatar:
            wrapper_module = sys.modules[H.generate_persona_avatar.__module__]
            stack.enter_context(patch.object(wrapper_module, '_generate_persona_avatar', stores.avatar))
        stack.enter_context(patch('shared.jobs.update_job_status', stores.status))
        stack.enter_context(patch('shared.jobs.notify_project_job', stores.notice))
        yield stores


def _import(ws: str | None) -> dict:
    event = {'project_id': PROJECT, 'job_id': JOB, 'import_config': dict(CONFIG)}
    if ws is not None:
        event['workspace_id'] = ws
    return H.handle_job(event)


@pytest.mark.parametrize('ws', [WS, None])
def test_an_import_writes_its_persona_and_its_job_row_in_its_scope(ws):
    with _stores() as stores:
        result = _import(ws)
    assert result['success'] is True
    scope = {_scope(ws)}
    assert stores.scopes() == {'avatar': scope, 'write': scope, 'status': scope, 'notice': scope}
    _table, project_id, item, counter = stores.write.call_args.args
    assert (project_id, counter, item['pk'], item['gsi1pk'], item['name']) == (
        PROJECT, 'persona_count', _pk(ws), f'{_pk(ws)}#PERSONAS', 'Pat')
    assert stores.status.call_args.args[2] == 'completed'


def test_a_workspaces_import_is_never_refused_before_it_runs():
    """The importer names its work per workspace (``job_handler``'s ``per_workspace``): the model is called and the
    job row is never marked failed."""
    with _stores() as stores:
        _import(WS)
    stores.model.assert_called_once()
    assert 'failed' not in [c.args[2] for c in stores.status.call_args_list]


def test_the_avatar_is_asked_for_in_the_workspace_with_its_project():
    with _stores() as stores:
        _import(WS)
    [call] = stores.avatar.call_args_list
    assert (call.kwargs['project_id'], call.kwargs['workspace'], call.args[0]['pk']) == (
        PROJECT, WorkspaceScope(WS), _pk(WS))


def test_a_workspaces_import_makes_its_avatar_in_the_workspace_through_the_real_wrapper():
    """Only the generator behind api/projects.py's wrapper is patched: in a workspace it is called once with the
    workspace's scope (3h-S6), and the persona row written names the avatar it made."""
    with _stores(inner_avatar=True) as stores:
        result = _import(WS)
    assert result['success'] is True
    [call] = stores.avatar.call_args_list
    assert call.kwargs['workspace'] == WorkspaceScope(WS)
    _table, _project_id, item, _counter = stores.write.call_args.args
    assert (item['pk'], item.get('avatar_url'), item.get('avatar_prompt')) == (_pk(WS), 's3://b/k.jpeg', 'p')
