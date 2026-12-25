"""The settings API takes a company-logo key by the same rule as the prototype's reader (shared/company_logo.py).

A logo key on the design-system row is an uploaded logo's only when it is exactly its scope's
``company-context/design/logo_<12 hex>.<png|jpg|webp>`` (the deployment's bare, a workspace's under ``ws/{ws}/``):
the shape every write path mints (``company_context.new_id('logo')`` and ``design_logo.LOGO_EXTENSIONS``). A row
naming a key that only starts with that prefix (a reference's ``logo_preview_*``, another extension, more after it)
or another scope's key is no logo: GET signs and promotes none, and a save carries none over. The writer and the
reader so agree on every key, not only on the keys written today.
"""
from __future__ import annotations

from typing import Final
from unittest.mock import patch

import boto3
import pytest
from botocore.config import Config
from cross_workspace_worlds import WS_A as WS_A_ID
from cross_workspace_worlds import WS_B as WS_B_ID
from handler_events_fixtures import call_route
from moto import mock_aws

import settings_handler
from settings_handler import lambda_handler
from shared import company_logo, design_assets
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

ADMIN: Final = {'sub': 'admin-sub', 'cognito:username': 'alice', 'cognito:groups': 'admins'}
ROW: Final = {'pk': 'SETTINGS#design_system', 'sk': 'config'}
GOOD_ID: Final = 'logo_0000000000a1.png'
#: Keys after a scope's design prefix that start with ``logo_`` but are no uploaded logo.
NOT_A_LOGO: Final = [
    'logo_preview_ref_0000000000a1.png',  # a reference's logo preview
    'logo_0000000000a1.svg',              # a type no logo route writes
    'logo_0000000000a1.png.html',         # more after the extension
    'logo_0000000000A1.png',              # not the minted lower-case hex
    'logo_00000000a1.png',                # too short an id
]
WS_A: Final = WorkspaceScope(WS_A_ID)
WS_B: Final = WorkspaceScope(WS_B_ID)


@pytest.fixture
def world():
    """A moto aggregates table and raw bucket behind the handler (SigV4, as production's client)."""
    with mock_aws():
        table = create_pk_sk_table('test-aggregates')
        s3 = boto3.client('s3', region_name='us-east-1', config=Config(signature_version='s3v4'))
        s3.create_bucket(Bucket=settings_handler.RAW_DATA_BUCKET)
        with patch.object(settings_handler, 'aggregates_table', table), \
                patch.object(settings_handler, 'get_s3_client', return_value=s3), \
                patch.object(settings_handler, 'DESIGN_INTEGRATIONS_SECRET_ARN', ''):
            yield table, s3


def _key(tail: str, workspace: WorkspaceScope | None = None) -> str:
    return f'{design_assets.design_prefix(workspace)}{tail}'


def _put_object(world, key: str) -> None:
    world[1].put_object(Bucket=settings_handler.RAW_DATA_BUCKET, Key=key, Body=b'png')


def _seed(world, **attrs: str) -> None:
    """The deployment's design-system row with ``attrs`` (logo keys), each key's object in the bucket."""
    world[0].put_item(Item={**ROW, 'guidelines': 'Calm.', **attrs})
    for key in attrs.values():
        _put_object(world, key)


def _call(api_gateway_event, lambda_context, method: str, body: dict | None = None):
    return call_route(lambda_handler, api_gateway_event, lambda_context, method=method,
                      path='/settings/design-system', body=body, claims=ADMIN)


@pytest.mark.parametrize('tail', NOT_A_LOGO)
def test_get_signs_no_current_logo_that_is_not_an_uploaded_logos_key(world, api_gateway_event, lambda_context,
                                                                       tail: str):
    _seed(world, **{settings_handler.LOGO_KEY_ATTR: _key(tail)})
    response, body = _call(api_gateway_event, lambda_context, 'GET')
    assert response['statusCode'] == 200
    assert 'logo_url' not in body


@pytest.mark.parametrize('tail', NOT_A_LOGO)
def test_get_promotes_no_pending_key_that_is_not_an_uploaded_logos(world, api_gateway_event, lambda_context,
                                                                    tail: str):
    pending = _key(tail)
    _seed(world, **{settings_handler.LOGO_PENDING_KEY_ATTR: pending})
    response, body = _call(api_gateway_event, lambda_context, 'GET')
    assert response['statusCode'] == 200
    assert 'logo_url' not in body
    item = world[0].get_item(Key=ROW)['Item']
    assert settings_handler.LOGO_KEY_ATTR not in item
    assert item[settings_handler.LOGO_PENDING_KEY_ATTR] == pending


@pytest.mark.parametrize('tail', NOT_A_LOGO)
def test_a_save_carries_over_no_key_that_is_not_an_uploaded_logos(world, api_gateway_event, lambda_context,
                                                                   tail: str):
    _seed(world, **{settings_handler.LOGO_KEY_ATTR: _key(tail)})
    response, _ = _call(api_gateway_event, lambda_context, 'PUT', {'tokens': {}, 'guidelines': 'Bold.'})
    assert response['statusCode'] == 200
    item = world[0].get_item(Key=ROW)['Item']
    assert item['guidelines'] == 'Bold.'
    assert settings_handler.LOGO_KEY_ATTR not in item


@pytest.mark.parametrize('tail', NOT_A_LOGO)
def test_a_save_carries_over_no_pending_key_that_is_not_an_uploaded_logos(world, api_gateway_event, lambda_context,
                                                                           tail: str):
    """Neither carried over as pending nor, through the view the save answers with, promoted to the logo."""
    _seed(world, **{settings_handler.LOGO_PENDING_KEY_ATTR: _key(tail)})
    response, body = _call(api_gateway_event, lambda_context, 'PUT', {'tokens': {}, 'guidelines': 'Bold.'})
    assert response['statusCode'] == 200
    assert 'logo_url' not in body
    item = world[0].get_item(Key=ROW)['Item']
    assert item['guidelines'] == 'Bold.'
    assert settings_handler.LOGO_PENDING_KEY_ATTR not in item
    assert settings_handler.LOGO_KEY_ATTR not in item


def test_an_uploaded_logos_key_is_signed(world, api_gateway_event, lambda_context):
    """The control for GET: the minted shape is the logo, as before."""
    key = _key(GOOD_ID)
    _seed(world, **{settings_handler.LOGO_KEY_ATTR: key})
    _, body = _call(api_gateway_event, lambda_context, 'GET')
    assert key in body['logo_url']


def test_an_uploaded_logos_key_is_kept_by_a_save(world, api_gateway_event, lambda_context):
    """The control for a save: the minted shape is carried over, as before."""
    key = _key(GOOD_ID)
    _seed(world, **{settings_handler.LOGO_KEY_ATTR: key})
    response, _ = _call(api_gateway_event, lambda_context, 'PUT', {'tokens': {}, 'guidelines': 'Bold.'})
    assert response['statusCode'] == 200
    assert world[0].get_item(Key=ROW)['Item'][settings_handler.LOGO_KEY_ATTR] == key


@pytest.mark.parametrize(('workspace', 'value', 'is_logo'), [
    (None, _key(GOOD_ID), True),
    (WS_A, _key(GOOD_ID, WS_A), True),
    (None, _key('logo_0000000000a1.jpg'), True),
    (WS_A, _key('logo_0000000000a1.webp', WS_A), True),
    (WS_A, _key(GOOD_ID, WS_B), False),   # another workspace's logo
    (WS_A, _key(GOOD_ID), False),         # the deployment's logo, read in a workspace
    (None, _key(GOOD_ID, WS_A), False),   # a workspace's logo, read by the deployment
    *[(scope, _key(tail, scope), False) for tail in NOT_A_LOGO for scope in (None, WS_A)],
    (None, None, False),
    (None, 42, False),
], ids=lambda v: getattr(v, 'ws', None) or str(v))
def test_only_a_scopes_own_minted_key_is_a_logo(workspace, value, is_logo: bool):
    """The one rule (``company_logo.uploaded_logo_key``) the settings API and the prototype's build both take: each
    key's expected answer is written out, so loosening the rule fails here as well as at the routes."""
    assert company_logo.uploaded_logo_key(value, workspace) == (value if is_logo else None)
    assert company_logo.logo_keys({company_logo.LOGO_KEY_ATTR: value}, workspace=workspace) == \
        ([value] if is_logo else [])


@pytest.mark.parametrize('logo_id', NOT_A_LOGO)
def test_a_drafted_logo_id_that_is_no_logo_is_refused(world, api_gateway_event, lambda_context, logo_id: str):
    """``PUT /settings/design-system``'s ``logo_id`` (from "Use this logo") names a logo only in the reader's shape:
    one only starting with ``logo_`` is a 400 even when its object exists, and the row is unchanged."""
    _seed(world)
    _put_object(world, _key(logo_id))
    before = world[0].get_item(Key=ROW)['Item']
    response, body = _call(api_gateway_event, lambda_context, 'PUT',
                           {'tokens': {}, 'guidelines': 'Bold.', 'logo_id': logo_id})
    assert response['statusCode'] == 400, body
    assert world[0].get_item(Key=ROW)['Item'] == before


@pytest.mark.parametrize('logo_id', [GOOD_ID, 'logo_0000000000a1.jpg', 'logo_0000000000a1.webp'])
def test_a_drafted_logo_id_in_the_minted_shape_becomes_the_logo(world, api_gateway_event, lambda_context,
                                                                 logo_id: str):
    """The control: a drafted logo whose object exists is the logo after the save, as before."""
    key = _key(logo_id)
    _seed(world)
    _put_object(world, key)
    response, _ = _call(api_gateway_event, lambda_context, 'PUT',
                        {'tokens': {}, 'guidelines': 'Bold.', 'logo_id': logo_id})
    assert response['statusCode'] == 200
    assert world[0].get_item(Key=ROW)['Item'][settings_handler.LOGO_KEY_ATTR] == key
