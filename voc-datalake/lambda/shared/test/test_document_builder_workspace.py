"""voc-wiki's project paths per workspace, as the 7.37.00 merge left them (docs/multi-workspace.md, the project plan).

The merge brought Revise from comments, the Prototype builder's drafts, feedback and incorporation, and the document
canvas's series checks. What reads or writes a project through the version stores is threaded (a keyword-only
``workspace``, None giving the request sent before): ``series_head_version``, ``require_series_head``,
``revise_document``, ``prototype_drafts.series_head`` / ``drafted_base`` and the draft's object key. A series'
feedback (``prototype_feedback.series_pins`` / ``read_feedback``) reads its scope's versions and pins since 3h-S7's
first part, and the store (``PrototypeStore``, a version's object and its pin form) its scope since the second. What
reads the deployment's job rows or draft objects, or an incorporation's pins, refuses a workspace
(``NotPerWorkspaceError``) before anything is sent, under ``PROTOTYPE_BUILDER_STORE``, until the rest of 3h-S7. Revise
from comments' evidence and pass take the workspace since 3h-S8 part 3 (api/test/test_document_assists_workspace.py).
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any
from unittest.mock import MagicMock

import pytest
from moto import mock_aws

from shared import (
    document_history,
    document_versions,
    prototype_drafts,
    prototype_feedback,
    prototype_incorporation,
    prototype_versions,
)
from shared.exceptions import ConflictError, NotFoundError
from shared.project_keys import (
    PROTOTYPE_BUILDER_STORE,
    NotPerWorkspaceError,
    document_listing,
    project_pk,
)
from shared.prototypes import prototype_draft_s3_key, prototype_draft_signed_url
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
SCOPES = (None, A, B)
PROJECT = 'proj_shared_id'
STAMP = '2026-11-15T09:00:00+00:00'
STORE_BUCKET = 'voc-raw-store-test'
ACTOR = {'sub': 'sub-ada', 'kind': 'user'}


@pytest.fixture
def table():
    with mock_aws():
        projects = create_pk_sk_table('voc-projects-builder-test')
        metas = [{'pk': project_pk(PROJECT, workspace=scope), 'sk': 'META', 'project_id': PROJECT,
                  'document_count': 0} for scope in SCOPES]
        for meta in metas:
            projects.put_item(Item=meta)
        yield projects


def _version(table, scope, allocation: str) -> dict[str, Any]:
    return document_versions.persist_versioned_document(
        table, PROJECT, 'prd', 'Trail map', allocation,
        {'created_at': STAMP, 'content': f'Trail map in {allocation}.', **document_listing(PROJECT, STAMP,
                                                                                          workspace=scope)},
        workspace=scope)


# ── Threaded: the series head and the revised version ───────────────────────

def test_each_scope_reads_its_own_series_head(table):
    _version(table, None, 'job_1')
    _version(table, A, 'job_1')
    _version(table, A, 'job_2')
    heads = [document_versions.series_head_version(table, PROJECT, 'prd', 'Trail map', workspace=scope)
             for scope in SCOPES]
    assert heads == [1, 2, 0]


def test_a_revise_checks_and_writes_the_next_version_in_its_own_workspace(table):
    _version(table, None, 'job_1')
    _version(table, A, 'job_1')
    head = _version(table, A, 'job_2')
    document_history.require_series_head(table, PROJECT, head, workspace=A)
    with pytest.raises(ConflictError):
        document_history.require_series_head(table, PROJECT, head, workspace=None)
    revised = document_history.revise_document(
        table, PROJECT, head, 'Trail map, revised.', revise_id='r1', now=STAMP, actor=ACTOR,
        llm_metadata={'model': 'model-a', 'prompt_version': '1.0.0'}, workspace=A)
    assert (revised['pk'], revised['version']) == (project_pk(PROJECT, workspace=A), 3)
    heads = [document_versions.series_head_version(table, PROJECT, 'prd', 'Trail map', workspace=scope)
             for scope in SCOPES]
    assert heads == [1, 3, 0]


def test_a_drafts_base_is_read_in_its_own_workspace(table):
    _version(table, None, 'job_1')
    head = _version(table, A, 'job_1')
    assert prototype_drafts.series_head(table, PROJECT, head, workspace=A)['pk'] == project_pk(PROJECT, workspace=A)
    assert prototype_drafts.drafted_base(table, PROJECT, head, {'base_document_id': head['document_id']},
                                         workspace=A) == prototype_drafts.series_head(table, PROJECT, head,
                                                                                      workspace=A)
    with pytest.raises(NotFoundError, match='Prototype not found'):
        prototype_drafts.series_head(table, PROJECT, head, workspace=B)


def test_a_drafts_object_key_is_under_its_workspace_and_never_signed():
    assert prototype_draft_s3_key('p1', 'job_1', workspace=None) == 'prototypes/p1/drafts/job_1.html'
    assert prototype_draft_s3_key('p1', 'job_1', workspace=A) == f'ws/{A.ws}/prototypes/p1/drafts/job_1.html'
    assert prototype_draft_signed_url('p1', 'job_1', 'https://cdn.example/prototypes', workspace=A) is None


def _prototype_version(table, scope, allocation: str) -> dict[str, Any]:
    return document_versions.persist_versioned_document(
        table, PROJECT, 'prototype', 'Checkout', allocation,
        {'created_at': STAMP, 'content': '', **document_listing(PROJECT, STAMP, workspace=scope)}, workspace=scope)


def _pin(pins, scope, document_id: str, text: str) -> None:
    from shared import prototype_pins

    form_id = prototype_pins.pin_form_id(document_id)
    pins.put_item(Item={**prototype_pins.pin_key(form_id, 'pin_20261115090000000000abc123', workspace=scope),
                        'pin_id': 'pin_20261115090000000000abc123', 'form_id': form_id, 'document_id': document_id,
                        'status': 'open', 'flagged': False, 'comment': text, 'anchor': {'selector': '#pay'},
                        'replies': [], 'created_at': STAMP})


def test_a_series_feedback_reads_its_own_workspaces_versions_and_pins(table):
    """A holds two versions of the series, the deployment one of the same title. A document id is a function of the
    project id, the type and the allocation only, so A's v1 and the deployment's v1 share their id and their pin form
    id: A's feedback still reads A's two versions and A's pins only."""
    deployment_v1 = _prototype_version(table, None, 'job_1')
    a_v1 = _prototype_version(table, A, 'job_1')
    a_v2 = _prototype_version(table, A, 'job_2')
    assert a_v1['document_id'] == deployment_v1['document_id']
    pins = create_pk_sk_table('voc-aggregates-builder-test')
    _pin(pins, None, deployment_v1['document_id'], 'the deployment pin')
    _pin(pins, A, a_v1['document_id'], 'A first')
    _pin(pins, A, a_v2['document_id'], 'A second')
    answer = prototype_feedback.read_feedback(table, pins, PROJECT, a_v2, workspace=A)
    assert [entry['version'] for entry in answer['versions_read']] == [2, 1]
    texts = sorted(pin['text'] for group in answer['groups'] for item in group['items'] for pin in item['pins'])
    assert texts == ['A first', 'A second']
    assert [pin['comment'] for pin in prototype_feedback.series_pins(table, pins, PROJECT, a_v2, workspace=A)] == [
        'A second', 'A first']
    deployment = prototype_feedback.read_feedback(table, pins, PROJECT, deployment_v1, workspace=None)
    assert [entry['version'] for entry in deployment['versions_read']] == [1]
    assert deployment['pin_count'] == 1


def test_a_workspace_stores_version_lives_under_its_own_keys(table):
    """3h-S7's store: a workspace's next version is its project's row, its object under ``ws/{ws}/`` and its pin form
    in its forms partition under its own form id, which the row names; the deployment's of the same ids untouched."""
    import boto3

    from shared import prototype_pins

    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=STORE_BUCKET)
    pins = create_pk_sk_table('voc-aggregates-store-test')
    lookups = create_pk_sk_table('voc-workspaces-store-test')
    store = prototype_versions.PrototypeStore(table=table, pins_table=pins, s3=s3, bucket=STORE_BUCKET, api_base=None,
                                              workspace=A, lookups=lookups)
    source = _prototype_version(table, A, 'job_1')
    item = prototype_versions.version_from_html(store, PROJECT, source, '<!DOCTYPE html><html><body>A</body></html>',
                                                allocation_id='job_2', now=STAMP, provenance={'edit_kind': 'edit'})
    own = prototype_pins.scoped_pin_form_id(item['document_id'], workspace=A)
    row = dict(item)
    assert (row['pk'], row['version'], row[prototype_pins.PIN_FORM_FIELD]) == (project_pk(PROJECT, workspace=A), 2, own)
    keys = [o.get('Key') for o in s3.list_objects_v2(Bucket=STORE_BUCKET).get('Contents', [])]
    assert keys == [f'ws/{A.ws}/prototypes/{PROJECT}/{item["document_id"]}.html']
    assert [(row['pk'], row['sk']) for row in pins.scan()['Items']] == [(f'WS#{A.ws}#FEEDBACK_FORM', f'FORM#{own}')]
    assert own in prototype_versions.version_html(s3, STORE_BUCKET, PROJECT, item, workspace=A)


def test_a_workspace_store_without_the_workspaces_table_is_refused():
    """A workspace's store must be able to claim its pin forms' lookup rows (3h-S7's submit part): without the
    workspaces table it is never built (the deployment's needs none)."""
    from shared.exceptions import ConfigurationError

    with pytest.raises(ConfigurationError, match='workspaces table'):
        prototype_versions.PrototypeStore(table='t', pins_table='p', s3='s', bucket=STORE_BUCKET, api_base=None,
                                          workspace=A)
    assert prototype_versions.PrototypeStore(table='t', pins_table='p', s3='s', bucket=STORE_BUCKET, api_base=None,
                                             workspace=None).lookups is None


def test_a_workspace_stores_pin_form_holds_its_public_lookup_row_once(table):
    """The form's ``FORM#{id}`` lookup row names the workspace (the public submit routes its pins there); a replayed
    save holds it as it is; a row naming another workspace is never overwritten (Unroutable)."""
    import boto3

    from shared import prototype_pins
    from shared.workspace_routing import Unroutable, hold_lookup, lookup_key

    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=STORE_BUCKET)
    pins = create_pk_sk_table('voc-aggregates-lookup-test')
    lookups = create_pk_sk_table('voc-workspaces-lookup-test')
    store = prototype_versions.PrototypeStore(table=table, pins_table=pins, s3=s3, bucket=STORE_BUCKET, api_base=None,
                                              workspace=A, lookups=lookups)
    source = _prototype_version(table, A, 'job_1')
    item = prototype_versions.version_from_html(store, PROJECT, source, '<!DOCTYPE html><html><body>A</body></html>',
                                                allocation_id='job_2', now=STAMP, provenance={'edit_kind': 'edit'})
    own = prototype_pins.scoped_pin_form_id(item['document_id'], workspace=A)
    row = lookups.get_item(Key=lookup_key(own)).get('Item')
    assert row is not None
    assert row.get('workspace_id') == A.ws
    hold_lookup(lookups, own, A, '2026-11-16T09:00:00+00:00')
    assert lookups.get_item(Key=lookup_key(own)).get('Item') == row
    with pytest.raises(Unroutable):
        hold_lookup(lookups, own, B, STAMP)
    assert lookups.get_item(Key=lookup_key(own)).get('Item') == row


# ── Refused: the deployment's pin forms, job rows and objects ─────

def _refusals() -> list[tuple[str, str, Callable[[Any], Any]]]:
    document = {'document_id': 'doc_1', 'version': 1}
    def store(handle: Any) -> prototype_versions.PrototypeStore:
        return prototype_versions.PrototypeStore(table=handle, pins_table=handle, s3=handle, bucket=STORE_BUCKET,
                                                 api_base=None, workspace=A, lookups=handle)

    return [
        ('draft_config', PROTOTYPE_BUILDER_STORE,
         lambda handle: prototype_drafts.draft_config(store(handle), PROJECT, document, ('instruction', 'x'), None)),
        ('apply_draft', PROTOTYPE_BUILDER_STORE,
         lambda handle: prototype_drafts.apply_draft(store(handle), PROJECT, {'job_id': 'job_1'}, {}, document,
                                                     now=STAMP, actor=ACTOR)),
        ('put_draft_html', PROTOTYPE_BUILDER_STORE,
         lambda handle: prototype_drafts.put_draft_html(handle, 'b', PROJECT, 'job_1', '<html>', workspace=A)),
        ('record_draft', PROTOTYPE_BUILDER_STORE,
         lambda handle: prototype_drafts.record_draft(handle, PROJECT, 'job_1', {}, workspace=A)),
        ('draft_object_exists', PROTOTYPE_BUILDER_STORE,
         lambda handle: prototype_drafts.draft_object_exists(handle, 'b', PROJECT, 'job_1', workspace=A)),
        ('selected_pins', PROTOTYPE_BUILDER_STORE,
         lambda handle: prototype_incorporation.selected_pins(handle, handle, PROJECT, document, ['pin_1'],
                                                              workspace=A)),
        ('incorporate', PROTOTYPE_BUILDER_STORE,
         lambda handle: prototype_incorporation.incorporate(
             handle, draft_id='job_1', accepted=[{'pin_id': 'pin_1', 'form_id': 'form_1'}],
             outcomes=[{'pin_id': 'pin_1', 'outcome': 'done'}], new_document_id='doc_2', actor=ACTOR,
             llm_metadata=None, now=STAMP, workspace=A)),
    ]


@pytest.mark.parametrize(('name', 'store', 'call'), _refusals(), ids=[entry[0] for entry in _refusals()])
def test_a_workspace_is_refused_before_anything_is_sent(name, store, call):
    handle = MagicMock()
    with pytest.raises(NotPerWorkspaceError, match=f'^{store} is not per workspace yet$'):
        call(handle)
    assert handle.mock_calls == [], name
