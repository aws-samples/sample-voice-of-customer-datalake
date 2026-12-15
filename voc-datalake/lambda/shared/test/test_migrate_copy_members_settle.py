"""(7.603.00, voc-lead's ruling B of 12-15) M3's delta settles default's members to the groups (scripts/workspaces/
migrate_copy.py ``_settle_members``; shared/workspace_members.py ``remove_migration_member``, ``set_migration_role``):
under the hold, a member no group lists any more is removed with an audit row, a role the groups changed is set,
each named by sub, a raise to admin first and on its own; a member still listed is never removed; nothing is
written without the hold; and the verify still refuses a member that differs after the step. Against moto through
the store's real wiring, M2's pass first."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType, SimpleNamespace
from typing import Any, Final

import pytest
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from shared import migration_lock
from shared.exceptions import NotFoundError
from shared.platform_workspaces import MIGRATION_ACTOR
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, answered, copy_deployment, loaded_script
from shared.test.repo_paths import repo_root
from shared.workspace_members import (
    MIGRATION_CHANGED,
    MIGRATION_REMOVED,
    MIGRATION_ROLE_SET,
    Account,
    remove_migration_member,
    set_migration_role,
)

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_verify.py'
HOLDER: Final = 'migration-m3-set123'
FREEZE: Final = '2026-12-08T09:00:00+00:00'
READY: Final = {'status': 'ready', 'checks': []}
ADA: Final = Account(sub='sub-ada', email='ada@example.com', name='Ada', created=False)
EVE: Final = Account(sub='sub-eve', email='eve@example.com', name='Eve', created=False)
BOB: Final = Account(sub='sub-bob', email='bob@example.com', name='Bob', created=False)
M2_GROUPS: Final = [(ADA, 'admin'), (BOB, 'editor'), (EVE, 'editor')]


@pytest.fixture(scope='module')
def verify() -> Iterator[ModuleType]:
    yield from loaded_script('migration_verify', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_verify',
                                                           'migration_routes'))


@pytest.fixture
def world(verify):
    """Default with M2's members: Ada an admin, Bob and Eve editors."""
    for found in copy_deployment(verify.m2, ()):
        store = dataclasses.replace(found.store, members=lambda: M2_GROUPS)
        assert _members(verify, store).get('outcome') == 'members_added'
        yield SimpleNamespace(store=store, ws=found.ws, workspaces=found.workspaces)


def _members(verify: ModuleType, store: Any) -> dict[str, Any]:
    return verify.m2.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=verify.m2.m1.utc_now)


def _delta(world: Any, groups: list[tuple[Account, str]], **more: Any) -> Any:
    return dataclasses.replace(world.store, delta=FREEZE, members=lambda: groups, **more)


def _held(world: Any) -> dict[str, str]:
    rows = world.workspaces.query(KeyConditionExpression=Key('pk').eq(f'WS#{world.ws}') & Key('sk').begins_with(
        'MEMBER#'), ConsistentRead=True)['Items']
    return {str(row['sk']).removeprefix('MEMBER#'): str(row.get('role')) for row in rows}


def _audit(world: Any) -> list[dict[str, Any]]:
    rows = world.workspaces.query(KeyConditionExpression=Key('pk').eq(f'AUDIT#WS#{world.ws}'))['Items']
    return [row for row in rows if row.get('via') == 'migration' and row.get('kind') != 'member_added']


def test_a_member_no_group_lists_is_removed_audited_and_named(verify, world):
    report = _members(verify, _delta(world, [(ADA, 'admin'), (EVE, 'editor')]))

    assert (report.get('status'), report.get('members_removed')) == ('ready', ['sub-bob'])
    assert _held(world) == {'sub-ada': 'admin', 'sub-eve': 'editor'}
    user_row = world.workspaces.get_item(Key={'pk': 'USER#sub-bob', 'sk': f'WS#{world.ws}'}).get('Item')
    assert user_row is None
    assert [(row.get('kind'), row.get('target'), row.get('role_before')) for row in _audit(world)] == [
        ('member_removed', 'sub-bob', 'editor')]


def test_a_role_change_each_way_is_set_and_named_the_raise_to_admin_on_its_own(verify, world):
    report = _members(verify, _delta(world, [(ADA, 'editor'), (BOB, 'editor'), (EVE, 'admin')]))

    assert (report.get('status'), report.get('outcome')) == ('ready', 'members_added')   # set, never left as role_differs
    assert report.get('members_raised_to_admin') == ['sub-eve']
    assert report.get('members_roles_set') == [{'sub': 'sub-ada', 'from': 'admin', 'to': 'editor'}]
    assert list(report).index('members_raised_to_admin') < list(report).index('members_roles_set')
    assert (report.get('members') or {}).get('raised_to_admin') == 1
    assert _held(world) == {'sub-ada': 'editor', 'sub-bob': 'editor', 'sub-eve': 'admin'}
    user_row = world.workspaces.get_item(Key={'pk': 'USER#sub-eve', 'sk': f'WS#{world.ws}'}).get('Item') or {}
    assert user_row.get('role') == 'admin'
    assert sorted((row.get('kind'), row.get('target')) for row in _audit(world)) == [
        ('member_role_changed', 'sub-ada'), ('member_role_changed', 'sub-eve')]


def test_a_member_still_listed_is_never_removed_and_an_unchanged_pass_writes_nothing(verify, world):
    report = _members(verify, _delta(world, M2_GROUPS))

    assert report.get('status') == 'ready'
    assert not {'members_removed', 'members_raised_to_admin', 'members_roles_set'} & set(report)
    assert _held(world) == {'sub-ada': 'admin', 'sub-bob': 'editor', 'sub-eve': 'editor'}
    assert _audit(world) == []


def test_m2s_own_pass_settles_nothing_and_leaves_a_role_that_differs_to_the_operator(verify, world):
    """Outside a delta pass the step is M2's as it was: nobody removed, a role that differs refused as it is."""
    groups = [(ADA, 'editor'), (EVE, 'editor')]
    report = _members(verify, dataclasses.replace(world.store, members=lambda: groups))

    assert (report.get('status'), report.get('reason')) == ('refused', 'role_differs')
    assert _held(world) == {'sub-ada': 'admin', 'sub-bob': 'editor', 'sub-eve': 'editor'}
    assert _audit(world) == []


def test_an_account_added_as_an_admin_since_m2_is_named_a_new_admin(verify, world):
    mallory = Account(sub='sub-mallory', email='mallory@example.com', name='Mallory', created=False)

    report = _members(verify, _delta(world, [*M2_GROUPS, (mallory, 'admin')]))

    assert report.get('members_raised_to_admin') == ['sub-mallory']
    assert _held(world).get('sub-mallory') == 'admin'


def test_groups_naming_no_admin_refuse_before_any_write(verify, world):
    report = _members(verify, _delta(world, [(ADA, 'editor'), (EVE, 'editor')]))

    assert (report.get('status'), report.get('reason')) == ('refused', 'members_no_admin')
    assert _held(world) == {'sub-ada': 'admin', 'sub-bob': 'editor', 'sub-eve': 'editor'}
    assert _audit(world) == []


def test_groups_whose_only_admin_is_disabled_refuse_before_any_write(verify, world):
    """M1's rule, judged on the very members the step settles from: an admin who cannot sign in is no admin."""
    eve_disabled = dataclasses.replace(EVE, enabled=False)

    report = _members(verify, _delta(world, [(ADA, 'editor'), (eve_disabled, 'admin')]))

    assert (report.get('status'), report.get('reason')) == ('refused', 'members_no_admin')
    assert _held(world) == {'sub-ada': 'admin', 'sub-bob': 'editor', 'sub-eve': 'editor'}


def test_a_listed_account_carries_whether_it_is_enabled_and_one_in_both_groups_is_an_admin(verify):
    from shared.workspace_members import listed_account

    def user(sub: str, *, enabled: bool | None) -> dict[str, Any]:
        return {'Attributes': [{'Name': 'sub', 'Value': sub}],
                **({'Enabled': enabled} if enabled is not None else {})}

    groups = {'admins': [user('sub-ada', enabled=True)],
              'users': [user('sub-ada', enabled=True), user('sub-eve', enabled=False), user('sub-zed', enabled=None)]}
    cognito = SimpleNamespace(list_users_in_group=lambda **request: {'Users': groups[request['GroupName']]})

    listed = [(listed_account(found), role) for found, role in verify.m2.m1.people.members_to_be(cognito, 'pool', 10)]

    assert [(account.sub, role, account.enabled) for account, role in listed] == [
        ('sub-ada', 'admin', True), ('sub-eve', 'editor', False), ('sub-zed', 'editor', False)]
    assert listed[0][0] == dataclasses.replace(listed[0][0], enabled=False)   # never part of the account's identity


def test_a_member_row_whose_role_a_workspace_does_not_know_is_refused_inconsistent(verify, world):
    """Before any write, the adds included: an account new to the groups is not added either."""
    world.workspaces.put_item(Item={'pk': f'WS#{world.ws}', 'sk': 'MEMBER#sub-bob', 'role': 'owner'})
    mallory = Account(sub='sub-mallory', email='mallory@example.com', name='Mallory', created=False)

    report = _members(verify, _delta(world, [(ADA, 'admin'), (EVE, 'editor'), (mallory, 'editor')]))

    assert report.get('reason') == 'membership_rows_inconsistent'
    assert _audit(world) == []
    assert 'sub-mallory' not in _held(world)


def test_an_add_that_finds_a_stray_row_stops_the_settling_before_it_writes(verify, world):
    """Mallory's my-workspaces row with no member row: her add is inconsistent, so Bob, whom no group lists, stays."""
    mallory = Account(sub='sub-mallory', email='mallory@example.com', name='Mallory', created=False)
    world.workspaces.put_item(Item={'pk': 'USER#sub-mallory', 'sk': f'WS#{world.ws}', 'role': 'editor'})

    report = _members(verify, _delta(world, [(ADA, 'admin'), (EVE, 'editor'), (mallory, 'editor')]))

    assert report.get('reason') == 'membership_rows_inconsistent'
    assert 'sub-bob' in _held(world)
    assert 'members_removed' not in report


def test_an_inconsistent_add_keeps_the_passs_other_adds_each_audited(verify, world):
    """Mallory's add finds a stray row; Zed, new to the groups too, is still added, with his audit row."""
    mallory = Account(sub='sub-mallory', email='mallory@example.com', name='Mallory', created=False)
    zed = Account(sub='sub-zed', email='zed@example.com', name='Zed', created=False)
    world.workspaces.put_item(Item={'pk': 'USER#sub-mallory', 'sk': f'WS#{world.ws}', 'role': 'editor'})

    report = _members(verify, _delta(world, [*M2_GROUPS, (mallory, 'editor'), (zed, 'editor')]))

    assert report.get('reason') == 'membership_rows_inconsistent'
    assert (_held(world).get('sub-zed'), _held(world).get('sub-mallory')) == ('editor', None)
    added = world.workspaces.query(KeyConditionExpression=Key('pk').eq(f'AUDIT#WS#{world.ws}'))['Items']
    assert [row.get('target') for row in added if row.get('kind') == 'member_added' and row.get('via') == 'migration'
            and row.get('target') in {'sub-zed', 'sub-mallory'}] == ['sub-zed']


def test_a_role_set_that_finds_its_row_gone_stops_the_settling_keeping_and_naming_what_it_did(verify, world):
    """Bob (in no group) removed first, then Eve's "my workspaces" row gone before her role is set: the settling
    stops there, Bob's removal kept, audited and named."""
    store = _delta(world, [(ADA, 'admin'), (EVE, 'admin')])
    setting = store.set_member_role

    def row_gone_first(ws: str, sub: str, before: str, role: str) -> str:
        world.workspaces.delete_item(Key={'pk': f'USER#{sub}', 'sk': f'WS#{ws}'})
        return setting(ws, sub, before, role)

    report = _members(verify, dataclasses.replace(store, set_member_role=row_gone_first))

    assert (report.get('reason'), report.get('members_removed')) == ('membership_rows_inconsistent', ['sub-bob'])
    assert _held(world) == {'sub-ada': 'admin', 'sub-eve': 'editor'}
    assert [(row.get('kind'), row.get('target')) for row in _audit(world)] == [('member_removed', 'sub-bob')]


def test_a_role_set_on_a_member_with_no_my_workspaces_row_is_inconsistent_and_audits_nothing(world):
    world.workspaces.delete_item(Key={'pk': 'USER#sub-eve', 'sk': f'WS#{world.ws}'})

    assert set_migration_role(world.workspaces, world.ws, 'sub-eve', 'editor', 'admin',
                              MIGRATION_ACTOR) == 'membership_rows_inconsistent'
    assert _audit(world) == []


def test_nothing_is_written_without_the_hold(verify, world):
    def held_elsewhere(_holder: str) -> None:
        raise migration_lock.MigrationLockHeld

    report = _members(verify, _delta(world, [(ADA, 'admin')], take_lock=held_elsewhere))

    assert report.get('status') == 'refused'
    assert _held(world) == {'sub-ada': 'admin', 'sub-bob': 'editor', 'sub-eve': 'editor'}
    assert _audit(world) == []


def test_a_hold_lost_during_the_settling_stops_it(verify, world):
    renewals: list[int] = []
    store = _delta(world, [(ADA, 'admin')], renew_lock=lambda _holder: (renewals.append(1), len(renewals) < 2)[1])

    report = _members(verify, store)

    assert (report.get('status'), report.get('reason')) == ('refused', 'migration_lock')
    assert report.get('members_removed') == ['sub-bob', 'sub-eve']   # what it wrote before the stop, named


def test_a_member_with_no_my_workspaces_row_is_refused_before_any_write(verify, world):
    """Eve's "my workspaces" row gone: checked for every member before the adds, so Bob (in no group) stays."""
    world.workspaces.delete_item(Key={'pk': 'USER#sub-eve', 'sk': f'WS#{world.ws}'})

    report = _members(verify, _delta(world, [(ADA, 'admin'), (EVE, 'admin')]))

    assert report.get('reason') == 'membership_rows_inconsistent'
    assert _held(world) == {'sub-ada': 'admin', 'sub-bob': 'editor', 'sub-eve': 'editor'}
    assert _audit(world) == []


def test_a_member_changed_under_the_hold_stops_and_the_verify_refuses_what_still_differs(verify, world):
    store = _delta(world, [(ADA, 'admin'), (EVE, 'editor')],
                   remove_member=lambda _ws, _sub, _role: MIGRATION_CHANGED, neither_group=lambda: 0)

    assert _members(verify, store).get('reason') == 'members_changed'
    assert verify.verify_members(store, world.ws, lambda: True) == {
        'status': 'refused', 'reason': 'members_differ', 'missing': 0, 'extra': 1, 'role_differs': 0}


def test_after_the_settling_the_verify_passes_with_the_neither_group_note(verify, world):
    store = _delta(world, [(ADA, 'admin'), (EVE, 'editor')], neither_group=lambda: 2)
    _members(verify, store)

    assert verify.verify_members(store, world.ws, lambda: True) == {'status': 'ready', 'summary': {
        'members_verified': 2, 'members_admin': 1, 'members_editor': 1, 'accounts_in_neither_group': 2}}


def test_the_neither_group_count_reads_the_pool_and_refuses_without_one(verify):
    def user(sub: str) -> dict[str, Any]:
        return {'Attributes': [{'Name': 'sub', 'Value': sub}], 'Enabled': True}

    groups = {'admins': [user('sub-ada')], 'users': [user('sub-ada'), user('sub-eve')]}
    cognito = SimpleNamespace(
        list_users_in_group=lambda **request: {'Users': groups[request['GroupName']]},
        list_users=lambda **_request: {'Users': [user('sub-ada'), user('sub-eve'), user('sub-new'), user('sub-two')]})
    aws = SimpleNamespace(client=lambda name: cognito if name == 'cognito-idp' else pytest.fail(name))

    assert verify.m2.neither_group_count(aws, 'pool-1', 10) == 2
    with pytest.raises(verify.m2.m1.SetupError):
        verify.m2.neither_group_count(aws, None, 10)


# ── the two writes ───────────────────────────────────────────────────────────

def test_a_write_finding_the_member_no_longer_as_read_writes_nothing(world):
    table = world.workspaces

    assert remove_migration_member(table, world.ws, 'sub-bob', 'admin',
                                   MIGRATION_ACTOR) == MIGRATION_CHANGED
    assert set_migration_role(table, world.ws, 'sub-ada', 'editor', 'admin',
                              MIGRATION_ACTOR) == MIGRATION_CHANGED
    assert _audit(world) == []


def test_a_write_outside_the_migrations_migrating_default_is_refused(world):
    table = world.workspaces
    table.update_item(Key={'pk': f'WS#{world.ws}', 'sk': 'META'}, UpdateExpression='SET #s = :a',
                      ExpressionAttributeNames={'#s': 'status'}, ExpressionAttributeValues={':a': 'active'})

    with pytest.raises(NotFoundError):
        remove_migration_member(table, world.ws, 'sub-bob', 'editor', MIGRATION_ACTOR)
    with pytest.raises(NotFoundError):
        set_migration_role(table, world.ws, 'sub-eve', 'editor', 'admin', MIGRATION_ACTOR)
    assert _audit(world) == []   # the audit row is in the refused transaction: never a change that did not happen
    assert _held(world) == {'sub-ada': 'admin', 'sub-bob': 'editor', 'sub-eve': 'editor'}


def test_each_write_answers_what_it_did(world):
    table = world.workspaces

    assert answered(lambda: remove_migration_member(table, world.ws, 'sub-bob', 'editor', MIGRATION_ACTOR),
                    ClientError, 'the removal') == MIGRATION_REMOVED
    assert answered(lambda: set_migration_role(table, world.ws, 'sub-eve', 'editor', 'admin', MIGRATION_ACTOR),
                    ClientError, 'the role set') == MIGRATION_ROLE_SET
