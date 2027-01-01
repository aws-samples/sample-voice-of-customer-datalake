"""voc-retention: an erasure by email reaches a skill decision's typed note and the administrators' names and typed
reasons on the engineering settings', the setup guide's and the repository connections' rows (stream R3D; TENETS.md
D1, D5; jobs/retention/engineering_notes.py, after the knowledge packs' walk).

Stream R3A moved what an administrator types on a skill's decision to a note row of the scope's skill partition
(``NOTE#LOG#…``), and on a connection's change to a note row of the connections' partition (``NOTE#LOG#…``), beside the
log rows in their audit partitions that no role may change, so an erasure could redact them; no walk read them. End to
end in moto, the rows written as the stores write them:

- a note row's ``note``, a log row of before 8.00.00's ``comment`` or ``reason`` and an attestation's ``reason`` lose
  the erased address (``[removed]``, the words around it kept), counted in ``free_text_redacted``; every name that is
  the person's sub or username (a skill log's ``by``; the setup guide's and the settings rows' ``updated_by``, a role's
  model's ``by:<role>``, the Kiro key's ``stored_by``, the old history rows' ``by``; a connection's ``created_by``, its
  old audit rows' ``by`` and ``by_name``, an attestation's) becomes the erased marker, counted in
  ``engineering_actors_cleared``; another person's names, what decides anything (the hard cap, a model, a key, a
  connection's repository, an attestation's state), a version row and the audit rows are kept;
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
from shared.engineering_agents_partitions import connections_pk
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


def _setup(eng: Mapping[str, Any], scope: str, dana: str) -> None:
    """The administrators' rows naming Dana (username ``dana``, sub ``dana``) and Oscar: the setup guide's row and two
    history rows of before 8.00.00; the engineering settings' hard cap, roles' models, Kiro key and Fable rows and an old
    history row; the live connection's row, a change's note row and an audit row of before 8.00.00 in the connections'
    partition; and one CI attestation version."""
    setup = engineering_notes.setting_partition(scope, 'engineering_setup')
    settings = _hard_cap(scope)
    connections = f'CONNECTIONS#{scope}'
    ci = engineering_notes.attestations_partition(scope, LIVE)
    for row in ({'pk': setup, 'sk': 'config', 'revision': 2, 'updated_by': 'dana', 'steps': {'s1': 'Install'}},
                {'pk': setup, 'sk': f'LOG#{AT}#0001', 'by': 'dana', 'at': AT, 'revision': 1},
                {'pk': setup, 'sk': f'LOG#{AT}#0002', 'by': 'oscar', 'at': AT, 'revision': 2},
                {'pk': settings, 'sk': 'HARD_CAP', 'hard_cap': True, 'updated_at': AT, 'updated_by': 'dana'},
                {'pk': settings, 'sk': 'ROLE_MODELS', 'model:fixer': 'opus', 'at:fixer': AT, 'by:fixer': 'dana',
                 'model:coach': 'sonnet', 'by:coach': 'oscar'},
                {'pk': settings, 'sk': 'KIRO_KEY', 'set': True, 'last4': 'abcd', 'stored_by': 'dana'},
                {'pk': settings, 'sk': 'JUDGEMENT_FABLE', 'on': True, 'by': 'oscar', 'at': AT},
                {'pk': settings, 'sk': f'LOG#{AT}#0003', 'by': 'dana', 'at': AT, 'hard_cap': True},
                {'pk': connections, 'sk': f'CONNECTION#{LIVE}', 'repo': 'example-air/app', 'repository': 'example-air/app',
                 'version': 3, 'created_by': 'dana', 'updated_by': 'oscar'},
                {'pk': connections, 'sk': f'NOTE#LOG#{AT}#ab12', 'note': TYPED},
                {'pk': connections, 'sk': f'LOG#{AT}#cd34', 'connection_id': LIVE, 'action': 'updated', 'by': dana,
                 'by_name': 'dana', 'reason': TYPED},
                {'pk': ci, 'sk': 'V#000001', 'state': 'attested', 'repository': 'example-air/app', 'version': 1,
                 'by': dana, 'by_name': 'dana', 'reason': TYPED}):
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
    agents_partitions = (*engineering_notes.admin_partitions(scope), engineering_notes.attestations_partition(scope, LIVE))
    return {**{pk: _rows(eng, 'engineering', pk) for pk in engineering_partitions},
            **{pk: _rows(eng, 'agents', pk) for pk in agents_partitions}}


def _seeded(eng: Mapping[str, Any], *scopes: str) -> dict[str, dict[str, dict[str, dict[str, Any]]]]:
    """The two accounts, then ``_skills`` and ``_setup`` in each of ``scopes``: every row as written, by scope."""
    dana, oscar = dana_and_oscar(eng)
    for scope in scopes:
        _skills(eng, scope, dana, oscar)
        _setup(eng, scope, dana)
    return {scope: _everything(eng, scope) for scope in scopes}


def _expected(before: Mapping[str, Mapping[str, Mapping[str, Any]]], scope: str) -> dict[str, Any]:
    """``before`` with the walk's changes: the five typed texts without the address, Dana's twelve names the marker."""
    expected = {pk: {sk: dict(row) for sk, row in rows.items()} for pk, rows in before.items()}
    shared = engineering_notes.skill_partition(scope, '', 'fixer')
    coach = engineering_notes.skill_partition(scope, LIVE, 'coach')
    setup, settings, connections = engineering_notes.admin_partitions(scope)
    ci = engineering_notes.attestations_partition(scope, LIVE)
    expected[shared][f'NOTE#{ACCEPTED}']['note'] = CLEANED
    expected[coach][REJECTED] |= {'comment': CLEANED, 'by': ERASED}
    expected[setup]['config']['updated_by'] = ERASED
    expected[setup][f'LOG#{AT}#0001']['by'] = ERASED
    expected[settings]['HARD_CAP']['updated_by'] = ERASED
    expected[settings]['ROLE_MODELS']['by:fixer'] = ERASED
    expected[settings]['KIRO_KEY']['stored_by'] = ERASED
    expected[settings][f'LOG#{AT}#0003']['by'] = ERASED
    expected[connections][f'CONNECTION#{LIVE}']['created_by'] = ERASED
    expected[connections][f'NOTE#LOG#{AT}#ab12']['note'] = CLEANED
    expected[connections][f'LOG#{AT}#cd34'] |= {'by': ERASED, 'by_name': ERASED, 'reason': CLEANED}
    expected[ci]['V#000001'] |= {'by': ERASED, 'by_name': ERASED, 'reason': CLEANED}
    return expected


class TestTheDeploymentsErasure:
    def test_the_typed_notes_lose_the_address_and_the_names_are_the_marker(self, aws, engineering, worker_context):
        before = _seeded(engineering, 'default')['default']

        assert _erase(aws, worker_context)['status'] == 'completed'

        assert _everything(engineering, 'default') == _expected(before, 'default')
        assert (_job(aws)[FREE_TEXT], _job(aws)[CLEARED]) == (5, 12)

    def test_nothing_that_decides_anything_moves(self, aws, engineering, worker_context):
        # (the hard cap, a model, the key, the Fable switch, a connection's repository and version, an attestation's
        # state: the role's Deny lets it update the names and texts alone, and the walk asks for no more)
        before = _seeded(engineering, 'default')['default']

        _erase(aws, worker_context)

        after = _everything(engineering, 'default')
        # (the engineering settings' and the connections' partitions, named, not by their place in admin_partitions)
        settings, connections = engineering_notes.setting_partition('default', 'engineering'), connections_pk('default')
        ci = engineering_notes.attestations_partition('default', LIVE)
        kept = {(settings, 'HARD_CAP'): ('hard_cap',), (settings, 'ROLE_MODELS'): ('model:fixer', 'by:coach'),
                (settings, 'KIRO_KEY'): ('set', 'last4'), (settings, 'JUDGEMENT_FABLE'): ('on', 'by'),
                (connections, f'CONNECTION#{LIVE}'): ('repository', 'version', 'updated_by'),
                (ci, 'V#000001'): ('state', 'repository', 'version')}
        assert {(pk, sk): {field: after[pk][sk][field] for field in fields} for (pk, sk), fields in kept.items()} == {
            (pk, sk): {field: before[pk][sk][field] for field in fields} for (pk, sk), fields in kept.items()}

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
        skills, setup = _ts_partitions('skills'), erasure.admin_row_partitions()
        skill_attributes = set(_ts_list(source, 'SKILL_NOTE_ATTRIBUTES'))
        setup_attributes = {*_ts_list(source, 'ADMIN_ROW_ATTRIBUTES'), *engineering_notes.ROLE_MODEL_NAMES}

        clients = (engineering['client'], aws['aggregates'].meta.client)
        with ExitStack() as stack:
            sent = {table: [stack.enter_context(recorded(client, table)) for client in clients]
                    for table in (ENGINEERING_TABLE, AGENTS_TABLE)}
            _erase(aws, worker_context)

        def on(table: str, marker: str) -> list[tuple[str, dict[str, Any]]]:
            return [(op, request) for calls in sent[table] for op, request in calls if marker in str(request)]

        on_skills = on(ENGINEERING_TABLE, '#SKILL#')
        on_setup = [call for call in on(AGENTS_TABLE, '')
                    if any(marker in str(call[1]) for marker in ('SETTINGS#engineering', 'CONNECTIONS#'))
                    and named(call[1]) - {'pk', 'sk'}]   # (the knowledge packs' listing by keys is its own walk's)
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
        assert workspace_job_row(aws)[CLEARED] == 12


@pytest.mark.parametrize('carried', [
    None, {}, {**engineering_notes._scope_start(0), 'role': len(engineering_notes.SKILL_ROLES)},
    {**engineering_notes._scope_start(0), 'scope': 5}, {**engineering_notes._scope_start(0), 'connections': ['Bad!']},
    {**engineering_notes._scope_start(0), 'admin': 'yes'}, {**engineering_notes._scope_start(0), 'admin': 4},
    {**engineering_notes._scope_start(0), 'role': engineering_notes.CI_ROLE},   # (the shared skill has no attestations)
])
def test_a_carried_part_of_the_wrong_shape_fails_the_job(carried):
    with pytest.raises(ValueError, match='engineering notes walk'):
        engineering_notes._checked(carried, 1)


def test_the_walk_s_lists_are_the_grants_and_the_stores():
    """The retention bundle holds no skills or connectors module: the roles, partitions and fields the walk names are
    the stores', and the attributes it reads and writes the policy's."""
    source = NOTES_POLICY.read_text(encoding='utf-8')
    assert _ts_list(source, 'SKILL_NOTE_ATTRIBUTES') == ['pk', 'sk', *engineering_notes.SKILL_FIELDS]
    assert _ts_list(source, 'ADMIN_ROW_ATTRIBUTES') == ['pk', 'sk', *engineering_notes.ADMIN_NAME_FIELDS,
                                                         *engineering_notes.ADMIN_TEXT_FIELDS]
    assert '...AGENT_ROLES.map((role) => `by:${role}`)];' in source
    assert tuple(f'by:{role}' for role in sorted(AGENT_ROLES)) == engineering_notes.ROLE_MODEL_NAMES
    assert engineering_notes.attestations_partition(WS, LIVE) == f'CONNECTIONS#{WS}#CI#{LIVE}'
    assert engineering_notes.admin_partitions(WS)[2] == connections_pk(WS)
    assert tuple(sorted(AGENT_ROLES)) == engineering_notes.SKILL_ROLES
    assert engineering_notes.SHARED_SKILL == skills_store.SHARED
    assert skills_store.NOTE_PREFIX == 'NOTE#'
    assert engineering_notes.skill_partition('default', LIVE, 'coach') == skills_store._pk('default', LIVE, 'coach')
    assert _ts_partitions('skills') == [f'{engineering_notes.skill_partition(scope, "", "")[:-1]}*'
                                        for scope in erasure.ERASURE_GRANT_SCOPES]
    for which in ('engineering_setup', 'engineering'):
        assert engineering_notes.setting_partition('default', which) == setting_partition(which, None)
        assert engineering_notes.setting_partition(WS, which) == setting_partition(which, WorkspaceScope(WS))
