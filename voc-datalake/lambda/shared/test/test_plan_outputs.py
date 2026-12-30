"""A plan step declares only an output it records (shared/plan_outputs.py; 8.00.00 live run, issues 5 and 6).

The live Just Eat plan declared ``document_id`` on ``generate_document`` (it answers a job id) and used it in
``build_prototype``: it passed proposal and approval and failed at run time. The approval validator
(``validate_plan``; the route's 400: api/test/test_agents_plans_routes.py) now refuses it at the step and field, and accepts the plan as it should be:
each document job's wait produces ``document_id``, the PRD reads the PR/FAQ by it, the prototype both. Such a PRD's
request reads the PR/FAQ, so its methodology block no longer says the PR/FAQ was not selected.
"""
from __future__ import annotations

from typing import Any

import pytest

from shared import methodology
from shared.plan_schema import CONTRACT, WRITE_TOOLS, validate_plan
from shared.test.plan_fixture_plans import fixture_plan

ALL_PACKS = tuple(CONTRACT['packs'])


def _errors(plan: dict) -> list[dict]:
    validated, errors = validate_plan(plan, is_admin=True, packs_allowed=ALL_PACKS)
    assert (validated is None) == bool(errors)
    return errors


def _step(plan: dict, step_id: str) -> dict[str, Any]:
    return next(step for step in plan['steps'] if step['id'] == step_id)


def test_the_live_plan_is_refused_at_each_document_job_write_that_declares_document_id():
    errors = _errors(fixture_plan('invalid-document-id-on-a-document-job-write'))
    assert [(error['step'], error['field']) for error in errors] == [('s5', 'produces'), ('s7', 'produces')]
    assert errors[0]['message'] == (
        'generate_document does not produce document_id: it produces job_id; the document its job writes is the '
        'document_id of the project_job wait on its job_id (that wait produces document_id)')


def test_the_live_plan_fixed_is_accepted():
    assert _errors(fixture_plan('valid-documents-from-their-waits')) == []


def test_a_wait_on_a_personas_job_produces_no_document():
    assert _errors(fixture_plan('invalid-document-id-on-a-personas-wait')) == [{
        'step': 's3', 'field': 'produces',
        'message': 'a project_job wait produces document_id only when its job_id is {{sN.job_id}} of a '
                   'generate_document, merge_documents, start_research, build_prototype step it runs after'}]


def test_a_wait_on_a_literal_job_id_produces_no_document():
    plan = fixture_plan('valid-documents-from-their-waits')
    _step(plan, 's6')['wait']['job_id'] = 'job_5'
    assert [(e['step'], e['field']) for e in _errors(plan)] == [('s6', 'produces')]


@pytest.mark.parametrize(('kind', 'name', 'known'), [
    ('agent_run', 'items_found', 'status'),
    ('source_run', 'document_id', 'status, items_found'),
])
def test_a_wait_declares_only_what_its_kind_records(kind: str, name: str, known: str):
    plan = fixture_plan('valid-agent-run-wait' if kind == 'agent_run' else 'valid-example')
    wait = next(step for step in plan['steps'] if step['kind'] == 'wait' and step['wait']['for'] == kind)
    wait['produces'] = [name]
    errors = _errors(plan)
    assert {'step': wait['id'], 'field': 'produces',
            'message': f'a {kind} wait does not produce {name}: it produces {known}'} in errors


def test_a_write_that_records_nothing_says_so():
    plan = fixture_plan('valid-documents-from-their-waits')
    plan['steps'].append({'id': 's11', 'pack': 'project', 'kind': 'write', 'after': ['s1'], 'title': 'Describe it',
                          'write': {'tool': 'update_project', 'args': {'project_id': '{{s1.project_id}}',
                                                                      'description': 'Late couriers'}},
                          'produces': ['project_id']})
    assert _errors(plan) == [{'step': 's11', 'field': 'produces',
                              'message': 'update_project does not produce project_id: it produces no output'}]


def test_a_think_step_names_its_outputs_freely():
    plan = fixture_plan('valid-example')
    think = next(step for step in plan['steps'] if step['kind'] == 'think')
    think['produces'] = ['findings']
    assert not [e for e in _errors(plan) if e.get('field') == 'produces']


def test_every_plan_write_tool_has_an_output_catalogue_and_nothing_else_has():
    plan_tools = {tool for tools in WRITE_TOOLS.values() for tool in tools}
    assert set(CONTRACT['write_outputs']) == plan_tools
    assert set(CONTRACT['wait_outputs']) == set(CONTRACT['wait_kinds'])
    assert set(CONTRACT['document_job_tools']) <= set(CONTRACT['job_tools'])


def test_a_prd_that_reads_the_plan_s_prfaq_reports_no_unselected_prfaq():
    """The PRD's request as the plan builds it (write-requests-project.ts ``generateDocument``: document_ids turn
    documents and research on, selected_document_ids the ids) once the wait's document_id is resolved."""
    items = [{'pk': 'PROJECT#p1', 'sk': 'PRFAQ#prfaq_ab12', 'document_id': 'prfaq_ab12', 'document_type': 'prfaq'}]
    config = {'data_sources': {'feedback': True, 'personas': False, 'documents': True, 'research': True},
              'selected_document_ids': ['prfaq_ab12']}
    block = methodology.for_document_request('prd', items, config)
    assert {'step': 'prfaq', 'reason': 'not_selected'} not in block['skipped']
    unselected = {**config, 'data_sources': {**config['data_sources'], 'documents': False, 'research': False},
                  'selected_document_ids': []}
    assert {'step': 'prfaq', 'reason': 'not_selected'} in methodology.for_document_request('prd', items, unselected)['skipped']
