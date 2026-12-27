"""The methodology block a PR/FAQ / PRD job stores on its document (shared/methodology.py, tenet 2)."""
from jobs.document_generator import handler as H
from shared import methodology as m


def _gathered(items_used=0, feature_request_ids=(), skipped=()):
    return H.GatheredContext(
        'FB', 'PE', {}, H.FeedbackSample('FB', items_used, False), tuple(feature_request_ids), tuple(skipped),
    )


def _docs(n):
    return [{'sk': f'DOC#d{i}', 'document_id': f'd{i}'} for i in range(n)]


class TestFinalMethodology:
    def test_the_forecasts_skipped_steps_are_kept_and_evidence_counted(self):
        forecast = {'skipped': [{'step': 'prfaq', 'reason': 'missing'}]}
        out = H._final_methodology({'doc_type': 'prd', 'methodology': forecast},
                                   _gathered(items_used=4, feature_request_ids=('fr1',)))
        assert out['step'] == 'prd'
        assert out['skipped'] == [{'step': 'prfaq', 'reason': 'missing'}]
        assert out['evidence'] == 5
        assert [w['code'] for w in out['warnings']] == ['missing_upstream']

    def test_no_evidence_is_said(self):
        out = H._final_methodology({'doc_type': 'prfaq'}, _gathered())
        assert out['evidence'] == 0
        assert [w['code'] for w in out['warnings']] == ['no_evidence']

    def test_documents_past_the_cap_are_recorded(self):
        out = H._final_methodology({'doc_type': 'prd'}, _gathered(items_used=1, skipped=('d3', 'd4')))
        [warning] = out['warnings']
        assert warning['code'] == 'reference_documents_skipped'
        assert warning['document_ids'] == ['d3', 'd4']
        assert warning['cap'] == H.REFERENCE_DOCUMENT_CAP


class TestPersonasWithoutEvidence:
    """8.01.00 (G176): the route's warning that some personas read carry no evidence stays on the document."""

    def test_the_forecasts_warning_is_kept_and_no_other_forecast_warning_is(self):
        unbacked = m.unbacked_personas_warning(['pe_imported'])
        forecast = {'skipped': [], 'warnings': [unbacked, {'code': 'missing_upstream', 'step': 'prfaq', 'message': 'x'}]}
        out = H._final_methodology({'doc_type': 'prd', 'methodology': forecast}, _gathered(items_used=3))
        assert out['warnings'] == [unbacked]
        assert out['evidence'] == 3

    def test_a_forecast_without_warnings_adds_none(self):
        out = H._final_methodology({'doc_type': 'prd', 'methodology': {'skipped': [], 'warnings': 'x'}},
                                   _gathered(items_used=1))
        assert out['warnings'] == []


class TestCappedReferenceIds:
    def test_within_the_cap_nothing_is_skipped(self):
        assert H._capped_reference_ids(_docs(3), {}) == ()

    def test_past_the_cap_the_rest_are_named(self):
        assert H._capped_reference_ids(_docs(5), {}) == ('d3', 'd4')

    def test_the_selection_is_applied_first(self):
        assert H._capped_reference_ids(_docs(5), {'selected_document_ids': ['d0', 'd4']}) == ()


class TestItemFields:
    def test_the_block_is_stored_on_the_document(self):
        fields = H._document_item_fields('p', 'j', 'idea', 'C', {}, {}, {}, {}, {'step': 'prd'}, workspace=None)
        assert fields['methodology'] == {'step': 'prd'}

    def test_no_block_no_field(self):
        assert 'methodology' not in H._document_item_fields('p', 'j', 'idea', 'C', {}, {}, {}, {}, workspace=None)
