"""A workspace's scanned PDF and its product extract run that workspace's AI-model picks (8.00.00, decision 6).

A PDF with no text layer is read by the model on the ``documents`` surface: on the projects API's assist twin for a
Product tab source (shared/product_source_worker.py, the real ``describe`` of shared/library_worker.py) and for a
Documents Library item. The product extract (shared/product_extract.py) asks its own surface's pick. In a workspace
the event's ``workspace_id`` sets the call's attribution first (shared/ws_repo.py ``message_scope`` / ``event_scope``),
so shared/model_config.py reads the workspace's picks (``WS#{ws}#SETTINGS#model``) above the deployment's floor, never
the deployment's per-surface picks, and the call is counted to the workspace (shared/usage_meter.py)."""
from __future__ import annotations

import hashlib
from collections.abc import Iterator
from typing import Any

import pytest

from shared import library_worker, usage_meter
from shared.model_config import PRODUCT_EXTRACT_SURFACE, clear_model_cache
from shared.product_extract import _requested_and_chain
from shared.product_source_worker import EXTRACT_ACTION, run
from shared.product_sources import product_doc_extracted_key, product_doc_source_key, source_row_key
from shared.test.library_fixtures import pdf
from shared.test.model_config_fixtures import stored_model_rows
from shared.test.product_source_fixtures import BUCKET, CLAIM, PROJECT, sources_world
from shared.ws_repo import WorkspaceScope, event_scope, message_scope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
SCOPE = WorkspaceScope(WS)
OPUS55 = 'global.anthropic.claude-opus-5-5'
SONNET5 = 'global.anthropic.claude-sonnet-5'
HAIKU55 = 'global.anthropic.claude-haiku-5-5'
HAIKU45 = 'global.anthropic.claude-haiku-4-5-20251001-v1:0'
#: The deployment picked Haiku 4.5 for documents and the product extract; the workspace picked Haiku 5.5 and Opus 5.5.
ROWS = {
    'SETTINGS#model': {'surfaces': {'documents': HAIKU45, PRODUCT_EXTRACT_SURFACE: HAIKU45}},
    'SETTINGS#model_default': {'model_id': SONNET5},
    f'WS#{WS}#SETTINGS#model': {'surfaces': {'documents': HAIKU55, PRODUCT_EXTRACT_SURFACE: OPUS55}},
}


class FakeBedrock:
    """Converse recorded with the attribution it was counted to, answering one text block."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def converse(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append((kwargs['modelId'], usage_meter.current_attribution()))
        return {'output': {'message': {'content': [{'text': 'Pricing: one plan per team.'}]}},
                'stopReason': 'end_turn', 'usage': {'inputTokens': 10, 'outputTokens': 5}}


@pytest.fixture(autouse=True)
def _picks(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    clear_model_cache()
    usage_meter.reset()
    with stored_model_rows(monkeypatch, ROWS):
        yield
    clear_model_cache()
    usage_meter.reset()


@pytest.fixture
def bedrock(monkeypatch: pytest.MonkeyPatch) -> FakeBedrock:
    fake = FakeBedrock()
    monkeypatch.setattr(library_worker, 'get_bedrock_client', lambda: fake)
    return fake


def test_a_workspaces_scanned_product_source_is_read_with_its_documents_pick(bedrock: FakeBedrock) -> None:
    data = pdf('')
    with sources_world(describe=library_worker.describe) as world:
        world.s3.put_object(Bucket=BUCKET, Key=product_doc_source_key(PROJECT, 'd1', 'pdf', workspace=SCOPE),
                            Body=data, ContentType='application/pdf')
        world.projects.put_item(Item={
            **source_row_key(PROJECT, 'd1', workspace=SCOPE), 'doc_id': 'd1', 'filename': 'd1.pdf',
            'content_type': 'application/pdf', 'size_bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'status': 'extracting', 'extract_token': CLAIM, 'source_kind': 'file',
            'created_at': '2026-11-26T10:00:00+00:00', 'claimed_at': '2026-11-26T10:00:00+00:00'})
        outcome = run({'action': EXTRACT_ACTION, 'project_id': PROJECT, 'doc_id': 'd1', 'token': CLAIM,
                       'workspace_id': WS})
        text = world.s3.get_object(Bucket=BUCKET, Key=product_doc_extracted_key(PROJECT, 'd1', workspace=SCOPE))
    assert outcome == {'status': 'done'}
    assert text['Body'].read().decode('utf-8') == 'Pricing: one plan per team.'
    assert bedrock.calls == [(HAIKU55, WS)]


def test_the_deployments_scanned_product_source_keeps_the_deployments_pick(bedrock: FakeBedrock) -> None:
    data = pdf('')
    with sources_world(describe=library_worker.describe) as world:
        world.upload('d1', 'pdf', data, 'application/pdf')
        world.claimed('d1', content_type='application/pdf', size_bytes=len(data),
                      sha256=hashlib.sha256(data).hexdigest())
        outcome = run({'action': EXTRACT_ACTION, 'project_id': PROJECT, 'doc_id': 'd1', 'token': CLAIM})
    assert outcome == {'status': 'done'}
    assert bedrock.calls == [(HAIKU45, usage_meter.DEPLOYMENT)]


def test_a_workspaces_scanned_library_item_is_read_with_its_documents_pick(bedrock: FakeBedrock) -> None:
    """The Documents Library's reading: its event's scope is set by ``message_scope`` before ``describe`` runs."""
    refused, scope = message_scope({'action': library_worker.EXTRACT_ACTION, 'workspace_id': WS})
    assert (refused, scope) == (False, SCOPE)
    library_worker.describe('pdf', pdf(''), 'document')
    assert bedrock.calls == [(HAIKU55, WS)]


def test_a_workspaces_product_extract_asks_its_own_pick() -> None:
    """The document generator's job sets the attribution from its event (shared/jobs.py ``job_handler``)."""
    assert event_scope({'workspace_id': WS}) == SCOPE
    requested, chain = _requested_and_chain()
    assert (requested, chain[0], usage_meter.current_attribution()) == (OPUS55, OPUS55, WS)


def test_the_deployments_product_extract_keeps_the_deployments_pick() -> None:
    assert event_scope({}) is None
    assert _requested_and_chain()[0] == HAIKU45
