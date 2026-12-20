"""A documents merge runs in its job's workspace (3h-S8, part 5).

A workspace's merge (its event's ``workspace_id``, api/projects_handler.py ``_job_event``) reads that workspace's
project (its documents and personas), its feedback window, and saves the merged document there (a PRD / PR-FAQ's
allocation and versioned save, a custom document's counted create and listing), with the job's progress and outcome
on that workspace's job row. Without a workspace every call names the deployment, as before.

The stores are patched on the handler module and in shared/jobs.py (each call's ``workspace`` is what is pinned).
"""
from __future__ import annotations

from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass, field
from typing import ClassVar, Final
from unittest.mock import MagicMock, patch

import pytest
from boto3.dynamodb.conditions import Key

from jobs.document_merger import handler as H
from jobs.test.workspace_stores import JOB, PROJECT, WS, JobStores
from jobs.test.workspace_stores import project_partition as _pk
from jobs.test.workspace_stores import scope_of as _scope
from jobs.workspace_export.project_fields import EXCLUDED, EXPORTED
from shared.ws_repo import WorkspaceScope

SAVED: Final = {'document_id': 'doc_1', 'title': 'Merged'}


def _config(output_type: str) -> dict:
    return {'output_type': output_type, 'title': 'Merged', 'instructions': 'Join them',
            'selected_document_ids': ['d1', 'd2'], 'selected_persona_ids': ['pe1'], 'use_feedback': True}


@dataclass
class Stores(JobStores):
    """The merge's store calls, recorded."""

    SCOPED: ClassVar[tuple[str, ...]] = ('feedback', 'allocation', 'persist', 'counted')

    projects: MagicMock
    feedback: MagicMock = field(default_factory=lambda: MagicMock(return_value=[]))
    allocation: MagicMock = field(default_factory=lambda: MagicMock(return_value=None))
    persist: MagicMock = field(default_factory=lambda: MagicMock(return_value=dict(SAVED)))
    counted: MagicMock = field(default_factory=lambda: MagicMock(return_value=dict(SAVED)))


@contextmanager
def _stores() -> Generator[Stores, None, None]:
    projects = MagicMock(name='projects')
    projects.query.return_value = {'Items': [
        {'sk': 'DOC#d1', 'document_id': 'd1', 'title': 'One', 'content': 'first'},
        {'sk': 'PRD#d2', 'document_id': 'd2', 'title': 'Two', 'content': 'second'},
        {'sk': 'PERSONA#pe1', 'persona_id': 'pe1', 'name': 'Pat'},
    ]}
    resource = MagicMock()
    resource.Table.side_effect = lambda name: projects if name == H.PROJECTS_TABLE else MagicMock(name=name)
    stores = Stores(projects)
    with ExitStack() as stack:
        for name, mock in {'get_dynamodb_resource': MagicMock(return_value=resource),
                           'query_feedback_by_date': stores.feedback,
                           'get_versioned_document_by_allocation': stores.allocation,
                           'persist_versioned_document': stores.persist,
                           'create_counted_project_child': stores.counted,
                           'converse': MagicMock(return_value='MERGED TEXT')}.items():
            stack.enter_context(patch.object(H, name, mock))
        stack.enter_context(patch('shared.jobs.update_job_status', stores.status))
        stack.enter_context(patch('shared.jobs.notify_project_job', stores.notice))
        yield stores


def _merge(ws: str | None, output_type: str) -> dict:
    event = {'project_id': PROJECT, 'job_id': JOB, 'merge_config': _config(output_type)}
    if ws is not None:
        event['workspace_id'] = ws
    return H.handle_job(event)


@pytest.mark.parametrize('ws', [WS, None])
def test_a_prd_merge_reads_and_saves_in_its_scope(ws):
    with _stores() as stores:
        assert _merge(ws, 'prd') == {'success': True, **SAVED}
    scope = {_scope(ws)}
    assert stores.scopes() == {'feedback': scope, 'allocation': scope, 'persist': scope, 'status': scope,
                               'notice': scope}
    stores.projects.query.assert_called_once_with(KeyConditionExpression=Key('pk').eq(_pk(ws)))
    item_fields = stores.persist.call_args.args[5]
    assert item_fields['gsi1pk'] == f'{_pk(ws)}#DOCUMENTS'
    assert stores.status.call_args.args[2] == 'completed'


@pytest.mark.parametrize('ws', [WS, None])
def test_a_custom_merge_is_created_and_listed_in_its_scope(ws):
    with _stores() as stores:
        assert _merge(ws, 'custom')['document_id'] == 'doc_1'
    assert stores.scopes()['counted'] == {_scope(ws)}
    _table, project_id, counter, build = stores.counted.call_args.args
    item = build('doc_9')
    assert (project_id, counter, item['pk'], item['sk'], item['gsi1pk']) == (
        PROJECT, 'doc', _pk(ws), 'DOC#doc_9', f'{_pk(ws)}#DOCUMENTS')


@pytest.mark.parametrize('output_type', ['prd', 'custom'])
def test_a_merges_fields_hold_only_fields_the_export_classifies(output_type):
    """7.619.00: the merge's save spreads its fields into a counted ``DOC#`` row, or hands them to a PRD's version
    series (persist_versioned_document adds its own, which the static check reads), through variables the static check
    (jobs/workspace_export/test/test_project_fields.py) cannot read. With reviews in the prompt, every field is
    EXPORTED or EXCLUDED."""
    with _stores() as stores:
        stores.feedback.return_value = [{'feedback_id': 'fb-1', 'original_text': 'Too slow', 'source_platform': 'web'}]
        _merge(WS, output_type)
    fields = stores.persist.call_args.args[5] if output_type == 'prd' else stores.counted.call_args.args[3]('doc_9')
    assert {'merge_instructions', 'source_documents', 'input_feedback_ids'} <= set(fields)
    assert sorted(set(fields) - EXPORTED - EXCLUDED) == []


def test_a_stored_feedback_list_past_its_cap_is_refused_before_the_read():
    # 7.620.00: a config stored before its lists were checked at the route may hold any value.
    from shared.exceptions import ValidationError
    with patch.object(H, 'query_feedback_by_date') as read, pytest.raises(ValidationError) as refusal:
        H._feedback_context(MagicMock(), {'feedback_categories': ['app'] * 101}, workspace=None)
    assert refusal.value.message == 'feedback_categories must hold at most 100 entries'
    read.assert_not_called()


@pytest.mark.parametrize(('stored', 'read'), [({}, 30), ({'days': 'thirty'}, 30), ({'days': 99999}, 9999),
                                             ({'days': '7'}, 7)],
                         ids=['absent', 'a-word', 'over-the-cap', 'digits'])
def test_a_stored_window_is_read_bounded(stored, read):
    # 7.621.00: a config stored before the merge route checked its window may hold any value; the read takes it as a
    # document's generation does (validate_days, the documents' default).
    with patch.object(H, 'query_feedback_by_date', return_value=[]) as query:
        H._feedback_context(MagicMock(), stored, workspace=None)
    assert query.call_args.kwargs['days'] == read


def test_a_workspaces_merge_is_never_refused_before_it_runs():
    with _stores() as stores:
        _merge(WS, 'prfaq')
    stores.projects.query.assert_called_once()
    assert 'failed' not in [c.args[2] for c in stores.status.call_args_list]


def test_a_replayed_merge_answers_its_scopes_committed_document():
    with _stores() as stores:
        stores.allocation.return_value = {'document_id': 'prd_old', 'title': 'Old'}
        assert _merge(WS, 'prd') == {'success': True, 'document_id': 'prd_old', 'title': 'Old'}
    assert stores.allocation.call_args.kwargs['workspace'] == WorkspaceScope(WS)
    stores.projects.query.assert_not_called()
