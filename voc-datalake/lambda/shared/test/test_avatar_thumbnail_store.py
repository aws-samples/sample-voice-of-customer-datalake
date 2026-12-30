"""Where the avatars' thumbnails are stored and kept (8.00.00, shared/avatar.py with shared/avatar_thumbnail.py).

moto S3 (real metadata and listing): the generated avatar's original and its 256 px copy sit under the persona's
prefix with the same owner stamp, the row names the copy (the original is never overwritten), a failed or missing
thumbnail leaves the row naming the original as before, and a regeneration's sweep keeps the new image's original and
thumbnail while removing the old pair. Workspace and project deletes list that prefix, so they take both."""
from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import boto3
import pytest
from moto import mock_aws

from shared import avatar
from shared.avatar import AVATAR_OWNER_METADATA_KEY, avatar_object_key, delete_superseded_avatars, persona_avatar_keys
from shared.avatar_thumbnail import Thumbnail, thumbnail_key
from shared.ws_repo import WorkspaceScope

BUCKET = 'test-thumb-avatars'
PROJECT = 'proj-a'
PERSONA = 'persona_1'
WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
THUMB = Thumbnail(b'small', 'webp')


@pytest.fixture
def s3() -> Iterator[object]:
    with mock_aws():
        client = boto3.client('s3', region_name='us-east-1')
        client.create_bucket(Bucket=BUCKET)
        with patch('shared.aws.get_s3_client', return_value=client):
            yield client


def _store(image: bytes = b'original-bytes') -> str:
    return avatar._store_avatar_image(image, 'jpeg', PERSONA, BUCKET, PROJECT, workspace=WS)


def _keys(s3) -> set[str]:
    return {entry['Key'] for entry in s3.list_objects_v2(Bucket=BUCKET).get('Contents', [])}


def test_the_row_names_the_thumbnail_and_both_objects_carry_the_owner(s3):
    with patch.object(avatar, 'make_thumbnail', return_value=THUMB):
        uri = _store()

    original = avatar_object_key(PERSONA, b'original-bytes', 'jpeg', workspace=WS)
    small = thumbnail_key(original, 'webp')
    assert uri == f's3://{BUCKET}/{small}'
    assert _keys(s3) == {original, small}
    head = s3.head_object(Bucket=BUCKET, Key=small)
    assert head['ContentType'] == 'image/webp'
    assert head['Metadata'] == {AVATAR_OWNER_METADATA_KEY: PROJECT}
    assert head['CacheControl'] == avatar.AVATAR_CACHE_CONTROL
    assert s3.get_object(Bucket=BUCKET, Key=original)['Body'].read() == b'original-bytes'
    assert set(persona_avatar_keys(s3, BUCKET, PERSONA, workspace=WS)) == {original, small}


def test_without_a_thumbnail_the_row_names_the_original(s3):
    with patch.object(avatar, 'make_thumbnail', return_value=None):
        uri = _store()
    original = avatar_object_key(PERSONA, b'original-bytes', 'jpeg', workspace=WS)
    assert uri == f's3://{BUCKET}/{original}'
    assert _keys(s3) == {original}


def test_a_failed_thumbnail_upload_keeps_the_original_and_names_it():
    client = MagicMock()
    client.put_object.side_effect = [{}, RuntimeError('slow down')]
    with patch('shared.aws.get_s3_client', return_value=client), \
            patch.object(avatar, 'make_thumbnail', return_value=THUMB):
        uri = _store()
    original = avatar_object_key(PERSONA, b'original-bytes', 'jpeg', workspace=WS)
    assert uri == f's3://{BUCKET}/{original}'
    assert client.put_object.call_count == 2


def test_a_regeneration_keeps_the_new_pair_and_removes_the_old_one(s3):
    with patch.object(avatar, 'make_thumbnail', return_value=THUMB):
        old = _store(b'first').removeprefix(f's3://{BUCKET}/')
        new = _store(b'second').removeprefix(f's3://{BUCKET}/')

    delete_superseded_avatars(s3, BUCKET, PERSONA, keep=new, project_id=PROJECT, previous_key=old, workspace=WS)

    assert _keys(s3) == {new, avatar_object_key(PERSONA, b'second', 'jpeg', workspace=WS)}
