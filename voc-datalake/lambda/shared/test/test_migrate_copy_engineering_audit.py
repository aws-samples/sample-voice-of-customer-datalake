"""``scripts/workspaces/migrate_copy.py engineering-audit``: the deployment's engineering audit trails copied into
default (8.00.00, stream A3).

The deployment's engineering audit (``AUDIT#engineering``), its repository connections' audit
(``AUDIT#engineering#connections``) and its engineering settings' history (``AUDIT#engineering#settings#<which>``) are
audit partitions of voc-agents, kept where they are for good. The connections' audit rows written before they had a
partition of their own move with ``CONNECTIONS#default`` (the ``engineering-agents`` step), so without this step
default's export would hold those and lack the rows written since. The step copies each row, put only if new, under
default's prefix as it is (``WS#{d}#AUDIT#engineering…``, the keys default's export reads); the originals stay. Since
stream A4 it also copies the settings' history written before 8.00.00 in the setting's own partition
(``SETTINGS#engineering`` / ``LOG#…``) into default's history partition, where default's export reads it (the
deployment's other settings rows stay where they are). Against moto; the script is loaded by path."""
from __future__ import annotations

import pytest

from jobs.workspace_export.engineering_agents import own_partitions
from shared.engineering_agents_partitions import connections_audit_pk
from shared.engineering_settings_rows import history_partition
from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import (
    copies_of,
    counted_then_redone,
    rows_by_key,
    step_runner,
    table_deployment,
    with_people,
)
from shared.ws_repo import WorkspaceScope

HOLDER = 'migration-m2-ea1234'
AGENTS = 'voc-agents'
STEP = 'engineering-audit'
FAMILY = 'engineering_audit'
AT = '2026-12-01T09:00:00+00:00'
#: The deployment's audit rows, as their writers put them (the sort keys their writers build).
AUDIT = [{'pk': 'AUDIT#engineering', 'sk': f'{AT}#a1b2#done', 'kind': 'skill.promote', 'actor': 'sub-1'},
         {'pk': 'AUDIT#engineering#connections', 'sk': f'LOG#{AT}#c3d4', 'action': 'connection_saved', 'by': 'sub-1'},
         {'pk': history_partition('engineering', None), 'sk': f'LOG#{AT}#e5f6', 'hard_cap': True, 'by': 'admin'},
         {'pk': history_partition('engineering_setup', None), 'sk': f'LOG#{AT}#a7b8', 'revision': 1, 'by': 'admin'}]
#: (Stream A4) The settings' history written before 8.00.00, in the setting's own partition (the sort keys
#: engineering_settings_rows.py ``history_put`` builds), and where default's copy of each goes.
OLD_HISTORY = [{'pk': 'SETTINGS#engineering', 'sk': f'LOG#{AT}#0a1b', 'hard_cap': True, 'by': 'admin'},
               {'pk': 'SETTINGS#engineering', 'sk': f'LOG#{AT}#2c3d', 'role': 'fixer', 'by': 'admin'}]
OLD_HISTORY_TO = 'engineering'
#: (R3A) The pool's accounts as the step resolves a recorded name: ``admin``'s username to its sub, a sub to itself.
PEOPLE = {'admin': 'sub-admin', 'sub-1': 'sub-1'}
#: Where each copied row names who: the rows' person attribute (migration_audit_people.py ``PERSON_FIELD``).
WHO = {'AUDIT#engineering': 'actor'}
#: Rows of voc-agents the step leaves alone: no engineering audit trail (the settings' own rows included, other steps').
LEFT = [{'pk': 'AUDIT#delete', 'sk': f'{AT}#x', 'what': 'agent'},
        {'pk': 'SETTINGS#engineering', 'sk': 'HARD_CAP', 'monthly_usd': 50},
        {'pk': 'SETTINGS#engineering', 'sk': 'KIRO_KEY', 'state': 'set'}]

_run = step_runner(STEP, HOLDER)


@pytest.fixture(scope='module')
def script():
    from shared.test.migrate_scripts import migrate_copy_script

    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    for found in table_deployment(script, AGENTS, [*AUDIT, *OLD_HISTORY, *LEFT]):
        yield with_people(found, PEOPLE)


def test_the_step_is_registered_and_m1_places_the_engineering_audit_trails_as_moving(script):
    families = script.m1.families
    assert script.COPY_STEPS[STEP] == (AGENTS, (FAMILY, 'agent_audit'))   # (stream A4: the agents' pause history)
    for row in (*AUDIT, *OLD_HISTORY):
        form = families.classify(AGENTS, row['pk'], row['sk'])
        assert (form.family, form.kind, form.personal) == (FAMILY, families.MOVES, True)
    for row in LEFT:
        assert families.classify(AGENTS, row['pk'], row['sk']).family != FAMILY
    assert (AGENTS, FAMILY) in families.STEPPED
    assert script.GONE_POLICY[FAMILY] == script.GONE_STOP


def test_the_rows_land_in_defaults_audit_partitions_as_they_are_and_the_deployments_stay(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report['outcome'], report['families'][FAMILY]['copied']) == ('ready', 'copied', 6)
    copies = copies_of(deployment, deployment.tables[AGENTS])
    moved_to = {row['pk']: f'WS#{deployment.ws}#{row["pk"]}' for row in AUDIT}
    moved_to['SETTINGS#engineering'] = history_partition(OLD_HISTORY_TO, WorkspaceScope(deployment.ws))
    assert set(copies) == {(moved_to[row['pk']], row['sk']) for row in (*AUDIT, *OLD_HISTORY)}
    for row in (*AUDIT, *OLD_HISTORY):
        copied = copies[(moved_to[row['pk']], row['sk'])]
        # (R3A) who, by their sub alone: a guarded audit partition never holds a username
        who = WHO.get(row['pk'], 'by')
        assert {name: value for name, value in copied.items() if name in row and name != 'pk'} == {
            **{name: value for name, value in row.items() if name != 'pk'}, who: PEOPLE[row[who]]}
        assert MIGRATED_AT in copied
    rows = rows_by_key(deployment.tables[AGENTS])
    for row in (*AUDIT, *OLD_HISTORY, *LEFT):   # (the deployment's rows, every one, unchanged)
        assert rows[(row['pk'], row['sk'])] == row


def test_the_settings_history_from_before_the_release_lands_where_defaults_export_reads_it(script, deployment):
    """(Stream A4) The rows a save wrote in ``SETTINGS#engineering`` before the history had a partition of its own are
    in default's history partition, beside the rows written since, and default's export reads both there (its
    ``ENGINEERING#engineering`` entry's last kind, ``_AUDIT_HISTORY``)."""
    _run(script, deployment.store)
    scope = WorkspaceScope(deployment.ws)
    history = {sk for pk, sk in copies_of(deployment, deployment.tables[AGENTS])
               if pk == history_partition(OLD_HISTORY_TO, scope)}
    assert history == {row['sk'] for row in OLD_HISTORY} | {AUDIT[2]['sk']}
    assert not any(pk.endswith('#SETTINGS#engineering') for pk, _sk in copies_of(deployment, deployment.tables[AGENTS]))


def test_the_copies_are_at_the_keys_defaults_export_reads(script, deployment):
    """The point of the step: the connections' audit and the settings' history at default's own audit partitions."""
    _run(script, deployment.store)
    copied = {pk for pk, _sk in copies_of(deployment, deployment.tables[AGENTS])}
    scope = WorkspaceScope(deployment.ws)
    assert connections_audit_pk(deployment.ws) in copied
    assert connections_audit_pk(deployment.ws) in own_partitions(deployment.ws)
    assert {history_partition(which, scope) for which in ('engineering', 'engineering_setup')} <= copied


def test_a_dry_run_counts_the_rows_and_a_rerun_writes_nothing_twice(script, deployment):
    families = counted_then_redone(script, deployment, AGENTS, STEP, HOLDER, FAMILY, 6)
    assert families[FAMILY]['copied'] == 0


def test_a_deployment_with_no_engineering_audit_copies_nothing(script):
    for empty in table_deployment(script, AGENTS, LEFT):
        report = _run(script, empty.store)
        assert (report['status'], report['outcome']) == ('ready', 'copied')
        assert copies_of(empty, empty.tables[AGENTS]) == {}


def test_a_copy_names_nobody_it_cannot_resolve_and_never_a_name(script):
    """(8.00.00, stream R3A) A recorded username no account has (deleted since) or a label is left off the copy, and
    a row's ``by_name`` or ``username`` is never copied: default's audit partitions are guarded, so no erasure could
    take them out there; the deployment's originals stay as they are."""
    rows = [{'pk': 'SETTINGS#engineering', 'sk': f'LOG#{AT}#9f9f', 'hard_cap': False, 'by': 'gone@example.com'},
            {'pk': 'AUDIT#engineering', 'sk': f'{AT}#b2c3#done', 'kind': 'kiro_key.store', 'actor': 'admin',
             'username': 'admin'},
            {'pk': 'AUDIT#engineering#connections', 'sk': f'LOG#{AT}#d4e5', 'action': 'connection_saved',
             'by': 'sub-1', 'by_name': 'Ada Admin'}]
    for found in table_deployment(script, AGENTS, rows):
        empty = with_people(found, PEOPLE)
        assert _run(script, empty.store)['families'][FAMILY]['copied'] == 3
        copies = copies_of(empty, empty.tables[AGENTS])
        by_sk = {sk: row for (_pk, sk), row in copies.items()}
        assert ('by' in by_sk[rows[0]['sk']], by_sk[rows[1]['sk']]['actor'], by_sk[rows[2]['sk']]['by']) == (
            False, 'sub-admin', 'sub-1')
        assert not {'username', 'by_name'} & {name for row in copies.values() for name in row}
        kept = rows_by_key(empty.tables[AGENTS])
        assert [kept[(row['pk'], row['sk'])] for row in rows] == rows


def test_an_unwired_store_copies_no_person(script) -> None:
    people = script.audit_people

    copied = people.audit_item({'pk': 'WS#d#AUDIT#engineering', 'sk': 'x', 'actor': 'admin',
                                'migrated_from': {'pk': 'AUDIT#engineering', 'sk': 'x'}}, person_sub=lambda _name: None)
    assert 'actor' not in copied
    other = {'pk': 'WS#d#AUDIT#agent#a', 'sk': 'y', 'by': 'sub-1', 'migrated_from': {'pk': 'AUDIT#agent#a', 'sk': 'y'}}
    assert people.audit_item(dict(other), person_sub=lambda _name: None) == other   # (not this rule's partition)


def test_the_pool_is_asked_by_sub_then_by_username_and_never_with_a_quote(script) -> None:
    people = script.audit_people

    asked: list[str] = []

    class Pool:
        def list_users(self, **kwargs):
            asked.append(kwargs['Filter'])
            if kwargs['Filter'] == 'username = "admin"':
                return {'Users': [{'Attributes': [{'Name': 'sub', 'Value': 'sub-admin'}]}]}
            return {'Users': []}

    lookup = people.cached_lookup(people.cognito_person_sub(Pool(), 'pool'))
    assert (lookup('admin'), lookup('admin'), lookup('x" or "1'), lookup('nobody')) == ('sub-admin', 'sub-admin', None,
                                                                                         None)
    assert asked == ['sub = "admin"', 'username = "admin"', 'sub = "nobody"', 'username = "nobody"']
