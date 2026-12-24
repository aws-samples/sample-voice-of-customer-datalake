"""The suite's one botocore data loader (voc-datalake/suite_botocore.py, installed by the root conftest)."""
import boto3
import botocore.session
from moto import mock_aws


def test_two_sessions_on_the_same_data_path_share_one_loader():
    # moto's mock_aws() resets boto3's default session on each start, so each mocked world makes a session like these.
    first = botocore.session.Session().get_component('data_loader')
    second = botocore.session.Session().get_component('data_loader')
    assert first is second


def test_a_session_on_another_data_path_gets_a_loader_of_its_own(tmp_path):
    default = botocore.session.Session().get_component('data_loader')
    elsewhere = botocore.session.Session()
    elsewhere.set_config_variable('data_path', str(tmp_path))
    loader = elsewhere.get_component('data_loader')
    assert loader is not default
    assert str(tmp_path) in loader.search_paths


def test_a_shared_loader_still_builds_working_clients():
    with mock_aws():
        s3 = boto3.client('s3', region_name='us-east-1')
        s3.create_bucket(Bucket='loader-bucket')
        s3.put_object(Bucket='loader-bucket', Key='k', Body=b'shared')
        assert s3.get_object(Bucket='loader-bucket', Key='k')['Body'].read() == b'shared'
