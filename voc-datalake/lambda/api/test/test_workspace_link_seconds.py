"""7.615.00: every signed link to a workspace's object lasts at most shared/scoped_keys.py ``WORKSPACE_LINK_SECONDS``
(15 minutes): with the 30 s the API still signs after a delete's mark, the last stops working within the delete
dialog's 16 minutes and under the fence, so none outlives the objects. The links that lasted an hour are capped where
they are signed (the data explorer's preview, the design system's logo and assets, a workspace's prototype by its
scope; the CDN's path cap in shared/test/test_cloudfront_signing.py); the rest were already at most the cap, and
stay pinned to it here. The deployment's own links keep their TTL."""
from unittest.mock import MagicMock, patch

import pytest

from shared.scoped_keys import WORKSPACE_LINK_SECONDS, link_seconds
from shared.workspace import MEMBERSHIP_TTL_SECONDS
from shared.workspace_deletes import FENCE
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
LOGO = 'company-context/design/logo_0123456789ab.png'


def test_the_last_workspace_link_ends_within_the_dialogs_sixteen_minutes_and_under_the_fence():
    last_link_ends = WORKSPACE_LINK_SECONDS + MEMBERSHIP_TTL_SECONDS
    assert (WORKSPACE_LINK_SECONDS, last_link_ends) == (15 * 60, 930)
    assert last_link_ends <= 16 * 60
    assert FENCE.total_seconds() > last_link_ends


@pytest.mark.parametrize(('key', 'seconds', 'expected'), [
    (f'ws/{WS}/raw/app/photo.png', 3600, WORKSPACE_LINK_SECONDS),
    (f'ws/{WS}/raw/app/photo.png', 300, 300),
    ('raw/app/photo.png', 3600, 3600),
    ('wsx/raw/app/photo.png', 3600, 3600),
], ids=['workspace-capped', 'workspace-shorter-kept', 'deployment-kept', 'not-the-workspace-prefix'])
def test_link_seconds_caps_a_workspaces_object_only(key, seconds, expected):
    assert link_seconds(key, seconds) == expected


def test_the_links_signed_shorter_already_stay_at_most_the_workspace_link():
    from api import product_context, s3_import_handler, settings_handler
    from shared import export_jobs, library_objects

    assert max(export_jobs.LINK_TTL_SECONDS, library_objects.UPLOAD_SECONDS, library_objects.DOWNLOAD_SECONDS,
               settings_handler.UPLOAD_URL_TTL_SECONDS, s3_import_handler.WORKSPACE_UPLOAD_URL_SECONDS,
               product_context.SOURCE_UPLOAD_SECONDS) <= WORKSPACE_LINK_SECONDS


def test_a_workspaces_prototype_is_signed_for_the_workspace_link_whatever_its_cdn_url():
    """By its scope: a CDN URL with a path before /prototypes would sign a path the /ws/ cap does not see."""
    from shared import prototypes

    asked: list[object] = []
    with patch('shared.cloudfront_signing.sign_url', lambda _url, ttl_seconds=None: asked.append(ttl_seconds) or 'u'):
        for cdn in ('https://d111.cloudfront.net/prototypes', 'https://d111.cloudfront.net/x/prototypes'):
            prototypes._signed_prototype_path('proj_1', 'prototype_1.html', cdn, workspace=WorkspaceScope(WS))
        prototypes._signed_prototype_path('proj_1', 'prototype_1.html', 'https://d111.cloudfront.net/prototypes',
                                          workspace=None)
    assert asked == [WORKSPACE_LINK_SECONDS, WORKSPACE_LINK_SECONDS, None]


def _signed_for(sign, key: str) -> int:
    """The ``ExpiresIn`` the design system's signer ``sign`` asks of S3 for ``key``."""
    client = MagicMock(name='s3')
    client.generate_presigned_url.return_value = 'https://s3/presigned'
    with patch('api.settings_handler.get_s3_client', return_value=client):
        sign(key)
    return client.generate_presigned_url.call_args.kwargs['ExpiresIn']


@pytest.mark.parametrize('which', ['logo', 'asset'])
def test_the_design_systems_links_last_at_most_the_workspace_link_in_a_workspace(which):
    from api import settings_handler

    def sign(key: str) -> object:
        if which == 'logo':
            return settings_handler._signed_logo_url(key)
        return settings_handler._signed_asset_url(key, False)

    signed = (_signed_for(sign, f'ws/{WS}/{LOGO}'), _signed_for(sign, LOGO))
    assert signed == (WORKSPACE_LINK_SECONDS, settings_handler.LOGO_URL_TTL_SECONDS)


def test_the_data_explorers_preview_link_lasts_at_most_the_workspace_link_in_a_workspace():
    from api import data_explorer_handler

    client = MagicMock(name='s3')
    client.head_object.return_value = {'ContentLength': 3, 'ContentType': 'image/png'}
    client.generate_presigned_url.return_value = 'https://s3/presigned'
    with patch.object(data_explorer_handler, 's3_client', client):
        data_explorer_handler._object_preview('the-bucket', f'ws/{WS}/raw/app/photo.png')
        data_explorer_handler._object_preview('the-bucket', 'raw/app/photo.png')
    seconds = [call.kwargs['ExpiresIn'] for call in client.generate_presigned_url.call_args_list]
    assert seconds == [WORKSPACE_LINK_SECONDS, data_explorer_handler.PREVIEW_URL_SECONDS]
