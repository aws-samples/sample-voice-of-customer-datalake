"""The company context reaches PRD / PR-FAQ and prototype prompts as DATA blocks; the
design system reaches PROTOTYPE prompts only (a PRD once described an unrelated
dashboard from the design references). Nothing configured leaves the prompts untouched (the
byte-identical case is also pinned by the golden prototype prompt)."""
from unittest.mock import MagicMock, patch

import pytest

from jobs.document_generator import handler
from jobs.document_generator.test.prototype_table_fixtures import (
    HTML,
    PRD_NEW,
    prompt_sent,
    run_prototype_build,
    wire_projects_table,
)
from shared.ws_repo import WorkspaceScope

COMPANY = '<company_context>\nDATA\n\nCompany vision:\nBe loved\n</company_context>'
DESIGN = '<design_system>\nDATA\n\nDesign tokens:\nColours: primary = #FF5A5F\n</design_system>'


def _blocks(company='', design=''):
    return patch.object(handler, '_org_context_blocks', return_value=(company, design))


def _readers(company='', design=''):
    """Patch the two real block readers (not the composition under test)."""
    return (patch.object(handler, 'company_context_block', return_value=company),
            patch.object(handler, 'design_system_block', return_value=design),
            patch.object(handler, 'get_dynamodb_resource'))


class TestWithOrgContext:
    def test_unchanged_when_nothing_configured(self):
        company, design, resource = _readers()
        with company, design, resource:
            assert handler._with_org_context('PRODUCT', workspace=None) == 'PRODUCT'

    def test_a_written_document_gets_the_company_context_but_never_the_design_system(self):
        company, design, resource = _readers(COMPANY, DESIGN)
        with company, design as design_reader, resource:
            assert handler._with_org_context('PRODUCT', workspace=None) == f'PRODUCT\n\n{COMPANY}'
        # Not even read: the design system is prototype-only input.
        design_reader.assert_not_called()

    def test_a_configured_design_system_alone_leaves_a_written_document_untouched(self):
        company, design, resource = _readers(design=DESIGN)
        with company, design, resource:
            assert handler._with_org_context('PRODUCT', workspace=None) == 'PRODUCT'

    def test_without_a_grounding_the_company_context_is_the_jobs_scopes(self):
        """(8.00.00) The company context read when no grounding is handed is the job's workspace's, never the
        deployment's in its place (the PRD / PR-FAQ chain and the prototype's blocks alike)."""
        scope = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
        company, design, resource = _readers(COMPANY)
        with company as company_reader, design, resource:
            handler._with_org_context('PRODUCT', workspace=scope)
            handler._org_context_blocks(workspace=scope)
        assert [call.kwargs['workspace'] for call in company_reader.call_args_list] == [scope, scope]

    def test_reads_the_aggregates_table(self, monkeypatch):
        monkeypatch.setenv('AGGREGATES_TABLE', 'agg')
        with patch.object(handler, 'company_context_block', return_value=COMPANY) as company, \
                patch.object(handler, 'design_system_block', return_value='') as design, \
                patch.object(handler, 'get_dynamodb_resource') as resource:
            assert handler._org_context_blocks(workspace=None) == (COMPANY, '')
        resource.return_value.Table.assert_called_once_with('agg')
        company.assert_called_once()
        design.assert_called_once()

    def test_no_table_env_means_no_blocks(self, monkeypatch):
        monkeypatch.delenv('AGGREGATES_TABLE', raising=False)
        assert handler._org_context_blocks(workspace=None) == ('', '')


def _capture_chain_steps(monkeypatch, builder_name: str, doc_type: str) -> dict:
    """Run ``_build_steps`` for ``doc_type`` with a configured company context AND design
    system; return the keyword arguments its step builder received."""
    captured: dict = {}

    def builder(**kwargs):
        captured.update(kwargs)
        return [{'system': '', 'user': 'u'}]

    monkeypatch.setattr(handler, builder_name, builder)
    monkeypatch.setattr(handler, 'get_versioned_document_by_allocation', lambda *_a, **_k: None)
    monkeypatch.setattr(handler, '_gather_context', lambda *_a, **_k: handler.GatheredContext('', '', {
        'sources': [], 'selected_document_count': 0, 'feedback_count': 0, 'persona_ids': ['pe1']},
        handler.NO_FEEDBACK))
    monkeypatch.setattr(handler, '_product_context', lambda _pid, **_k: (handler.NO_PRODUCT_CONTEXT, False))
    monkeypatch.setattr(handler, '_document_grounding', lambda _cfg, **_k: handler.Grounding(text=COMPANY))
    monkeypatch.setattr(handler, '_put_text', lambda key, _text: key)
    monkeypatch.setattr(handler, 'get_dynamodb_resource', MagicMock)
    monkeypatch.setattr(handler, 'design_system_block', lambda *_a, **_k: DESIGN)
    monkeypatch.setattr(handler.JobContext, 'update_progress', lambda *_a, **_k: None)
    handler._build_steps('p1', 'j1', {'doc_type': doc_type, 'feature_idea': 'x'}, workspace=None)
    return captured


class TestWrittenDocumentChains:
    @pytest.mark.parametrize(('builder_name', 'doc_type'), [
        ('get_prd_generation_steps', 'prd'),
        ('get_prfaq_generation_steps', 'prfaq'),
    ])
    def test_the_company_context_reaches_the_steps_and_the_design_system_does_not(
        self, monkeypatch, builder_name, doc_type,
    ):
        captured = _capture_chain_steps(monkeypatch, builder_name, doc_type)
        assert captured['product_context'] == f'{handler.NO_PRODUCT_CONTEXT}\n\n{COMPANY}'
        assert '<design_system>' not in captured['product_context']


class TestPrototypePrompt:
    @pytest.mark.usefixtures('mock_jobs_table', 'mock_s3')
    def test_design_system_and_company_context_reach_the_prompt(
        self, mock_dynamodb, mock_converse, sample_job_event, lambda_context,
    ):
        wire_projects_table(mock_dynamodb, prd_pages=[{'Items': [PRD_NEW]}], prfaq_pages=[{'Items': []}])
        mock_converse.return_value = HTML
        with _blocks(COMPANY, DESIGN):
            run_prototype_build(sample_job_event, lambda_context, brand='ACME')
        prompt = prompt_sent(mock_converse)
        assert DESIGN in prompt
        assert handler.DESIGN_SYSTEM_INSTRUCTION in prompt
        assert COMPANY in prompt
        assert handler.COMPANY_CONTEXT_INSTRUCTION in prompt
        # Beside BRAND, before the spec it styles.
        assert prompt.index('BRAND: ACME') < prompt.index('<design_system>') < prompt.index('PRD:')
        # The system prompt is untouched: the binding instruction is user-turn DATA guidance.
        assert mock_converse.call_args.kwargs['system_prompt'] == handler.PROTOTYPE_HTML_SYSTEM_PROMPT

    @pytest.mark.usefixtures('mock_jobs_table', 'mock_s3')
    def test_nothing_configured_adds_nothing(self, mock_dynamodb, mock_converse, sample_job_event, lambda_context):
        wire_projects_table(mock_dynamodb, prd_pages=[{'Items': [PRD_NEW]}], prfaq_pages=[{'Items': []}])
        mock_converse.return_value = HTML
        with _blocks():
            run_prototype_build(sample_job_event, lambda_context)
        prompt = prompt_sent(mock_converse)
        assert '<design_system>' not in prompt
        assert '<company_context>' not in prompt
        assert handler.DESIGN_SYSTEM_INSTRUCTION not in prompt
