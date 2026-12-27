"""shared/persona_delete.py: a persona's objects deleted before its row, its review threads marked after (8.00.00,
G117, TENETS.md D5).

Before 8.00.00 a persona's delete swept its avatars and revisions after the row, best effort, so an object the bucket
refused stayed for good, and its review threads were not marked. Here, against moto: what the persona's container
owns goes (every version), another project's and an unstamped object the row does not name stay; a refused object is
a ``ServiceError`` with nothing deleted; and the deleted persona's threads, the project's own or (a company persona)
every project's of the scope that has no persona of that id, carry ``author_deleted_at``.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import persona_delete
from shared.avatar import AVATAR_OWNER_METADATA_KEY
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.document_comments import comment_key, persona_author, thread_view, user_author
from shared.exceptions import ServiceError
from shared.persona_delete import AUTHOR_DELETED_AT, delete_persona_objects, mark_persona_threads
from shared.project_keys import (
    comment_series_item,
    deployment_series_item,
    persona_revision_key,
    project_pk,
    project_registry_key,
)
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

BUCKET = 'test-raw-persona-delete'
PROJECT = 'proj_a'
OTHER = 'proj_b'
PERSONA = 'persona_20261227T100000_ab12cd_0'
SERIES = 'ser_0123456789abcdef01234567'
SERIES_B = 'ser_fedcba9876543210fedcba98'
AT = '2026-12-27T10:00:00+00:00'
WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


class World:
    def __init__(self, table: Any, s3: Any) -> None:
        self.table, self.s3 = table, s3

    def put_avatar(self, key: str, owner: str | None, versions: int = 1) -> None:
        for n in range(versions):
            self.s3.put_object(Bucket=BUCKET, Key=key, Body=f'v{n}'.encode(),
                               Metadata={AVATAR_OWNER_METADATA_KEY: owner} if owner else {})

    def versions(self) -> set[str]:
        page = self.s3.list_object_versions(Bucket=BUCKET)
        return {entry['Key'] for entry in [*page.get('Versions', []), *page.get('DeleteMarkers', [])]}

    def put_persona(self, project: str, *, avatar: str | None = None, scope: WorkspaceScope | None = None) -> None:
        item = {'pk': project_pk(project, workspace=scope), 'sk': f'PERSONA#{PERSONA}', 'persona_id': PERSONA}
        if avatar:
            item['avatar_url'] = f's3://{BUCKET}/{avatar}'
        self.table.put_item(Item=item)

    def put_thread(self, project: str, series: str, comment: str, author: dict[str, str], *,
                   scope: WorkspaceScope | None = None, **extra: str) -> dict[str, str]:
        key = comment_key(project, series, comment, workspace=scope)
        self.table.put_item(Item={**key, 'comment_id': comment, 'project_id': project, 'series_id': series,
                                  'author': author, 'text': 'Too many steps', **extra})
        return key

    def list_series(self, project: str, series: str, *, scope: WorkspaceScope | None = None) -> None:
        if scope is None:
            self.table.put_item(Item=deployment_series_item(project, series, AT))
        else:
            self.table.put_item(Item=comment_series_item(project, series, AT, workspace=scope))
            self.table.put_item(Item={**project_registry_key(project, workspace=scope), 'created_at': AT})

    def row(self, key: dict[str, str]) -> dict[str, Any]:
        return self.table.get_item(Key=key, ConsistentRead=True)['Item']


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> Iterator[World]:
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)
    with mock_aws():
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        s3.put_bucket_versioning(Bucket=BUCKET, VersioningConfiguration={'Status': 'Enabled'})
        yield World(create_pk_sk_table('test-projects'), s3)


def _delete(world: World, project: str = PROJECT, scope: WorkspaceScope | None = None) -> int:
    return delete_persona_objects(world.table, project, PERSONA, s3=lambda: world.s3, workspace=scope)


class TestObjectsBeforeTheRow:
    def test_every_version_of_what_the_container_owns_goes_and_the_rest_stays(self, world):
        mine, named = f'avatars/{PERSONA}/one.jpeg', f'avatars/{PERSONA}/legacy.jpeg'
        theirs, unstamped = f'avatars/{PERSONA}/theirs.jpeg', f'avatars/{PERSONA}/unknown.jpeg'
        world.put_avatar(mine, PROJECT, versions=3)
        world.put_avatar(named, None)
        world.put_avatar(theirs, OTHER)
        world.put_avatar(unstamped, None)
        world.put_persona(PROJECT, avatar=named)

        assert _delete(world) == 2

        # (the row is the evidence the unstamped image it names was this project's, as delete_superseded_avatars
        # reads it; another project's stamp, or none on an image no row names, is kept)
        assert world.versions() == {theirs, unstamped}

    def test_its_saved_revisions_go_too(self, world):
        revision = persona_revision_key(PROJECT, PERSONA, 1, workspace=None)
        world.table.put_item(Item={**revision, 'persona': {'name': 'Budget Ben'}})

        _delete(world)

        assert world.table.get_item(Key=revision).get('Item') is None

    def test_a_workspaces_persona_deletes_under_its_own_prefix_only(self, world):
        ours, deployments = f'ws/{WS.ws}/avatars/{PERSONA}/one.jpeg', f'avatars/{PERSONA}/one.jpeg'
        world.put_avatar(ours, PROJECT)
        world.put_avatar(deployments, PROJECT)

        assert _delete(world, scope=WS) == 1

        assert world.versions() == {deployments}

    def test_without_a_bucket_no_object_is_read_and_the_revisions_still_go(self, world, monkeypatch):
        monkeypatch.delenv('RAW_DATA_BUCKET')
        revision = persona_revision_key(PROJECT, PERSONA, 1, workspace=None)
        world.table.put_item(Item=revision)
        factory = MagicMock()

        assert delete_persona_objects(world.table, PROJECT, PERSONA, s3=factory, workspace=None) == 0

        factory.assert_not_called()
        assert world.table.get_item(Key=revision).get('Item') is None


class TestARefusedObjectKeepsThePersona:
    def test_an_owner_the_bucket_refuses_to_read_stops_the_delete_before_any_object_goes(self, world):
        key = f'avatars/{PERSONA}/one.jpeg'
        world.put_avatar(key, PROJECT)
        refusing = MagicMock(wraps=world.s3)
        refusing.head_object.side_effect = ClientError({'Error': {'Code': '403', 'Message': 'Forbidden'}},
                                                        'HeadObject')
        revision = persona_revision_key(PROJECT, PERSONA, 1, workspace=None)
        world.table.put_item(Item=revision)

        with pytest.raises(ServiceError, match="persona's images"):
            delete_persona_objects(world.table, PROJECT, PERSONA, s3=lambda: refusing, workspace=None)

        assert world.versions() == {key}
        assert world.table.get_item(Key=revision).get('Item') is not None

    def test_a_version_the_bucket_refused_to_delete_stops_the_delete_before_the_revisions(self, world):
        world.put_avatar(f'avatars/{PERSONA}/one.jpeg', PROJECT)
        revision = persona_revision_key(PROJECT, PERSONA, 1, workspace=None)
        world.table.put_item(Item=revision)

        with patch.object(persona_delete, 'delete_every_version_of_keys', return_value=1), \
                pytest.raises(ServiceError, match="persona's images"):
            _delete(world)

        assert world.table.get_item(Key=revision).get('Item') is not None


def _persona(name: str = 'Budget Ben', persona: str = PERSONA) -> dict[str, str]:
    return persona_author(persona, name)


class TestThreadsMarkedAfterTheRow:
    def test_a_project_personas_threads_in_its_own_series_are_marked(self, world):
        world.list_series(PROJECT, SERIES)
        theirs = world.put_thread(PROJECT, SERIES, 'dc_1', _persona())
        someone = world.put_thread(PROJECT, SERIES, 'dc_2', user_author('sub-ada', 'Ada'))
        another = world.put_thread(PROJECT, SERIES, 'dc_3', _persona('Ops Omar', 'persona_other'))
        world.list_series(OTHER, SERIES_B)
        elsewhere = world.put_thread(OTHER, SERIES_B, 'dc_4', _persona())

        assert mark_persona_threads(world.table, PROJECT, PERSONA, deleted_at=AT, workspace=None) == 1

        assert world.row(theirs)[AUTHOR_DELETED_AT] == AT
        for kept in (someone, another, elsewhere):
            assert AUTHOR_DELETED_AT not in world.row(kept)

    def test_a_thread_marked_already_keeps_its_first_mark(self, world):
        world.list_series(PROJECT, SERIES)
        key = world.put_thread(PROJECT, SERIES, 'dc_1', _persona(), **{AUTHOR_DELETED_AT: '2026-12-01T00:00:00+00:00'})

        assert mark_persona_threads(world.table, PROJECT, PERSONA, deleted_at=AT, workspace=None) == 0

        assert world.row(key)[AUTHOR_DELETED_AT] == '2026-12-01T00:00:00+00:00'

    def test_a_company_persona_marks_every_project_of_the_scope_that_has_no_persona_of_that_id(self, world):
        """A company persona reviews a project with no personas of its own (shared/document_review.py
        ``reviewers``); a project holding a persona of the same id keeps its threads unmarked: they are its own."""
        world.list_series(PROJECT, SERIES)
        reviewed = world.put_thread(PROJECT, SERIES, 'dc_1', _persona())
        world.list_series(OTHER, SERIES_B)
        world.put_persona(OTHER)
        own = world.put_thread(OTHER, SERIES_B, 'dc_2', _persona())

        assert mark_persona_threads(world.table, COMPANY_PERSONAS_CONTAINER, PERSONA, deleted_at=AT,
                                    workspace=None) == 1

        assert world.row(reviewed)[AUTHOR_DELETED_AT] == AT
        assert AUTHOR_DELETED_AT not in world.row(own)

    def test_a_workspaces_company_persona_marks_its_own_projects_only(self, world):
        world.list_series(PROJECT, SERIES, scope=WS)
        inside = world.put_thread(PROJECT, SERIES, 'dc_1', _persona(), scope=WS)
        world.list_series(PROJECT, SERIES)
        deployments = world.put_thread(PROJECT, SERIES, 'dc_2', _persona())

        assert mark_persona_threads(world.table, COMPANY_PERSONAS_CONTAINER, PERSONA, deleted_at=AT,
                                    workspace=WS) == 1

        assert world.row(inside)[AUTHOR_DELETED_AT] == AT
        assert AUTHOR_DELETED_AT not in world.row(deployments)

    def test_a_marked_thread_shows_its_mark(self, world):
        world.list_series(PROJECT, SERIES)
        key = world.put_thread(PROJECT, SERIES, 'dc_1', _persona())
        mark_persona_threads(world.table, PROJECT, PERSONA, deleted_at=AT, workspace=None)

        assert thread_view(world.row(key), team=True)[AUTHOR_DELETED_AT] == AT

    def test_a_failure_is_logged_never_raised(self):
        table = MagicMock()
        table.query.side_effect = RuntimeError('throttled')
        with patch.object(persona_delete, 'logger') as log:
            assert mark_persona_threads(table, PROJECT, PERSONA, deleted_at=AT, workspace=None) == 0
        log.warning.assert_called_once()
        assert log.warning.call_args.kwargs['extra']['error_type'] == 'RuntimeError'
