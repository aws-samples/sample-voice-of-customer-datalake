"""voc-wiki's project paths per workspace, as the 7.37.00 merge left them (docs/multi-workspace.md, the project plan).

The merge brought Revise from comments, the Prototype builder's drafts, feedback and incorporation, and the document
canvas's series checks. What reads or writes a project through the version stores is threaded (a keyword-only
``workspace``, None giving the request sent before): ``series_head_version``, ``require_series_head``,
``revise_document``, ``prototype_drafts.series_head`` / ``drafted_base`` and the draft's object key. A series'
feedback (``prototype_feedback.series_pins`` / ``read_feedback``) reads its scope's versions and pins since 3h-S7's
first part, and the store (``PrototypeStore``, a version's object and its pin form) its scope since the second. A
draft's start, its job and its Apply (its config and pins, its job row and object, its version and its marks and
replies) take their scope since 3h-S7's drafts (the routes' suite: api/test/test_prototype_drafts_workspace.py; the
job's: jobs/document_generator/test/test_prototype_draft_workspace.py). Revise
from comments' evidence and pass take the workspace since 3h-S8 part 3 (api/test/test_document_assists_workspace.py).
"""
from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest
from moto import mock_aws

from shared import (
    document_history,
    document_versions,
    prototype_drafts,
    prototype_feedback,
    prototype_versions,
)
from shared.exceptions import ConflictError, NotFoundError
from shared.project_keys import (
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
#: An API base the pin submit URL accepts (shared/prototype_pins.py ``_API_BASE_RE``).
API_BASE = 'https://abcde12345.execute-api.us-east-1.amazonaws.com/prod'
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


def test_a_drafts_object_key_and_signed_path_are_under_its_workspace():
    """Since 7.356.00 a workspace's draft is signed on its own path, the key one to one (never the deployment's)."""
    assert prototype_draft_s3_key('p1', 'job_1', workspace=None) == 'prototypes/p1/drafts/job_1.html'
    assert prototype_draft_s3_key('p1', 'job_1', workspace=A) == f'ws/{A.ws}/prototypes/p1/drafts/job_1.html'
    # sign_url's own signature: a workspace's link is signed for the workspace link (test_workspace_link_seconds.py).
    with patch('shared.cloudfront_signing.sign_url', side_effect=lambda url, **_: url):
        assert prototype_draft_signed_url('p1', 'job_1', 'https://cdn.example/prototypes', workspace=A) == (
            f'https://cdn.example/ws/{A.ws}/prototypes/p1/drafts/job_1.html')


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


def test_a_selected_pin_names_the_form_its_version_lists_it_from_never_the_deployments_formula(table):
    """A workspace version's pin form is the one its row stores (``scoped_pin_form_id``). A pin listed from that form
    whose own row lacks a ``form_id`` (a row written before the field, or cut short) is still accepted with that form,
    so Apply marks and replies to it where it lives: never the deployment's ``pin_form_id`` of its document id, the
    partition a deployment pin of the same id would be in (red when selected_pins falls back to that formula)."""
    from shared import prototype_incorporation, prototype_pins

    version = _prototype_version(table, A, 'job_1')
    form_id = prototype_pins.scoped_pin_form_id(version['document_id'], workspace=A)
    table.update_item(Key={'pk': version['pk'], 'sk': version['sk']}, UpdateExpression='SET #f = :f',
                      ExpressionAttributeNames={'#f': prototype_pins.PIN_FORM_FIELD},
                      ExpressionAttributeValues={':f': form_id})
    version[prototype_pins.PIN_FORM_FIELD] = form_id
    assert form_id != prototype_pins.pin_form_id(version['document_id'])
    pins = create_pk_sk_table('voc-aggregates-builder-test')
    pin_id = 'pin_20261115090000000000abc123'
    pins.put_item(Item={**prototype_pins.pin_key(form_id, pin_id, workspace=A), 'pin_id': pin_id,
                        'document_id': version['document_id'], 'status': 'open', 'flagged': False, 'comment': 'A pin',
                        'replies': [], 'created_at': STAMP})
    accepted, withheld = prototype_incorporation.selected_pins(table, pins, PROJECT, version, [pin_id], workspace=A)
    assert withheld == []
    assert accepted == [{'pin_id': pin_id, 'form_id': form_id, 'document_id': version['document_id'], 'version': 1}]


def test_a_workspace_stores_version_lives_under_its_own_keys(table):
    """3h-S7's store: a workspace's next version is its project's row, its object under ``ws/{ws}/`` and its pin form
    in its forms partition under its own form id, which the row names; the deployment's of the same ids untouched."""
    from shared import prototype_pins

    s3, pins, _lookups, _store, item = _a_store_and_its_version_two(table, 'store')
    own = prototype_pins.scoped_pin_form_id(item['document_id'], workspace=A)
    row = dict(item)
    assert (row['pk'], row['version'], row[prototype_pins.PIN_FORM_FIELD]) == (project_pk(PROJECT, workspace=A), 2, own)
    keys = [o.get('Key') for o in s3.list_objects_v2(Bucket=STORE_BUCKET).get('Contents', [])]
    assert keys == [f'ws/{A.ws}/prototypes/{PROJECT}/{item["document_id"]}.html']
    assert [(row['pk'], row['sk']) for row in pins.scan()['Items']] == [(f'WS#{A.ws}#FEEDBACK_FORM', f'FORM#{own}')]
    assert own in prototype_versions.version_html(s3, STORE_BUCKET, PROJECT, item, workspace=A)


def _a_store_and_its_version_two(table: Any, suffix: str) -> tuple[Any, Any, Any, Any, dict]:
    """Workspace A's prototype store over moto (its bucket, pins and lookups tables, named by ``suffix``) and the
    version 2 it makes from version 1's HTML: ``(s3, pins, lookups, store, item)``."""
    import boto3

    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=STORE_BUCKET)
    pins = create_pk_sk_table(f'voc-aggregates-{suffix}-test')
    lookups = create_pk_sk_table(f'voc-workspaces-{suffix}-test')
    store = prototype_versions.PrototypeStore(table=table, pins_table=pins, s3=s3, bucket=STORE_BUCKET, api_base=None,
                                              workspace=A, lookups=lookups)
    source = _prototype_version(table, A, 'job_1')
    item = prototype_versions.version_from_html(store, PROJECT, source, '<!DOCTYPE html><html><body>A</body></html>',
                                                allocation_id='job_2', now=STAMP, provenance={'edit_kind': 'edit'})
    return s3, pins, lookups, store, item


def test_a_save_whose_form_id_another_workspace_holds_is_a_409_and_writes_nothing(table):
    """A lookup row for the version's form id already naming another workspace (``hold_lookup``'s Unroutable; it
    cannot happen for a scoped id, and nothing is overwritten if it ever does) is a 409 the caller can read, never a
    500, and no form, object or version is written (red with Unroutable left unmapped)."""
    import boto3

    from shared import prototype_pins
    from shared.document_versions import versioned_document_id
    from shared.prototypes import prototype_s3_key
    from shared.workspace_routing import lookup_key

    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=STORE_BUCKET)
    pins = create_pk_sk_table('voc-aggregates-taken-test')
    lookups = create_pk_sk_table('voc-workspaces-taken-test')
    store = prototype_versions.PrototypeStore(table=table, pins_table=pins, s3=s3, bucket=STORE_BUCKET, api_base=None,
                                              workspace=A, lookups=lookups)
    source = _prototype_version(table, A, 'job_1')
    doc_id = versioned_document_id(PROJECT, 'prototype', 'job_2')
    form_id = prototype_pins.scoped_pin_form_id(doc_id, workspace=A)
    lookups.put_item(Item={**lookup_key(form_id), 'workspace_id': B.ws, 'created_at': STAMP})
    with pytest.raises(ConflictError) as refused:
        prototype_versions.version_from_html(store, PROJECT, source, '<!DOCTYPE html><html><body>A</body></html>',
                                             allocation_id='job_2', now=STAMP, provenance={'edit_kind': 'edit'})
    assert str(refused.value) == prototype_versions.PIN_FORM_TAKEN_MESSAGE
    assert lookups.get_item(Key=lookup_key(form_id)).get('Item', {}).get('workspace_id') == B.ws  # B's, as it was
    assert pins.scan()['Items'] == []
    assert 'Contents' not in s3.list_objects_v2(Bucket=STORE_BUCKET, Prefix=prototype_s3_key(PROJECT, doc_id,
                                                                                               workspace=A))
    assert table.get_item(Key={'pk': source['pk'], 'sk': f'PROTOTYPE#{doc_id}'}).get('Item') is None


def test_a_workspace_versions_object_names_its_own_forms_submit_url(table):
    """Through the version's own put (``version_from_html`` -> ``put_prototype_html``), with the API base configured,
    the object's metadata (which the prototype CSP reads for its one connect-src) names the workspace's own form's
    submit URL, never the deployment's formula's (red with the put's metadata built for the deployment)."""
    import boto3

    from shared import prototype_pins
    from shared.prototypes import prototype_s3_key

    s3 = boto3.client('s3', region_name='us-east-1')
    s3.create_bucket(Bucket=STORE_BUCKET)
    store = prototype_versions.PrototypeStore(
        table=table, pins_table=create_pk_sk_table('voc-aggregates-meta-test'), s3=s3, bucket=STORE_BUCKET,
        api_base=API_BASE, workspace=A, lookups=create_pk_sk_table('voc-workspaces-meta-test'))
    item = prototype_versions.version_from_html(store, PROJECT, _prototype_version(table, A, 'job_1'),
                                                '<!DOCTYPE html><html><body>A</body></html>',
                                                allocation_id='job_2', now=STAMP, provenance={'edit_kind': 'edit'})
    head = s3.head_object(Bucket=STORE_BUCKET, Key=prototype_s3_key(PROJECT, item['document_id'], workspace=A))
    own = prototype_pins.scoped_pin_form_id(item['document_id'], workspace=A)
    expected = prototype_pins.pin_submit_url(own, API_BASE)
    assert expected is not None
    assert head['Metadata'].get(prototype_pins.PIN_SUBMIT_URL_METADATA_KEY) == expected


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
    from shared import prototype_pins
    from shared.workspace_routing import Unroutable, hold_lookup, lookup_key

    _s3, _pins, lookups, _store, item = _a_store_and_its_version_two(table, 'lookup')
    own = prototype_pins.scoped_pin_form_id(item['document_id'], workspace=A)
    row = lookups.get_item(Key=lookup_key(own)).get('Item')
    assert row is not None
    assert row.get('workspace_id') == A.ws
    hold_lookup(lookups, own, A, '2026-11-16T09:00:00+00:00')
    assert lookups.get_item(Key=lookup_key(own)).get('Item') == row
    with pytest.raises(Unroutable):
        hold_lookup(lookups, own, B, STAMP)
    assert lookups.get_item(Key=lookup_key(own)).get('Item') == row
