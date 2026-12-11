"""scripts/projects/backfill_deleted_project_links.py: the participant links of projects whose delete finished before
7.558.00, found through the project registry, counted in a dry run and removed with ``--apply --operator``.

A moto voc-projects whose registry lists ``gone`` (a finished delete with its audit row, linked to a list and a
person), ``bare`` (a finished delete with no link), ``stopped`` (a delete still running, linked), ``live`` (linked)
and the persona library's container; a moto voc-participants holding the links and the list and person they name,
and a stray ``LIST#`` key with no id in ``gone``'s partition, which is no link.
"""
from __future__ import annotations

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

from shared.indexes import PARTICIPANTS_LISTING_INDEX
from shared.participants_keys import list_key, person_key
from shared.participants_lists import link, project_links
from shared.test.moto_tables import create_projects_table_with_type_index, create_table_with_gsi1
from shared.test.repo_paths import load_module_from_path, repo_root
from shared.test.test_backfill_project_delete_audit_script import _project

_SCRIPT = repo_root() / 'scripts' / 'projects' / 'backfill_deleted_project_links.py'
backfill = load_module_from_path('backfill_deleted_project_links', _SCRIPT)

LIST_ID = 'lst_0123456789abcdef'
PERSON_ID = 'per_0123456789abcdef'
FINISHED = {'status': 'deleted', 'deletion_started_at': '2026-11-20T10:00:00+00:00'}


def _recorded(projects: Any, project_id: str) -> None:
    projects.put_item(Item={'pk': 'AUDIT#delete', 'sk': f'project#{project_id}', 'kind': 'project',
                            'target': {'project_id': project_id}, 'actor': {'sub': 'owner', 'kind': 'user'},
                            'deleted_at': '2026-11-20T10:00:00+00:00'})


@pytest.fixture
def tables() -> Iterator[SimpleNamespace]:
    with mock_aws():
        projects = create_projects_table_with_type_index('projects')
        participants = create_table_with_gsi1(boto3.resource('dynamodb', region_name='us-east-1'), 'participants',
                                              PARTICIPANTS_LISTING_INDEX)
        participants.put_item(Item={**list_key(LIST_ID, workspace=None), 'list_id': LIST_ID})
        participants.put_item(Item={**person_key(PERSON_ID, workspace=None), 'person_id': PERSON_ID})
        for project_id, meta in (('gone', FINISHED), ('bare', FINISHED),
                                 ('stopped', {**FINISHED, 'status': 'deleting'}), ('live', {'name': 'Live'}),
                                 ('company_personas', None)):
            _project(projects, project_id, meta)
        _recorded(projects, 'gone')
        for project_id in ('gone', 'stopped', 'live'):
            link(participants, project_id, 'LIST', LIST_ID, 'sub-ada', workspace=None)
        link(participants, 'gone', 'PERSON', PERSON_ID, 'sub-ada', workspace=None)
        participants.put_item(Item={'pk': 'PROJECT#gone', 'sk': 'LIST#'})
        yield SimpleNamespace(projects=projects, participants=participants)


def _projects_of(participants: Any, key: dict[str, str]) -> set[str]:
    return set(participants.get_item(Key=key, ConsistentRead=True)['Item'].get('project_ids') or ())


def test_the_dry_run_counts_what_apply_removes_and_writes_nothing(tables):
    before = tables.participants.scan(ConsistentRead=True)['Items']

    found = backfill.run(tables.projects, tables.participants, apply=False)

    assert found == backfill.Found(with_links=1, links=2, unrecorded=0, removed=0)
    assert tables.participants.scan(ConsistentRead=True)['Items'] == before
    assert backfill.summary(found, False) == (
        '1 finished delete(s) with 2 participant link(s); none removed (dry run; --apply --operator ID removes them)')


def test_apply_removes_only_the_finished_deletes_links_and_a_second_run_finds_none(tables):
    assert backfill.run(tables.projects, tables.participants, apply=True).removed == 2

    # The stray key, no link, stays: the view reads it as an empty id, as before.
    assert project_links(tables.participants, 'gone', workspace=None) == ([''], [])
    for kept in ('stopped', 'live'):
        assert project_links(tables.participants, kept, workspace=None) == ([LIST_ID], [])
    assert _projects_of(tables.participants, list_key(LIST_ID, workspace=None)) == {'stopped', 'live'}
    assert _projects_of(tables.participants, person_key(PERSON_ID, workspace=None)) == set()
    assert backfill.run(tables.projects, tables.participants, apply=True) == backfill.Found(0, 0, 0, 0)


def test_apply_is_refused_while_a_finished_delete_with_links_has_no_audit_row(tables):
    """The links are part of the project's delete, which its audit row records: that row comes first."""
    tables.projects.delete_item(Key={'pk': 'AUDIT#delete', 'sk': 'project#gone'})
    before = tables.participants.scan(ConsistentRead=True)['Items']

    assert backfill.run(tables.projects, tables.participants, apply=False).unrecorded == 1
    with pytest.raises(SystemExit, match='backfill_project_delete_audit'):
        backfill.run(tables.projects, tables.participants, apply=True)

    assert tables.participants.scan(ConsistentRead=True)['Items'] == before


def test_the_summary_names_no_project_list_or_person_only_the_operator(tables):
    text = backfill.summary(backfill.run(tables.projects, tables.participants, apply=True), True, 'operator-sub-1')
    assert text == '1 finished delete(s) with 2 participant link(s); 2 removed (run by operator-sub-1)'
    assert not any(name in text for name in ('gone', LIST_ID, PERSON_ID))


def test_the_command_line_reads_both_tables_and_apply_needs_an_operator(tables, capsys):
    with pytest.raises(SystemExit):
        backfill.parse_args(['--apply'])
    with patch.object(backfill.one_off_cli, 'projects_table', return_value=tables.projects), \
            patch.object(backfill, 'participants_table', return_value=tables.participants):
        assert backfill.main(['--apply', '--operator', 'operator-sub-1']) == 0
    assert capsys.readouterr().out.strip() == (
        '1 finished delete(s) with 2 participant link(s); 2 removed (run by operator-sub-1)')


class _Stacks:
    def __init__(self, outputs: list[dict[str, str]]) -> None:
        self.outputs = outputs

    def describe_stacks(self, StackName: str) -> dict:
        return {'Stacks': [{'StackName': StackName, 'Outputs': self.outputs}]}


def test_voc_participants_is_the_stacks_output_never_a_flag_or_the_environment(monkeypatch):
    monkeypatch.setenv('PARTICIPANTS_TABLE', 'another-deployments-table')
    options = SimpleNamespace(stack='VocCoreStack', region=None)
    stack = _Stacks([{'OutputKey': 'ParticipantsTableName', 'OutputValue': 'voc-participants-abc'},
                     {'OutputKey': 'ProjectsTableName', 'OutputValue': 'voc-projects-abc'}])

    assert backfill.participants_name(options, stack, 'voc-projects-abc') == 'voc-participants-abc'
    assert '--participants-table' not in {flag for flag, _settings in backfill.OPTIONS}
    with pytest.raises(SystemExit):
        backfill.parse_args(['--participants-table', 'given'])
    with pytest.raises(SystemExit, match='ParticipantsTableName'):
        backfill.participants_name(options, _Stacks([]), 'voc-projects-abc')


def test_voc_projects_from_another_deployment_is_refused():
    """A ``PROJECTS_TABLE`` (or ``--projects-table``) naming another deployment's table: its deletes would be paired
    with this one's links."""
    options = SimpleNamespace(stack='VocCoreStack', region=None)
    stack = _Stacks([{'OutputKey': 'ParticipantsTableName', 'OutputValue': 'voc-participants-abc'},
                     {'OutputKey': 'ProjectsTableName', 'OutputValue': 'voc-projects-abc'}])

    with pytest.raises(SystemExit, match='one stack'):
        backfill.participants_name(options, stack, 'voc-projects-other')
