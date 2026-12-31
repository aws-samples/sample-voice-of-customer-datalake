"""shared/methodology.py: the upstream steps a generation skips, said on the answer and the artifact."""
from decimal import Decimal

import pytest

from shared import methodology as m


def _items(*sks):
    return [{'sk': sk, 'document_id': sk.split('#', 1)[1]} for sk in sks]


class TestAssess:
    def test_prd_on_an_empty_project_skips_personas_and_prfaq(self):
        out = m.assess('prd', [])
        assert out['step'] == 'prd'
        assert out['skipped'] == [
            {'step': 'personas', 'reason': 'missing'},
            {'step': 'prfaq', 'reason': 'missing'},
        ]
        assert [w['code'] for w in out['warnings']] == ['missing_upstream', 'missing_upstream']
        assert out['evidence'] is None

    def test_feedback_is_never_missing_only_not_selected(self):
        out = m.assess('prfaq', _items('PERSONA#p1'), used={'feedback': False})
        assert out['skipped'] == [{'step': 'feedback', 'reason': 'not_selected'}]
        assert out['warnings'][0]['code'] == 'upstream_not_selected'

    def test_present_but_unused_upstream_is_not_selected(self):
        out = m.assess('prd', _items('PERSONA#p1', 'PRFAQ#f1'), used={'personas': False, 'prfaq': True})
        assert out['skipped'] == [{'step': 'personas', 'reason': 'not_selected'}]

    def test_the_full_path_skips_nothing(self):
        out = m.assess('prd', _items('PERSONA#p1', 'PRFAQ#f1'), evidence=12)
        assert out == {'step': 'prd', 'skipped': [], 'warnings': [], 'evidence': 12}

    def test_zero_evidence_is_a_warning(self):
        out = m.assess('prfaq', _items('PERSONA#p1'), evidence=0)
        assert [w['code'] for w in out['warnings']] == ['no_evidence']

    @pytest.mark.parametrize('step', ['research', 'prfaq', 'prd'])
    def test_personas_with_no_evidence_behind_them_are_a_warning_naming_them(self, step):
        """8.00.00 (G176): imported or copied personas are kept and marked, and said on what reads them."""
        items = [{'sk': 'PERSONA#pe_gen', 'persona_id': 'pe_gen'},
                 {'sk': 'PERSONA#pe_imp', 'persona_id': 'pe_imp', 'evidence': {'source': 'import', 'count': 0}},
                 {'sk': 'PERSONA#pe_copy', 'persona_id': 'pe_copy', 'evidence': {'source': 'copy', 'count': 4}},
                 {'sk': 'PRFAQ#f1', 'document_id': 'f1', 'evidence': {'count': 0}}]
        out = m.assess(step, items, evidence=5)
        [warning] = [w for w in out['warnings'] if w['code'] == 'personas_without_evidence']
        assert (warning['step'], warning['persona_ids'], warning['count']) == ('personas', ['pe_imp'], 1)

    def test_a_stored_marker_read_back_as_a_decimal_is_a_warning_too(self):
        # review 8.00.00 documents-07: the projects table hands the marker back with ``count: Decimal('0')``.
        items = [{'sk': 'PERSONA#pe_imp', 'persona_id': 'pe_imp', 'evidence': {'source': 'import',
                                                                               'count': Decimal(0)}},
                 {'sk': 'PERSONA#pe_gen', 'persona_id': 'pe_gen', 'evidence': {'count': Decimal(3)}}]
        out = m.assess('prd', [*items, *_items('PRFAQ#f1')], evidence=5)
        [warning] = [w for w in out['warnings'] if w['code'] == 'personas_without_evidence']
        assert warning['persona_ids'] == ['pe_imp']

    @pytest.mark.parametrize(('used', 'marker'), [({'personas': False}, {'count': 0}), (None, {'count': 1}),
                                                  (None, {'count': False}), (None, 'none')])
    def test_no_warning_when_the_personas_are_not_read_or_have_evidence(self, used, marker):
        out = m.assess('prd', [{'sk': 'PERSONA#p1', 'persona_id': 'p1', 'evidence': marker}, *_items('PRFAQ#f1')],
                       used=used, evidence=5)
        assert 'personas_without_evidence' not in [w['code'] for w in out['warnings']]

    def test_the_warning_names_at_most_twenty_ids_and_counts_them_all(self):
        warning = m.unbacked_personas_warning([f'p{n}' for n in range(25)])
        assert (len(warning['persona_ids']), warning['count']) == (20, 25)

    def test_a_generator_of_items_is_read_once_for_both_checks(self):
        rows = ({'sk': f'PERSONA#p{n}', 'persona_id': f'p{n}', 'evidence': {'count': 0}} for n in range(2))
        out = m.assess('prfaq', rows, evidence=1)
        assert out['skipped'] == []
        assert [w['code'] for w in out['warnings']] == ['personas_without_evidence']

    def test_unknown_step_is_refused(self):
        with pytest.raises(ValueError, match='unknown methodology step'):
            m.assess('review', [])


class TestDocumentRequest:
    def test_feedback_defaults_on(self):
        assert m.data_sources_with_defaults(None) == {'feedback': True}
        assert m.data_sources_with_defaults({'personas': True}) == {'personas': True, 'feedback': True}

    def test_explicit_false_is_honoured(self):
        assert m.data_sources_with_defaults({'feedback': False}) == {'feedback': False}

    def test_a_non_object_reads_as_empty(self):
        assert m.data_sources_with_defaults('yes') == {'feedback': True}

    def test_prd_reading_documents_with_no_selection_uses_the_prfaq(self):
        out = m.for_document_request('prd', _items('PERSONA#p1', 'PRFAQ#f1'), {
            'data_sources': {'feedback': True, 'personas': True, 'documents': True},
        })
        assert out['skipped'] == []

    def test_prd_selecting_other_documents_does_not_use_the_prfaq(self):
        out = m.for_document_request('prd', _items('PERSONA#p1', 'PRFAQ#f1', 'DOC#d1'), {
            'data_sources': {'feedback': True, 'personas': True, 'documents': True},
            'selected_document_ids': ['d1'],
        })
        assert out['skipped'] == [{'step': 'prfaq', 'reason': 'not_selected'}]

    def test_headless_post_with_no_data_sources(self):
        out = m.for_document_request('prfaq', [], {})
        assert out['skipped'] == [{'step': 'personas', 'reason': 'missing'}]

    @pytest.mark.parametrize(('selected', 'warned'), [([], ['pe_imp']), (['pe_gen'], None), (['pe_imp'], ['pe_imp'])])
    def test_only_the_personas_the_request_reads_are_warned_of(self, selected, warned):
        """8.00.00 (G176): the generator reads the selected personas, or all when none is selected."""
        items = [{'sk': 'PERSONA#pe_gen', 'persona_id': 'pe_gen'},
                 {'sk': 'PERSONA#pe_imp', 'persona_id': 'pe_imp', 'evidence': {'source': 'import', 'count': 0}}]
        out = m.for_document_request('prd', items, {'data_sources': {'personas': True},
                                                    'selected_persona_ids': selected})
        found = [w['persona_ids'] for w in out['warnings'] if w['code'] == 'personas_without_evidence']
        assert found == ([warned] if warned else [])

    def test_research_warns_only_of_its_selected_personas(self):
        items = [{'sk': 'PERSONA#pe_imp', 'persona_id': 'pe_imp', 'evidence': {'count': 0}}]
        assert m.assess('research', items, read_persona_ids={'pe_other'})['warnings'] == []
        [warning] = m.assess('research', items, read_persona_ids={'pe_imp'})['warnings']
        assert warning['persona_ids'] == ['pe_imp']


class TestPrototype:
    def test_no_source_is_blocked(self):
        out = m.for_prototype_request([])
        assert m.is_blocked(out)
        assert {'step': 'prd', 'reason': 'missing'} in out['skipped']

    def test_a_prfaq_alone_warns_but_is_not_blocked(self):
        out = m.for_prototype_request(_items('PRFAQ#f1'))
        assert not m.is_blocked(out)
        assert out['skipped'] == [{'step': 'prd', 'reason': 'missing'}]


class TestHumanAndOverview:
    def test_human_document_has_zero_evidence(self):
        out = m.human_document('prfaq')
        assert out['evidence'] == 0
        assert out['warnings'][0]['code'] == 'no_evidence'

    def test_a_legacy_block_is_marked_and_counts_nothing(self):
        out = m.legacy_block('prfaq')
        assert (out['step'], out['skipped'], out['evidence'], out['legacy']) == ('prfaq', [], None, True)
        assert [w['code'] for w in out['warnings']] == ['legacy_document']
        compacted = m.compact(out)
        assert compacted is not None
        assert compacted['warnings'][0]['code'] == 'legacy_document'

    def test_a_human_document_citing_reviews_counts_them_and_has_no_warning(self):
        assert m.human_document('prd', 3) == {'step': 'prd', 'skipped': [], 'warnings': [], 'evidence': 3}

    def test_documents_skipped_warning(self):
        w = m.documents_skipped_warning(['a', 'b'], 3)
        assert w['code'] == 'reference_documents_skipped'
        assert w['document_ids'] == ['a', 'b']
        assert w['cap'] == 3

    def test_overview_on_an_empty_project(self):
        out = m.overview([{'sk': 'META'}])
        assert out['order'] == ['personas', 'research', 'prfaq', 'prd', 'prototype', 'validation']
        assert out['steps']['prd'] == {'missing': ['personas', 'prfaq'], 'count': 0}
        assert out['steps']['prototype']['blocked'] is True

    def test_overview_counts_and_unblocks(self):
        out = m.overview(_items('PERSONA#p1', 'PRFAQ#f1', 'PRFAQ#f2'))
        assert out['steps']['prfaq'] == {'missing': [], 'count': 2}
        assert out['steps']['prototype'] == {'missing': ['prd'], 'count': 0, 'blocked': False}
        assert out['steps']['research']['missing'] == []


FOCUS_GROUP = {'sk': 'DOC#doc_fg', 'document_id': 'doc_fg', 'document_type': 'focus_group', 'synthetic': True,
               'input_feedback_ids': ['f1', 'f2']}


class TestAFocusGroupIsAReferenceOnly:
    """7.64.00, owner decision: a saved focus group (synthetic personas) is never a methodology step or evidence."""

    def test_it_is_no_step(self):
        assert m.present_steps([FOCUS_GROUP]) == {step: [] for step in m.STEPS}

    def test_a_prd_after_it_still_misses_its_personas_and_pr_faq(self):
        skipped = m.assess('prd', [FOCUS_GROUP])['skipped']
        assert {entry['step'] for entry in skipped} == {'personas', 'prfaq'}


def _doc(document_id, document_type, **extra):
    return {'sk': f'DOC#{document_id}', 'document_id': document_id, 'document_type': document_type, **extra}


class TestValidateIsTheReviewStep:
    """7.68.00, owner decisions: Validate is tenet 2's "review" (after the prototype, reading it and the PRD); a
    synthetic run is never its output; a decision made on an unvalidated prototype is reported, never refused."""

    def test_it_comes_last_and_reads_the_prototype_and_the_prd(self):
        assert m.STEPS[-2:] == ('prototype', 'validation')
        assert m.UPSTREAM['validation'] == ('prototype', 'prd')

    def test_a_plan_without_a_prototype_or_a_prd_is_reported_not_refused(self):
        out = m.assess('validation', [{'sk': 'META'}])
        assert out['skipped'] == [{'step': 'prototype', 'reason': 'missing'}, {'step': 'prd', 'reason': 'missing'}]
        assert out['warnings'][0]['message'] == 'This validation is made without a prototype: the project has none yet.'
        assert not m.is_blocked(out)

    def test_its_plans_and_reports_count_and_a_synthetic_run_never_does(self):
        items = [*_items('PROTOTYPE#v1', 'PRD#d1'), _doc('doc_p', 'validation_plan'),
                 _doc('doc_r', 'validation_run', synthetic=True), _doc('doc_rep', 'validation_report')]
        assert m.present_steps(items)['validation'] == ['doc_p', 'doc_rep']
        assert m.overview(items)['steps']['validation'] == {'missing': [], 'count': 2, 'skipped': False}

    def test_a_decision_on_an_unvalidated_prototype_is_reported_as_skipped(self):
        items = [*_items('PROTOTYPE#v1'), _doc('doc_d', 'decision'), _doc('doc_r', 'validation_run')]
        assert m.overview(items)['steps']['validation'] == {'missing': ['prd'], 'count': 0, 'skipped': True}
        assert m.overview([*items, _doc('doc_rep', 'validation_report')])['steps']['validation']['skipped'] is False

    def test_no_skip_without_a_decision_or_without_a_prototype(self):
        assert m.validation_skipped(_items('PROTOTYPE#v1')) is False
        assert m.validation_skipped([_doc('doc_d', 'decision')]) is False
