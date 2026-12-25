"""moto_state.py: a world's tables and buckets kept once and put back, a copy each time."""
import boto3
from moto import mock_aws
from moto_state import REGION, capture, restore

BUCKET = 'state-bucket'


def _seed() -> None:
    table = boto3.resource('dynamodb', region_name=REGION).create_table(
        TableName='t', KeySchema=[{'AttributeName': 'pk', 'KeyType': 'HASH'}],
        AttributeDefinitions=[{'AttributeName': 'pk', 'AttributeType': 'S'}], BillingMode='PAY_PER_REQUEST')
    table.put_item(Item={'pk': 'seeded', 'v': 'one'})
    s3 = boto3.client('s3', region_name=REGION)
    s3.create_bucket(Bucket=BUCKET)
    s3.put_object(Bucket=BUCKET, Key='seeded.txt', Body=b'seeded bytes')


def _captured():
    with mock_aws():
        _seed()
        return capture()


def _row_keys() -> list[str]:
    items = boto3.resource('dynamodb', region_name=REGION).Table('t').scan().get('Items', [])
    return sorted(str(item.get('pk')) for item in items)


def _object_keys() -> list[str]:
    listed = boto3.client('s3', region_name=REGION).list_objects_v2(Bucket=BUCKET).get('Contents', [])
    return [str(obj.get('Key')) for obj in listed]


def _body(key: str) -> bytes:
    return boto3.client('s3', region_name=REGION).get_object(Bucket=BUCKET, Key=key)['Body'].read()


def test_a_restored_world_holds_the_seeded_rows_and_objects_with_their_bytes():
    state = _captured()
    with mock_aws():
        restore(state)
        table = boto3.resource('dynamodb', region_name=REGION).Table('t')
        assert table.get_item(Key={'pk': 'seeded'}).get('Item') == {'pk': 'seeded', 'v': 'one'}
        assert _body('seeded.txt') == b'seeded bytes'


def test_writes_in_one_restored_world_never_reach_the_next():
    state = _captured()
    with mock_aws():
        restore(state)
        table = boto3.resource('dynamodb', region_name=REGION).Table('t')
        table.put_item(Item={'pk': 'written'})
        table.delete_item(Key={'pk': 'seeded'})
        s3 = boto3.client('s3', region_name=REGION)
        s3.put_object(Bucket=BUCKET, Key='written.txt', Body=b'x')
        s3.put_object(Bucket=BUCKET, Key='seeded.txt', Body=b'overwritten')
    with mock_aws():
        restore(state)
        assert _row_keys() == ['seeded']
        assert _object_keys() == ['seeded.txt']
        assert _body('seeded.txt') == b'seeded bytes'


def test_a_capture_is_not_changed_by_later_writes_in_its_own_world():
    with mock_aws():
        _seed()
        state = capture()
        boto3.resource('dynamodb', region_name=REGION).Table('t').put_item(Item={'pk': 'after'})
    with mock_aws():
        restore(state)
        assert _row_keys() == ['seeded']


def test_a_restore_replaces_what_the_world_already_held():
    state = _captured()
    with mock_aws():
        boto3.client('s3', region_name=REGION).create_bucket(Bucket='other-bucket')
        restore(state)
        buckets = boto3.client('s3', region_name=REGION).list_buckets().get('Buckets', [])
        assert [bucket.get('Name') for bucket in buckets] == [BUCKET]
