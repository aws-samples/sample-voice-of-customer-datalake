"""The standalone board page's brand (8.00.00, W7e): ``GET /feature-requests/boards`` answers ``brand_name``, the brand
of the boards' own scope, which pages/Board/Board.tsx titles itself with. A workspace's public board page (its slug in
``X-Board-Workspace``) shows that workspace's brand and never the deployment's or another workspace's; without the header
the deployment's; a scope with no brand ``''``; a brand that cannot be read ``''`` too, the boards still listed."""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import boto3
import pytest
from botocore.exceptions import ClientError
from cross_workspace_worlds import B_MARK, WS_A, WS_B
from test_feature_boards_public_workspace import _in
from test_feature_boards_public_workspace import call as public_call

from shared.engagement_config import BRAND_KEY
from shared.workspace_settings import settings_key

call = public_call
#: B's public page slug (the public-board world's guard).
B_SLUG = f'{B_MARK}-bikes'


@pytest.fixture
def brands(call: Any) -> Any:
    """The deployment's brand, A's and B's, each its own row of the aggregates table."""
    aggregates = boto3.resource('dynamodb', region_name='us-east-1').Table('engagement-aggregates')
    aggregates.put_item(Item={**BRAND_KEY, 'brand_name': 'Deployment Co'})
    for ws, name in ((WS_A, 'Example Air'), (WS_B, 'Bikes B')):
        aggregates.put_item(Item={**settings_key(ws, 'brand'), 'brand_name': name})
    return call


def _brand(call: Any, headers: dict[str, str]) -> tuple[int, Any]:
    status, answer = call('GET', '/feature-requests/boards', headers=headers)
    return status, answer.get('brand_name') if isinstance(answer, dict) else answer


def test_a_workspaces_public_board_page_shows_its_own_brand(brands):
    assert [_brand(brands, _in(slug)) for slug in ('acme', B_SLUG)] == [(200, 'Example Air'), (200, 'Bikes B')]


def test_without_the_header_the_page_shows_the_deployments_brand(brands):
    assert _brand(brands, {}) == (200, 'Deployment Co')


def test_a_workspace_with_no_brand_never_shows_the_deployments(call):
    boto3.resource('dynamodb', region_name='us-east-1').Table('engagement-aggregates').put_item(
        Item={**BRAND_KEY, 'brand_name': 'Deployment Co'})
    assert _brand(call, _in('acme')) == (200, '')


def test_a_brand_that_cannot_be_read_leaves_the_plain_title_and_the_boards(brands):
    failure = ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')
    with patch('shared.engagement_config.brand_name', side_effect=failure):
        status, answer = brands('GET', '/feature-requests/boards', headers=_in('acme'))
    assert (status, answer['brand_name'], len(answer['boards'])) == (200, '', 1)
