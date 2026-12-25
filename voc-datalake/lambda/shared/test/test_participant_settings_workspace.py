"""The participants' engagement settings and the boards' audience in a workspace (7.448.00, working; the Mac's 19:43
blocker families, 2 of 3): their workspace form (shared/participants_settings.py ``settings_key``,
``board_audience_key``), a person added in a workspace judged by its own settings (shared/participants_store.py
``upsert_person``, participants_intake.py ``collect_people``), M2's ``participant-settings`` step copying the
deployment's engagement row into default's form (the boards' audience is rebuilt there, never copied), and default's
delete reading the partition by its keys alone (the role's Query there requires it)."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, cast

import pytest
from moto import mock_aws

from shared.participants_intake import collect_people
from shared.participants_settings import (
    BOARD_AUDIENCE_KEY,
    SETTINGS_KEY,
    board_audience_key,
    load_settings,
    settings_key,
)
from shared.participants_store import REASON_EXTERNAL, upsert_person
from shared.scoped_keys import scoped_pk
from shared.test.migrate_scripts import copies_of, copy_deployment, migrate_copy_script, rows_by_key, run_copy_step
from shared.test.moto_tables import create_pk_sk_table
from shared.ws_repo import WorkspaceScope

A = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8')
B = WorkspaceScope('ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9')
#: A workspace's own settings: only its company's addresses may be added.
CLOSED = {'company_domains': ['example.com'], 'allow_external_people': False}
#: The settings a caller passes (the deployment's, as the routes load them): anyone may be added.
OPEN = {'company_domains': [], 'allow_external_people': True}


def _pk_sk(key: Mapping[str, str]) -> tuple[str, str]:
    return key['pk'], key['sk']


@pytest.fixture
def table():
    with mock_aws():
        yield create_pk_sk_table('voc-participants')


# ---- the form ----

def test_the_settings_and_the_audience_are_the_participants_prefixed_settings_partition():
    """The participants' own prefix (shared/scoped_keys.py ``scoped_pk``), built without importing it: the trigger
    bundle ships this module alone."""
    assert settings_key(workspace=A) == {'pk': scoped_pk(A, 'SETTINGS'), 'sk': 'engagement'} == {
        'pk': f'WS#{A.ws}#SETTINGS', 'sk': 'engagement'}
    assert board_audience_key(workspace=A) == {'pk': f'WS#{A.ws}#SETTINGS', 'sk': 'board_audience'}
    assert (settings_key(workspace=None), board_audience_key(workspace=None)) == (SETTINGS_KEY, BOARD_AUDIENCE_KEY)


def test_a_workspaces_settings_are_its_own_row_and_its_defaults_while_it_has_none(table):
    table.put_item(Item={**SETTINGS_KEY, 'company_domains': ['deployment.example'], 'daily_send_cap': 40})
    table.put_item(Item={**settings_key(workspace=A), 'company_domains': ['example.com'], 'daily_send_cap': 90})

    assert (load_settings(table, workspace=A)['company_domains'], load_settings(table, workspace=A)['daily_send_cap']) == (
        ['example.com'], 90)
    assert load_settings(table, workspace=None)['company_domains'] == ['deployment.example']   # the deployment's, untouched
    assert load_settings(table, workspace=B)['company_domains'] == []           # B saved none: the defaults


# ---- who may be added ----

def closed_to_outsiders_in_a(table: Any, passed: dict[str, Any]) -> None:
    """Workspace A's own settings admit its company's addresses only: a new outside person is refused there, whatever
    settings the caller ``passed``."""
    table.put_item(Item={**settings_key(workspace=A), **CLOSED})
    with pytest.raises(ValueError, match=REASON_EXTERNAL):
        upsert_person(table, passed, {'email': 'pat@elsewhere.test'}, origin='manual', created_by='sub-ada', workspace=A)


def test_a_new_person_in_a_workspace_is_judged_by_its_own_settings_not_the_ones_passed(table):
    """The workspace's settings refuse an external address even when the caller passes the deployment's open ones;
    its company's address is added."""
    closed_to_outsiders_in_a(table, OPEN)
    person_id, created = upsert_person(table, OPEN, {'email': 'kim@example.com'}, origin='manual',
                                       created_by='sub-ada', workspace=A)
    assert created
    assert person_id


def test_a_workspace_with_no_settings_adds_as_the_defaults_say(table):
    _, created = upsert_person(table, {**CLOSED}, {'email': 'pat@elsewhere.test'}, origin='manual',
                               created_by='sub-ada', workspace=B)
    assert created   # B's defaults allow external people; the closed settings passed in do not decide for B


@pytest.mark.parametrize('reader', [True, False], ids=['admin', 'probe'])
def test_an_intake_in_a_workspace_is_judged_by_its_settings_alone(table, reader):
    """``collect_people`` reads the workspace's settings once and judges every new entry by them, its email probes'
    pre-check (``reader`` False) too: never the deployment's ``settings`` passed in."""
    table.put_item(Item={**settings_key(workspace=A), **CLOSED})
    intake = collect_people(table, OPEN, {'people': [{'email': 'pat@elsewhere.test'}, {'email': 'kim@example.com'}]},
                            created_by='sub-ada', workspace=A, reader=reader)

    assert (intake.created, [entry['reason'] for entry in intake.rejected]) == (1, [REASON_EXTERNAL])


def test_a_probe_in_a_workspace_learns_nothing_of_a_known_external_address(table):
    """The email probes (``reader`` False) are refused before the address is looked up when the workspace's settings
    would refuse it, so the answer never tells whether it is known: an external person the workspace already holds
    is rejected like a new one, never returned (the deployment's open settings passed in do not decide)."""
    from shared.participants_store import create_person

    create_person(table, email='pat@elsewhere.test', email_lc='pat@elsewhere.test', fields={}, origin='manual',
                  created_by='sub-ada', workspace=A)
    table.put_item(Item={**settings_key(workspace=A), **CLOSED})
    intake = collect_people(table, OPEN, {'people': [{'email': 'pat@elsewhere.test'}]}, created_by='sub-probe',
                            workspace=A, reader=False)

    assert (intake.person_ids, [entry['reason'] for entry in intake.rejected]) == ([], [REASON_EXTERNAL])


def test_the_deployment_is_still_judged_by_the_settings_passed(table):
    table.put_item(Item={**settings_key(workspace=A), 'allow_external_people': True})   # a workspace's: never the deployment's
    with pytest.raises(ValueError, match=REASON_EXTERNAL):
        upsert_person(table, CLOSED, {'email': 'pat@elsewhere.test'}, origin='manual', created_by='sub-ada',
                      workspace=None)


# ---- M2's participant-settings step ----

HOLDER = 'migration-m2-ps1234'
ENGAGEMENT = {**SETTINGS_KEY, 'company_domains': ['example.com'], 'allow_external_people': False,
              'daily_send_cap': 120, 'sender_name': 'Research team', 'updated_by': 'sub-admin'}
AUDIENCE = {**BOARD_AUDIENCE_KEY, 'company': True, 'anyone': False, 'domains': ['partner.example'],
            'emails': ['pat@elsewhere.test']}
#: Another family of the same table (the participants' own step): never this one's.
PERSON = {'pk': 'PERSON#per_0123456789abcdef', 'sk': 'META', 'email': 'kim@example.com'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """The deployment's engagement row and audience beside one person, in voc-participants (``participants``)."""
    seeded = {'voc-participants': [ENGAGEMENT, AUDIENCE, PERSON]}
    for found in copy_deployment(script, (), tables=seeded):
        found.participants = found.tables['voc-participants']
        yield found


def test_the_step_is_the_families_own(script):
    assert script.COPY_STEPS['participant-settings'] == ('voc-participants', ('participant_settings',))
    assert ('voc-participants', 'participant_settings') in script.m1.families.STEPPED


def test_a_dry_run_counts_the_engagement_row_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.participants)
    report = run_copy_step(script, 'participant-settings', deployment.store, HOLDER, apply=False)

    assert (report['status'], report['outcome'], report['families']) == (
        'ready', 'would_copy', {'participant_settings': 1})
    assert rows_by_key(deployment.participants) == before


def test_the_engagement_row_lands_on_defaults_form_whole_and_the_audience_is_not_copied(script, deployment):
    """The key default's store reads (``settings_key``), every field as it was; the boards' audience, derived from
    the boards and listing addresses, is never copied (``rebuilt``: the boards' slice writes default's from its own
    boards), so no stale copy keeps an address an erasure removed from the boards."""
    report = run_copy_step(script, 'participant-settings', deployment.store, HOLDER)
    scope = WorkspaceScope(deployment.ws)
    copies = copies_of(deployment, deployment.participants)

    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert set(copies) == {_pk_sk(settings_key(workspace=scope))}
    engagement = copies[_pk_sk(settings_key(workspace=scope))]
    assert (engagement['company_domains'], engagement['sender_name'], engagement['migrated_from']) == (
        ['example.com'], 'Research team', {'pk': 'SETTINGS', 'sk': 'engagement'})


def test_default_judges_a_new_person_by_the_copied_settings(script, deployment):
    run_copy_step(script, 'participant-settings', deployment.store, HOLDER)
    scope = WorkspaceScope(deployment.ws)

    assert load_settings(deployment.participants, workspace=scope)['company_domains'] == ['example.com']
    with pytest.raises(ValueError, match=REASON_EXTERNAL):
        upsert_person(deployment.participants, OPEN, {'email': 'pat@elsewhere.test'}, origin='manual',
                      created_by='sub-ada', workspace=scope)


def test_the_people_and_the_deployments_rows_stay(script, deployment):
    run_copy_step(script, 'participant-settings', deployment.store, HOLDER)
    rows = rows_by_key(deployment.participants)

    assert (f'WS#{deployment.ws}#PERSON#per_0123456789abcdef', 'META') not in rows   # the participants step's
    assert all((row['pk'], row['sk']) in rows for row in (ENGAGEMENT, AUDIENCE, PERSON))   # nothing deleted


# ---- default's delete reads the partition by its keys alone ----

def test_the_delete_sweeps_and_verifies_the_partition_by_its_keys_alone():
    """The delete role's Query on voc-participants requires ``Select`` ``SPECIFIC_ATTRIBUTES`` with the key
    attributes named (lib/stacks/workspace-delete-worker.ts ``keysOnly``): the sweep's page and the verify pass's
    check of the partition both ask for that, never a count or a whole row (the audience lists addresses)."""
    from jobs.workspace_delete import sweeps
    from shared.dynamo_paging import KEYS_ONLY

    asked: list[dict[str, Any]] = []

    class View:
        def query(self, _attribute: str, partition: str, **kwargs: Any) -> dict[str, Any]:
            asked.append({'partition': partition, **kwargs})
            return {'Items': [{'pk': partition, 'sk': 'engagement'}]}

    cursor = {'inv': None, 'inv_done': True, 'todo': [f'WS#{A.ws}#SETTINGS'], 'start': None}
    view = cast('Any', View())   # a stand-in for the delete's WorkspaceTable: only its query is called
    sweeps.walk_listed(cast('Any', None), view, 'participant_settings', cursor,
                       **sweeps.PARTITION_FAMILY_QUERIES['participant_settings'])
    assert sweeps.partition_has_rows(view, f'WS#{A.ws}#SETTINGS') is True
    for call in asked:
        assert {key: call[key] for key in KEYS_ONLY} == KEYS_ONLY
        assert 'COUNT' not in str(call.get('Select'))
