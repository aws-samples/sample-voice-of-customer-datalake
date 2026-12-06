"""A prototype's draft job in a workspace (3h-S7's drafts part 2; docs/multi-workspace.md, "3h, the switch").

``draft_prototype`` is a per-workspace work (``_per_workspace_work``): a job whose event names A runs with
``ctx.workspace`` A, and everything it reads and writes is A's: the base version and its HTML under ``ws/{ws}/``, the
pins of a feedback draft in A's own pin partitions, the project's name, the job row (``WS#{ws}#PROJECT#…``) and the
draft's object (``ws/{ws}/prototypes/{project}/drafts/{job}.html``). Since 3h-S7's data item its design system and
company logo are A's own too (its ``WS#{ws}#SETTINGS#design_system`` row and a logo object under
``ws/{ws}/company-context/design/``), never the deployment's, and a row naming another scope's logo key gives no logo
and reads no object. Against moto, the model
stubbed, over the draft mode's world (test_prototype_draft_mode.py), with the deployment holding the same ids beside A.
"""
import base64
from typing import Any, Final
from unittest.mock import MagicMock, patch

from jobs.document_generator import handler as H
from jobs.document_generator.test.test_prototype_draft_mode import BUCKET, INSTRUCTION, JOB, PROJECT, World, world
from shared.company_context import design_system_key
from shared.company_logo import LOGO_INSTRUCTION, LOGO_PLACEHOLDER
from shared.converse import ConverseResult
from shared.document_versions import persist_versioned_document, versioned_document_id
from shared.prototype_drafts import KIND_FEEDBACK
from shared.prototype_pins import inject_pin_widget, pin_key, scoped_pin_form_id
from shared.prototypes import prototype_draft_s3_key, prototype_s3_key
from shared.ws_repo import WorkspaceScope

__all__ = ['world']  # the draft mode's world, which this file's cases build on

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
A: Final = WorkspaceScope(WS)
PIN: Final = 'pin_20261101090000000001a1b2c3'
#: The real org sections, taken at import: the draft mode's world patches them to nothing for every case.
REAL_ORG_SECTIONS: Final = H._prototype_org_sections


def _base(world: World, scope: WorkspaceScope | None, words: str, *, row: bool = True) -> dict | None:
    """The first version of the same prototype in ``scope``: its object, and its row unless ``row`` is False."""
    doc_id = versioned_document_id(PROJECT, 'prototype', 'job_build')
    page = inject_pin_widget(f'<!DOCTYPE html><html><body><aside>{words}</aside></body></html>',
                             scoped_pin_form_id(doc_id, workspace=scope))
    world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, doc_id, workspace=scope), Body=page.encode())
    if not row:
        return None
    return persist_versioned_document(world.projects, PROJECT, 'prototype', 'Checkout', 'job_build', {
        'content': '', 'prototype_format': 'html', 'created_at': '2026-05-01T00:00:00+00:00'}, workspace=scope)


def _seed(world: World) -> dict:
    """A's project (its META and its first version), and under the deployment's key of the same ids an object with
    other words but no row (the draft mode's world holds the deployment's META): a wrong-scope row read finds no
    base, a wrong-scope HTML read the deployment's words. A's version is the base."""
    world.projects.put_item(Item={'pk': f'WS#{WS}#PROJECT#{PROJECT}', 'sk': 'META', 'project_id': PROJECT,
                                  'name': 'Shop in A', 'document_count': 0})
    _base(world, None, 'deployment summary', row=False)
    base = _base(world, A, 'A summary')
    assert base is not None
    return base


def _job(world: World, base: dict, **config: Any) -> dict:
    doc_config = {'doc_type': 'draft_prototype', 'base_document_id': base['document_id'],
                  'base_version': int(base['version']), 'instruction': INSTRUCTION, **config}
    world.jobs.put_item(Item={'pk': f'WS#{WS}#PROJECT#{PROJECT}', 'sk': f'JOB#{JOB}', 'job_id': JOB,
                              'project_id': PROJECT, 'job_type': 'draft_prototype', 'status': 'pending',
                              'doc_config': doc_config})
    return doc_config


def _run(doc_config: dict) -> dict:
    return H.handle_job({'project_id': PROJECT, 'job_id': JOB, 'doc_config': doc_config, 'workspace_id': WS})


def _row(world: World, scope: str) -> dict:
    return world.jobs.get_item(Key={'pk': f'{scope}PROJECT#{PROJECT}', 'sk': f'JOB#{JOB}'}).get('Item', {})


def test_the_draft_work_takes_a_workspace():
    assert H._per_workspace_work({'doc_type': 'draft_prototype'}) is True


def test_a_workspaces_draft_is_drafted_from_its_base_and_stored_under_its_own_keys(world):
    """A's base HTML is the prompt's (never the deployment's of the same ids), the project's name is A's, the detail is
    on A's job row and the object under A's prefix; the deployment's draft key holds nothing."""
    base = _seed(world)
    answer = _run(_job(world, base))
    assert answer == {'success': True, 'draft_id': JOB}
    prompt = world.prompt()
    assert ('A summary' in prompt, 'deployment summary' in prompt, 'Shop in A' in prompt) == (True, False, True)
    row = _row(world, f'WS#{WS}#')
    assert (row.get('status'), row.get('draft', {}).get('base_document_id')) == ('completed', base['document_id'])
    keys = sorted(o['Key'] for o in world.s3.list_objects_v2(Bucket=BUCKET).get('Contents', []))
    assert prototype_draft_s3_key(PROJECT, JOB, workspace=A) in keys
    assert prototype_draft_s3_key(PROJECT, JOB, workspace=None) not in keys


def test_a_workspaces_feedback_draft_sends_its_own_pins(world):
    """The accepted pin is read again from A's own pin partition: its comment is in the prompt, never the deployment
    pin's of the same form and pin ids."""
    base = _seed(world)
    form_id = scoped_pin_form_id(base['document_id'], workspace=A)
    for scope, comment in ((A, 'A pin comment'), (None, 'deployment pin comment')):
        world.pins.put_item(Item={**pin_key(form_id, PIN, workspace=scope), 'pin_id': PIN, 'form_id': form_id,
                                  'document_id': base['document_id'], 'status': 'open', 'flagged': False,
                                  'comment': comment, 'anchor': {'selector': '#total', 'route': '/checkout'},
                                  'replies': [], 'created_at': '2026-05-02T00:00:00+00:00'})
    accepted = [{'pin_id': PIN, 'form_id': form_id, 'document_id': base['document_id'], 'version': 1}]
    _run(_job(world, base, kind=KIND_FEEDBACK, pins=accepted))
    prompt = world.prompt()
    assert ('A pin comment' in prompt, 'deployment pin comment' in prompt) == (True, False)


#: A PNG as the logo upload stores it (the type comes from the bytes); A's told from the others by its last bytes.
PNG: Final = b'\x89PNG\r\n\x1a\n' + b'\x00' * 32
PNG_A: Final = b'\x89PNG\r\n\x1a\n' + b'\x00' * 29 + b'AAA'
LOGO_A: Final = f'ws/{WS}/company-context/design/logo_aaaaaaaaaaaa.png'
LOGO_DEPLOYMENT: Final = 'company-context/design/logo_dddddddddddd.png'
LOGO_B: Final = 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9/company-context/design/logo_bbbbbbbbbbbb.png'


def _design(world: World, scope: WorkspaceScope | None, **fields: Any) -> None:
    """``scope``'s design system row, as the settings API stores it (its config key, in the aggregates table)."""
    world.pins.put_item(Item={**design_system_key(workspace=scope), **fields})


def _logos(world: World) -> MagicMock:
    """A's, B's and the deployment's logo objects, and a spy on every GetObject the job makes."""
    for key in (LOGO_B, LOGO_DEPLOYMENT):
        world.s3.put_object(Bucket=BUCKET, Key=key, Body=PNG)
    world.s3.put_object(Bucket=BUCKET, Key=LOGO_A, Body=PNG_A)
    return MagicMock(wraps=world.s3.get_object)


def _read_keys(spy: MagicMock) -> list[str]:
    return [call.kwargs['Key'] for call in spy.call_args_list]


def test_a_workspaces_draft_reads_its_own_design_system_never_the_deployments(world):
    """A's draft's prompt carries A's design system, never the deployment's (red with the deployment's read for A,
    as before 3h-S7's data item, or none read, as in 7.359.00)."""
    base = _seed(world)
    _design(world, A, guidelines='Rounded corners, as A writes them.')
    _design(world, None, guidelines='Square corners, as the deployment writes them.')
    with patch.object(H, '_prototype_org_sections', REAL_ORG_SECTIONS):
        assert _run(_job(world, base)) == {'success': True, 'draft_id': JOB}
    prompt = world.prompt()
    assert ('Rounded corners, as A writes them.' in prompt,
            'Square corners, as the deployment writes them.' in prompt) == (True, False)


def test_a_workspaces_draft_reads_its_own_company_logo_never_the_deployments(world):
    """A's row names A's logo: the job reads that object, tells the model to place it and inlines A's bytes where
    it did, recording it (Apply copies the record to the version); the deployment's logo object is never read (red
    with the deployment's row or key read for A)."""
    base = _seed(world)
    _design(world, A, logo_s3_key=LOGO_A)
    _design(world, None, logo_s3_key=LOGO_DEPLOYMENT)
    spy = _logos(world)
    page = f'<!DOCTYPE html><html><body><img src="{LOGO_PLACEHOLDER}" alt="Company logo"></body></html>'
    placed = f'<change_summary>Home: the logo</change_summary>{page}'
    world.converse.return_value = ConverseResult(text=placed, model_id='model-that-answered')
    with patch.object(world.s3, 'get_object', spy):
        assert _run(_job(world, base)) == {'success': True, 'draft_id': JOB}
    assert (LOGO_A in _read_keys(spy), LOGO_DEPLOYMENT in _read_keys(spy)) == (True, False)
    assert LOGO_INSTRUCTION in world.prompt()
    assert _row(world, f'WS#{WS}#').get('draft', {}).get('company_logo') == {'included': True}
    stored = world.s3.get_object(Bucket=BUCKET, Key=prototype_draft_s3_key(PROJECT, JOB, workspace=A))
    assert base64.b64encode(PNG_A).decode() in stored['Body'].read().decode()


def test_a_workspace_row_naming_another_scopes_logo_gives_no_logo_and_reads_nothing(world):
    """A row in A naming the deployment's logo key, or B's, is not A's logo: no logo, and neither object is fetched
    (red with the key's scope unchecked)."""
    base = _seed(world)
    _design(world, A, logo_s3_key=LOGO_DEPLOYMENT, logo_pending_s3_key=LOGO_B)
    spy = _logos(world)
    with patch.object(world.s3, 'get_object', spy):
        assert _run(_job(world, base)) == {'success': True, 'draft_id': JOB}
    assert not {LOGO_DEPLOYMENT, LOGO_B} & set(_read_keys(spy))
    assert LOGO_INSTRUCTION not in world.prompt()
    assert _row(world, f'WS#{WS}#').get('draft', {}).get('company_logo') == {'included': None}


def test_a_workspaces_replayed_draft_finds_its_own_attempt(world):
    """A second delivery finds A's detail and A's object: no second model call."""
    base = _seed(world)
    doc_config = _job(world, base)
    _run(doc_config)
    world.jobs.update_item(Key={'pk': f'WS#{WS}#PROJECT#{PROJECT}', 'sk': f'JOB#{JOB}'},
                           UpdateExpression='SET #s = :pending', ExpressionAttributeNames={'#s': 'status'},
                           ExpressionAttributeValues={':pending': 'pending'})
    world.converse.reset_mock()
    assert _run(doc_config) == {'success': True, 'draft_id': JOB}
    world.converse.assert_not_called()
