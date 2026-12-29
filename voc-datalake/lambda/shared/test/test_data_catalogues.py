"""The catalogues beside the feedback item's: projects, documents, personas, aggregates, settings, jobs and audit
(shared/data_catalogue.py; TENETS.md D7; G140).

Each dataset's entries are one module; this pins that the served shape is the feedback catalogue's, that the doc's
tables and the dev mock's copy are the generated ones, and that the writers it can run here store nothing the
catalogues do not name: the aggregator's counter list and its two update builders, the document generator's and the
focus group's item builders. The projects API's REST writers are run in api/test/test_data_catalogue_writers.py, the
settings API's (settings, job and audit rows) and the persona builders in test_data_catalogue_rows.py and
api/test/test_data_catalogue_rows_writers.py.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from decimal import Decimal

import pytest

from aggregator import handler as aggregator
from jobs.document_generator import handler as generator
from shared import catalogue_aggregates, catalogue_documents, data_catalogue, feedback_catalogue
from shared.exceptions import ValidationError
from shared.focus_group_documents import focus_group_fields
from shared.mcp_global_tools_work import CATALOGUE_DATASETS
from shared.test.fresh_interpreter import run_json
from shared.ws_repo import WorkspaceScope

WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
#: A fully enriched item: every conditional counter family has its row.
FULL_ITEM = {
    'source_platform': 'web', 'category': 'delivery', 'subcategory': 'late', 'sentiment_label': 'negative',
    'urgency': 'high', 'persona_type': 'advocate', 'dimensions': {'product': 'app'}, 'tags': ['vip'],
    'source_channel': 'review', 'usefulness': 'high', 'rating': Decimal('2'), 'original_text': 'Two weeks late',
}


def _names(dataset: str) -> set[str]:
    return {entry['name'] for entry in data_catalogue.catalogue(dataset)['fields']}


def _update_names(request: Mapping[str, object]) -> set[str]:
    expression, names = request['UpdateExpression'], request.get('ExpressionAttributeNames') or {}
    assert isinstance(expression, str)
    assert isinstance(names, Mapping)
    return {str(names.get(token, token)) for token in re.findall(r'#?\b[a-z_]+\b(?= =)', expression)}


# ── The shape ──────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('dataset', sorted(data_catalogue.DATASETS))
def test_each_dataset_answers_the_feedback_catalogues_shape(dataset):
    served = data_catalogue.catalogue(dataset)
    feedback = feedback_catalogue.catalogue()
    assert set(served) == set(feedback)
    feedback_keys = {key for entry in feedback['fields'] for key in entry}
    assert all(set(entry) <= feedback_keys for entry in served['fields'])
    assert all(entry['under_redact'] == entry['under_summary_only'] == 'not_applicable' for entry in served['fields'])
    assert [effect['name'] for effect in served['policy_effects']] == ['not_applicable']


@pytest.mark.parametrize('dataset', sorted(data_catalogue.DATASETS))
def test_names_are_unique_and_every_step_is_declared(dataset):
    declared = data_catalogue.dataset(dataset)
    names = [field.name for field in declared.fields]
    assert len(names) == len(set(names))
    assert {step for field in declared.fields for step in field.steps} <= set(declared.steps)
    assert all(field.meaning and field.steps for field in declared.fields)


def test_the_tables_are_the_datasets_own():
    tables = {name: data_catalogue.catalogue(name)['table'] for name in data_catalogue.DATASETS}
    assert tables == {'projects': 'voc-projects', 'documents': 'voc-projects', 'personas': 'voc-projects',
                      'aggregates': 'voc-aggregates', 'settings': 'voc-aggregates', 'jobs': 'voc-aggregates',
                      'audit': 'voc-aggregates'}


def test_a_datasets_module_is_imported_only_when_it_is_asked_for():
    """The metrics API serves every catalogue; its cold start imports none of the datasets' modules, and asking for
    one imports that one alone."""
    answer = run_json("""
        import json, sys
        import metrics_handler
        from shared import data_catalogue
        def loaded():
            return sorted(m for m in sys.modules if m.startswith('shared.catalogue_') and m != 'shared.catalogue_kit')
        cold = loaded()
        data_catalogue.catalogue_for('personas')
        print(json.dumps({'cold': cold, 'asked': loaded()}))
    """)
    assert answer == {'cold': [], 'asked': ['shared.catalogue_personas']}


@pytest.mark.parametrize('dataset', [None, 'feedback'])
def test_no_dataset_is_the_feedback_items_catalogue(dataset):
    assert data_catalogue.catalogue_for(dataset) is feedback_catalogue.catalogue()


@pytest.mark.parametrize('dataset', ['persona', '', 'Projects', 7, ['projects'], 'catalogue_kit'])
def test_another_dataset_is_a_400(dataset):
    with pytest.raises(ValidationError, match='feedback, projects, documents, personas, aggregates, settings, jobs, '
                                              'audit'):
        data_catalogue.catalogue_for(dataset)


def test_the_mcp_tool_offers_exactly_these_datasets():
    assert tuple(data_catalogue.DATASETS) == CATALOGUE_DATASETS


# ── The doc and the mock ───────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize('dataset', sorted(data_catalogue.DATASETS))
def test_the_doc_holds_each_generated_table(dataset):
    doc = data_catalogue.DOC_PATH.read_text(encoding='utf-8')
    start, end = data_catalogue.start_marker(dataset), data_catalogue.end_marker(dataset)
    assert start in doc, f'docs/data-catalogue.md lost the {dataset} markers'
    assert end in doc, f'docs/data-catalogue.md lost the {dataset} markers'
    section = doc.split(start, 1)[1].split(end, 1)[0].strip('\n')
    assert section == data_catalogue.render_markdown(dataset), (
        'docs/data-catalogue.md is stale: cd voc-datalake/lambda && ../.venv/bin/python -m shared.data_catalogue')


def test_the_dev_mock_serves_the_current_catalogues():
    assert data_catalogue.MOCK_PATH.read_text(encoding='utf-8') == data_catalogue.mock_json(), (
        'frontend/mock-data-catalogues.json is stale: cd voc-datalake/lambda && ../.venv/bin/python -m '
        'shared.data_catalogue')


# ── The writers ────────────────────────────────────────────────────────────────────────────────────────────────

def _family_pattern(family: str) -> re.Pattern[str]:
    return re.compile(re.sub(r'\\\{[a-z_]+\\\}', '[^#]+', re.escape(family)))


FAMILY_PATTERNS = {family: _family_pattern(family) for family in catalogue_aggregates.FAMILIES}


def test_every_counter_partition_the_aggregator_moves_is_a_catalogued_family():
    pks = {pk for pk, _field in aggregator.counter_dimensions(dict(FULL_ITEM))}
    matched = {family for family, pattern in FAMILY_PATTERNS.items() for pk in pks if pattern.fullmatch(pk)}
    unmatched = {pk for pk in pks if not any(pattern.fullmatch(pk) for pattern in FAMILY_PATTERNS.values())}
    assert unmatched == set()
    # The full item reaches every counter family but the average's and the watermark's (written apart).
    assert set(catalogue_aggregates.FAMILIES) - matched == {catalogue_aggregates.SENTIMENT_AVG_PK,
                                                            catalogue_aggregates.METRIC_META_PK}


def test_the_per_source_subcategory_family_is_catalogued_and_written_for_a_subcategory():
    """(8.00.00, the owner's decision of 2026-12-27) The threshold trigger over sources reads it per subcategory."""
    family = 'METRIC#daily_source_subcategory#{source}#{category}#{subcategory}'
    assert family in catalogue_aggregates.FAMILIES
    pks = {pk for pk, _field in aggregator.counter_dimensions(dict(FULL_ITEM))}
    assert {pk for pk in pks if FAMILY_PATTERNS[family].fullmatch(pk)} == {
        'METRIC#daily_source_subcategory#web#delivery#late'}


def test_every_counter_field_and_update_attribute_is_catalogued():
    names = _names('aggregates')
    fields = {field for _pk, field in aggregator.counter_dimensions(dict(FULL_ITEM))}
    fields |= {field for _pk, field in aggregator.counter_dimensions({'tags': ['voc_app']})}
    assert fields - names == set()
    with aggregator.in_scope(WorkspaceScope(WS)):
        written = (_update_names(aggregator._counter_request('METRIC#daily_source#web', '2026-11-27', 'count', 1))
                   | _update_names(aggregator._average_request(catalogue_aggregates.SENTIMENT_AVG_PK, '2026-11-27',
                                                               Decimal('0.5'), 1)))
    assert written - names == set()
    assert {'metric_type', 'ws_counter', 'updated_at', 'sum', 'count'} <= written


def test_the_document_generators_item_stores_only_catalogued_attributes():
    sample = generator.FeedbackSample(context='', items_used=2, truncated=False, input_ids=('f1', 'f2'))
    item = generator._document_item_fields(
        'p1', 'job1', 'An idea', 'Content', {'kind': 'prd'}, {'themes': []},
        generator._stashed_feedback_fields(sample), {'date_basis': 'imported'}, {'step': 'prd'}, workspace=None)
    assert set(item) - _names('documents') == set()
    assert {'input_feedback_ids', 'feedback_items_used', 'context_truncated', 'methodology'} <= set(item)


def test_a_focus_groups_fields_are_catalogued():
    body = {'title': 'Round', 'content': 'Slow. [fb:f1]',
            'derivation': {'persona_ids': ['pe1'], 'rounds': 1, 'feedback_ids': ['f1']}}
    fields = focus_group_fields(body, list)
    assert set(fields) - _names('documents') == set()


def test_the_documents_enum_values_come_from_the_code():
    values = {entry['name']: entry.get('values') for entry in data_catalogue.catalogue('documents')['fields']}
    assert values['edit_kind'] == list(catalogue_documents.EDIT_KINDS) == ['edit', 'restore', 'revise']
    assert values['origin'] == ['human']
