"""The document job's evidence (7.617.00): it reads its project's persona and reference-document rows, every page,
consistently and nothing else of the partition, so a persona or a reference document past the first page reaches the
prompt as it reaches the route's count; and a document that keeps the feedback on and got nothing to ground it (no
review, board request, persona or reference document) is refused, with the route's own text as a 4xx, before the
product context, the grounding or any model call is read.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from jobs.document_generator import handler
from shared.exceptions import ValidationError
from shared.feature_request_context import NO_FEATURE_REQUESTS, FeatureRequestContext
from shared.methodology import DOCUMENT_NO_FEEDBACK_MESSAGE
from shared.project_keys import REFERENCE_DOCUMENT_PREFIXES
from shared.test.prefix_reads import rows_under, sk_prefix, table_of

PERSONA = {'pk': 'PROJECT#p1', 'sk': 'PERSONA#pe1', 'persona_id': 'pe1', 'name': 'Pat'}
REFERENCE = {'pk': 'PROJECT#p1', 'sk': 'PRFAQ#d1', 'document_id': 'd1', 'title': 'Earlier PR/FAQ', 'content': 'x'}
#: Rows of the partition the job never reads: its META, a comment and another row.
OTHERS = [{'pk': 'PROJECT#p1', 'sk': 'META'}, {'pk': 'PROJECT#p1', 'sk': 'COMMENT#c1', 'content': 'y' * 1000},
          {'pk': 'PROJECT#p1', 'sk': 'NOTE#n1', 'content': 'z'}]
GROUNDED = {'data_sources': {'feedback': False, 'personas': True, 'documents': True}}


class TwoPages:
    """A projects table whose every query answers in two pages, the rows under its prefix on the second."""

    def __init__(self) -> None:
        self.rows = [PERSONA, REFERENCE, *OTHERS]
        self.calls: list[dict[str, Any]] = []

    def query(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        if 'ExclusiveStartKey' not in kwargs:
            return {'Items': [], 'LastEvaluatedKey': {'pk': 'PROJECT#p1', 'sk': 'page'}}
        return {'Items': rows_under(self.rows, kwargs)}


class Empty:
    """A projects table with nothing in the project."""

    def query(self, **_kwargs: Any) -> dict[str, Any]:
        return {'Items': []}


def test_a_persona_and_a_document_past_the_first_page_reach_the_prompt():
    gathered = handler._gather_context(MagicMock(), TwoPages(), MagicMock(), 'p1', GROUNDED, workspace=None)
    assert (gathered.derivation_inputs['persona_ids'], len(gathered.derivation_inputs['sources'])) == (['pe1'], 1)


def test_the_read_is_the_personas_and_the_documents_alone_consistent_the_documents_projected():
    """Tenet 7: one query per prefix, never the whole partition (its META and comment rows), each consistent (a
    persona a plan's step made just before is read, P3-1), a reference document projected to what its prompt holds."""
    table = TwoPages()
    handler._gather_context(MagicMock(), table, MagicMock(), 'p1', GROUNDED, workspace=None)
    first_pages = [call for call in table.calls if 'ExclusiveStartKey' not in call]
    documents = {'ProjectionExpression': '#f0, #f1, #f2, #f3, #f4',
                 'ExpressionAttributeNames': {'#f0': 'sk', '#f1': 'document_id', '#f2': 'title', '#f3': 'content',
                                               '#f4': 'derivation'}}
    assert [(sk_prefix(call['KeyConditionExpression']), call.get('ConsistentRead'),
             {key: call[key] for key in documents if key in call}) for call in first_pages] == [
        ('PERSONA#', True, {}), *((prefix, True, documents) for prefix in sorted(REFERENCE_DOCUMENT_PREFIXES))]


def _chain_inputs(doc_config: dict[str, Any], table: Any,
                  requests: FeatureRequestContext = NO_FEATURE_REQUESTS) -> handler.ChainInputs:
    """The job's inputs with no review found and ``requests`` from the boards (both reads doubled)."""
    with patch.object(handler, '_feedback_context', return_value=handler.NO_FEEDBACK), \
            patch.object(handler, '_board_requests', return_value=requests), \
            patch.object(handler, '_product_context', return_value=('', False)), \
            patch.object(handler, '_document_grounding', return_value=MagicMock()), \
            patch.object(handler, '_with_org_context', return_value=''):
        return handler._chain_inputs(MagicMock(), table, MagicMock(), 'p1', doc_config, workspace=None)


def _went_on(doc_config: dict[str, Any], table: Any,
             requests: FeatureRequestContext = NO_FEATURE_REQUESTS) -> handler.ChainInputs:
    """The job's inputs; a refusal fails the test at its own assertion."""
    try:
        return _chain_inputs(doc_config, table, requests)
    except ValidationError as refused:
        pytest.fail(f'refused: {refused}')


def test_board_requests_asked_for_with_the_boards_empty_and_no_review_are_refused():
    """The route counts board requests by their flag (only their own read could count them): the job refuses."""
    doc_config = {'data_sources': {'feedback': True, 'feature_requests': True}}
    with pytest.raises(ValidationError, match='No feedback data found for the given filters'):
        _chain_inputs(doc_config, Empty())


def test_the_feedback_alone_with_none_found_is_refused_with_the_routes_text_as_a_4xx():
    """A 4xx ends the job with its text and no alarm (shared/jobs.py ``_is_terminal_user_outcome``)."""
    with pytest.raises(ValidationError) as refused:
        _chain_inputs({'data_sources': {'feedback': True}}, Empty())
    assert (str(refused.value), refused.value.status_code) == (DOCUMENT_NO_FEEDBACK_MESSAGE, 400)


@pytest.mark.parametrize('doc_config', [{'data_sources': {}}, {}], ids=['no-feedback-key', 'no-data-sources'])
def test_the_feedback_on_by_default_with_none_found_is_refused(doc_config):
    """Feedback is ON when absent (M1), so a config naming no sources is the feedback alone."""
    with pytest.raises(ValidationError):
        _chain_inputs(doc_config, Empty())


def test_the_refusal_comes_before_the_product_context_or_any_model_call():
    """Counted, not left to the fakes raising: neither the product context nor the grounding is read."""
    with patch.object(handler, '_feedback_context', return_value=handler.NO_FEEDBACK), \
            patch.object(handler, '_board_requests', return_value=NO_FEATURE_REQUESTS), \
            patch.object(handler, '_product_context', return_value=('', False)) as product, \
            patch.object(handler, '_document_grounding', return_value=MagicMock()) as grounding, \
            patch.object(handler, '_with_org_context', return_value=''), pytest.raises(ValidationError):
        handler._chain_inputs(MagicMock(), Empty(), MagicMock(), 'p1', {}, workspace=None)
    assert (product.call_count, grounding.call_count) == (0, 0)


def test_a_document_grounded_in_a_persona_found_on_a_later_page_goes_on():
    doc_config = {'data_sources': {'feedback': True, 'personas': True}}
    assert _went_on(doc_config, TwoPages()).gathered.derivation_inputs['persona_ids'] == ['pe1']


def test_a_document_grounded_in_a_reference_document_alone_goes_on():
    doc_config = {'data_sources': {'feedback': True, 'documents': True}}
    assert len(_went_on(doc_config, TwoPages()).gathered.derivation_inputs['sources']) == 1


def test_a_document_grounded_in_board_requests_found_goes_on():
    doc_config = {'data_sources': {'feedback': True, 'feature_requests': True}}
    found = FeatureRequestContext(section='\n\n## FEATURE REQUESTS\n[FR:fr1] Export', ids=('fr1',))
    assert _went_on(doc_config, Empty(), found).gathered.feature_request_ids == ('fr1',)


def test_a_document_with_the_feedback_off_goes_on_as_before():
    assert _went_on({'data_sources': {'feedback': False}}, Empty()).gathered.feedback.items_used == 0


@pytest.mark.parametrize('workspace', [None, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'])
def test_a_document_reads_the_board_requests_of_its_own_scope(workspace):
    """8.00.00: a workspace's document reads its own workspace's boards, the deployment's its own (never the other)."""
    from shared.ws_repo import WorkspaceScope
    scope = None if workspace is None else WorkspaceScope(workspace)
    doc_config = {'data_sources': {'feedback': True, 'feature_requests': True}, 'days': 30}
    with patch.object(handler, 'document_context', return_value=NO_FEATURE_REQUESTS) as read:
        assert handler._board_requests(doc_config, workspace=scope) is NO_FEATURE_REQUESTS
    read.assert_called_once_with(doc_config, workspace=scope, inherited=False)


@pytest.mark.parametrize(('persona', 'reference', 'named', 'inherited'), [
    ({}, {}, {}, False),
    ({'input_feature_request_ids': ['fr_1']}, {}, {}, True),
    ({}, {'derivation': {'input_feature_request_ids': ['fr_1']}}, {}, True),
    ({}, {'derivation': {'input_feature_request_ids': ['fr_1']}}, {'selected_document_ids': ['other']}, False),
])
def test_a_request_naming_no_flag_inherits_it_from_what_reached_its_prompt(persona, reference, named, inherited):
    """8.00.00 (G180): the personas and reference documents that reached the prompt decide (an agent's, a Pursue's)."""
    table = table_of([{**PERSONA, **persona}, {**REFERENCE, **reference}, *OTHERS])
    doc_config = {**GROUNDED, **named}
    with patch.object(handler, 'document_context', return_value=NO_FEATURE_REQUESTS) as read:
        handler._gather_context(MagicMock(), table, MagicMock(), 'p1', doc_config, workspace=None)
    assert read.call_args.kwargs['inherited'] is inherited
