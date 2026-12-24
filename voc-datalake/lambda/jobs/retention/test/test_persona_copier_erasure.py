"""voc-retention: an erasure by email takes the person off the personas they copied (7.498.00, VBF-2, TENETS.md D5;
jobs/retention/person_walks.py, in board_ballots.py's walk).

A persona copied from a project or the company library keeps ``copied_from`` (shared/persona_copy.py), whose
``copied_by`` is the copier's Cognito sub. End to end in moto, as test_agent_people_fields.py:

- a ``copied_by`` that is the person's sub is removed, the rest of ``copied_from`` and of the persona kept, in a
  deployment project, the deployment's persona library, a listed workspace's project and its library; counted in
  ``persona_copiers_cleared``;
- another person's copy is left; a rerun finds nothing; a workspace's own erasure reaches its own personas only;
- the walk's reads are the deployment Query's attributes (retention-worker.ts ``DEPLOYMENT_QUERY_ATTRIBUTES``) and
  its update writes ``copied_from`` only, of the partitions RetentionPeopleFieldsPolicy names
  (lib/stacks/retention-people-fields.ts).
"""
from __future__ import annotations

from typing import Any, Final

from jobs.retention.test import test_agent_people_fields as people
from jobs.retention.test.people_records_support import (
    granted,
    matches,
    named,
    partition_of,
    partitions,
    recorded,
    worker_list,
)
from jobs.retention.test.test_board_ballots import ADDRESS, OTHER_ADDRESS, SECOND_JOB, STAMP, _account, _erase
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_project_erasure import _list_workspace, deployment_project
from jobs.retention.test.test_radar_people_fields import _job, erase_in_ws
from jobs.retention.test.test_workspace_erasure import WS, WS_TWO
from shared.company_personas import COMPANY_PERSONAS_CONTAINER
from shared.project_keys import project_pk
from shared.project_writes import create_workspace_project
from shared.ws_repo import WorkspaceScope

CLEARED: Final = 'persona_copiers_cleared'
DEPLOYMENT_PROJECT: Final = 'proj_dep_copies_01'
#: Each listed workspace's project (an id is claimed deployment-wide, so one per workspace).
WORKSPACE_PROJECTS: Final = {WS: 'proj_ws_copies_02', WS_TWO: 'proj_ws_copies_03'}

pool = people.pool


def _scope(ws: str | None) -> WorkspaceScope | None:
    return None if ws is None else WorkspaceScope(ws)


def _provenance(copier: str) -> dict[str, str]:
    """A copy's ``copied_from`` as shared/persona_copy.py ``copied_from`` writes it (a copy from a project)."""
    return {'scope': 'project', 'persona_id': 'persona_source_1', 'project_id': 'proj_source', 'project_name': 'Source',
            'copied_at': STAMP, 'copied_by': copier}


def _persona(aws: Any, ws: str | None, container: str, persona_id: str, copier: str) -> None:
    aws['projects'].put_item(Item={'pk': project_pk(container, workspace=_scope(ws)), 'sk': f'PERSONA#{persona_id}',
                                   'persona_id': persona_id, 'name': 'Avid shopper', 'created_at': STAMP,
                                   'copied_from': _provenance(copier)})


def _copied_from(aws: Any, ws: str | None, container: str, persona_id: str) -> dict[str, Any]:
    return aws['projects'].get_item(Key={'pk': project_pk(container, workspace=_scope(ws)),
                                         'sk': f'PERSONA#{persona_id}'}, ConsistentRead=True)['Item']['copied_from']


def _workspace_project(aws: Any, ws: str, project_id: str) -> None:
    create_workspace_project(aws['projects'], {
        'pk': project_pk(project_id, workspace=WorkspaceScope(ws)), 'sk': 'META', 'project_id': project_id,
        'name': 'Checkout', 'created_at': STAMP, 'owner_sub': 'sub-ada'}, workspace=WorkspaceScope(ws))


def _seed(aws: Any, copier: str) -> None:
    """A copy by ``copier`` in a deployment project and the deployment's library, and in ``WS``'s and ``WS_TWO``'s
    project and library (both listed)."""
    deployment_project(aws, DEPLOYMENT_PROJECT)
    _persona(aws, None, DEPLOYMENT_PROJECT, 'persona_dep', copier)
    _persona(aws, None, COMPANY_PERSONAS_CONTAINER, 'persona_lib', copier)
    for ws, name in ((WS, 'Acme'), (WS_TWO, 'Larkspur')):
        _list_workspace(aws, ws, name)
        _workspace_project(aws, ws, WORKSPACE_PROJECTS[ws])
        _persona(aws, ws, WORKSPACE_PROJECTS[ws], 'persona_ws', copier)
        _persona(aws, ws, COMPANY_PERSONAS_CONTAINER, 'persona_ws_lib', copier)


def _copiers(aws: Any, ws: str | None) -> tuple[Any, Any]:
    """Who copied the scope's project persona and its library persona (None where nobody is named)."""
    project, library = ('persona_dep', 'persona_lib') if ws is None else ('persona_ws', 'persona_ws_lib')
    container = DEPLOYMENT_PROJECT if ws is None else WORKSPACE_PROJECTS[ws]
    return (_copied_from(aws, ws, container, project).get('copied_by'),
            _copied_from(aws, ws, COMPANY_PERSONAS_CONTAINER, library).get('copied_by'))


class TestTheDeploymentsErasure:
    def test_the_person_s_copies_no_longer_name_them_the_rest_kept(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username=people.USERNAME)
        _seed(aws, avery)

        assert _erase(aws, worker_context)['status'] == 'completed'

        for ws in (None, WS, WS_TWO):
            assert _copiers(aws, ws) == (None, None)
        kept = dict(_provenance(avery))
        del kept['copied_by']
        assert _copied_from(aws, None, DEPLOYMENT_PROJECT, 'persona_dep') == kept
        assert _job(aws).get(CLEARED) == 6

    def test_another_person_s_copy_is_left_and_a_rerun_finds_nothing(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username=people.USERNAME)
        blake = _account(pool, OTHER_ADDRESS, username='blake')
        _seed(aws, avery)
        _persona(aws, None, DEPLOYMENT_PROJECT, 'persona_theirs', blake)
        _erase(aws, worker_context)

        assert _erase(aws, worker_context, job_id=SECOND_JOB)['status'] == 'completed'

        assert _copied_from(aws, None, DEPLOYMENT_PROJECT, 'persona_theirs')['copied_by'] == blake
        assert CLEARED not in _job(aws, SECOND_JOB)

    def test_the_calls_are_the_ones_iam_grants(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username=people.USERNAME)
        _seed(aws, avery)

        with recorded(aws['aggregates'].meta.client, aws['projects'].name) as sent:
            _erase(aws, worker_context)

        copies = [(op, request) for op, request in sent if 'copied_from' in named(request)]
        assert sorted({op for op, _ in copies}) == ['Query', 'UpdateItem']
        for op, request in copies:
            if op == 'Query' and not partition_of(request).startswith('WS#'):
                assert named(request) <= worker_list('DEPLOYMENT_QUERY_ATTRIBUTES')
                assert request['Select'] == 'SPECIFIC_ATTRIBUTES'
            elif op == 'UpdateItem':
                assert matches(partition_of(request), partitions('PERSONA_COPIER_PARTITIONS'))
                assert named(request) <= granted('PERSONA_COPIER_ATTRIBUTES')
                assert request.get('ReturnValues', 'NONE') == 'NONE'


class TestAWorkspacesOwnErasure:
    def test_it_reaches_that_workspace_s_personas_only(self, aws, pool, worker_context):
        avery = _account(pool, ADDRESS, username=people.USERNAME)
        _seed(aws, avery)

        erase_in_ws(aws, worker_context)

        assert _copiers(aws, WS) == (None, None)
        for ws in (None, WS_TWO):
            assert _copiers(aws, ws) == (avery, avery)
        assert workspace_job_row(aws).get(CLEARED) == 2
