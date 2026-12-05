"""``scripts/workspaces/migrate_copy.py members``: 3h-M2c, default's members from the deployment's groups
(docs/multi-workspace.md, "The members"), and shared/workspace_members.py ``add_migration_member``, which it calls,
and scripts/workspaces/migration_people.py ``members_to_be``, which lists them.

The step's decision over an injected store and dry run (no AWS), then the add against moto (DynamoDB) and the listing
over a stub Cognito. The script is loaded by path.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from types import SimpleNamespace
from typing import Any

import boto3
import pytest
from moto import mock_aws

from shared import migration_lock
from shared.exceptions import NotFoundError
from shared.platform_workspaces import MIGRATION_ACTOR, create_default
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script, rows_by_key
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root
from shared.workspace import MIGRATION_PENDING, list_my_workspaces
from shared.workspace_members import (
    MIGRATION_ADDED,
    MIGRATION_ALREADY,
    MIGRATION_INCONSISTENT,
    MIGRATION_ROLE_DIFFERS,
    Account,
    add_migration_member,
    listed_account,
)

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
OURS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
HOLDER = 'migration-m2-abc123'
OPERATOR = 'arn:aws:iam::111122223333:role/Operator'
READY = {'status': 'ready', 'checks': [{'name': 'members', 'passed': True}]}
MIGRATING_OURS = {'status': 'migrating', 'created_by': MIGRATION_ACTOR}
ADA = Account(sub='sub-ada', email='ada@example.com', name='Ada Admin', created=False)
EVE = Account(sub='sub-eve', email='eve@example.com', name='Eve Editor', created=False)


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', _SCRIPT, LOADED_BY_MIGRATE_COPY)


class FakeStore:
    """The member pass's store as a record of calls; ``outcomes`` answers each add by sub (default: added)."""

    def __init__(self, holder: str | None = OURS, meta: Mapping[str, Any] | None = None,
                 members: list[tuple[Account, str]] | None = None, outcomes: Mapping[str, str] | None = None,
                 lock_held: bool = False):
        self.holder, self.meta_row = holder, MIGRATING_OURS if meta is None else meta
        self.members_list = [(ADA, 'admin'), (EVE, 'editor')] if members is None else members
        self.outcomes, self.lock_held = dict(outcomes or {}), lock_held
        self.calls: list[tuple[Any, ...]] = []

    def take(self, holder: str) -> None:
        self.calls.append(('take', holder))
        if self.lock_held:
            raise migration_lock.MigrationLockHeld

    def add(self, ws: str, account: Account, role: str) -> str:
        self.calls.append(('add', ws, account.sub, role))
        return self.outcomes.get(account.sub, MIGRATION_ADDED)

    def store(self, script):
        return script.Store(
            default_holder=lambda: self.holder, meta=lambda _ws: self.meta_row, first_item_time=lambda: None,
            operator=lambda: OPERATOR, take_lock=self.take,
            release_lock=lambda holder: self.calls.append(('release', holder)),
            create=lambda _created_at: pytest.fail('the member pass never creates default'),
            members=lambda: self.members_list, add_member=self.add)


def _step(script, fake: FakeStore, dry_run: Mapping[str, Any] = READY, *, apply: bool = True) -> dict[str, Any]:
    return script.members_step(fake.store(script), lambda: dry_run, apply=apply, holder=HOLDER,
                               now=script.m1.utc_now)


# ── The decision ─────────────────────────────────────────────────────────────

def test_an_applied_pass_adds_each_member_under_the_lock_and_counts_by_role(script):
    fake = FakeStore()
    report = _step(script, fake)
    assert (report['status'], report.get('outcome'), report['workspace_id'], report['step']) == (
        'ready', 'members_added', OURS, 'members')
    assert report['members'] == {'added': {'admin': 1, 'editor': 1}}
    assert fake.calls == [('take', HOLDER), ('add', OURS, 'sub-ada', 'admin'), ('add', OURS, 'sub-eve', 'editor'),
                          ('release', HOLDER)]


def test_the_report_names_no_account(script):
    report = _step(script, FakeStore())
    assert not any(marker in str(report) for marker in ('sub-ada', 'ada@example.com', 'Ada Admin', 'sub-eve'))


def test_without_apply_it_counts_who_would_be_added_and_writes_nothing(script):
    fake = FakeStore()
    report = _step(script, fake, apply=False)
    assert (report['status'], report.get('outcome'), report['members']) == (
        'ready', 'would_add', {'to_be': {'admin': 1, 'editor': 1}})
    assert fake.calls == []


@pytest.mark.parametrize(('holder', 'meta', 'reason'), [
    (None, None, 'no_default'),
    ('ws_other', {'status': 'active', 'created_by': 'sub-1'}, 'default_taken'),
    ('ws_other', {'status': 'migrating', 'created_by': 'sub-1'}, 'default_taken'),
], ids=['no-default-yet', 'an-admins-workspace', 'an-admins-migrating-workspace'])
def test_a_default_that_is_not_the_migrations_own_refuses_before_the_dry_run(script, holder, meta, reason):
    ran: list[bool] = []
    fake = FakeStore(holder=holder, meta=meta)
    report = script.members_step(fake.store(script), lambda: ran.append(True) or READY, apply=True, holder=HOLDER,
                                 now=script.m1.utc_now)
    assert (report['status'], report.get('reason')) == ('refused', reason)
    assert (fake.calls, ran) == ([], [])


def test_a_dry_run_that_is_not_ready_refuses_and_adds_nobody(script):
    fake = FakeStore()
    refused = {'status': 'refused', 'checks': [{'name': 'members', 'passed': False}]}
    report = _step(script, fake, refused)
    assert (report['status'], report.get('reason'), report['dry_run']['refused']) == (
        'refused', 'dry_run_refused', ['members'])
    assert fake.calls == []
    report = _step(script, fake, {'status': 'error', 'checks': [], 'error_code': 'AccessDeniedException'})
    assert (report['status'], report['error_code']) == ('error', 'AccessDeniedException')


def test_a_held_lock_refuses_before_any_add(script):
    fake = FakeStore(lock_held=True)
    report = _step(script, fake)
    assert (report['status'], report.get('reason')) == ('refused', 'migration_lock')
    assert fake.calls == [('take', HOLDER)]


def test_a_rerun_counts_who_was_there_and_a_member_at_another_role_refuses(script):
    fake = FakeStore(outcomes={'sub-ada': MIGRATION_ALREADY})
    report = _step(script, fake)
    assert (report['status'], report['members']) == (
        'ready', {'added': {'admin': 0, 'editor': 1}, 'already_member': {'admin': 1, 'editor': 0}})
    fake = FakeStore(outcomes={'sub-eve': MIGRATION_ROLE_DIFFERS})
    report = _step(script, fake)
    assert (report['status'], report.get('reason'), report['members']['role_differs']) == (
        'refused', 'role_differs', {'admin': 0, 'editor': 1})
    assert fake.calls[-1] == ('release', HOLDER)  # every add was made, then the lock let go


def _sixty_editors() -> FakeStore:
    return FakeStore(members=[(Account(sub=f'sub-{n:03}', email='', name='', created=False), 'editor')
                              for n in range(60)])


def test_a_long_pass_holds_the_lock_once_for_every_add(script):
    """One hold for the whole pass: an erasure by email waits for it rather than run between two adds (a member's row
    copies the address from the user directory), unless the pass stalls past the lock's hour, which its next check
    sees (test_a_renewal_that_finds_the_hold_lost_stops_the_pass_there)."""
    fake = _sixty_editors()
    store = replace(fake.store(script), renew_lock=lambda holder: fake.calls.append(('renew', holder)) or True)
    script.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert [call[0] for call in fake.calls if call[0] != 'add'] == ['take', 'renew', 'renew', 'renew', 'release']
    assert [call[0] for call in fake.calls].count('add') == 60
    assert (fake.calls[0], fake.calls[-1]) == (('take', HOLDER), ('release', HOLDER))  # every add inside the hold
    # Renewed after the 25th and the 50th add (RENEW_EVERY), and once after the last: a takeover is always seen.
    renewed_after = [sum(1 for call in fake.calls[:index] if call[0] == 'add')
                     for index, call in enumerate(fake.calls) if call[0] == 'renew']
    assert (renewed_after, script.RENEW_EVERY) == ([25, 50, 60], 25)


def test_a_pass_ending_on_a_renewal_s_count_checks_its_hold_once_there(script):
    """Fifty adds: renewals after the 25th and the 50th, the last being the final check, never two at one count."""
    fake = FakeStore(members=[(Account(sub=f'sub-{n:03}', email='', name='', created=False), 'editor')
                              for n in range(50)])
    store = replace(fake.store(script), renew_lock=lambda holder: fake.calls.append(('renew', holder)) or True)
    script.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert [call[0] for call in fake.calls if call[0] != 'add'] == ['take', 'renew', 'renew', 'release']


def test_a_hold_lost_in_the_last_stretch_is_seen_by_the_final_check(script):
    """Ten adds, no 25th: the check after the last add finds the hold lost, and the pass reports it, refused."""
    fake = FakeStore(members=[(Account(sub=f'sub-{n:03}', email='', name='', created=False), 'editor')
                              for n in range(10)])
    store = replace(fake.store(script), renew_lock=lambda holder: fake.calls.append(('renew', holder)) or False)
    report = script.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report.get('reason'), report['members']) == (
        'refused', 'migration_lock', {'added': {'admin': 0, 'editor': 10}})  # never members_added


def test_a_renewal_that_finds_the_hold_lost_stops_the_pass_there(script):
    """A pass stalled past the lock's hour, its lock taken over: it stops at that renewal, refused."""
    fake = _sixty_editors()
    store = replace(fake.store(script), renew_lock=lambda holder: fake.calls.append(('renew', holder)) or False)
    report = script.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report.get('reason'), report['members']) == (
        'refused', 'migration_lock', {'added': {'admin': 0, 'editor': 25}})
    assert [call[0] for call in fake.calls].count('add') == 25  # stopped at the renewal, before the 26th add


def test_the_pass_yields_to_a_waiting_erasure_before_it_starts_and_adds_nobody(script):
    fake = _sixty_editors()
    report = script.members_step(replace(fake.store(script), erasure_waiting=lambda: True),
                                 lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report.get('reason'), report['members']) == ('refused', 'erasure_waiting', {})
    assert fake.calls == []  # never took the lock, added no one: a rerun adds them all
    assert 'lock_released' not in report


def test_an_erasure_that_starts_waiting_mid_pass_waits_for_its_end(script):
    """The waiting check is read once, before the pass: never between two adds."""
    fake = _sixty_editors()
    checks = {'n': 0}

    def waiting_once_the_pass_runs() -> bool:
        checks['n'] += 1
        return checks['n'] > 1

    report = script.members_step(replace(fake.store(script), erasure_waiting=waiting_once_the_pass_runs),
                                 lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report.get('outcome'), checks['n']) == ('ready', 'members_added', 1)
    assert report['members'] == {'added': {'admin': 0, 'editor': 60}}


def test_a_failed_release_is_said_on_the_pass_s_report(script):
    fake = _sixty_editors()

    def failing_release(_holder: str) -> None:
        from botocore.exceptions import ClientError
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'UpdateItem')

    report = script.members_step(replace(fake.store(script), release_lock=failing_release), lambda: READY,
                                 apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert (report.get('outcome'), report.get('lock_released')) == ('members_added', False)


def test_a_default_opened_mid_pass_refuses_by_name_with_the_counts_so_far(script):
    fake = FakeStore()
    added: list[str] = []

    def second_fails(_ws: str, account: Account, _role: str) -> str:
        if added:
            raise NotFoundError('gone')
        added.append(account.sub)
        return MIGRATION_ADDED

    report = script.members_step(replace(fake.store(script), add_member=second_fails), lambda: READY, apply=True,
                                 holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report.get('reason'), report['members']) == (
        'refused', 'default_not_migrating', {'added': {'admin': 1, 'editor': 0}})
    assert fake.calls == [('take', HOLDER), ('release', HOLDER)]


def test_any_other_failure_still_releases_the_lock(script):
    fake = FakeStore()

    def fail(_ws: str, _account: Account, _role: str) -> str:
        raise RuntimeError('throttled')

    with pytest.raises(RuntimeError):
        script.members_step(replace(fake.store(script), add_member=fail), lambda: READY, apply=True, holder=HOLDER,
                            now=script.m1.utc_now)
    assert fake.calls == [('take', HOLDER), ('release', HOLDER)]


def test_an_inconsistent_membership_refuses_and_the_report_says_who_ran_it(script):
    fake = FakeStore(outcomes={'sub-ada': MIGRATION_INCONSISTENT})
    report = _step(script, fake)
    assert (report['status'], report.get('reason'), report['operator']) == (
        'refused', 'membership_rows_inconsistent', OPERATOR)


def test_a_deployment_without_a_user_pool_is_a_setup_error(script):
    store = script.store_for(SimpleNamespace(resource=lambda _name: SimpleNamespace(Table=lambda name: name),
                                             client=lambda _name: None),
                             script.m1.Deployment(resources=[], tables={'workspaces': 'w'},
                                                  family_tables={'voc-aggregates': 'a', 'voc-feedback': 'f'}))
    with pytest.raises(script.m1.SetupError, match='VocUserPool'):
        store.members()


# ── The add, against moto ────────────────────────────────────────────────────

_rows = rows_by_key


@mock_aws
def test_the_add_writes_the_membership_and_its_audit_row_as_the_migration():
    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, '2025-03-01T10:00:00+00:00', ws=OURS)
    before = {key for key in _rows(table) if key[0].startswith('AUDIT#')}
    assert add_migration_member(table, ws, 'Default', 'default', ADA, 'admin', MIGRATION_ACTOR) == MIGRATION_ADDED
    rows = _rows(table)
    member, mine = rows[f'WS#{ws}', 'MEMBER#sub-ada'], rows['USER#sub-ada', f'WS#{ws}']
    assert (member['role'], member['invited_by'], member['email'], member['name']) == (
        'admin', MIGRATION_ACTOR, 'ada@example.com', 'Ada Admin')
    assert (mine['role'], mine['name'], mine['slug']) == ('admin', 'Default', 'default')
    [audit] = [rows[key] for key in rows if key[0].startswith('AUDIT#') and key not in before]
    assert (audit['kind'], audit['actor'], audit['target'], audit['role_after'], audit['via']) == (
        'member_added', MIGRATION_ACTOR, 'sub-ada', 'admin', 'migration')
    assert not any('ttl' in row for row in rows.values())


@mock_aws
def test_a_rerun_adds_nothing_and_records_nothing():
    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, '2025-03-01T10:00:00+00:00', ws=OURS)
    add_migration_member(table, ws, 'Default', 'default', ADA, 'admin', MIGRATION_ACTOR)
    rows = _rows(table)
    assert add_migration_member(table, ws, 'Default', 'default', ADA, 'admin', MIGRATION_ACTOR) == MIGRATION_ALREADY
    assert add_migration_member(table, ws, 'Default', 'default', ADA, 'editor', MIGRATION_ACTOR) == (
        MIGRATION_ROLE_DIFFERS)
    assert _rows(table) == rows
    assert rows[f'WS#{ws}', 'MEMBER#sub-ada']['role'] == 'admin'


@mock_aws
@pytest.mark.parametrize('meta', [{'status': 'active', 'created_by': MIGRATION_ACTOR},
                                  {'status': 'migrating', 'created_by': 'sub-admin'}],
                         ids=['opened', 'an-admins'])
def test_the_add_refuses_a_workspace_that_is_not_the_migrations_migrating_one(meta):
    table = create_pk_sk_table('voc-workspaces')
    table.put_item(Item={'pk': f'WS#{OURS}', 'sk': 'META', 'name': 'Default', 'slug': 'default', **meta})
    with pytest.raises(NotFoundError):
        add_migration_member(table, OURS, 'Default', 'default', EVE, 'editor', MIGRATION_ACTOR)
    assert not any(key[1].startswith('MEMBER#') or key[0].startswith('USER#') for key in _rows(table))


@mock_aws
def test_my_workspaces_never_lists_default_before_it_opens():
    """A deployment user with no other workspace would be sent to default's 404 page."""
    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, '2025-03-01T10:00:00+00:00', ws=OURS)
    add_migration_member(table, ws, 'Default', 'default', ADA, 'admin', MIGRATION_ACTOR)
    assert _rows(table)['USER#sub-ada', f'WS#{ws}'][MIGRATION_PENDING] is True
    assert list_my_workspaces(table, 'sub-ada') == []
    other = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
    table.put_item(Item={'pk': 'USER#sub-ada', 'sk': f'WS#{other}', 'name': 'Team', 'slug': 'team', 'role': 'viewer'})
    assert [workspace['id'] for workspace in list_my_workspaces(table, 'sub-ada')] == [other]


@mock_aws
def test_a_member_added_meanwhile_is_read_as_a_rerun_reads_it():
    """Two runs at once: the second's transaction loses to the first's rows and reads the member again."""
    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, '2025-03-01T10:00:00+00:00', ws=OURS)
    add_migration_member(table, ws, 'Default', 'default', ADA, 'admin', MIGRATION_ACTOR)
    real_get = table.get_item
    reads: list[int] = []

    def first_read_misses(**request: Any) -> Any:  # the role's and the two rows' reads, before the other run
        reads.append(1)
        return {} if len(reads) <= 3 else real_get(**request)

    racing = SimpleNamespace(name=table.name, meta=table.meta, get_item=first_read_misses, put_item=table.put_item)
    assert add_migration_member(racing, ws, 'Default', 'default', ADA, 'admin', MIGRATION_ACTOR) == MIGRATION_ALREADY
    reads.clear()
    assert add_migration_member(racing, ws, 'Default', 'default', ADA, 'editor', MIGRATION_ACTOR) == (
        MIGRATION_ROLE_DIFFERS)


@mock_aws
@pytest.mark.parametrize('left', [
    {'pk': 'USER#sub-eve', 'sk': f'WS#{OURS}', 'name': 'Default', 'slug': 'default', 'role': 'admin'},
    {'pk': f'WS#{OURS}', 'sk': 'MEMBER#sub-eve', 'role': 'owner'},
], ids=['a-user-row-without-its-member-row', 'a-member-row-with-a-role-no-one-knows'])
def test_a_membership_row_with_nothing_behind_it_is_inconsistent_and_records_nothing(left):
    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, '2025-03-01T10:00:00+00:00', ws=OURS)
    table.put_item(Item=left)
    rows = _rows(table)
    for _rerun in range(2):
        assert add_migration_member(table, ws, 'Default', 'default', EVE, 'editor', MIGRATION_ACTOR) == (
            MIGRATION_INCONSISTENT)
    assert _rows(table) == rows  # no membership, and no audit row recording an add that never happens


@mock_aws
def test_a_racing_user_row_without_a_member_row_is_inconsistent_too():
    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, '2025-03-01T10:00:00+00:00', ws=OURS)
    table.put_item(Item={'pk': 'USER#sub-eve', 'sk': f'WS#{ws}', 'name': 'Default', 'slug': 'default', 'role': 'admin'})
    real_get = table.get_item
    reads: list[int] = []

    def user_read_misses(**request: Any) -> Any:  # the user row written between this run's read and its write
        reads.append(1)
        return {} if len(reads) == 2 else real_get(**request)

    racing = SimpleNamespace(name=table.name, meta=table.meta, get_item=user_read_misses, put_item=table.put_item)
    assert add_migration_member(racing, ws, 'Default', 'default', EVE, 'editor', MIGRATION_ACTOR) == (
        MIGRATION_INCONSISTENT)
    assert (f'WS#{ws}', 'MEMBER#sub-eve') not in _rows(table)


@mock_aws
def test_a_refused_add_keeps_its_audit_row_which_records_the_attempt():
    table = create_pk_sk_table('voc-workspaces')
    table.put_item(Item={'pk': f'WS#{OURS}', 'sk': 'META', 'status': 'active', 'created_by': MIGRATION_ACTOR})
    with pytest.raises(NotFoundError):
        add_migration_member(table, OURS, 'Default', 'default', EVE, 'editor', MIGRATION_ACTOR)
    [audit] = [row for key, row in _rows(table).items() if key[0] == f'AUDIT#WS#{OURS}']
    assert (audit['kind'], audit['target'], audit['via']) == ('member_added', 'sub-eve', 'migration')


# ── The listing ──────────────────────────────────────────────────────────────

def _user(sub: str, email: str = '') -> dict[str, Any]:
    return {'Username': sub, 'Enabled': True, 'Attributes': [{'Name': 'sub', 'Value': sub},
                                                             {'Name': 'email', 'Value': email or f'{sub}@example.com'}]}


class _Cognito:
    """ListUsersInGroup by group, in pages of ``page`` users."""

    def __init__(self, groups: Mapping[str, list[dict[str, Any]]], page: int = 60):
        self.groups, self.page, self.asked = groups, page, 0

    def list_users_in_group(self, *, UserPoolId: str, GroupName: str, Limit: int, NextToken: str | None = None):
        assert (UserPoolId, Limit) == ('pool-1', 60)
        self.asked += 1
        start = int(NextToken or 0)
        users = self.groups.get(GroupName, [])
        more = start + self.page < len(users)
        return {'Users': users[start:start + self.page], **({'NextToken': str(start + self.page)} if more else {})}


def test_members_to_be_lists_both_groups_an_account_in_both_once_as_an_admin(script):
    cognito = _Cognito({'admins': [_user('sub-b'), _user('sub-a')], 'users': [_user('sub-a'), _user('sub-c')]}, page=1)
    listed = script.m1.people.members_to_be(cognito, 'pool-1', 10)
    assert [(listed_account(user).sub, role) for user, role in listed] == [
        ('sub-a', 'admin'), ('sub-b', 'admin'), ('sub-c', 'editor')]
    assert listed_account(listed[0][0]).email == 'sub-a@example.com'


def test_members_to_be_stops_at_its_page_cap(script):
    cognito = _Cognito({'admins': [_user(f'sub-{n}') for n in range(5)]}, page=1)
    with pytest.raises(script.m1.quiet.CapReached):
        script.m1.people.members_to_be(cognito, 'pool-1', 3)


# ── The store, against moto ──────────────────────────────────────────────────

@mock_aws
def test_the_store_makes_the_members_after_create_default_and_frees_the_lock(script):
    workspaces, aggregates = create_pk_sk_table('voc-workspaces'), create_pk_sk_table('voc-aggregates')
    create_pk_sk_table('voc-feedback')
    cognito = _Cognito({'admins': [_user('sub-a')], 'users': [_user('sub-a'), _user('sub-c')]})
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    aws = SimpleNamespace(resource=lambda _name: dynamodb, client=lambda name: {
        'cognito-idp': cognito, 'dynamodb': boto3.client('dynamodb', region_name='us-east-1'),
        'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': 'arn:aws:iam::111122223333:role/Operator'})}[name])
    resources = [{'ResourceType': 'AWS::Cognito::UserPool', 'LogicalResourceId': 'VocUserPool1A2B3C4D',
                  'PhysicalResourceId': 'pool-1'}]
    deployment = script.m1.Deployment(resources=resources, tables={'workspaces': 'voc-workspaces'},
                                      family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
    store = script.store_for(aws, deployment)
    created = script.create_default_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    report = script.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report['members']) == ('ready', {'added': {'admin': 1, 'editor': 1}})
    rows = _rows(workspaces)
    ws = created['workspace_id']
    assert (rows[f'WS#{ws}', 'MEMBER#sub-a']['role'], rows[f'WS#{ws}', 'MEMBER#sub-c']['role']) == ('admin', 'editor')
    assert migration_lock.holder(aggregates, script.m1.utc_now()) is None
    again = script.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert again['members'] == {'already_member': {'admin': 1, 'editor': 1}}
    runs = sorted((row['step'], row['outcome']) for row in aggregates.scan()['Items'] if row['pk'] == 'MIGRATION#runs')
    assert runs == [('create-default', 'created'), ('members', 'members_added'), ('members', 'members_added')]


# ── The run's record (D4) ────────────────────────────────────────────────────

def test_the_run_record_keeps_what_the_step_did_never_a_persons_data(script):
    report = {'status': 'ready', 'step': 'members', 'outcome': 'members_added', 'workspace_id': OURS,
              'operator': OPERATOR, 'members': {'added': {'admin': 1, 'editor': 0}}, 'applied': True,
              'checked_at': 'x', 'dry_run': {'status': 'ready', 'refused': []}, 'reason': None}
    at = '2026-12-05T07:40:00+00:00'
    assert script.run_record(HOLDER, report, '7.343.0', at) == {
        'pk': 'MIGRATION#runs', 'sk': f'{at}#{HOLDER}', 'holder': HOLDER, 'release': '7.343.0', 'at': at,
        'step': 'members', 'status': 'ready', 'outcome': 'members_added', 'workspace_id': OURS, 'operator': OPERATOR,
        'members': {'added': {'admin': 1, 'editor': 0}}}


def test_every_applied_step_is_recorded_and_a_record_that_fails_is_said(script):
    recorded: list[tuple[str, Mapping[str, Any]]] = []
    fake = FakeStore()
    store = replace(fake.store(script), record_run=lambda holder, report: recorded.append((holder, report)) or True)
    report = script.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert (report.get('run_recorded'), [(holder, run.get('outcome')) for holder, run in recorded]) == (
        True, [(HOLDER, 'members_added')])
    report = script.members_step(replace(store, record_run=lambda _holder, _report: False), lambda: READY,
                                 apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report.get('run_recorded')) == ('ready', False)
    assert fake.calls[-1] == ('release', HOLDER)
    recorded.clear()
    script.members_step(store, lambda: READY, apply=False, holder=HOLDER, now=script.m1.utc_now)
    assert recorded == []  # a dry run records nothing


@mock_aws
def test_the_record_is_a_new_row_in_voc_aggregates_and_a_failed_put_returns_false(script, capsys):
    aggregates = create_pk_sk_table('voc-aggregates')
    report = {'status': 'ready', 'step': 'create-default', 'outcome': 'created', 'workspace_id': OURS,
              'operator': OPERATOR}
    at = '2026-12-05T07:40:00+00:00'
    assert script.record_run(aggregates, HOLDER, report, '7.343.0', at) is True
    [row] = aggregates.scan()['Items']
    assert (row['pk'], row['operator'], row['release'], row.get('outcome')) == (
        'MIGRATION#runs', OPERATOR, '7.343.0', 'created')
    assert 'ttl' not in row
    assert script.record_run(aggregates, HOLDER, report, '7.343.0', at) is False  # never over a record
    assert 'could not be recorded' in capsys.readouterr().err


def test_main_runs_the_members_step_it_is_named(script, monkeypatch, tmp_path):
    import json

    monkeypatch.setattr(boto3.session, 'Session', lambda **_options: SimpleNamespace(region_name='eu-west-1'))
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc123', True))
    monkeypatch.setattr(script.m1, 'read_deployment', lambda aws, prefix: (aws, prefix))
    monkeypatch.setattr(script, 'store_for',
                        lambda _aws, _deployment, **_pages: FakeStore(holder=None).store(script))
    path = tmp_path / 'm2c.json'
    assert script.main(['members', '--apply', '--report', str(path)]) == 1
    report = json.loads(path.read_text('utf-8'))
    assert (report['step'], report['status'], report.get('reason'), report['applied']) == (
        'members', 'refused', 'no_default', True)


# ── Edge cases: each one pins one rule of the pass ───────────────────────────

def test_a_fault_mid_pass_is_recorded_with_the_counts_so_far(script):
    from botocore.exceptions import ClientError

    recorded: list[Mapping[str, Any]] = []
    fake = FakeStore()
    calls = iter([MIGRATION_ADDED])

    def throttled(_ws: str, _account: Account, _role: str) -> str:
        outcome = next(calls, None)
        if outcome is None:
            raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow'}}, 'TransactWriteItems')
        return outcome

    store = replace(fake.store(script), add_member=throttled,
                    record_run=lambda _holder, run: recorded.append(run) or True)
    report = script.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert (report['status'], report['error_code'], report['members'], report['operator'], report['workspace_id']) == (
        'error', 'ThrottlingException', {'added': {'admin': 1, 'editor': 0}}, OPERATOR, OURS)
    assert [run['error_code'] for run in recorded] == ['ThrottlingException']


def test_any_other_fault_is_recorded_as_an_error_before_it_goes_on(script):
    recorded: list[Mapping[str, Any]] = []
    fake = FakeStore()

    def broken(_ws: str, _account: Account, _role: str) -> str:
        raise RuntimeError('bug')

    store = replace(fake.store(script), add_member=broken, record_run=lambda _holder, run: recorded.append(run) or True)
    with pytest.raises(RuntimeError):
        script.members_step(store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)
    assert [(run['status'], run['error_code'], run['operator']) for run in recorded] == [
        ('error', 'RuntimeError', OPERATOR)]
    assert fake.calls[-1] == ('release', HOLDER)


def test_counts_add_up_and_a_refusal_names_the_workspace_and_who_ran_it(script):
    people = [(Account(sub=f'sub-{n}', email='', name='', created=False), role)
              for n, role in enumerate(('admin', 'admin', 'editor', 'editor', 'editor'))]
    report = _step(script, FakeStore(members=people))
    assert report['members'] == {'added': {'admin': 2, 'editor': 3}}
    fake = FakeStore()

    def gone(_ws: str, _account: Account, _role: str) -> str:
        raise NotFoundError('gone')

    report = script.members_step(replace(fake.store(script), add_member=gone), lambda: READY, apply=True,
                                 holder=HOLDER, now=script.m1.utc_now)
    assert (report.get('reason'), report['workspace_id'], report['operator']) == (
        'default_not_migrating', OURS, OPERATOR)


def test_the_record_keeps_a_refusals_reason_and_a_creates_time(script):
    row = script.run_record(HOLDER, {'step': 'create-default', 'status': 'refused', 'reason': 'default_taken',
                                     'created_at': '2025-03-01T10:00:00+00:00'}, '7.343.0', 'now')
    assert (row.get('reason'), row['created_at']) == ('default_taken', '2025-03-01T10:00:00+00:00')


@mock_aws
def test_the_add_audits_as_the_migration_and_stamps_when():
    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, '2025-03-01T10:00:00+00:00', ws=OURS)
    before = set(_rows(table))
    add_migration_member(table, ws, 'Default', 'default', ADA, 'admin', MIGRATION_ACTOR)
    rows = _rows(table)
    [audit] = [rows[key] for key in rows if key not in before and key[0].startswith('AUDIT#')]
    assert (audit['account'], audit['platform_admin']) == ('existing', False)
    member = rows[f'WS#{ws}', 'MEMBER#sub-ada']
    assert member['joined_at'] >= audit['at']
    assert 'playbook' not in member


@mock_aws
def test_a_transaction_that_fails_for_another_reason_is_raised_never_counted():
    from botocore.exceptions import ClientError

    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, '2025-03-01T10:00:00+00:00', ws=OURS)
    error = ClientError({'Error': {'Code': 'TransactionCanceledException', 'Message': 'x'},
                         'CancellationReasons': [{'Code': 'None'}, {'Code': 'None'}, {'Code': 'TransactionConflict'}]},
                        'TransactWriteItems')

    def conflicting(**_request: Any) -> None:
        raise error

    racing = SimpleNamespace(name=table.name, get_item=table.get_item, put_item=table.put_item,
                             meta=SimpleNamespace(client=SimpleNamespace(transact_write_items=conflicting)))
    with pytest.raises(ClientError):
        add_migration_member(racing, ws, 'Default', 'default', ADA, 'admin', MIGRATION_ACTOR)


@mock_aws
def test_a_member_row_written_meanwhile_alone_is_read_as_a_rerun_reads_it():
    """The MEMBER# put alone failing (the other run's USER# row not there yet)."""
    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, '2025-03-01T10:00:00+00:00', ws=OURS)
    table.put_item(Item={'pk': f'WS#{ws}', 'sk': 'MEMBER#sub-ada', 'role': 'admin'})
    real_get = table.get_item
    reads: list[int] = []

    def reads_miss(**request: Any) -> Any:
        reads.append(1)
        return {} if len(reads) <= 3 else real_get(**request)

    racing = SimpleNamespace(name=table.name, meta=table.meta, get_item=reads_miss, put_item=table.put_item)
    assert add_migration_member(racing, ws, 'Default', 'default', ADA, 'admin', MIGRATION_ACTOR) == MIGRATION_ALREADY


@mock_aws
def test_the_store_renews_its_own_hold_of_the_lock_with_the_clocks_time(script):
    """The member pass's renewal as wired (shared/migration_lock.py ``renew``): the holder's locked_at moves on."""
    from datetime import UTC, datetime, timedelta
    aggregates = create_pk_sk_table('voc-aggregates')
    create_pk_sk_table('voc-workspaces')
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    clock = iter([datetime(2026, 12, 5, 12, 0, tzinfo=UTC) + timedelta(minutes=n) for n in range(5)])
    deployment = script.m1.Deployment(resources=[], tables={'workspaces': 'voc-workspaces'},
                                      family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
    store = script.store_for(SimpleNamespace(resource=lambda _name: dynamodb, client=lambda _name: None), deployment,
                             now=lambda: next(clock))
    store.take_lock(HOLDER)  # at 12:00
    store.renew_lock(HOLDER)  # at 12:01
    row = aggregates.get_item(Key=dict(migration_lock.MIGRATION_LOCK_KEY)).get('Item') or {}
    assert (row.get('job_id'), row.get('locked_at')) == (HOLDER, '2026-12-05T12:01:00+00:00')


@mock_aws
def test_the_store_wires_the_release_the_names_the_lock_and_the_page_cap(script):
    workspaces, aggregates = create_pk_sk_table('voc-workspaces'), create_pk_sk_table('voc-aggregates')
    cognito = _Cognito({'admins': [_user('sub-a')], 'users': [_user('sub-b'), _user('sub-c')]}, page=1)
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    aws = SimpleNamespace(resource=lambda _name: dynamodb, client=lambda name: {
        'cognito-idp': cognito,
        'sts': SimpleNamespace(get_caller_identity=lambda: {'Arn': 'arn:aws:iam::111122223333:role/Operator'})}[name])
    deployment = script.m1.Deployment(
        resources=[{'ResourceType': 'AWS::Cognito::UserPool', 'LogicalResourceId': 'VocUserPool1A2B3C4D',
                    'PhysicalResourceId': 'pool-1'}],
        tables={'workspaces': 'voc-workspaces'},
        family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})
    with pytest.raises(script.m1.quiet.CapReached):
        script.store_for(aws, deployment, max_pages=1).members()
    store = script.store_for(aws, deployment, max_pages=5)
    assert len(store.members()) == 3
    ws = create_default(workspaces, '2025-03-01T10:00:00+00:00', ws=OURS)
    store.add_member(ws, ADA, 'admin')
    mine = _rows(workspaces)['USER#sub-ada', f'WS#{ws}']
    assert (mine['name'], mine['slug']) == ('Default', 'default')
    store.take_lock(HOLDER)
    assert migration_lock.holder(aggregates, script.m1.utc_now()) == HOLDER
    store.release_lock(HOLDER)
    assert migration_lock.holder(aggregates, script.m1.utc_now()) is None
    assert store.record_run(HOLDER, {'step': 'members', 'status': 'ready'})
    [run] = [row for row in aggregates.scan()['Items'] if row['pk'] == 'MIGRATION#runs']
    assert run['release'] == script.m1.checkout_version()
