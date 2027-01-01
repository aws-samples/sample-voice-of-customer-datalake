"""voc-retention: an erasure by email reaches a skill decision's typed note and the setup guide's names of before
8.00.00 (stream R3D; TENETS.md D1, D5; jobs/retention/engineering_notes.py, after the knowledge packs' walk).

Stream R3A moved what an administrator types on a skill's decision to a note row of the scope's skill partition
(``NOTE#LOG#…``), beside the log row in its audit partition that no role may change, so an erasure could redact it;
no walk read it. End to end in moto, the rows written as engineering/skills/store.py and the setup guide's route write
them:

- a note row's ``note`` and a log row of before 8.00.00's ``comment`` lose the erased address (``[removed]``, the
  words around it kept), counted in ``free_text_redacted``; an old log row's ``by`` that is the person's sub, and the
  setup guide's ``updated_by`` and old history rows' ``by`` that are their username, become the erased marker,
  counted in ``engineering_actors_cleared``; another person's rows, a version row and the audit rows are kept;
- the connections' note rows and the hard cap's old history are left as they are: every role but the Agents API is
  denied writing their partitions (the documented limit);
- a rerun changes nothing; a workspace's own erasure reaches its own scope and never the deployment's (D8);
- every call falls under the grants (lib/stacks/retention-engineering-knowledge.ts), whose lists are the module's.
"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import ExitStack
from typing import Any, Final

import pytest

from engineering.connectors.identity import AGENT_ROLES
from engineering.skills import store as skills_store
from jobs.retention import engineering_notes, handler
from jobs.retention.test import test_engineering_erasure as erasure
from jobs.retention.test.people_records_support import matches, named, partition_of, recorded
from jobs.retention.test.test_engineering_actor_erasure import CLEARED, ERASED, dana_and_oscar
from jobs.retention.test.test_engineering_erasure import (
    ADDRESS,
    AGENTS_TABLE,
    ENGINEERING_TABLE,
    RETENTION_WORKER,
    SECOND_JOB,
    _erase,
    _ts_list,
    _ts_partitions,
)
from jobs.retention.test.test_named_workspace_erasure import _job as workspace_job
from jobs.retention.test.test_named_workspace_erasure import _job_row as workspace_job_row
from jobs.retention.test.test_project_erasure import _list_workspace
from jobs.retention.test.test_radar_people_fields import _job
from jobs.retention.test.test_workspace_erasure import WS
from shared.engineering_settings_rows import setting_partition
from shared.ws_repo import WorkspaceScope

engineering = erasure.engineering   # (voc-engineering, voc-agents and the user pool: the fixture)

NOTES_POLICY: Final = RETENTION_WORKER.with_name('retention-engineering-knowledge.ts')
FREE_TEXT: Final = 'free_text_redacted'
LIVE: Final = 'c-live'
AT: Final = '2026-11-21T09:00:00+00:00'
TYPED: Final = f'Accepted after a call with {ADDRESS.upper()}: fewer retries.'
CLEANED: Final = 'Accepted after a call with [removed]: fewer retries.'
ACCEPTED, REJECTED, OLD_KEPT = 'LOG#000001#accepted', 'LOG#000002#rejected', 'LOG#000003#accepted'


def _skills(eng: Mapping[str, Any], scope: str, dana: str, oscar: str) -> None:
    """In ``scope``, the connection ``LIVE`` listed; the fixer's shared skill: Dana's acceptance of version 1 with her
    note (the log row in the audit partition, the note row beside the version as store.py ``_log`` writes them since
    stream R3A); the live connection's coach skill: a rejection of before 8.00.00 by Dana, its comment inline, and
    Oscar's acceptance with his own comment. A version row names Dana too (its proposer), outside the walk's range."""
    eng['agents'].put_item(Item={'pk': f'CONNECTIONS#{scope}', 'sk': f'CONNECTION#{LIVE}', 'repo': 'example-air/app'})
    shared = engineering_notes.skill_partition(scope, engineering_notes.SHARED_SKILL, 'fixer')
    for row in ({'pk': shared, 'sk': 'HEAD', 'versions': 1, 'current_version': 1},
                {'pk': shared, 'sk': 'VER#000001', 'status': 'accepted', 'by': dana, 'why': f'Asked by {ADDRESS}'},
                {'pk': shared, 'sk': f'NOTE#{ACCEPTED}', 'note': TYPED},
                {'pk': f'WS#{scope}#AUDIT#engineering#skill##fixer', 'sk': ACCEPTED, 'by': dana, 'at': AT,
                 'note_sk': f'NOTE#{ACCEPTED}'}):
        eng['engineering'].put_item(Item=row)
    coach = engineering_notes.skill_partition(scope, LIVE, 'coach')
    for row in ({'pk': coach, 'sk': REJECTED, 'by': dana, 'at': AT, 'event': 'rejected', 'comment': TYPED},
                {'pk': coach, 'sk': OLD_KEPT, 'by': oscar, 'at': AT, 'event': 'accepted', 'comment': 'Looks right'}):
        eng['engineering'].put_item(Item=row)


def _setup(eng: Mapping[str, Any], scope: str) -> None:
    """The setup guide's row and two history rows of before 8.00.00 (by username: Dana's and Oscar's), and, beyond the
    walk's reach, the hard cap's old history row and a connection's note row, each naming Dana."""
    setup = engineering_notes.setup_partition(scope)
    for row in ({'pk': setup, 'sk': 'config', 'revision': 2, 'updated_by': 'dana', 'steps': {'s1': 'Install'}},
                {'pk': setup, 'sk': f'LOG#{AT}#0001', 'by': 'dana', 'at': AT, 'revision': 1},
                {'pk': setup, 'sk': f'LOG#{AT}#0002', 'by': 'oscar', 'at': AT, 'revision': 2},
                {'pk': _hard_cap(scope), 'sk': f'LOG#{AT}#0003', 'by': 'dana', 'at': AT},
                {'pk': f'CONNECTIONS#{scope}', 'sk': f'NOTE#LOG#{AT}#ab12', 'note': TYPED}):
        eng['agents'].put_item(Item=row)


def _hard_cap(scope: str) -> str:
    return setting_partition('engineering', None if scope == 'default' else WorkspaceScope(scope))


def _rows(eng: Mapping[str, Any], table: str, pk: str) -> dict[str, dict[str, Any]]:
    found = eng[table].query(KeyConditionExpression='pk = :pk', ExpressionAttributeValues={':pk': pk})['Items']
    return {str(row['sk']): row for row in found}


def _everything(eng: Mapping[str, Any], scope: str) -> dict[str, dict[str, dict[str, Any]]]:
    """Every row ``_skills`` and ``_setup`` write, by partition then sort key."""
    engineering_partitions = (engineering_notes.skill_partition(scope, '', 'fixer'),
                              engineering_notes.skill_partition(scope, LIVE, 'coach'),
                              f'WS#{scope}#AUDIT#engineering#skill##fixer')
    agents_partitions = (engineering_notes.setup_partition(scope), _hard_cap(scope), f'CONNECTIONS#{scope}')
    return {**{pk: _rows(eng, 'engineering', pk) for pk in engineering_partitions},
            **{pk: _rows(eng, 'agents', pk) for pk in agents_partitions}}


def _seeded(eng: Mapping[str, Any], *scopes: str) -> dict[str, dict[str, dict[str, dict[str, Any]]]]:
    """The two accounts, then ``_skills`` and ``_setup`` in each of ``scopes``: every row as written, by scope."""
    dana, oscar = dana_and_oscar(eng)
    for scope in scopes:
        _skills(eng, scope, dana, oscar)
        _setup(eng, scope)
    return {scope: _everything(eng, scope) for scope in scopes}


def _expected(before: Mapping[str, Mapping[str, Mapping[str, Any]]], scope: str) -> dict[str, Any]:
    """``before`` with the walk's changes: the two typed texts without the address, Dana's three names the marker."""
    expected = {pk: {sk: dict(row) for sk, row in rows.items()} for pk, rows in before.items()}
    shared = engineering_notes.skill_partition(scope, '', 'fixer')
    coach = engineering_notes.skill_partition(scope, LIVE, 'coach')
    setup = engineering_notes.setup_partition(scope)
    expected[shared][f'NOTE#{ACCEPTED}']['note'] = CLEANED
    expected[coach][REJECTED] |= {'comment': CLEANED, 'by': ERASED}
    expected[setup]['config']['updated_by'] = ERASED
    expected[setup][f'LOG#{AT}#0001']['by'] = ERASED
    return expected


class TestTheDeploymentsErasure:
    def test_the_typed_notes_lose_the_address_and_the_names_are_the_marker(self, aws, engineering, worker_context):
        before = _seeded(engineering, 'default')['default']

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _everything(engineering, 'default') == _expected(before, 'default')
        assert (_job(aws)[FREE_TEXT], _job(aws)[CLEARED]) == (2, 3)

    def test_the_connections_notes_and_the_hard_caps_history_are_left_as_written(self, aws, engineering,
                                                                                 worker_context):
        # (the documented limit: their partitions are denied to every writer but the Agents API)
        before = _seeded(engineering, 'default')['default']

        _erase(aws, worker_context)

        after = _everything(engineering, 'default')
        for pk in (_hard_cap('default'), 'CONNECTIONS#default'):
            assert after[pk] == before[pk]

    def test_a_rerun_changes_nothing(self, aws, engineering, worker_context):
        _seeded(engineering, 'default')
        _erase(aws, worker_context)
        once = _everything(engineering, 'default')

        _erase(aws, worker_context, job_id=SECOND_JOB)

        assert _everything(engineering, 'default') == once
        assert (_job(aws, SECOND_JOB).get(FREE_TEXT, 0), _job(aws, SECOND_JOB).get(CLEARED, 0)) == (0, 0)

    def test_every_call_is_one_its_grants_allow(self, aws, engineering, worker_context):
        _seeded(engineering, 'default')
        source = NOTES_POLICY.read_text(encoding='utf-8')
        skills, setup = _ts_partitions('skills'), erasure.setup_guide_partitions()
        skill_attributes = set(_ts_list(source, 'SKILL_NOTE_ATTRIBUTES'))
        setup_attributes = set(_ts_list(source, 'SETUP_GUIDE_ATTRIBUTES'))

        clients = (engineering['client'], aws['aggregates'].meta.client)
        with ExitStack() as stack:
            sent = {table: [stack.enter_context(recorded(client, table)) for client in clients]
                    for table in (ENGINEERING_TABLE, AGENTS_TABLE)}
            _erase(aws, worker_context)

        def on(table: str, marker: str) -> list[tuple[str, dict[str, Any]]]:
            return [(op, request) for calls in sent[table] for op, request in calls if marker in str(request)]

        on_skills, on_setup = on(ENGINEERING_TABLE, '#SKILL#'), on(AGENTS_TABLE, 'SETTINGS#engineering')
        assert {op for op, _ in on_skills} == {op for op, _ in on_setup} == {'Query', 'UpdateItem'}
        for (op, request), (partitions, attributes) in [*((call, (skills, skill_attributes)) for call in on_skills),
                                                        *((call, (setup, setup_attributes)) for call in on_setup)]:
            assert matches(partition_of(request), partitions), request
            assert named(request) <= attributes, named(request)
            assert request.get('ReturnValues', 'NONE') == 'NONE'
            assert op == 'UpdateItem' or request['Select'] == 'SPECIFIC_ATTRIBUTES'


class TestAWorkspacesOwnErasure:
    def test_it_reaches_its_own_notes_and_never_the_deployment_s(self, aws, engineering, worker_context):
        before = _seeded(engineering, WS, 'default')
        _list_workspace(aws, WS, 'Acme')

        assert handler.handle_event(workspace_job(aws, 'email', ADDRESS), worker_context)['status'] == 'completed'

        assert _everything(engineering, WS) == _expected(before[WS], WS)
        assert _everything(engineering, 'default') == before['default']
        assert workspace_job_row(aws)[CLEARED] == 3


@pytest.mark.parametrize('carried', [
    None, {}, {**engineering_notes._scope_start(0), 'role': len(engineering_notes.SKILL_ROLES)},
    {**engineering_notes._scope_start(0), 'scope': 5}, {**engineering_notes._scope_start(0), 'connections': ['Bad!']},
    {**engineering_notes._scope_start(0), 'setup': 'yes'},
])
def test_a_carried_part_of_the_wrong_shape_fails_the_job(carried):
    with pytest.raises(ValueError, match='engineering notes walk'):
        engineering_notes._checked(carried, 1)


def test_the_walk_s_lists_are_the_grants_and_the_stores():
    """The retention bundle holds no skills or connectors module: the roles, partitions and fields the walk names are
    the stores', and the attributes it reads and writes the policy's."""
    source = NOTES_POLICY.read_text(encoding='utf-8')
    assert _ts_list(source, 'SKILL_NOTE_ATTRIBUTES') == ['pk', 'sk', *engineering_notes.SKILL_FIELDS]
    assert _ts_list(source, 'SETUP_GUIDE_ATTRIBUTES') == ['pk', 'sk', *engineering_notes.SETUP_FIELDS]
    assert tuple(sorted(AGENT_ROLES)) == engineering_notes.SKILL_ROLES
    assert engineering_notes.SHARED_SKILL == skills_store.SHARED
    assert skills_store.NOTE_PREFIX == 'NOTE#'
    assert engineering_notes.skill_partition('default', LIVE, 'coach') == skills_store._pk('default', LIVE, 'coach')
    assert _ts_partitions('skills') == [f'{engineering_notes.skill_partition(scope, "", "")[:-1]}*'
                                        for scope in erasure.ERASURE_GRANT_SCOPES]
    assert engineering_notes.setup_partition('default') == setting_partition('engineering_setup', None)
    assert engineering_notes.setup_partition(WS) == setting_partition('engineering_setup', WorkspaceScope(WS))
