"""A project job's wait records the document its job wrote (8.00.00, the live run's issues 5 and 6).

A plan's PRD could not name the plan's PR/FAQ (its job answers a job id; a wait learned a status only), so every
plan's PRD said "made without a PR/FAQ: it was not selected", and a plan that declared ``document_id`` on the job's
write failed at run time. A done ``project_job`` wait now records ``result.document_id`` as ``document_id``, only when
its ``job_id`` is a reference (the job a step of the plan started as the approver): a literal job id could be anyone's
job, so its wait still learns only that it ended.
"""
from __future__ import annotations

from collections.abc import Iterator
from unittest.mock import MagicMock, patch

import pytest

from agents import plan_waits
from agents.plan_waits import WaitResult, poll

PLAN_JOB_WAIT = {'for': 'project_job', 'project_id': '{{s1.project_id}}', 'job_id': '{{s5.job_id}}'}
RESOLVED = {'s1.project_id': 'proj_1', 's5.job_id': 'job_5'}


@pytest.fixture
def jobs() -> Iterator[MagicMock]:
    table = MagicMock()
    with patch.object(plan_waits, 'get_jobs_table', return_value=table), \
            patch.object(plan_waits, 'get_aggregates_table', return_value=MagicMock()):
        yield table


def _row(jobs: MagicMock, item: dict) -> None:
    jobs.get_item.return_value = {'Item': item}


def test_the_plan_s_own_document_job_records_its_document(jobs: MagicMock):
    _row(jobs, {'status': 'completed', 'result': {'document_id': 'prfaq_ab12', 'title': 'Late couriers PR/FAQ'}})
    assert poll(PLAN_JOB_WAIT, RESOLVED, workspace=None) == WaitResult(
        'done', {'status': 'completed', 'document_id': 'prfaq_ab12'})


def test_a_literal_job_id_learns_only_that_it_ended(jobs: MagicMock):
    _row(jobs, {'status': 'completed', 'result': {'document_id': 'prfaq_ab12'}})
    wait = {'for': 'project_job', 'project_id': 'proj_1', 'job_id': 'job_5'}
    assert poll(wait, {}, workspace=None) == WaitResult('done', {'status': 'completed'})


@pytest.mark.parametrize('result', [None, {}, {'document_id': ''}, {'document_id': 7}, 'prfaq_ab12', {'persona_count': 3}])
def test_a_job_with_no_document_records_none(jobs: MagicMock, result: object):
    _row(jobs, {'status': 'completed', 'result': result})
    assert poll(PLAN_JOB_WAIT, RESOLVED, workspace=None) == WaitResult('done', {'status': 'completed'})


def test_the_document_id_is_bounded(jobs: MagicMock):
    _row(jobs, {'status': 'completed', 'result': {'document_id': 'd' * 900}})
    assert poll(PLAN_JOB_WAIT, RESOLVED, workspace=None).outputs['document_id'] == 'd' * 500


def test_a_running_or_failed_job_records_no_document(jobs: MagicMock):
    _row(jobs, {'status': 'running', 'result': {'document_id': 'prfaq_ab12'}})
    assert poll(PLAN_JOB_WAIT, RESOLVED, workspace=None) == WaitResult('pending')
    _row(jobs, {'status': 'failed', 'result': {'document_id': 'prfaq_ab12'}})
    assert poll(PLAN_JOB_WAIT, RESOLVED, workspace=None) == WaitResult('failed', error='The project job failed.')


def test_another_wait_kind_never_records_a_document():
    aggregates = MagicMock()
    aggregates.get_item.return_value = {'Item': {'status': 'completed', 'result': {'document_id': 'x'}}}
    wait = {'for': 'source_run', 'source': 'app_reviews_ios', 'execution_id': '{{s2.execution_id}}'}
    with patch.object(plan_waits, 'get_aggregates_table', return_value=aggregates):
        assert poll(wait, {'s2.execution_id': 'run_1'}, workspace=None) == WaitResult('done', {'status': 'completed'})


def test_the_output_name_is_the_contract_s():
    assert plan_waits.DOCUMENT_OUTPUT == 'document_id'
