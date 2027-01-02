"""An uploaded design reference is read once its file lands (8.00.00 live run: an uploaded screenshot stayed "pending"
for minutes, because nothing started its read until ``…/refresh`` was called by hand).

``POST …/references/{id}/refresh`` is an upload's upload-complete call (the web app makes it after the PUT, any API
client the same, tenet 4): it checks the file is in the bucket (one HEAD), then starts the read; a file that is not
there is a 409 ``not_uploaded`` with the reference marked failed and its reason, never left "Reading…", and no worker
started. Against a moto table and bucket."""
from collections.abc import Iterator
from typing import Any, NamedTuple
from unittest.mock import MagicMock, patch

import boto3
import pytest
from botocore.exceptions import ClientError
from settings_fixtures import settings_aggregates, settings_route

import settings_handler
from shared import design_references
from shared.ws_repo import WorkspaceScope

ADMIN = {'sub': 'admin-sub', 'cognito:username': 'alice', 'cognito:groups': 'admins'}
SCREENSHOT = {'kind': 'screenshot', 'title': 'Home', 'content_type': 'image/png', 'size_bytes': 3}
REFERENCES = '/settings/design-system/references'


class Doubles(NamedTuple):
    """The moto raw bucket's client the handler signs and HEADs with, and its async invoke (the read's start)."""

    s3: Any
    invoke: MagicMock


@pytest.fixture
def aggregates() -> Iterator[Any]:
    """The moto voc-aggregates the handler reads (and, inside it, the moto bucket below)."""
    yield from settings_aggregates()


@pytest.fixture
def doubles(aggregates: Any) -> Iterator[Doubles]:  # noqa: ARG001 - the moto table and its mock_aws, by its name
    bucket = boto3.client('s3', region_name='us-east-1')
    bucket.create_bucket(Bucket=settings_handler.RAW_DATA_BUCKET)
    with patch.object(settings_handler, 'get_s3_client', return_value=bucket), \
            patch.object(settings_handler, 'invoke_lambda_async') as started, \
            patch.dict('os.environ', {'AWS_LAMBDA_FUNCTION_NAME': 'voc-settings-api'}):
        yield Doubles(bucket, started)


def _call(api_gateway_event, lambda_context, method: str, path: str, body: dict | None = None):
    return settings_route(path, ADMIN)(api_gateway_event, lambda_context, method, body)


def _created(api_gateway_event, lambda_context) -> dict:
    response, body = _call(api_gateway_event, lambda_context, 'POST', REFERENCES, SCREENSHOT)
    assert response['statusCode'] == 201
    return body['reference']


def _refresh(api_gateway_event, lambda_context, ref_id: str):
    return _call(api_gateway_event, lambda_context, 'POST', f'{REFERENCES}/{ref_id}/refresh')


def _land(doubles: Doubles, reference: dict) -> None:
    doubles.s3.put_object(Bucket=settings_handler.RAW_DATA_BUCKET, Key=reference['s3_key'], Body=b'png',
                          ContentType='image/png')


def test_the_upload_complete_call_starts_the_read_once_the_file_landed(api_gateway_event, lambda_context, doubles):
    reference = _created(api_gateway_event, lambda_context)
    doubles.invoke.assert_not_called()  # nothing to read before the PUT
    _land(doubles, reference)

    response, body = _refresh(api_gateway_event, lambda_context, reference['id'])

    assert (response['statusCode'], body['reference']['status']) == (202, 'pending')
    doubles.invoke.assert_called_once_with('voc-settings-api', {
        'action': 'design_reference_refresh', 'ref_id': reference['id'], 'started_by': 'admin-sub'})


def test_a_file_that_never_landed_is_a_409_and_the_reference_says_why(api_gateway_event, lambda_context, doubles):
    reference = _created(api_gateway_event, lambda_context)

    response, body = _refresh(api_gateway_event, lambda_context, reference['id'])

    assert (response['statusCode'], body['code']) == (409, 'not_uploaded')
    assert body['error'] == design_references.UPLOAD_NOT_ARRIVED
    doubles.invoke.assert_not_called()
    _, view = _call(api_gateway_event, lambda_context, 'GET', '/settings/design-system')
    (stored,) = [ref for ref in view['references'] if ref['id'] == reference['id']]
    assert (stored['status'], stored['error']) == ('error', design_references.UPLOAD_NOT_ARRIVED)
    # Once the file is there, the same call reads it (the retry the web app offers).
    _land(doubles, reference)
    assert _refresh(api_gateway_event, lambda_context, reference['id'])[0]['statusCode'] == 202
    doubles.invoke.assert_called_once()


def test_a_link_reference_is_refreshed_without_any_bucket_check(api_gateway_event, lambda_context, doubles):
    _, created = _call(api_gateway_event, lambda_context, 'POST', REFERENCES,
                       {'kind': 'github', 'title': 'Repo', 'url': 'https://github.com/acme/ui'})
    with patch.object(doubles.s3, 'head_object') as head:
        response, _ = _refresh(api_gateway_event, lambda_context, created['reference']['id'])
    assert response['statusCode'] == 202
    head.assert_not_called()


# ── upload_landed ──────────────────────────────────────────────────────────────────────────────────────────────────

WS = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')


def test_an_upload_landed_only_under_its_own_scopes_design_prefix(doubles):
    s3, bucket = doubles.s3, settings_handler.RAW_DATA_BUCKET
    deployment_key = 'company-context/design/ref_0123456789ab.png'
    s3.put_object(Bucket=bucket, Key=deployment_key, Body=b'png')
    assert design_references.upload_landed(s3, bucket, {'s3_key': deployment_key}, workspace=None)
    # The same key read for a workspace is outside its prefix: never another scope's file.
    assert not design_references.upload_landed(s3, bucket, {'s3_key': deployment_key}, workspace=WS)
    assert not design_references.upload_landed(s3, bucket, {'s3_key': 'company-context/design/missing.png'},
                                               workspace=None)
    assert not design_references.upload_landed(s3, bucket, {}, workspace=None)
    assert not design_references.upload_landed(s3, '', {'s3_key': deployment_key}, workspace=None)


def test_an_s3_error_other_than_a_missing_object_propagates():
    s3 = MagicMock()
    s3.head_object.side_effect = ClientError({'Error': {'Code': 'SlowDown'}}, 'HeadObject')
    with pytest.raises(ClientError):
        design_references.upload_landed(s3, 'bucket', {'s3_key': 'company-context/design/a.png'}, workspace=None)
