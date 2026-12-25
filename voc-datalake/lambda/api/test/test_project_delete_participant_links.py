"""A project's delete takes its links to lists and people in voc-participants (7.558.00, TENETS.md D5).

Before 7.558.00 ``delete_project`` never touched voc-participants: a deleted project's ``PROJECT#{id}`` / ``LIST#…``
and ``PERSON#…`` rows stayed, and each linked list and person kept the project in its ``project_ids``. Now the delete
removes both, in the deployment and in a workspace (``WS#{ws}#PROJECT#{id}``), after its review links and before the
``deleted`` tombstone, so a delete stopped there is finished by its retry. The lists and people stay. Its object and
voc-jobs sweeps are stubbed (test_project_delete_lifecycle_moto.py proves those).
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

import projects
from shared.exceptions import ConfigurationError
from shared.indexes import PARTICIPANTS_LISTING_INDEX
from shared.participants_keys import list_key, person_key
from shared.participants_lists import link, project_links
from shared.project_writes import PROJECT_DELETION_ATTRIBUTE, project_meta_key
from shared.test.moto_tables import create_pk_sk_table, create_table_with_gsi1
from shared.ws_repo import WorkspaceScope

WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
LIST_ID = 'lst_0123456789abcdef'
PERSON_ID = 'per_0123456789abcdef'


class World:
    def __init__(self, projects_table: Any, participants: Any) -> None:
        self.projects = projects_table
        self.participants = participants

    def seed(self, scope: WorkspaceScope | None) -> None:
        """Projects ``p1`` and ``p2``; a list linked to both, a person linked to ``p1``."""
        for project_id in ('p1', 'p2'):
            self.projects.put_item(Item={**project_meta_key(project_id, workspace=scope), 'project_id': project_id,
                                         'status': 'active'})
        self.participants.put_item(Item={**list_key(LIST_ID, workspace=scope), 'list_id': LIST_ID})
        self.participants.put_item(Item={**person_key(PERSON_ID, workspace=scope), 'person_id': PERSON_ID})
        link(self.participants, 'p1', 'LIST', LIST_ID, 'sub-ada', workspace=scope)
        link(self.participants, 'p1', 'PERSON', PERSON_ID, 'sub-ada', workspace=scope)
        link(self.participants, 'p2', 'LIST', LIST_ID, 'sub-ada', workspace=scope)

    def projects_of(self, key: dict[str, str]) -> set[str]:
        return set(self.participants.get_item(Key=key, ConsistentRead=True)['Item'].get('project_ids') or ())

    def status(self, project_id: str, scope: WorkspaceScope | None) -> str | None:
        return self.projects.get_item(Key=project_meta_key(project_id, workspace=scope),
                                      ConsistentRead=True)['Item'].get('status')


@pytest.fixture
def world() -> Iterator[World]:
    with mock_aws():
        resource = boto3.resource('dynamodb', region_name='us-east-1')
        found = World(create_pk_sk_table('projects'),
                      create_table_with_gsi1(resource, 'participants', PARTICIPANTS_LISTING_INDEX))
        with patch.object(projects, 'projects_table', found.projects), \
                patch.object(projects, 'get_participants_table', return_value=found.participants), \
                patch.object(projects, '_sweep_project_objects'), patch.object(projects, '_delete_project_job_rows'):
            yield found


def _delete(scope: WorkspaceScope | None, project_id: str = 'p1') -> dict:
    return projects.delete_project(project_id, workspace=scope, actor={'sub': 'owner-sub', 'kind': 'user'})


@pytest.mark.parametrize('scope', [None, WS], ids=['deployment', 'workspace'])
def test_a_projects_delete_takes_its_links_and_its_lists_and_people_forget_it(world, scope):
    world.seed(scope)

    assert _delete(scope) == {'success': True}

    assert world.status('p1', scope) == 'deleted'
    assert project_links(world.participants, 'p1', workspace=scope) == ([], [])
    assert project_links(world.participants, 'p2', workspace=scope) == ([LIST_ID], [])
    assert world.projects_of(list_key(LIST_ID, workspace=scope)) == {'p2'}
    assert world.projects_of(person_key(PERSON_ID, workspace=scope)) == set()


def test_a_workspaces_delete_leaves_the_deployments_links_with_the_same_ids(world):
    world.seed(None)
    world.seed(WS)

    _delete(WS)

    assert project_links(world.participants, 'p1', workspace=None) == ([LIST_ID], [PERSON_ID])
    assert world.projects_of(list_key(LIST_ID, workspace=None)) == {'p1', 'p2'}


def test_a_delete_stopped_at_its_links_stays_deleting_and_its_retry_finishes_them(world):
    world.seed(None)
    with patch.object(projects, 'delete_project_links', side_effect=RuntimeError('stopped')), \
            pytest.raises(RuntimeError, match='stopped'):
        _delete(None)
    assert world.status('p1', None) != 'deleted'
    assert project_links(world.participants, 'p1', workspace=None) == ([LIST_ID], [PERSON_ID])

    assert _delete(None) == {'success': True}

    assert project_links(world.participants, 'p1', workspace=None) == ([], [])
    assert world.status('p1', None) == 'deleted'


def test_without_the_participants_table_the_delete_refuses_before_its_fence(world):
    """Fail-closed: a delete that could not remove the links deletes nothing (it is never reopened once
    ``deleted``), so the project stays as it was, and a retry once it is configured finishes it."""
    world.seed(None)
    with patch.object(projects, 'get_participants_table', return_value=None), \
            pytest.raises(ConfigurationError, match='Participants'):
        _delete(None)
    meta = world.projects.get_item(Key=project_meta_key('p1', workspace=None), ConsistentRead=True)['Item']
    assert (meta['status'], PROJECT_DELETION_ATTRIBUTE in meta) == ('active', False)
    assert project_links(world.participants, 'p1', workspace=None) == ([LIST_ID], [PERSON_ID])
