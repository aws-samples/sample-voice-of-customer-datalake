"""A workspace's design objects, behind the projects seam (company context per workspace, part 2a; docs/company-context.md).

With the seam on, the design system's object routes act in the request's workspace: the uploaded logo, a drafted logo
("Use this logo"), the upload, Figma and GitHub references' create, refresh, archive and apply, and the settings
worker's read of a reference. Every object is the workspace's own, under ``ws/{ws}/company-context/design/``
(shared/design_assets.py ``design_prefix``), and every row its own design system's. Another workspace's reference id,
or one of the deployment's, is the 404 of one that exists nowhere, and another scope's object (a drafted logo, a
preview) is never signed, copied or deleted. Without a workspace, the deployment's objects and rows, as before.

The world is test_company_context_workspace.py's (two workspaces and the deployment, each with its design system and a
ready and an archived reference), plus the raw bucket in moto.
"""
from __future__ import annotations

from typing import Any, Final
from unittest.mock import MagicMock

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from cross_workspace_worlds import A_MARK, ADA, B_MARK, WS_A, WS_B, World
from test_company_context_workspace import REF_A, REF_B, REF_DEP, REF_UNKNOWN, VIC, _rows, _table
from test_company_context_workspace import world as context_world

import settings_handler
from shared import design_references, project_request_scope, tables
from shared.ws_repo import WorkspaceScope

#: test_company_context_workspace.py's world (the seam on), under the name this file's own ``world`` builds on.
contexts = context_world

BUCKET: Final = 'raw-bucket'
A_PREFIX: Final = f'ws/{WS_A}/company-context/design/'
DEPLOYMENT_PREFIX: Final = 'company-context/design/'
#: A PNG's magic bytes and a little body: what the upload checks read as an image.
PNG: Final = b'\x89PNG\r\n\x1a\n' + b'\x00' * 64


#: The settings worker's async invoke, recorded (the world's double).
INVOKES: Final = MagicMock(name='invoke_lambda_async')


@pytest.fixture
def world(contexts: World, monkeypatch: pytest.MonkeyPatch) -> World:
    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=BUCKET)
    INVOKES.reset_mock()
    # The archive's audit reaches voc-workspaces through shared/tables.py's process cache: a table opened here is
    # bound to this test's moto mock, so the cache is this test's own and the one before comes back after it.
    monkeypatch.setattr(tables, '_cache', {})
    monkeypatch.setattr(settings_handler, 'RAW_DATA_BUCKET', BUCKET)
    monkeypatch.setattr(settings_handler, 'get_s3_client', lambda: s3)
    monkeypatch.setattr(settings_handler, 'invoke_lambda_async', INVOKES)
    return contexts


def _s3() -> Any:
    return settings_handler.get_s3_client()


def _keys() -> list[str]:
    return sorted(o['Key'] for o in _s3().list_objects_v2(Bucket=BUCKET).get('Contents', []))


def _put(key: str, body: bytes = PNG, content_type: str = 'image/png') -> None:
    _s3().put_object(Bucket=BUCKET, Key=key, Body=body, ContentType=content_type)


def _row(pk: str, sk: str = 'config') -> dict:
    return _table().get_item(Key={'pk': pk, 'sk': sk}).get('Item') or {}


# ── The company logo ──────────────────────────────────────────────────────────────────────────────────────────────

def test_a_workspace_admin_uploads_the_workspaces_own_logo(world: World):
    status, body = world.call('POST', '/settings/design-system/logo', ws=WS_A, caller=ADA,
                              body={'content_type': 'image/png', 'size_bytes': 100})
    assert status == 201, body
    pending = _row(f'WS#{WS_A}#SETTINGS#design_system')[settings_handler.LOGO_PENDING_KEY_ATTR]
    assert pending.startswith(f'{A_PREFIX}logo_')
    assert settings_handler.LOGO_PENDING_KEY_ATTR not in _row('SETTINGS#design_system')
    assert pending in body['upload']['url']


def _shown_logo(world: World, key: str) -> Any:
    """A's design view, its row naming the uploaded logo ``key`` (the object stored)."""
    _put(key)
    _table().update_item(Key={'pk': f'WS#{WS_A}#SETTINGS#design_system', 'sk': 'config'},
                         UpdateExpression='SET #k = :k', ExpressionAttributeNames={'#k': settings_handler.LOGO_KEY_ATTR},
                         ExpressionAttributeValues={':k': key})
    status, body = world.call('GET', '/settings/design-system', ws=WS_A, caller=VIC)
    assert status == 200
    return body.get('logo_url')


def test_a_workspace_shows_its_own_uploaded_logo(world: World):
    key = f'{A_PREFIX}logo_0000000000a1.png'
    assert key in _shown_logo(world, key)


def test_a_deployment_logo_key_on_a_workspaces_row_is_never_shown(world: World):
    assert _shown_logo(world, f'{DEPLOYMENT_PREFIX}logo_0000000000d0.png') is None


def test_a_workspace_saves_a_logo_it_drafted_itself(world: World):
    _put(f'{A_PREFIX}logo_0000000000a2.png')
    status, body = world.call('PUT', '/settings/design-system', ws=WS_A, caller=ADA,
                              body={'tokens': {}, 'guidelines': 'x', 'logo_id': 'logo_0000000000a2.png'})
    assert status == 200, body
    assert _row(f'WS#{WS_A}#SETTINGS#design_system')[settings_handler.LOGO_KEY_ATTR] == \
        f'{A_PREFIX}logo_0000000000a2.png'


def test_a_logo_another_scope_drafted_is_not_found_in_a_workspace(world: World):
    _put(f'{DEPLOYMENT_PREFIX}logo_0000000000d2.png')
    before = _rows()
    theirs = world.call('PUT', '/settings/design-system', ws=WS_A, caller=ADA,
                        body={'tokens': {}, 'guidelines': 'x', 'logo_id': 'logo_0000000000d2.png'})
    nowhere = world.call('PUT', '/settings/design-system', ws=WS_A, caller=ADA,
                         body={'tokens': {}, 'guidelines': 'x', 'logo_id': 'logo_0000000000ff.png'})
    assert theirs[0] == 400
    assert theirs == nowhere
    assert _rows() == before


# ── References ────────────────────────────────────────────────────────────────────────────────────────────────────

def test_a_workspaces_upload_reference_is_its_own_row_and_object(world: World):
    status, body = world.call('POST', '/settings/design-system/references', ws=WS_A, caller=ADA,
                              body={'kind': 'screenshot', 'title': f'{A_MARK} screen',
                                    'content_type': 'image/png', 'size_bytes': 100})
    assert status == 201, body
    ref_id = body['reference']['id']
    row = _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{ref_id}')
    assert row['s3_key'].startswith(A_PREFIX)
    assert row['s3_key'] in body['upload']['url']
    assert _row('SETTINGS#design_system', f'REF#{ref_id}') == {}


def test_a_workspaces_refresh_names_the_workspace_to_the_worker(world: World):
    ref_id = 'ref_0000000000a6'
    _table().put_item(Item={'pk': f'WS#{WS_A}#SETTINGS#design_system', 'sk': f'REF#{ref_id}', 'id': ref_id,
                            'kind': 'github', 'title': 'g', 'status': 'ready', 'url': 'https://github.com/o/r',
                            'created_at': '2026-12-01T00:00:00+00:00'})
    status, _body = world.call('POST', f'/settings/design-system/references/{ref_id}/refresh', ws=WS_A, caller=ADA)
    assert status == 202
    (_function, payload), _kwargs = INVOKES.call_args
    assert (payload['ref_id'], payload['workspace_id']) == (ref_id, WS_A)


def test_a_figma_reference_in_a_workspace_is_never_refreshed(world: World):
    """Figma's API needs a token even for a public file; a workspace has none until part 2b."""
    before = _rows()
    status, body = world.call('POST', f'/settings/design-system/references/{REF_A}/refresh', ws=WS_A, caller=ADA)
    assert (status, body.get('code')) == (409, 'not_per_workspace_yet')
    assert _rows() == before
    INVOKES.assert_not_called()


@pytest.mark.parametrize(('method', 'template'), [
    pytest.param('POST', '/settings/design-system/references/{ref}/refresh', id='refresh'),
    pytest.param('DELETE', '/settings/design-system/references/{ref}', id='archive'),
    pytest.param('POST', '/settings/design-system/references/{ref}/apply', id='apply'),
    pytest.param('POST', '/settings/design-system/references/{ref}/logo', id='use-logo'),
])
@pytest.mark.parametrize('ref_id', [REF_B, REF_DEP], ids=['another-workspaces', 'the-deployments'])
def test_another_scopes_reference_is_answered_as_one_that_exists_nowhere(world: World, method: str, template: str,
                                                                          ref_id: str):
    before, objects = _rows(), _keys()
    theirs = world.call(method, template.format(ref=ref_id), ws=WS_A, caller=ADA)
    nowhere = world.call(method, template.format(ref=REF_UNKNOWN), ws=WS_A, caller=ADA)
    assert theirs[0] == 404
    assert theirs == nowhere
    assert B_MARK not in str(theirs[1])
    assert (_rows(), _keys()) == (before, objects)


def test_a_workspaces_apply_merges_into_its_own_design_system(world: World):
    status, body = world.call('POST', f'/settings/design-system/references/{REF_A}/apply', ws=WS_A, caller=ADA)
    assert status == 200, body
    assert f'{A_MARK} guidelines' in body['draft']['guidelines']
    assert f'{A_MARK} extracted' in body['draft']['guidelines']


#: Another workspace's prefix: B's copies under the same reference id are never A's to delete.
B_PREFIX: Final = f'ws/{WS_B}/company-context/design/'


def _copies(prefix: str, ref_id: str) -> list[str]:
    """A reference's read copies under ``prefix``: its logo preview, the sanitised SVG beside it, an icon."""
    return [f'{prefix}logo_preview_{ref_id}.png', f'{prefix}logo_preview_{ref_id}.svg', f'{prefix}icons_{ref_id}/d1.png']


def _workspace_audit(ws: str, kind: str) -> list[dict]:
    """The workspace's audit rows of ``kind`` (voc-workspaces, ``AUDIT#WS#{ws}``)."""
    rows = boto3.resource('dynamodb', region_name='us-east-1').Table('workspaces').query(
        KeyConditionExpression=Key('pk').eq(f'AUDIT#WS#{ws}'))['Items']
    return [row for row in rows if row.get('kind') == kind]


def test_a_workspaces_archive_deletes_its_own_copies_only_and_records_it_in_the_workspace(world: World):
    """A workspace's archive deletes the read copies of its own reference, under its own prefix (part 2b), and records
    it in the workspace's audit: never the deployment's or another workspace's copies under the same reference id,
    never its upload, and no deployment row."""
    own = _copies(A_PREFIX, REF_A)
    kept = [*_copies(DEPLOYMENT_PREFIX, REF_A), *_copies(B_PREFIX, REF_A), f'{A_PREFIX}upload_{REF_A}.png']
    for key in [*own, *kept]:
        _put(key)
    status, _body = world.call('DELETE', f'/settings/design-system/references/{REF_A}', ws=WS_A, caller=ADA)
    assert status == 200
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{REF_A}')['status'] == 'archived'
    assert _row('SETTINGS#design_system', f'REF#{REF_DEP}')['status'] == 'ready'
    assert _keys() == sorted(kept)
    [audit] = _workspace_audit(WS_A, 'design_reference_copies')
    assert audit['target'] == {'ref_id': REF_A}
    assert audit['actor']['sub'] == 'sub-ada'
    assert _workspace_audit(WS_B, 'design_reference_copies') == []
    assert [row for row in _rows() if row['pk'] == 'AUDIT#delete'] == []


def test_a_workspaces_archive_whose_copies_s3_refuses_is_a_503_to_retry(world: World,
                                                                         monkeypatch: pytest.MonkeyPatch):
    """S3 refusing the delete leaves the row archived and answers 503 (the call is safe to repeat), as the
    deployment's archive does; nothing is recorded for a delete that did not happen."""
    for key in _copies(A_PREFIX, REF_A):
        _put(key)

    def refuse(*_args: Any, **_kwargs: Any) -> list[str]:
        raise settings_handler.design_logo.LogoPreviewDeleteError('partial')

    monkeypatch.setattr(settings_handler.design_logo, 'delete_previews', refuse)
    status, _body = world.call('DELETE', f'/settings/design-system/references/{REF_A}', ws=WS_A, caller=ADA)
    assert status == 503
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{REF_A}')['status'] == 'archived'
    assert _workspace_audit(WS_A, 'design_reference_copies') == []


#: Every design object route of a workspace's admins (method, path, body).
_ADMIN_ROUTES: Final = [
    pytest.param('POST', '/settings/design-system/logo', {'content_type': 'image/png', 'size_bytes': 100}, id='logo'),
    pytest.param('POST', '/settings/design-system/references',
                 {'kind': 'figma', 'title': 'F', 'url': 'https://www.figma.com/file/zz/y'}, id='create'),
    pytest.param('POST', f'/settings/design-system/references/{REF_A}/refresh', None, id='refresh'),
    pytest.param('DELETE', f'/settings/design-system/references/{REF_A}', None, id='archive'),
    pytest.param('POST', f'/settings/design-system/references/{REF_A}/apply', None, id='apply'),
    pytest.param('POST', f'/settings/design-system/references/{REF_A}/logo', None, id='use-logo'),
]


@pytest.mark.parametrize(('method', 'path', 'payload'), _ADMIN_ROUTES)
def test_a_workspace_viewer_may_not_use_a_design_object_route(world: World, method: str, path: str, payload: Any):
    before, objects = _rows(), _keys()
    status, _body = world.call(method, path, ws=WS_A, caller=VIC, body=payload)
    assert status == 403
    assert (_rows(), _keys()) == (before, objects)


def test_a_website_reference_in_a_workspace_is_never_refreshed(world: World):
    """One a migration copied there: refused by name before its row changes, and never handed to the capture."""
    _table().put_item(Item={'pk': f'WS#{WS_A}#SETTINGS#design_system', 'sk': 'REF#ref_0000000000a9',
                            'id': 'ref_0000000000a9', 'kind': 'website', 'title': 'w', 'status': 'ready',
                            'url': 'https://www.example.com/', 'created_at': '2026-12-01T00:00:00+00:00'})
    before = _rows()
    status, body = world.call('POST', '/settings/design-system/references/ref_0000000000a9/refresh', ws=WS_A,
                              caller=ADA)
    assert (status, body.get('code')) == (409, 'not_per_workspace_yet')
    assert _rows() == before
    INVOKES.assert_not_called()


def test_a_workspace_reference_answer_never_shows_its_object_key(world: World):
    status, body = world.call('POST', '/settings/design-system/references', ws=WS_A, caller=ADA,
                              body={'kind': 'screenshot', 'title': 's', 'content_type': 'image/png', 'size_bytes': 100})
    assert status == 201
    assert 's3_key' not in body['reference']


def _rendered_logo(preview_key: str) -> None:
    _table().update_item(
        Key={'pk': f'WS#{WS_A}#SETTINGS#design_system', 'sk': f'REF#{REF_A}'},
        UpdateExpression='SET extracted_design.logo = :l',
        ExpressionAttributeValues={':l': {'source_url': 'https://example.com/logo.svg', 'content_type': 'image/png',
                                          'rendered': True, 'preview_key': preview_key}})


def test_a_workspace_uses_its_own_references_rendered_logo(world: World):
    preview = f'{A_PREFIX}logo_preview_{REF_A}.png'
    _put(preview)
    _rendered_logo(preview)
    status, body = world.call('POST', f'/settings/design-system/references/{REF_A}/logo', ws=WS_A, caller=ADA)
    assert status == 200, body
    assert f'{A_PREFIX}{body["logo_id"]}' in _keys()


def test_a_rendered_logo_naming_another_scopes_preview_is_never_copied(world: World):
    theirs = f'{DEPLOYMENT_PREFIX}logo_preview_{REF_A}.png'
    _put(theirs)
    _rendered_logo(theirs)
    objects = _keys()
    status, _body = world.call('POST', f'/settings/design-system/references/{REF_A}/logo', ws=WS_A, caller=ADA)
    assert status == 409
    assert _keys() == objects


def test_a_workspaces_reference_preview_is_signed_from_its_own_prefix(world: World):
    preview = f'{A_PREFIX}logo_preview_{REF_A}.png'
    _table().update_item(
        Key={'pk': f'WS#{WS_A}#SETTINGS#design_system', 'sk': f'REF#{REF_A}'},
        UpdateExpression='SET extracted_design.logo = :l',
        ExpressionAttributeValues={':l': {'source_url': 'https://example.com/logo.png', 'content_type': 'image/png',
                                          'preview_key': preview}})
    status, body = world.call('GET', '/settings/design-system', ws=WS_A, caller=VIC)
    assert status == 200
    (reference,) = [r for r in body['references'] if r['id'] == REF_A]
    assert preview in reference['extracted_design']['logo']['preview_url']
    assert 's3_key' not in reference


# ── The settings worker ───────────────────────────────────────────────────────────────────────────────────────────

def _deps(seen: list) -> Any:
    def make(workspace: WorkspaceScope | None) -> design_references.ProcessDeps:
        seen.append(workspace)
        return design_references.ProcessDeps(
            s3=_s3(), bucket=BUCKET, secrets={}, summarise=lambda _digest: '{"summary": "s"}',
            summarise_image=lambda _image, _format, _facts='': f'{{"summary": "{A_MARK} screen"}}',
            workspace=workspace)
    return make


def _screenshot(ref_id: str, key: str) -> None:
    _table().put_item(Item={'pk': f'WS#{WS_A}#SETTINGS#design_system', 'sk': f'REF#{ref_id}', 'id': ref_id,
                            'kind': 'screenshot', 'title': 's', 'status': 'pending', 's3_key': key,
                            'content_type': 'image/png', 'created_at': '2026-12-01T00:00:00+00:00'})


@pytest.mark.usefixtures('world')
def test_the_worker_reads_a_workspaces_upload_in_the_workspace():
    ref_id = 'ref_0000000000a7'
    _screenshot(ref_id, f'{A_PREFIX}{ref_id}.png')
    _put(f'{A_PREFIX}{ref_id}.png')
    seen: list = []
    answer = design_references.process_reference_event(
        _table(), {'action': 'design_reference_refresh', 'ref_id': ref_id, 'workspace_id': WS_A}, _deps(seen))
    assert answer == {'status': 'ready'}
    assert seen == [WorkspaceScope(WS_A)]
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{ref_id}')['status'] == 'ready'


@pytest.mark.usefixtures('world')
def test_the_worker_never_reads_an_upload_outside_the_references_scope():
    ref_id = 'ref_0000000000a8'
    _screenshot(ref_id, f'{DEPLOYMENT_PREFIX}{ref_id}.png')
    _put(f'{DEPLOYMENT_PREFIX}{ref_id}.png')
    answer = design_references.process_reference_event(
        _table(), {'action': 'design_reference_refresh', 'ref_id': ref_id, 'workspace_id': WS_A}, _deps([]))
    assert answer == {'status': 'error'}
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{ref_id}')['error'] == 'This reference has no uploaded file'


@pytest.mark.usefixtures('world')
def test_the_worker_skips_an_event_whose_workspace_is_no_workspace():
    seen: list = []
    answer = design_references.process_reference_event(
        _table(), {'action': 'design_reference_refresh', 'ref_id': REF_A, 'workspace_id': 'junk'}, _deps(seen))
    assert answer == {'status': 'skipped'}
    assert seen == []


@pytest.mark.usefixtures('world')
def test_a_workspaces_worker_never_takes_the_deployments_tokens_or_the_browser(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings_handler, 'DESIGN_CAPTURE_FUNCTION', 'voc-design-capture')
    monkeypatch.setattr(settings_handler, '_read_integration_secret',
                        lambda: pytest.fail("a workspace's reference read the deployment's tokens"))
    deps = settings_handler._reference_deps(WorkspaceScope(WS_A))
    assert (deps.secrets, deps.start_logo_render, deps.workspace) == ({}, None, WorkspaceScope(WS_A))


@pytest.mark.usefixtures('world')
def test_the_worker_skips_a_reference_its_event_does_not_scope():
    seen: list = []
    answer = design_references.process_reference_event(
        _table(), {'action': 'design_reference_refresh', 'ref_id': REF_A}, _deps(seen))
    assert answer == {'status': 'skipped'}
    assert seen == []


# ── Until the flip: the deployment's, exactly as before ───────────────────────────────────────────────────────────

def test_with_the_seam_off_a_logo_upload_naming_a_workspace_is_the_deployments(world: World,
                                                                              monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(project_request_scope, 'RESOLVE', False)
    status, _body = world.call('POST', '/settings/design-system/logo', ws=WS_A, caller=ADA,
                               body={'content_type': 'image/png', 'size_bytes': 100})
    assert status == 201
    pending = _row('SETTINGS#design_system')[settings_handler.LOGO_PENDING_KEY_ATTR]
    assert pending.startswith(f'{DEPLOYMENT_PREFIX}logo_')
    assert settings_handler.LOGO_PENDING_KEY_ATTR not in _row(f'WS#{WS_A}#SETTINGS#design_system')
