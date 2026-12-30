"""``scripts/projects/backfill_avatar_thumbnails.py`` (8.00.00): a persona avatar made before 8.00.00 (its row names the
1536 px original) gets the generator's 256 px thumbnail beside the original, with the original's owner stamp, and its
row is pointed at it only while it still names that original. Dry by default, idempotent, never touching the original.
Against moto (S3 metadata, conditional writes) and real Pillow images; the script is loaded by path."""
from argparse import Namespace
from collections.abc import Iterator
from io import BytesIO
from typing import Any, Final
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

from shared.avatar import AVATAR_CACHE_CONTROL, AVATAR_OWNER_METADATA_KEY
from shared.avatar_thumbnail import THUMBNAIL_PIXELS, make_thumbnail, thumbnail_key
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_script, scoped_script
from shared.ws_repo import WorkspaceScope

PIL = pytest.importorskip('PIL.Image')

BUCKET: Final = 'test-avatar-backfill'
WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER_WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'


def _jpeg(size: int = 1536, colour: tuple[int, int, int] = (200, 80, 40)) -> bytes:
    out = BytesIO()
    PIL.new('RGB', (size, size), colour).save(out, format='JPEG', quality=90)
    return out.getvalue()


ORIGINAL: Final = _jpeg()
#: The originals made before 8.00.00 (row, key, owner stamp), each a candidate.
CANDIDATES: Final = [
    ('PROJECT#p1', 'PERSONA#pe1', 'avatars/pe1/aaa.jpeg', 'p1'),
    ('PROJECT#company_personas', 'PERSONA#cp1', 'avatars/cp1/bbb.jpeg', 'company_personas'),
    (f'WS#{WS}#PROJECT#p2', 'PERSONA#pe2', f'ws/{WS}/avatars/pe2/ccc.jpeg', 'p2'),
    (f'WS#{WS}#PROJECT#company_personas', 'PERSONA#cp2', f'ws/{WS}/avatars/cp2/ddd.jpeg', 'company_personas'),
    (f'WS#{OTHER_WS}#PROJECT#p3', 'PERSONA#pe3', f'ws/{OTHER_WS}/avatars/pe3/eee.jpeg', 'p3'),
]
#: Rows a run leaves as they are (each with the reason the summary gives), and rows it never takes.
LEFT: Final = [
    ({'pk': 'PROJECT#p1', 'sk': 'PERSONA#done', 'avatar_url': f's3://{BUCKET}/avatars/done/fff.thumb.webp'}, None),
    ({'pk': 'PROJECT#p1', 'sk': 'PERSONA#link', 'avatar_url': 'https://example.com/a.png'}, None),
    ({'pk': 'PROJECT#p1', 'sk': 'PERSONA#cross', 'avatar_url': f's3://{BUCKET}/ws/{WS}/avatars/cross/x.jpeg'}, None),
    ({'pk': 'PROJECT#p1', 'sk': 'PERSONA#flat', 'avatar_url': f's3://{BUCKET}/avatars/flat.png'}, None),
    ({'pk': 'PROJECT#p1', 'sk': 'PERSONA#plain', 'avatar_url': f's3://{BUCKET}/avatars/plain/ggg.jpeg'}, ''),
    ({'pk': 'PROJECT#p1', 'sk': 'PERSONA#foreign', 'avatar_url': f's3://{BUCKET}/avatars/foreign/hhh.jpeg'}, 'p9'),
    ({'pk': 'PROJECT#p1', 'sk': 'PERSONA#gone', 'avatar_url': f's3://{BUCKET}/avatars/gone/iii.jpeg'}, None),
]
NEVER: Final = [
    {'pk': 'PROJECT#p1', 'sk': 'PERSONA#none', 'name': 'No avatar'},
    {'pk': 'PROJECT#p1', 'sk': 'META', 'avatar_url': f's3://{BUCKET}/avatars/pe1/aaa.jpeg'},
    {'pk': 'PROJECT#p1#DOCUMENTS', 'sk': 'PERSONA#pe1', 'avatar_url': f's3://{BUCKET}/avatars/pe1/aaa.jpeg'},
]
LEFT_TEXT: Final = ('left: 1 already naming a thumbnail; 2 naming an avatar outside its scope or bucket; '
                    '1 on a legacy flat key; 2 with its original gone or without an owner stamp; '
                    '1 with an original stamped for another container')


@pytest.fixture(scope='module')
def script():
    yield from scoped_script('backfill_avatar_thumbnails', repo_script('projects', 'backfill_avatar_thumbnails.py'))


@pytest.fixture
def world() -> Iterator[tuple[Any, Any]]:
    with mock_aws():
        table = create_pk_sk_table('test-projects')
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket=BUCKET)
        for pk, sk, key, owner in CANDIDATES:
            table.put_item(Item={'pk': pk, 'sk': sk, 'name': sk, 'avatar_url': f's3://{BUCKET}/{key}'})
            s3.put_object(Bucket=BUCKET, Key=key, Body=ORIGINAL, ContentType='image/jpeg',
                          Metadata={AVATAR_OWNER_METADATA_KEY: owner})
        for row, owner in LEFT:
            table.put_item(Item=row)
            if owner is not None:
                key = row['avatar_url'].removeprefix(f's3://{BUCKET}/')
                s3.put_object(Bucket=BUCKET, Key=key, Body=ORIGINAL,
                              Metadata={AVATAR_OWNER_METADATA_KEY: owner} if owner else {})
        for row in NEVER:
            table.put_item(Item=row)
        yield table, s3


def _rows(table: Any) -> dict[tuple[str, str], dict]:
    return {(row['pk'], row['sk']): row for row in table.scan()['Items']}


def _objects(s3: Any) -> dict[str, bytes]:
    keys = [entry['Key'] for entry in s3.list_objects_v2(Bucket=BUCKET).get('Contents', [])]
    return {key: s3.get_object(Bucket=BUCKET, Key=key)['Body'].read() for key in keys}


def _args(*, apply: bool, workspace: str | None = None) -> Namespace:
    return Namespace(apply=apply, operator='ops-role' if apply else None,
                     workspace=WorkspaceScope(workspace) if workspace else None)


def _thumb(key: str) -> str:
    thumbnail = make_thumbnail(ORIGINAL)
    assert thumbnail is not None
    return thumbnail_key(key, thumbnail.image_format)


def test_the_dry_run_counts_and_writes_nothing(script, world):
    table, s3 = world
    rows, objects = _rows(table), _objects(s3)
    text = script.run(table, s3, BUCKET, _args(apply=False))
    assert text == f'12 personas with an avatar; 5 without a thumbnail; {LEFT_TEXT}; dry run, nothing written'
    assert _rows(table) == rows
    assert _objects(s3) == objects


def test_apply_makes_exactly_the_missing_thumbnails_beside_their_originals(script, world):
    table, s3 = world
    rows, objects = _rows(table), _objects(s3)
    text = script.run(table, s3, BUCKET, _args(apply=True))
    assert text.endswith('5 pointed at their thumbnail (0 stored by an earlier run), 0 changed meanwhile (left), '
                         '0 without a thumbnail (original gone or unreadable as an image); run by ops-role')
    after_rows, after_objects = _rows(table), _objects(s3)
    made = {_thumb(key) for _, _, key, _ in CANDIDATES}
    assert set(after_objects) == set(objects) | made
    for key, body in objects.items():
        assert after_objects[key] == body  # every original, and every other object, byte for byte
    for pk, sk, key, owner in CANDIDATES:
        small = _thumb(key)
        assert after_rows[(pk, sk)] == {**rows[(pk, sk)], 'avatar_url': f's3://{BUCKET}/{small}'}
        head = s3.head_object(Bucket=BUCKET, Key=small)
        assert head['Metadata'] == {AVATAR_OWNER_METADATA_KEY: owner}
        assert head['CacheControl'] == AVATAR_CACHE_CONTROL
        assert head['ContentType'] == f'image/{small.rsplit(".", 1)[-1]}'
        with PIL.open(BytesIO(after_objects[small])) as image:
            assert max(image.size) == THUMBNAIL_PIXELS
    for key in set(rows) - {(pk, sk) for pk, sk, _, _ in CANDIDATES}:
        assert after_rows[key] == rows[key]


def test_a_second_run_does_nothing(script, world):
    table, s3 = world
    script.run(table, s3, BUCKET, _args(apply=True))
    rows, objects = _rows(table), _objects(s3)
    with patch.object(s3, 'put_object', side_effect=AssertionError('no write')):
        text = script.run(table, s3, BUCKET, _args(apply=True))
    assert text.startswith('12 personas with an avatar; 0 without a thumbnail; left: 6 already naming a thumbnail;')
    assert '0 pointed at their thumbnail' in text
    assert _rows(table) == rows
    assert _objects(s3) == objects


def test_a_row_whose_avatar_changed_meanwhile_is_left(script, world):
    table, s3 = world
    found = script.find(table, s3, BUCKET)
    new = f's3://{BUCKET}/avatars/pe1/zzz.thumb.webp'
    table.update_item(Key={'pk': 'PROJECT#p1', 'sk': 'PERSONA#pe1'}, UpdateExpression='SET avatar_url = :u',
                      ExpressionAttributeValues={':u': new})
    script.backfill_thumbnails(table, s3, BUCKET, found)
    assert (found.pointed, found.changed) == (4, 1)
    assert _rows(table)[('PROJECT#p1', 'PERSONA#pe1')]['avatar_url'] == new
    assert s3.get_object(Bucket=BUCKET, Key='avatars/pe1/aaa.jpeg')['Body'].read() == ORIGINAL


def test_an_interrupted_run_reuses_the_thumbnail_it_stored(script, world):
    table, s3 = world
    found = script.find(table, s3, BUCKET)
    with patch.object(script, '_point', return_value=False):  # stored, then stopped before the row was written
        script.backfill_thumbnails(table, s3, BUCKET, found)
    with patch.object(s3, 'put_object', side_effect=AssertionError('no write')):
        text = script.run(table, s3, BUCKET, _args(apply=True))
    assert '5 pointed at their thumbnail (5 stored by an earlier run)' in text


def test_one_workspace_only(script, world):
    table, s3 = world
    text = script.run(table, s3, BUCKET, _args(apply=True, workspace=WS))
    assert text.startswith('2 personas with an avatar; 2 without a thumbnail; left: none;')
    rows = _rows(table)
    assert rows[(f'WS#{OTHER_WS}#PROJECT#p3', 'PERSONA#pe3')]['avatar_url'].endswith('/eee.jpeg')
    assert rows[('PROJECT#p1', 'PERSONA#pe1')]['avatar_url'].endswith('/aaa.jpeg')


def test_apply_needs_an_operator_id_and_workspace_a_workspace_id(script):
    with pytest.raises(SystemExit):
        script.main(['--apply', '--operator', 'ada@example.com', '--projects-table', 't', '--bucket', 'b'])
    with pytest.raises(SystemExit):
        script.main(['--workspace', 'not-a-workspace', '--projects-table', 't', '--bucket', 'b'])
