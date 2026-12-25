"""A workspace's feedback-board raw copies (7.494.00, B2b-3; shared/feature_requests_raw.py).

A workspace's request or +1 is archived under its own ``ws/{ws}/raw/feature_requests/…``, and only under that
workspace's own saved ``feature_requests`` profile: the deployment's profile opts no workspace in, and a workspace's
profile none of the deployment's. The deployment's copies are as before.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from moto import mock_aws

from shared.feature_requests_raw import archive_request, archive_support
from shared.test.raw_lake_fixtures import raw_keys, raw_lake_client
from shared.test.source_profile_fixtures import seeded_source_profiles
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
PROFILE = [{'id': 'feature_requests', 'label': 'Feedback boards', 'pii': 'allow'}]
REQUEST = {'request_id': 'fr_00000000000000e1', 'board_id': 'brd_sales', 'title': 'Dark mode', 'description': 'Please',
           'fields': {}, 'reporter_email': 'rhea@example.com', 'reporter_name': 'Rhea',
           'created_at': '2026-12-01T00:00:00Z', 'status': 'new'}
SUPPORT = {'pk': 'x', 'sk': 'y', 'support_id': 'sup_00000000000000e1', 'request_id': REQUEST['request_id'],
           'email': 'kai@example.com', 'name': 'Kai', 'created_at': '2026-12-01T00:00:00Z'}


@pytest.fixture
def s3() -> Iterator[Any]:
    with mock_aws(), raw_lake_client() as client:
        yield client


def test_a_workspaces_request_and_support_are_archived_under_its_own_prefix_by_its_own_profile(s3):
    here = WorkspaceScope(WS)
    with seeded_source_profiles(workspaces={WS: PROFILE}):
        request_uri = archive_request(REQUEST, here)
        support_uri = archive_support(SUPPORT, here)

    assert request_uri is not None
    assert support_uri is not None
    keys = raw_keys(s3)
    assert len(keys) == 2
    assert all(key.startswith(f'ws/{WS}/raw/feature_requests/2026/12/01/') for key in keys)


def test_the_deployments_profile_opts_no_workspace_in_and_a_workspaces_none_of_the_deployments(s3):
    here = WorkspaceScope(WS)
    with seeded_source_profiles(PROFILE):
        assert archive_request(REQUEST, here) is None
    with seeded_source_profiles(workspaces={WS: PROFILE}):
        assert archive_request(REQUEST, None) is None
    assert raw_keys(s3) == []


def test_the_deployments_copy_is_under_raw_as_before(s3):
    with seeded_source_profiles(PROFILE):
        assert archive_request(REQUEST, None) is not None
    [key] = raw_keys(s3)
    assert key.startswith('raw/feature_requests/2026/12/01/')
