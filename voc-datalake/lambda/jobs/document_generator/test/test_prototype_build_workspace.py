"""A prototype's build job in a workspace (3h-S7's build; docs/multi-workspace.md, "3h, the switch").

``build_prototype`` is a per-workspace work (``_per_workspace_work``): a job whose event names A runs with
``ctx.workspace`` A, and everything it reads and writes is A's: the PRD it builds from, the project's name, the version
and its listing (``WS#{ws}#PROJECT#…``), its object under ``ws/{ws}/prototypes/``, and its pin form in A's forms
partition under A's own form id (``scoped_pin_form_id``), whose public lookup row in voc-workspaces is claimed first,
naming A (shared/workspace_routing.py ``hold_lookup``), and which the version names (``PIN_FORM_FIELD``). Against moto,
the model stubbed, over the draft mode's world (test_prototype_draft_mode.py), with the deployment holding a PRD and a
project under the same ids beside A.
"""
from collections.abc import Iterator
from typing import Any, Final
from unittest.mock import MagicMock, patch

import boto3
import pytest

from jobs.document_generator import handler as H
from jobs.document_generator.test.test_prototype_draft_mode import BUCKET, PROJECT, World, world
from jobs.workspace_export.project_fields import EXCLUDED, EXPORTED
from shared.actor_stamp import REQUESTED_BY_CONFIG
from shared.document_versions import persist_versioned_document, versioned_document_id
from shared.exceptions import ServiceError
from shared.product_sources import product_doc_extracted_key
from shared.project_keys import PRODUCT_CONTEXT_SK, PRODUCT_DOC_SK_PREFIX, document_listing, project_pk
from shared.prototype_pins import (
    PIN_FORM_FIELD,
    PIN_SUBMIT_API_BASE_ENV,
    PIN_SUBMIT_URL_METADATA_KEY,
    WIDGET_START,
    pin_form_id,
    pin_forms_pk,
    pin_submit_url,
    scoped_pin_form_id,
)
from shared.prototype_walkthrough import extract_steps, inject_walkthrough
from shared.prototypes import prototype_s3_key
from shared.test.moto_tables import create_pk_sk_table
from shared.workspace_routing import lookup_key
from shared.ws_repo import WorkspaceScope

__all__ = ['world']  # the draft mode's world, which this file's cases build on

WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: The real prompt sections (the draft mode's world stubs them out): the grounding case reads them.
REAL_ORG_SECTIONS: Final = H._prototype_org_sections
A: Final = WorkspaceScope(WS)
BUILD_JOB: Final = 'job_build_a'
STAMP: Final = '2026-12-06T09:00:00+00:00'
#: An API base the pin submit URL accepts (shared/prototype_pins.py ``_API_BASE_RE``).
API_BASE: Final = 'https://abcde12345.execute-api.us-east-1.amazonaws.com/prod'
HTML: Final = '<!DOCTYPE html><html><body><main>Checkout</main></body></html>'
#: Who asked for a build, as the route records it (api/projects_handler.py ``api_build_prototype``).
REQUESTER: Final = {'sub': 'sub-editor', 'kind': 'user'}


@pytest.fixture
def build(world: World) -> Iterator[tuple[World, Any, MagicMock]]:
    """The draft mode's world with voc-workspaces (the lookup rows) and the build's model stubbed; A's project and
    PRD, and the deployment's PRD of the same id with other words."""
    lookups = create_pk_sk_table('test-workspaces-table', boto3.resource('dynamodb', region_name='us-east-1'))
    world.projects.put_item(Item={'pk': project_pk(PROJECT, workspace=A), 'sk': 'META', 'project_id': PROJECT,
                                  'name': 'Shop in A', 'document_count': 0})
    for scope, words in ((A, 'A PRD words'), (None, 'deployment PRD words')):
        persist_versioned_document(world.projects, PROJECT, 'prd', 'Checkout', 'job_prd', {
            'content': words, 'created_at': STAMP, **document_listing(PROJECT, STAMP, workspace=scope),
        }, workspace=scope)
    model = MagicMock(return_value=HTML)
    with patch.object(H, 'get_workspaces_table', return_value=lookups), patch('shared.converse.converse', model):
        yield world, lookups, model


def _run(world: World, job_id: str = BUILD_JOB, **config: Any) -> dict:
    doc_config = {'doc_type': 'build_prototype', 'title': 'Checkout prototype', **config}
    world.jobs.put_item(Item={'pk': project_pk(PROJECT, workspace=A), 'sk': f'JOB#{job_id}', 'job_id': job_id,
                              'project_id': PROJECT, 'job_type': 'build_prototype', 'status': 'pending',
                              'doc_config': doc_config})
    return H.handle_job({'project_id': PROJECT, 'job_id': job_id, 'doc_config': doc_config, 'workspace_id': WS})


def _keys(world: World) -> list[str]:
    return sorted(o['Key'] for o in world.s3.list_objects_v2(Bucket=BUCKET).get('Contents', []))


def _requested_build(world: World, *, revision: bool) -> dict[str, Any]:
    """A build's config naming its requester and, for a revision, a feedback revision of a base A holds (the row then
    also records what it revised and why)."""
    config: dict[str, Any] = {REQUESTED_BY_CONFIG: REQUESTER}
    if not revision:
        return config
    base = _twins(world, 'prototype', 'job_base', '', prototype_format='html')
    world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, base, workspace=A),
                        Body=b'<!DOCTYPE html><html><body>A base page</body></html>')
    return {**config, 'base_prototype_id': base, 'feedback': 'Make it bolder'}


def _built_row(world: World) -> dict[str, Any]:
    doc_id = versioned_document_id(PROJECT, 'prototype', BUILD_JOB)
    return world.projects.get_item(Key={'pk': project_pk(PROJECT, workspace=A), 'sk': f'PROTOTYPE#{doc_id}'})['Item']


def test_the_build_work_takes_a_workspace():
    assert H._per_workspace_work({'doc_type': 'build_prototype'}) is True


@pytest.mark.parametrize('revision', [False, True])
def test_a_workspace_builds_row_holds_only_fields_the_export_classifies(build, revision):
    """7.619.00: the build's row spreads its object's identity and names its pin form through a constant, which the
    static check (jobs/workspace_export/test/test_project_fields.py) cannot read; both reached a workspace export as
    ``unclassified:*``. Every field the stored row holds is EXPORTED or EXCLUDED."""
    world, _lookups, _model = build
    _run(world, **_requested_build(world, revision=revision))
    row = _built_row(world)
    assert {'prototype_etag', PIN_FORM_FIELD, 'created_by'} <= set(row)
    assert ({'revised_from_id', 'revision_feedback', 'edited_by'} <= set(row)) is revision
    assert sorted(set(row) - EXPORTED - EXCLUDED) == []


@pytest.mark.parametrize('revision', [False, True])
def test_a_built_version_names_who_asked_for_it(build, revision):
    """D4 (8.00.00): the requester lived on the job row only, which expires. The version keeps them as ``created_by``,
    and a revision through ``build-prototype`` as ``edited_by`` too (red before: neither field was written)."""
    world, _lookups, _model = build
    _run(world, **_requested_build(world, revision=revision))
    row = _built_row(world)
    assert row['created_by'] == REQUESTER
    assert row.get('edited_by') == (REQUESTER if revision else None)


def test_a_build_started_before_the_route_named_its_requester_stamps_nobody(build):
    """A job in flight across the upgrade has no ``requested_by``: the version names nobody rather than a guess."""
    world, _lookups, _model = build
    _run(world)
    assert {'created_by', 'edited_by'} & set(_built_row(world)) == set()


def test_a_workspaces_build_reads_its_own_prd_and_stores_under_its_own_keys(build):
    """A's PRD is the prompt's (never the deployment's of the same id), the version is A's, its object is under A's
    prefix and the deployment's key of the same ids holds nothing (red with any of them the deployment's)."""
    world, _lookups, model = build
    answer = _run(world)
    doc_id = versioned_document_id(PROJECT, 'prototype', BUILD_JOB)
    assert answer == {'success': True, 'document_id': doc_id, 'title': 'Checkout prototype (v1)'}
    prompt = model.call_args.kwargs['prompt']
    assert ('A PRD words' in prompt, 'deployment PRD words' in prompt, 'Shop in A' in prompt) == (True, False, True)
    row = world.projects.get_item(Key={'pk': project_pk(PROJECT, workspace=A), 'sk': f'PROTOTYPE#{doc_id}'})
    assert row.get('Item', {}).get('version') == 1
    assert world.projects.get_item(Key={'pk': project_pk(PROJECT, workspace=None),
                                        'sk': f'PROTOTYPE#{doc_id}'}).get('Item') is None
    keys = _keys(world)
    assert prototype_s3_key(PROJECT, doc_id, workspace=A) in keys
    assert prototype_s3_key(PROJECT, doc_id, workspace=None) not in keys


def test_a_workspaces_build_claims_its_pin_forms_lookup_row_and_names_its_form(build):
    """The version's pin form is A's own id, in A's forms partition, named on the row; its lookup row names A; the
    deployment's formula's form and lookup are never written (red with the deployment's form or no claim)."""
    world, lookups, _model = build
    _run(world)
    doc_id = versioned_document_id(PROJECT, 'prototype', BUILD_JOB)
    form_id = scoped_pin_form_id(doc_id, workspace=A)
    assert form_id != pin_form_id(doc_id)
    row = world.projects.get_item(Key={'pk': project_pk(PROJECT, workspace=A), 'sk': f'PROTOTYPE#{doc_id}'})['Item']
    assert row.get(PIN_FORM_FIELD) == form_id
    form = world.pins.get_item(Key={'pk': pin_forms_pk(workspace=A), 'sk': f'FORM#{form_id}'}).get('Item')
    assert form is not None
    assert form.get('document_id') == doc_id
    assert world.pins.get_item(Key={'pk': pin_forms_pk(workspace=None), 'sk': f'FORM#{pin_form_id(doc_id)}'}).get(
        'Item') is None
    lookup = lookups.get_item(Key=lookup_key(form_id)).get('Item')
    assert lookup is not None
    assert lookup.get('workspace_id') == WS
    assert lookups.get_item(Key=lookup_key(pin_form_id(doc_id))).get('Item') is None
    stored = world.s3.get_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, doc_id, workspace=A))['Body'].read()
    assert form_id.encode() in stored


def test_a_replayed_workspace_build_writes_nothing_twice(build):
    """A second delivery of the same job finds A's version and writes nothing more: no second model call, the one
    lookup row and the one form as they were."""
    world, lookups, model = build
    first = _run(world)
    rows = (sorted(lookups.scan()['Items'], key=str), sorted(world.pins.scan()['Items'], key=str))
    model.reset_mock()
    assert _run(world) == first
    model.assert_not_called()
    assert (sorted(lookups.scan()['Items'], key=str), sorted(world.pins.scan()['Items'], key=str)) == rows


def _twins(world: World, doc_type: str, allocation: str, words: str, **fields: Any) -> str:
    """A ``doc_type`` document under the same id in A (``A <words>``) and in the deployment's project of A's id
    (``deployment <words>``); its id."""
    for scope, prefix in ((A, 'A'), (None, 'deployment')):
        persist_versioned_document(world.projects, PROJECT, doc_type, 'Checkout', allocation, {
            'content': f'{prefix} {words}', 'created_at': STAMP, **fields,
            **document_listing(PROJECT, STAMP, workspace=scope),
        }, workspace=scope)
    return versioned_document_id(PROJECT, doc_type, allocation)


def test_a_workspaces_build_reads_its_named_sources_research_and_base_never_the_deployments(build):
    """The aimed PRD, the research it names and the base a revision names (its HTML read under A's prefix) are A's,
    never the deployment's documents and object under the same ids (red with any by-id read the deployment's)."""
    world, _lookups, model = build
    prd = _twins(world, 'prd', 'job_aimed', 'aimed PRD')
    research = 'research_twin'
    for scope, prefix in ((A, 'A'), (None, 'deployment')):  # a report is a plain row (not a versioned document)
        world.projects.put_item(Item={'pk': project_pk(PROJECT, workspace=scope), 'sk': f'RESEARCH#{research}',
                                      'document_id': research, 'title': 'Research', 'created_at': STAMP,
                                      'content': f'{prefix} research report'})
    base = _twins(world, 'prototype', 'job_base', '', prototype_format='html')
    for scope, words in ((A, 'A base page'), (None, 'deployment base page')):
        world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, base, workspace=scope),
                            Body=f'<!DOCTYPE html><html><body>{words}</body></html>'.encode())
    _run(world, source_prd_id=prd, use_research=True, selected_research_ids=[research],
         base_prototype_id=base, feedback='Make it bolder')
    prompt = model.call_args.kwargs['prompt']
    for words in ('aimed PRD', 'research report', 'base page'):
        assert (f'A {words}' in prompt, f'deployment {words}' in prompt) == (True, False), words


def test_a_workspace_build_whose_claim_is_refused_has_no_widget_and_writes_no_form(build):
    """A lookup row already naming another workspace (``hold_lookup``'s Unroutable): the build is kept without the
    widget, no form is written, and the row still names A's own form id (a later form write lands at it)."""
    world, lookups, _model = build
    doc_id = versioned_document_id(PROJECT, 'prototype', BUILD_JOB)
    form_id = scoped_pin_form_id(doc_id, workspace=A)
    lookups.put_item(Item={**lookup_key(form_id), 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9', 'created_at': STAMP})
    _run(world)
    _no_widget_and_no_form(world, doc_id, form_id)
    row = world.projects.get_item(Key={'pk': project_pk(PROJECT, workspace=A), 'sk': f'PROTOTYPE#{doc_id}'})['Item']
    assert row.get(PIN_FORM_FIELD) == form_id
    assert lookups.get_item(Key=lookup_key(form_id))['Item']['workspace_id'] != WS


def test_a_workspace_build_without_voc_workspaces_has_no_widget_and_writes_no_form(build):
    world, _lookups, _model = build
    with patch.object(H, 'get_workspaces_table', return_value=None):
        _run(world)
    doc_id = versioned_document_id(PROJECT, 'prototype', BUILD_JOB)
    _no_widget_and_no_form(world, doc_id, scoped_pin_form_id(doc_id, workspace=A))


def _no_widget_and_no_form(world, doc_id: str, form_id: str) -> None:
    """A's build ``doc_id`` is stored without the pin widget, and A has no form ``form_id``."""
    stored = world.s3.get_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, doc_id, workspace=A))['Body'].read()
    assert WIDGET_START.encode() not in stored
    assert world.pins.get_item(Key={'pk': pin_forms_pk(workspace=A), 'sk': f'FORM#{form_id}'}).get('Item') is None


def test_a_workspace_builds_object_names_its_own_forms_submit_url(build, monkeypatch):
    """With the API base configured, the object's metadata (which the prototype CSP reads for its one connect-src)
    names A's own form's submit URL, never the deployment's formula's."""
    world, _lookups, _model = build
    monkeypatch.setenv(PIN_SUBMIT_API_BASE_ENV, API_BASE)
    _run(world)
    doc_id = versioned_document_id(PROJECT, 'prototype', BUILD_JOB)
    head = world.s3.head_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, doc_id, workspace=A))
    expected = pin_submit_url(scoped_pin_form_id(doc_id, workspace=A), API_BASE)
    assert expected is not None
    assert head['Metadata'].get(PIN_SUBMIT_URL_METADATA_KEY) == expected


def test_a_workspace_build_replayed_after_its_claim_keeps_its_one_lookup_and_its_widget(build):
    """A delivery that stopped after the object and the claim, before the row: the replay re-claims through
    ``hold_lookup``'s own-row branch (one lookup row, naming A), keeps the one form and the widget."""
    world, lookups, _model = build
    real_persist = H.persist_versioned_document
    with patch.object(H, 'persist_versioned_document', side_effect=RuntimeError('stopped before the row')), \
            pytest.raises(ServiceError, match='Document generation failed'):
        _run(world)
    doc_id = versioned_document_id(PROJECT, 'prototype', BUILD_JOB)
    assert world.projects.get_item(Key={'pk': project_pk(PROJECT, workspace=A),
                                        'sk': f'PROTOTYPE#{doc_id}'}).get('Item') is None
    with patch.object(H, 'persist_versioned_document', real_persist), \
            patch.object(H.metrics, 'add_metric') as metric:
        _run(world)
    # The replay's own claim held (hold_lookup's own-row branch): nothing degraded, so no failure was counted.
    assert 'PrototypePinFormFailed' not in [call.kwargs.get('name') for call in metric.call_args_list]
    form_id = scoped_pin_form_id(doc_id, workspace=A)
    assert [row['workspace_id'] for row in lookups.scan()['Items']] == [WS]
    forms = [row for row in world.pins.scan()['Items'] if str(row.get('sk', '')).startswith('FORM#')]
    assert [row['form_id'] for row in forms] == [form_id]
    stored = world.s3.get_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, doc_id, workspace=A))['Body'].read()
    assert WIDGET_START.encode() in stored


def test_a_base_only_the_deployments_project_holds_fails_the_workspace_build_before_the_model(build):
    """A revision naming a base A's project does not hold (the deployment's prototype of A's project id, its object
    under the deployment's key) fails, named, before any model call (red with the base's row read in the
    deployment's project)."""
    world, _lookups, model = build
    base = versioned_document_id(PROJECT, 'prototype', 'job_deployment_base')
    persist_versioned_document(world.projects, PROJECT, 'prototype', 'Checkout', 'job_deployment_base', {
        'content': '', 'prototype_format': 'html', 'created_at': STAMP,
        **document_listing(PROJECT, STAMP, workspace=None)}, workspace=None)
    world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, base, workspace=None),
                        Body=b'<!DOCTYPE html><html><body>deployment base</body></html>')
    # An object under A's key of the same id (no row in A): only the row read decides, so a deployment row read
    # would let the build go on to the model.
    world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, base, workspace=A),
                        Body=b'<!DOCTYPE html><html><body>stray</body></html>')
    with pytest.raises(ServiceError, match='Document generation failed'):
        _run(world, base_prototype_id=base, feedback='Make it bolder')
    model.assert_not_called()


def test_a_workspaces_build_reads_its_own_visuals_never_the_deployments(build, monkeypatch):
    """A selected visual under the same doc id in A's project and the deployment's project of A's id: the brief is
    A's description, never the deployment's (api/product_context.py ``build_visual_brief_block`` reads A's source rows
    and their extracted text, A's under ``ws/{ws}/``; red with its rows read in the deployment's project). Since
    8.00.00 a workspace's image upload is described with its own model picks, so a live flow writes A's row."""
    from api import product_context

    world, _lookups, model = build
    monkeypatch.setattr(product_context, 'projects_table', world.projects)
    monkeypatch.setattr(product_context, '_s3', lambda: world.s3)
    monkeypatch.setenv('RAW_DATA_BUCKET', BUCKET)
    for scope, words in ((A, 'A teal cards'), (None, 'deployment orange cards')):
        key = product_doc_extracted_key(PROJECT, 'vis_1', workspace=scope)
        world.s3.put_object(Bucket=BUCKET, Key=key, Body=f'Palette: {words}'.encode())
        world.projects.put_item(Item={'pk': project_pk(PROJECT, workspace=scope), 'sk': f'{PRODUCT_DOC_SK_PREFIX}vis_1',
                                      'doc_id': 'vis_1', 'status': 'ready', 'content_type': 'image/png',
                                      's3_extracted_key': key, 'created_at': STAMP})
    _run(world, selected_product_doc_ids=['vis_1'])
    prompt = model.call_args.kwargs['prompt']
    assert ('A teal cards' in prompt, 'deployment orange cards' in prompt) == (True, False)


def test_a_workspaces_build_reads_its_own_product_context_never_the_deployments(build, monkeypatch):
    """``use_product_context``: the product context in A's project and the deployment's project of A's id each hold a
    one-liner; the build's section is A's, never the deployment's (red with the build's product context read in the
    deployment's scope)."""
    from api import product_context

    world, _lookups, model = build
    monkeypatch.setattr(product_context, 'projects_table', world.projects)
    for scope, words in ((A, 'A invoices in a minute'), (None, 'deployment receipts by post')):
        world.projects.put_item(Item={'pk': project_pk(PROJECT, workspace=scope), 'sk': PRODUCT_CONTEXT_SK,
                                      'one_liner': words, 'updated_at': STAMP})
    _run(world, use_product_context=True)
    prompt = model.call_args.kwargs['prompt']
    assert ('A invoices in a minute' in prompt, 'deployment receipts by post' in prompt) == (True, False)


def test_a_workspace_build_with_no_named_prd_takes_its_own_newest(build):
    """No PRD named: the newest is decided over A's own PRDs, never the deployment's project of A's id, which holds a
    newer one of its own id (red with ``_newest_document_id`` read in the deployment's project)."""
    world, _lookups, model = build
    later = '2026-12-06T10:00:00+00:00'
    persist_versioned_document(world.projects, PROJECT, 'prd', 'Checkout', 'job_deployment_newer', {
        'content': 'deployment newer PRD words', 'created_at': later,
        **document_listing(PROJECT, later, workspace=None)}, workspace=None)
    _run(world)
    prompt = model.call_args.kwargs['prompt']
    assert ('A PRD words' in prompt, 'deployment newer PRD words' in prompt) == (True, False)


def test_a_workspace_revisions_walkthrough_steps_are_its_bases_own(build):
    """A revision with no feedback keeps its base's walkthrough: the steps in A's base object, never those of the
    deployment's object under the same ids (red with ``_base_steps`` reading the deployment's object)."""
    world, _lookups, _model = build
    base = _twins(world, 'prototype', 'job_base', '', prototype_format='html')
    for scope, words in ((A, 'A tour step'), (None, 'deployment tour step')):
        page = inject_walkthrough('<!DOCTYPE html><html><body><main>Base</main></body></html>',
                                  [{'title': words, 'body': 'Start here', 'selector': 'main'}])
        world.s3.put_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, base, workspace=scope), Body=page.encode())
    answer = _run(world, base_prototype_id=base)
    stored = world.s3.get_object(Bucket=BUCKET, Key=prototype_s3_key(PROJECT, answer['document_id'], workspace=A))
    steps = [step['title'] for step in extract_steps(stored['Body'].read().decode())]
    assert steps == ['A tour step']


def test_a_workspace_build_with_a_named_prfaq_reads_its_own_never_the_deployments(build):
    """A named PR/FAQ under the same id in A's project and the deployment's project of A's id: the prompt holds A's
    (red with the build's PR/FAQ read in the deployment's project)."""
    world, _lookups, model = build
    prfaq = _twins(world, 'prfaq', 'job_prfaq', 'named PR/FAQ')
    _run(world, source_prfaq_id=prfaq)
    prompt = model.call_args.kwargs['prompt']
    assert ('A named PR/FAQ' in prompt, 'deployment named PR/FAQ' in prompt) == (True, False)


def test_a_workspace_build_is_grounded_in_its_own_company_context_never_the_deployments(build, monkeypatch):
    """The company context in the build's prompt is A's own, never the deployment's (shared/grounding.py: in a
    workspace its own company context and no memory; red with the build's grounding read in the deployment)."""
    from shared import job_knowledge
    from shared.company_context import COMPANY_CONTEXT_PK, put_company_context

    world, _lookups, model = build
    world.pins.put_item(Item={'pk': COMPANY_CONTEXT_PK, 'sk': 'config', 'vision': 'Deployment vision.',
                              'objectives': []})
    put_company_context(world.pins, {'vision': 'Alderbrook vision.', 'objectives': []}, updated_at=STAMP,
                        updated_by_username=None, workspace=A)
    monkeypatch.setattr(job_knowledge, 'get_aggregates_table', lambda: world.pins)
    monkeypatch.setattr(job_knowledge.memory_store, 'get_memory_table', lambda: MagicMock(name='memory'))
    monkeypatch.setattr('shared.grounding.memory_store.retrieve', MagicMock(return_value=[]))
    # The generator's conftest answers an empty grounding (no_company_knowledge) and the world stubs the prompt
    # sections, each with a ``patch`` that ends at its fixture's teardown: the real ones here, by a ``patch`` that ends
    # with the build, never by ``monkeypatch``, whose undo runs after those fixtures' teardown (an autouse fixture of
    # the root conftest takes it first) and would put their stubs back for every later test of the worker.
    with patch.object(H, 'shared_grounding', job_knowledge.shared_grounding), \
            patch.object(H, '_prototype_org_sections', REAL_ORG_SECTIONS):
        _run(world)
    sent = f"{model.call_args.kwargs.get('system_prompt', '')}\n{model.call_args.kwargs['prompt']}"
    assert ('Alderbrook vision.' in sent, 'Deployment vision.' in sent) == (True, False)
