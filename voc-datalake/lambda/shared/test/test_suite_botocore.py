"""The suite's one botocore data loader and moto's stubber (voc-datalake/suite_botocore.py, via the root conftest)."""
import subprocess
import sys
from pathlib import Path

import boto3
import botocore.session
from moto import mock_aws

SUITE_ROOT = Path(__file__).resolve().parents[3]
# A fresh interpreter: imports a client-building module's way (boto3 first, moto never named), then asks whether the
# session it made carries moto's stubber.
_FIRST_SESSION_PROBE = """
import sys
sys.path.insert(0, {root!r})
import suite_botocore
{stub}
import boto3
client = boto3.client('s3', region_name='us-east-1')
models = sys.modules.get('moto.core.models')
stubber = getattr(models, 'botocore_stubber', None)
emitter = client.meta.events._emitter
handlers = [] if stubber is None else list(emitter._handlers.prefix_search('before-send.s3.PutObject'))
print(stubber is not None and stubber in handlers)
"""


def _first_session_is_stubbed(*, stub: bool) -> str:
    """'True' when the probe's first client carries moto's stubber (read from botocore's private handler registry, as
    moto's own ``patch_client`` does: botocore lists no handlers publicly)."""
    code = _FIRST_SESSION_PROBE.format(root=str(SUITE_ROOT),
                                       stub='suite_botocore.stub_sessions_with_moto()' if stub else '')
    done = subprocess.run(  # noqa: S603 (this interpreter, on a fixed script)
        [sys.executable, '-c', code], check=True, capture_output=True, text=True, cwd=SUITE_ROOT)
    return done.stdout.strip()


def test_a_session_made_before_any_test_imports_moto_carries_moto_stubber():
    # The aggregator, the processor and most API handlers build a client at import; collected before any module that
    # imports moto, that session had no stubber and its calls inside mock_aws() reached real AWS.
    assert _first_session_is_stubbed(stub=True) == 'True'
    assert _first_session_is_stubbed(stub=False) == 'False'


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
