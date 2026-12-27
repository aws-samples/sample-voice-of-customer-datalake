"""8.00.00 (G179): a version the AI revised records the way of working its own request was made in, never the one
of the version it revised; an edit keeps its predecessor's (shared/document_history.py, shared/artifact_ai_mode.py).
Versions land in a moto projects table."""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any, Final

import pytest
from moto import mock_aws

from shared import document_history as dh
from shared import document_revision as rev
from shared.test.moto_tables import create_pk_sk_table

DOCUMENT: Final = {'pk': 'PROJECT#p1', 'sk': 'PRD#d1', 'document_id': 'd1', 'document_type': 'prd', 'version': 1,
                   'title': 'Launch (v1)', 'base_title': 'Launch', 'content': 'Old text', 'ai_mode': 'ai_driven'}
ACTOR: Final = {'sub': 'owner-sub', 'kind': 'user'}
MODEL: Final = 'global.anthropic.claude-sonnet-5-5'


@pytest.fixture
def table() -> Iterator[Any]:
    with mock_aws():
        projects = create_pk_sk_table('projects')
        projects.put_item(Item={'pk': 'PROJECT#p1', 'sk': 'META', 'project_id': 'p1', 'name': 'P'})
        projects.put_item(Item=DOCUMENT)
        yield projects


@pytest.mark.parametrize(('mode', 'stored'), [('ai_assisted', 'ai_assisted'), (None, None), ('robot', None)])
def test_an_applied_pass_records_its_starter_s_way_of_working_only(table, mode, stored):
    item = dh.revise_document(table, 'p1', dict(DOCUMENT), 'New text', revise_id='r1', now='t', actor=ACTOR,
                              llm_metadata=rev.pass_llm_metadata(MODEL), workspace=None, requester_mode=mode)
    assert item['edit_kind'] == 'revise'
    assert item.get('ai_mode') == stored


def test_a_saved_proposal_records_the_pass_s_way_of_working_and_an_edit_keeps_its_predecessor_s(table):
    revise = {'edited_by': dict(ACTOR), 'revise_job_id': 'job-1', 'ai_mode': 'human_driven'}
    saved = dh.edit_document(table, 'p1', dict(DOCUMENT), {'content': 'Revised'}, now='t1', revise=revise,
                             workspace=None)['document']
    assert (saved['edit_kind'], saved['ai_mode']) == ('revise', 'human_driven')
    unrecorded = dh.edit_document(table, 'p1', dict(saved), {'content': 'Revised again'}, now='t2',
                                  revise={'edited_by': dict(ACTOR), 'revise_job_id': 'job-2'},
                                  workspace=None)['document']
    assert 'ai_mode' not in unrecorded
    edited = dh.edit_document(table, 'p1', dict(saved), {'content': 'By hand'}, now='t3', workspace=None)['document']
    assert (edited['edit_kind'], edited['ai_mode']) == ('edit', 'human_driven')
