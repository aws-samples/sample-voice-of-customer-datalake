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

import json
from typing import Any, Final
from unittest.mock import MagicMock

import boto3
import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from cross_workspace_worlds import A_MARK, ADA, B_MARK, WS_A, WS_B, World
from test_company_context_workspace import REF_A, REF_B, REF_DEP, REF_UNKNOWN, VIC, _rows, _table, set_reference_logo
from test_company_context_workspace import world as context_world

import settings_handler
from shared import design_logo_render, design_references, project_request_scope, tables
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
    monkeypatch.setattr(design_references, '_STATUS', [])   # the design workers' status check, this test's own
    # A workspace's design-tool tokens: its SSM parameter (moto), under the prefix CDK hands the settings Lambda.
    ssm = boto3.client('ssm', region_name='us-east-1')
    monkeypatch.setattr(settings_handler, 'get_ssm_client', lambda: ssm)
    monkeypatch.setenv('WORKSPACE_PARAMETER_PREFIX', PARAMETER_PREFIX)
    monkeypatch.setenv('WORKSPACE_PARAMETER_KEY_ARN', 'arn:aws:kms:us-east-1:111111111111:key/k')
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


def test_a_workspaces_figma_reference_is_refreshed_in_the_workspace(world: World):
    """Since part 2b's tokens a workspace reads its Figma files with its own token: its refresh names it to the
    worker, as a GitHub reference's does."""
    status, _body = world.call('POST', f'/settings/design-system/references/{REF_A}/refresh', ws=WS_A, caller=ADA)
    assert status == 202
    (_function, payload), _kwargs = INVOKES.call_args
    assert (payload['ref_id'], payload['workspace_id']) == (REF_A, WS_A)
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{REF_A}')['status'] == 'pending'


def test_a_workspace_adds_a_figma_reference_of_its_own(world: World):
    status, body = world.call('POST', '/settings/design-system/references', ws=WS_A, caller=ADA,
                              body={'kind': 'figma', 'title': 'F', 'url': 'https://www.figma.com/file/zz/y'})
    assert status in (201, 202), body
    ref_id = body['reference']['id']
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{ref_id}')['kind'] == 'figma'
    assert _row('SETTINGS#design_system', f'REF#{ref_id}') == {}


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
    deployment's archive does; the attempt was recorded before it (7.323.00: no delete is ever without its row), so a
    retry records again."""
    for key in _copies(A_PREFIX, REF_A):
        _put(key)

    def refuse(*_args: Any, **_kwargs: Any) -> list[str]:
        raise settings_handler.design_logo.LogoPreviewDeleteError('partial')

    monkeypatch.setattr(settings_handler.design_logo, 'delete_previews', refuse)
    status, _body = world.call('DELETE', f'/settings/design-system/references/{REF_A}', ws=WS_A, caller=ADA)
    assert status == 503
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{REF_A}')['status'] == 'archived'
    assert [row['target'] for row in _workspace_audit(WS_A, 'design_reference_copies')] == [{'ref_id': REF_A}]


def test_a_workspaces_archive_whose_record_cannot_be_written_deletes_nothing(world: World,
                                                                            monkeypatch: pytest.MonkeyPatch):
    """The workspace's record is written before its delete: a record refused is a 503 (a 500 before 8.01.00) with
    every copy kept, and a retry records and deletes (never a delete without its row)."""
    own = _copies(A_PREFIX, REF_A)
    for key in own:
        _put(key)

    put = settings_handler.put_workspace_audit_row
    refusals = [ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'PutItem')]

    def refuse_once(*args: Any, **kwargs: Any) -> None:
        if refusals:
            raise refusals.pop()
        put(*args, **kwargs)

    monkeypatch.setattr(settings_handler, 'put_workspace_audit_row', refuse_once)
    status, body = world.call('DELETE', f'/settings/design-system/references/{REF_A}', ws=WS_A, caller=ADA)
    assert (status, body['code']) == (503, 'delete_not_recorded')
    assert _keys() == sorted(own)
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{REF_A}')['status'] == 'archived'
    status, _body = world.call('DELETE', f'/settings/design-system/references/{REF_A}', ws=WS_A, caller=ADA)
    assert (status, _keys(), len(_workspace_audit(WS_A, 'design_reference_copies'))) == (200, [], 1)


#: Every design object route of a workspace's admins (method, path, body).
_ADMIN_ROUTES: Final = [
    pytest.param('POST', '/settings/design-system/logo', {'content_type': 'image/png', 'size_bytes': 100}, id='logo'),
    pytest.param('POST', '/settings/design-system/references',
                 {'kind': 'figma', 'title': 'F', 'url': 'https://www.figma.com/file/zz/y'}, id='create'),
    pytest.param('POST', f'/settings/design-system/references/{REF_A}/refresh', None, id='refresh'),
    pytest.param('DELETE', f'/settings/design-system/references/{REF_A}', None, id='archive'),
    pytest.param('POST', f'/settings/design-system/references/{REF_A}/apply', None, id='apply'),
    pytest.param('POST', f'/settings/design-system/references/{REF_A}/logo', None, id='use-logo'),
    pytest.param('PUT', '/settings/design-system/integrations', {'figma_token': 'f'}, id='tokens'),
]


@pytest.mark.parametrize(('method', 'path', 'payload'), _ADMIN_ROUTES)
def test_a_workspace_viewer_may_not_use_a_design_object_route(world: World, method: str, path: str, payload: Any):
    before, objects = _rows(), _keys()
    status, _body = world.call(method, path, ws=WS_A, caller=VIC, body=payload)
    assert status == 403
    assert (_rows(), _keys(), _stored_tokens(WS_A)) == (before, objects, None)


def test_a_workspaces_website_reference_is_handed_to_the_capture_naming_the_workspace(
        world: World, monkeypatch: pytest.MonkeyPatch):
    """Since part 2b's third slice a website reference is read in its workspace: the capture's event names it, from
    the resolved membership."""
    monkeypatch.setattr(settings_handler, 'DESIGN_CAPTURE_FUNCTION', 'voc-design-capture')
    _table().put_item(Item={'pk': f'WS#{WS_A}#SETTINGS#design_system', 'sk': 'REF#ref_0000000000a9',
                            'id': 'ref_0000000000a9', 'kind': 'website', 'title': 'w', 'status': 'ready',
                            'url': 'https://www.example.com/', 'created_at': '2026-12-01T00:00:00+00:00'})
    status, _body = world.call('POST', '/settings/design-system/references/ref_0000000000a9/refresh', ws=WS_A,
                               caller=ADA)
    assert status == 202
    (function, payload), _kwargs = INVOKES.call_args
    assert (function, payload['action'], payload['ref_id'], payload['workspace_id']) == (
        'voc-design-capture', 'design_capture', 'ref_0000000000a9', WS_A)


def test_a_workspace_adds_a_website_reference_of_its_own(world: World, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings_handler, 'DESIGN_CAPTURE_FUNCTION', 'voc-design-capture')
    monkeypatch.setattr(settings_handler, '_require_public_url', lambda _url: None)
    status, body = world.call('POST', '/settings/design-system/references', ws=WS_A, caller=ADA,
                              body={'kind': 'website', 'title': 'Site', 'url': 'https://www.example.com/'})
    assert status in (201, 202), body
    ref_id = body['reference']['id']
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{ref_id}')['kind'] == 'website'
    assert INVOKES.call_args[0][1]['workspace_id'] == WS_A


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
    set_reference_logo(preview)
    status, body = world.call('GET', '/settings/design-system', ws=WS_A, caller=VIC)
    assert status == 200
    (reference,) = [r for r in body['references'] if r['id'] == REF_A]
    assert preview in reference['extracted_design']['logo']['preview_url']
    assert 's3_key' not in reference


# ── The settings worker ───────────────────────────────────────────────────────────────────────────────────────────

def _deps(seen: list) -> Any:
    def make(workspace: WorkspaceScope | None, _kind: object = None) -> design_references.ProcessDeps:
        seen.append(workspace)
        return design_references.ProcessDeps(
            s3=_s3(), bucket=BUCKET, secrets={}, summarise=lambda _digest: '{"summary": "s"}',
            summarise_image=lambda _image, _format, _facts='': f'{{"summary": "{A_MARK} screen"}}',
            workspace=workspace)
    return make


def _refresh(ref_id: str, make_deps: Any) -> dict:
    """The settings worker's refresh of A's reference, with the worker's real status check (A is active in the
    world's voc-workspaces)."""
    return design_references.process_reference_event(
        _table(), {'action': 'design_reference_refresh', 'ref_id': ref_id, 'workspace_id': WS_A}, make_deps,
        workspace_active=design_references.workspace_status_check())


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
    answer = _refresh(ref_id, _deps(seen))
    assert answer == {'status': 'ready'}
    assert seen == [WorkspaceScope(WS_A)]
    assert _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{ref_id}')['status'] == 'ready'


@pytest.mark.usefixtures('world')
def test_the_worker_never_reads_an_upload_outside_the_references_scope():
    ref_id = 'ref_0000000000a8'
    _screenshot(ref_id, f'{DEPLOYMENT_PREFIX}{ref_id}.png')
    _put(f'{DEPLOYMENT_PREFIX}{ref_id}.png')
    answer = _refresh(ref_id, _deps([]))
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
def test_a_workspaces_worker_takes_its_own_tokens_never_the_deployments(monkeypatch: pytest.MonkeyPatch):
    _no_deployment_tokens(monkeypatch)
    _save_tokens(WS_A, {'figma_token': 'a-figma'})
    _save_tokens(WS_B, {'github_token': 'b-github'})
    deps = settings_handler._reference_deps(WorkspaceScope(WS_A))
    assert (deps.secrets, deps.workspace) == ({'figma_token': 'a-figma'}, WorkspaceScope(WS_A))


@pytest.mark.usefixtures('world')
def test_a_workspaces_refresh_is_skipped_while_the_workspace_is_not_active(monkeypatch: pytest.MonkeyPatch):
    """A workspace being deleted gets nothing new from the settings worker either: its refresh reads nothing and
    writes nothing (7.341.00); without a status check it is skipped too (fail closed)."""
    fetched: list = []
    # A read that runs answers as a real one does, so a break that lets it run fails at the assertion below.
    monkeypatch.setattr(design_references, 'process_reference',
                        lambda *args: fetched.append(args) or {'status': 'ready'})
    before = _rows()
    event = {'action': 'design_reference_refresh', 'ref_id': REF_A, 'workspace_id': WS_A}
    deleting = design_references.process_reference_event(_table(), event, settings_handler._reference_deps,
                                                         workspace_active=lambda _scope: False)
    unchecked = design_references.process_reference_event(_table(), event, settings_handler._reference_deps)
    assert (deleting, unchecked, fetched, _rows()) == ({'status': 'skipped'}, {'status': 'skipped'}, [], before)


def _throttle_token_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every read of the token store throttled (an SSM fault the worker must not read as "no tokens")."""
    def throttled(**_request: Any) -> dict:
        raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'x'}}, 'GetParameter')

    monkeypatch.setattr(_ssm(), 'get_parameter', throttled)


@pytest.mark.usefixtures('world')
def test_a_workspaces_refresh_whose_tokens_cannot_be_read_is_an_error_to_retry(monkeypatch: pytest.MonkeyPatch):
    """An SSM fault or throttle on the workspace's tokens is never read as "no tokens" by the worker (a Figma file
    would then read as one the reader cannot open): the reference records an error saying to try again, and nothing
    is fetched. The design system's view still reads it as none (it shows only whether a token is set)."""
    _save_tokens(WS_A, {'figma_token': 'a-figma'})
    _throttle_token_reads(monkeypatch)
    fetched: list = []
    monkeypatch.setattr(design_references, 'process_reference', lambda *args: fetched.append(args))
    answer = _refresh(REF_A, settings_handler._reference_deps)
    assert answer == {'status': 'error'}
    assert fetched == []
    row = _row(f'WS#{WS_A}#SETTINGS#design_system', f'REF#{REF_A}')
    assert (row['status'], row['error']) == ('error', 'The design-tool tokens could not be read; try Fetch again')
    assert settings_handler._design_tokens(WorkspaceScope(WS_A)) == {}


@pytest.mark.usefixtures('world')
def test_a_workspaces_upload_refresh_never_waits_on_its_tokens(monkeypatch: pytest.MonkeyPatch):
    """A screenshot or HTML reference uses no design-tool token, so an unreadable token store never stops its refresh
    (7.344.00 read the tokens strictly before the reference's kind was known)."""
    ref_id = 'ref_0000000000b1'
    _screenshot(ref_id, f'{A_PREFIX}{ref_id}.png')
    _throttle_token_reads(monkeypatch)
    processed: list = []
    monkeypatch.setattr(design_references, 'process_reference',
                        lambda _table, item, deps: processed.append((item['id'], deps.secrets)) or {'status': 'ready'})
    answer = _refresh(ref_id, settings_handler._reference_deps)
    assert answer == {'status': 'ready'}
    assert processed == [(ref_id, {})]


@pytest.mark.usefixtures('world')
def test_a_workspace_with_no_saved_tokens_refreshes_with_none_never_an_error():
    """The worker's strict read tells unreadable from none: a workspace that saved no tokens (no parameter at all)
    refreshes with no tokens, as before, never the "could not be read" error (a Figma reference: a kind that reads
    them strictly, since 7.341.00). The refusal is caught before the comparison, so a worker that took none for
    unreadable fails at this assertion, naming the refusal."""
    try:
        secrets: object = settings_handler._reference_deps(WorkspaceScope(WS_A), 'figma').secrets
    except design_references.DepsUnavailable as refused:
        secrets = refused
    assert secrets == {}


@pytest.mark.usefixtures('world')
def test_a_workspaces_logo_render_is_handed_to_the_browser_naming_the_workspace(monkeypatch: pytest.MonkeyPatch):
    """Since part 2b's third slice a workspace's repository logo is drawn by the browser too, its event naming the
    workspace (the worker's own scope, from its validated event)."""
    monkeypatch.setattr(settings_handler, 'DESIGN_CAPTURE_FUNCTION', 'voc-design-capture')
    deps = settings_handler._reference_deps(WorkspaceScope(WS_A))
    assert deps.start_logo_render is not None
    logo = design_logo_render.SvgLogo('logo.svg', 'https://raw.githubusercontent.com/o/r/main/logo.svg', '<svg/>')
    assert deps.start_logo_render(design_logo_render.render_event(REF_A, logo, 'f', workspace=WorkspaceScope(WS_A)))
    (function, payload), _kwargs = INVOKES.call_args
    assert (function, payload['ref_id'], payload['workspace_id']) == ('voc-design-capture', REF_A, WS_A)


# ── A workspace's design-tool tokens (part 2b) ────────────────────────────────────────────────────────────────────

#: The parameters' prefix the settings Lambda is handed (WORKSPACE_PARAMETER_PREFIX).
PARAMETER_PREFIX: Final = '/voc/ws'


def _tokens_name(ws: str) -> str:
    return f'{PARAMETER_PREFIX}/{ws}/credentials/_design_tools'


def _stored_tokens(ws: str) -> dict | None:
    """The workspace's stored tokens parameter, or None when there is none."""
    try:
        value = _ssm().get_parameter(Name=_tokens_name(ws), WithDecryption=True)['Parameter']['Value']
    except _ssm().exceptions.ParameterNotFound:
        return None
    return json.loads(value)


def _save_tokens(ws: str, tokens: dict) -> None:
    _ssm().put_parameter(Name=_tokens_name(ws), Value=json.dumps(tokens), Type='SecureString', Overwrite=True)


def _ssm() -> Any:
    return settings_handler.get_ssm_client()


#: The deployment's design-tool tokens (its SecureString since 8.00.00, lib/utils/deployment-parameters.ts).
DEPLOYMENT_TOKENS = '/voc/design/integrations'


def _deployment_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    """The deployment's tokens' parameter and the key a save encrypts it with are configured."""
    monkeypatch.setattr(settings_handler, 'DESIGN_INTEGRATIONS_PARAMETER', DEPLOYMENT_TOKENS)
    monkeypatch.setattr(settings_handler, 'DEPLOYMENT_PARAMETER_KEY', 'arn:aws:kms:us-east-1:111111111111:key/k')


def _no_deployment_tokens(monkeypatch: pytest.MonkeyPatch) -> None:
    """The deployment's tokens are never read or written for a workspace."""
    _deployment_tokens(monkeypatch)
    monkeypatch.setattr(settings_handler, '_read_deployment_tokens',
                        lambda **_k: pytest.fail("a workspace read the deployment's tokens"))
    monkeypatch.setattr(settings_handler, '_save_deployment_tokens',
                        lambda *_a, **_k: pytest.fail("a workspace wrote the deployment's tokens"))


def test_a_workspace_admin_saves_the_workspaces_own_tokens_only(world: World, monkeypatch: pytest.MonkeyPatch):
    _no_deployment_tokens(monkeypatch)
    _save_tokens(WS_B, {'figma_token': 'b-figma'})
    status, body = world.call('PUT', '/settings/design-system/integrations', ws=WS_A, caller=ADA,
                              body={'figma_token': ' a-figma ', 'github_token': None})
    assert (status, body) == (200, {'integrations': {'figma': True, 'github': False}})
    assert _stored_tokens(WS_A) == {'figma_token': 'a-figma'}
    assert _stored_tokens(WS_B) == {'figma_token': 'b-figma'}
    [audit] = _workspace_audit(WS_A, 'design_tool_tokens')
    assert (audit['fields'], audit['actor']['sub']) == (['figma_token'], 'sub-ada')
    assert 'a-figma' not in json.dumps(audit, default=str)
    assert _workspace_audit(WS_B, 'design_tool_tokens') == []


def test_a_workspace_token_change_is_recorded_before_it_is_written(world: World, monkeypatch: pytest.MonkeyPatch):
    """A write AWS refuses is a 500 naming no token, its change already recorded: no change is without its row."""
    _no_deployment_tokens(monkeypatch)

    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'x'}}, 'PutParameter')

    monkeypatch.setattr(settings_handler, 'save_design_tools', refuse)
    status, body = world.call('PUT', '/settings/design-system/integrations', ws=WS_A, caller=ADA,
                              body={'github_token': 'a-github'})
    assert status == 500
    assert 'a-github' not in json.dumps(body)
    assert [row['fields'] for row in _workspace_audit(WS_A, 'design_tool_tokens')] == [['github_token']]
    assert _stored_tokens(WS_A) is None


def test_a_workspace_save_that_changes_nothing_writes_and_records_nothing(world: World,
                                                                         monkeypatch: pytest.MonkeyPatch):
    _no_deployment_tokens(monkeypatch)
    _save_tokens(WS_A, {'figma_token': 'a-figma'})
    status, _body = world.call('PUT', '/settings/design-system/integrations', ws=WS_A, caller=ADA,
                               body={'figma_token': 'a-figma', 'github_token': None})
    assert status == 200
    assert _ssm().get_parameter(Name=_tokens_name(WS_A))['Parameter']['Version'] == 1
    assert _workspace_audit(WS_A, 'design_tool_tokens') == []


def test_a_workspace_clears_one_token_and_keeps_the_other(world: World, monkeypatch: pytest.MonkeyPatch):
    _no_deployment_tokens(monkeypatch)
    _save_tokens(WS_A, {'figma_token': 'a-figma', 'github_token': 'a-github'})
    status, body = world.call('PUT', '/settings/design-system/integrations', ws=WS_A, caller=ADA,
                              body={'github_token': ''})
    assert (status, body) == (200, {'integrations': {'figma': True, 'github': False}})
    assert _stored_tokens(WS_A) == {'figma_token': 'a-figma'}


def test_a_workspaces_design_system_shows_whether_its_own_tokens_are_set(world: World,
                                                                         monkeypatch: pytest.MonkeyPatch):
    """Its own status only, never the token, and never another workspace's or the deployment's."""
    _no_deployment_tokens(monkeypatch)
    _save_tokens(WS_A, {'github_token': 'a-github'})
    _save_tokens(WS_B, {'figma_token': 'b-figma'})
    status, body = world.call('GET', '/settings/design-system', ws=WS_A, caller=VIC)
    assert status == 200, body
    assert body['integrations'] == {'figma': False, 'github': True}
    assert 'a-github' not in json.dumps(body)


@pytest.mark.parametrize('body', [
    pytest.param({'figma_token': 'x' * 1001}, id='a-token-over-1000-characters'),
    # Two tokens within 1,000 characters each, whose UTF-8 is over the parameter's 4,096 bytes.
    pytest.param({'figma_token': '\U0001d11e' * 600, 'github_token': '\U0001d11e' * 600}, id='over-4096-bytes'),
])
def test_a_workspace_tokens_value_over_a_limit_is_refused_and_nothing_written(
        world: World, monkeypatch: pytest.MonkeyPatch, body: dict):
    """Each token is at most 1,000 characters, and together they must fit the parameter (4,096 bytes of UTF-8)."""
    _no_deployment_tokens(monkeypatch)
    status, answer = world.call('PUT', '/settings/design-system/integrations', ws=WS_A, caller=ADA, body=body)
    assert status == 400, answer
    assert _stored_tokens(WS_A) is None
    assert _workspace_audit(WS_A, 'design_tool_tokens') == []


@pytest.mark.parametrize('variable', ['WORKSPACE_PARAMETER_PREFIX', 'WORKSPACE_PARAMETER_KEY_ARN'])
def test_a_workspaces_tokens_need_the_parameter_prefix_and_key(world: World, monkeypatch: pytest.MonkeyPatch,
                                                               variable: str):
    _no_deployment_tokens(monkeypatch)
    monkeypatch.delenv(variable)
    status, body = world.call('PUT', '/settings/design-system/integrations', ws=WS_A, caller=ADA,
                              body={'figma_token': 'a-figma'})
    assert status == 500
    assert 'a-figma' not in json.dumps(body)
    assert _stored_tokens(WS_A) is None


def test_the_deployments_tokens_are_set_as_before(world: World, monkeypatch: pytest.MonkeyPatch):
    """Without a workspace: the deployment's own tokens (its SecureString since 8.00.00), read and written whole; no
    workspace parameter."""
    _deployment_tokens(monkeypatch)
    _ssm().put_parameter(Name=DEPLOYMENT_TOKENS, Value=json.dumps({'github_token': 'dep-github'}), Type='SecureString')
    status, body = world.call('PUT', '/settings/design-system/integrations', ws=None, caller=ADA,
                              body={'figma_token': 'dep-figma'})
    assert (status, body) == (200, {'integrations': {'figma': True, 'github': True}})
    stored = _ssm().get_parameter(Name=DEPLOYMENT_TOKENS, WithDecryption=True)['Parameter']
    assert (json.loads(stored['Value']), stored['Type']) == (
        {'github_token': 'dep-github', 'figma_token': 'dep-figma'}, 'SecureString')
    assert _stored_tokens(WS_A) is None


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
