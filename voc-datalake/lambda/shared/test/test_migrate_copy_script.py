"""``scripts/workspaces/migrate_copy.py``: 3h-M2's steps, M2b's ``create-default`` (docs/multi-workspace.md, "The
migration into `default`", M2), and shared/platform_workspaces.py ``create_default``, which it calls.

The step's decision over an injected store and dry run (no AWS), then the store and the create against moto
(DynamoDB), and ``main`` with its AWS reads stubbed. The script is loaded by path.
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

import boto3
import pytest
from botocore.exceptions import ClientError
from moto import mock_aws

from shared import migration_lock
from shared.exceptions import ConflictError
from shared.platform_workspaces import (
    LISTING_PK,
    MIGRATION_ACTOR,
    SLUG_TAKEN,
    create_default,
    listing_sort_key,
)
from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script, rows_by_key
from shared.test.moto_tables import create_pk_sk_table
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migrate_copy.py'
NOW = datetime(2026, 12, 5, 7, 0, tzinfo=UTC)
FIRST = '2025-03-01T10:00:00+00:00'
OURS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OPERATOR = 'arn:aws:iam::111122223333:role/Operator'
HOLDER = 'migration-m2-abc123'
READY = {'status': 'ready', 'checks': [{'name': 'default_slug', 'passed': True}]}


@pytest.fixture(scope='module')
def script():
    yield from loaded_script('migrate_copy', _SCRIPT, LOADED_BY_MIGRATE_COPY)


class FakeStore:
    """The step's store as a record of calls: ``holders`` answers the guard reads in turn (the last one repeats)."""

    def __init__(self, *holders: str | None, metas: Mapping[str, Mapping[str, Any]] | None = None,
                 first: str | None = FIRST, lock_held: bool = False, create_raises: Exception | None = None):
        self.holders, self.metas, self.first = list(holders) or [None], dict(metas or {}), first
        self.lock_held, self.create_raises = lock_held, create_raises
        self.calls: list[tuple[Any, ...]] = []

    def default_holder(self) -> str | None:
        self.calls.append(('holder',))
        return self.holders.pop(0) if len(self.holders) > 1 else self.holders[0]

    def take(self, holder: str) -> None:
        self.calls.append(('take', holder))
        if self.lock_held:
            raise migration_lock.MigrationLockHeld

    def create(self, created_at: str) -> str:
        self.calls.append(('create', created_at))
        if self.create_raises is not None:
            raise self.create_raises
        return OURS

    def store(self, script):
        return script.Store(
            default_holder=self.default_holder, meta=self.metas.get, first_item_time=lambda: self.first,
            operator=lambda: OPERATOR, take_lock=self.take,
            release_lock=lambda holder: self.calls.append(('release', holder)), create=self.create)

    def writes(self) -> list[tuple[Any, ...]]:
        return [call for call in self.calls if call[0] != 'holder']


def _step(script, fake: FakeStore, dry_run: Mapping[str, Any] = READY, *, apply: bool = True,
          seen: list[str] | None = None) -> dict[str, Any]:
    def run_m1() -> Mapping[str, Any]:
        if seen is not None:
            seen.append('dry run')
        return dry_run
    return script.create_default_step(fake.store(script), run_m1, apply=apply, holder=HOLDER, now=lambda: NOW)


MIGRATING_OURS = {'status': 'migrating', 'created_by': MIGRATION_ACTOR}


# ── M1's lists of what M2 copies (voc-mp-e's finding 1, D5) ──────────────────

def test_m1s_stepped_families_are_exactly_the_copy_steps_families(script):
    """M1 cannot import M2 (a cycle), so it keeps the families M2 copies as a list (migration_families.py
    ``STEPPED``, by table): held here to every table and family of ``COPY_STEPS``, both ways. A family placed ``moves`` without a step, or a
    step whose family M1 still refuses, fails by name, and each step's commit adds its family to both."""
    stepped = {(table, family) for table, families in script.COPY_STEPS.values() for family in families}
    assert stepped == script.m1.families.STEPPED


def test_m1s_stepped_prefixes_are_exactly_the_objects_steps_prefixes(script):
    """M1's list holds the ``objects`` step's prefixes, the row-object steps' (P2: the objects a row names),
    7.436.00's ``memory-imports`` and ``import-processed`` steps' (the import bucket's by M1's ``import:`` name), and
    E2's ``engineering-objects`` step's (the engineering workspace bucket's by M1's name for it)."""
    stepped = (set(script.objects.COPY_PREFIXES.values()) | set(script.objects.ROW_PREFIXES)
               | set(script.objects.MEMORY_IMPORTS_PREFIXES.values())
               | {f'import:{prefix}' for prefix in script.objects.PROCESSED_PREFIXES.values()}
               | {f'{script.ENGINEERING_BUCKET}:{prefix}' for prefix in script.ENGINEERING_PLAN.prefixes.values()})
    assert stepped == script.m1.quiet.STEPPED_PREFIXES
    assert script.ENGINEERING_BUCKET == script.m1.quiet.ENGINEERING_BUCKET
    assert {plan.step for plan in (script.MEMORY_IMPORTS_PLAN, script.PROCESSED_PLAN)} <= set(script.PAGED_STEPS)


# ── The decision ─────────────────────────────────────────────────────────────

def test_an_applied_step_creates_default_under_the_lock_and_releases_it(script):
    fake = FakeStore()
    report = _step(script, fake)
    assert (report['status'], report['outcome'], report['workspace_id'], report['created_at'], report['operator']) == (
        'ready', 'created', OURS, FIRST, OPERATOR)
    assert fake.writes() == [('take', HOLDER), ('create', FIRST), ('release', HOLDER)]
    assert (report['step'], report['applied'], report['checked_at']) == ('create-default', True, NOW.isoformat())
    assert report['dry_run'] == {'status': 'ready', 'refused': []}


def test_without_apply_nothing_is_written_and_no_lock_is_taken(script):
    fake = FakeStore()
    report = _step(script, fake, apply=False)
    assert (report['status'], report['outcome'], report['created_at'], report['applied']) == (
        'ready', 'would_create', FIRST, False)
    assert fake.writes() == []


def test_a_slug_held_by_any_other_workspace_refuses_before_the_dry_run(script):
    seen: list[str] = []
    for meta in ({'status': 'active', 'created_by': 'sub-1'}, {'status': 'migrating', 'created_by': 'sub-1'},
                 {'status': 'active', 'created_by': MIGRATION_ACTOR}, None):
        fake = FakeStore('ws_other', metas={} if meta is None else {'ws_other': meta})
        report = _step(script, fake, seen=seen)
        assert (report['status'], report['reason'], report['workspace_id']) == (
            'refused', 'default_taken', 'ws_other'), meta
        assert fake.writes() == []
    assert seen == []


def test_the_migrations_own_default_is_reused_after_the_dry_run(script):
    seen: list[str] = []
    fake = FakeStore(OURS, metas={OURS: MIGRATING_OURS})
    report = _step(script, fake, seen=seen)
    assert (report['status'], report['outcome'], report['workspace_id']) == ('ready', 'reused', OURS)
    assert seen == ['dry run']
    assert fake.writes() == []


def test_a_lock_release_that_fails_keeps_the_created_outcome(script):
    fake = FakeStore()
    store = fake.store(script)

    def release(_holder: str) -> None:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException', 'Message': 'x'}}, 'UpdateItem')

    report = script.create_default_step(replace(store, release_lock=release), lambda: READY, apply=True,
                                        holder=HOLDER, now=lambda: NOW)
    assert (report['status'], report['outcome'], report['lock_released']) == ('ready', 'created', False)
    assert script.m1.exit_code(report) == 0


def test_each_run_holds_the_lock_under_a_holder_of_its_own(script):
    holders = {script.new_holder() for _ in range(20)}
    assert len(holders) == 20
    assert all(holder.startswith('migration-m2-') and len(holder) > len('migration-m2-') for holder in holders)


def test_a_dry_run_that_is_not_ready_refuses_naming_its_failed_checks(script):
    refused = {'status': 'refused', 'checks': [{'name': 'default_slug', 'passed': True},
                                               {'name': 'migration_lock', 'passed': False},
                                               {'name': 'stream_consumers_skip', 'passed': False}]}
    for apply in (True, False):
        fake = FakeStore()
        report = _step(script, fake, refused, apply=apply)
        assert (report['status'], report['reason']) == ('refused', 'dry_run_refused')
        assert report['dry_run'] == {'status': 'refused', 'refused': ['migration_lock', 'stream_consumers_skip']}
        assert fake.writes() == []
    fake = FakeStore(OURS, metas={OURS: MIGRATING_OURS})  # a default of its own is not reused past a refusal
    assert _step(script, fake, refused)['reason'] == 'dry_run_refused'


def test_a_dry_run_error_is_the_steps_error(script):
    fake = FakeStore()
    report = _step(script, fake, {'status': 'error', 'checks': [], 'error_code': 'AccessDeniedException'})
    assert (report['status'], report['error_code']) == ('error', 'AccessDeniedException')
    assert script.m1.exit_code(report) == 2
    assert fake.writes() == []


def test_an_unknown_first_item_time_refuses_before_any_write(script):
    fake = FakeStore(first=None)
    report = _step(script, fake)
    assert (report['status'], report['reason']) == ('refused', 'first_day_unknown')
    assert fake.writes() == []


def test_a_held_lock_refuses_and_writes_nothing(script):
    fake = FakeStore(lock_held=True)
    report = _step(script, fake)
    assert (report['status'], report['reason']) == ('refused', 'migration_lock')
    assert fake.writes() == [('take', HOLDER)]


def test_the_slug_is_read_again_under_the_lock(script):
    fake = FakeStore(None, OURS, metas={OURS: MIGRATING_OURS})
    report = _step(script, fake)
    assert (report['outcome'], report['workspace_id']) == ('reused', OURS)
    assert fake.writes() == [('take', HOLDER), ('release', HOLDER)]
    fake = FakeStore(None, 'ws_other', metas={'ws_other': {'status': 'active', 'created_by': 'sub-1'}})
    report = _step(script, fake)
    assert (report['status'], report['reason'], report['workspace_id']) == ('refused', 'default_taken', 'ws_other')
    assert fake.writes() == [('take', HOLDER), ('release', HOLDER)]


def test_a_create_that_loses_the_slug_refuses_and_any_failure_still_releases_the_lock(script):
    fake = FakeStore(create_raises=ConflictError(SLUG_TAKEN))
    report = _step(script, fake)
    assert (report['status'], report['reason']) == ('refused', 'default_taken')
    assert fake.writes() == [('take', HOLDER), ('create', FIRST), ('release', HOLDER)]
    fake = FakeStore(create_raises=ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'x'}}, 'Tx'))
    with pytest.raises(ClientError):
        _step(script, fake)
    assert fake.writes()[-1] == ('release', HOLDER)


def test_the_holder_names_the_kind_m1_and_erasures_read(script):
    assert script.HOLDER_PREFIX == 'migration-m2-'
    assert script.HOLDER_PREFIX.startswith(migration_lock.MIGRATION_HOLDER_PREFIX)


def test_first_item_time_is_the_tables_creation_unless_it_was_restored(script):
    created = datetime(2025, 3, 1, 12, 0, tzinfo=timezone(timedelta(hours=2)))
    assert script.first_item_time({'CreationDateTime': created}) == FIRST
    assert script.first_item_time({'CreationDateTime': created, 'RestoreSummary': {'RestoreInProgress': False}}) is None
    assert script.first_item_time({}) is None


# ── The create, against moto ─────────────────────────────────────────────────

_items = rows_by_key


@mock_aws
def test_create_default_writes_its_four_rows_migrating_backdated_and_no_member():
    table = create_pk_sk_table('voc-workspaces')
    ws = create_default(table, FIRST, ws=OURS)
    rows = _items(table)
    audit = [key for key in rows if key[0] == f'AUDIT#WS#{OURS}']
    assert ws == OURS
    assert len(audit) == 1
    assert set(rows) == {('SLUG#default', 'META'), (f'WS#{OURS}', 'META'),
                         (LISTING_PK, listing_sort_key('Default', OURS)), *audit}
    meta, listing = rows[f'WS#{OURS}', 'META'], rows[LISTING_PK, listing_sort_key('Default', OURS)]
    assert (meta['status'], meta['created_by'], meta['created_at'], meta['slug'], meta['name'],
            meta['secret_status']) == ('migrating', MIGRATION_ACTOR, FIRST, 'default', 'Default', 'ready')
    assert (listing['status'], listing['created_at'], listing['workspace_id'], listing['name'],
            listing['secret_status']) == ('migrating', FIRST, OURS, 'Default', 'ready')
    made = rows['SLUG#default', 'META']['created_at']
    assert made > FIRST  # the guard and the audit row: when it was made
    assert rows[audit[0]]['at'] == made
    assert rows[audit[0]]['actor'] == MIGRATION_ACTOR
    assert not any('ttl' in row for row in rows.values())
    # The operator's account is the deployment's: never on default's rows, which its export copies whole.
    assert not any('operator' in row or '111122223333' in str(row) for row in rows.values())


@mock_aws
def test_create_default_refuses_a_taken_slug_writing_nothing():
    table = create_pk_sk_table('voc-workspaces')
    table.put_item(Item={'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'ws_other'})
    with pytest.raises(ConflictError, match='slug is taken'):
        create_default(table, FIRST, ws=OURS)
    assert list(_items(table)) == [('SLUG#default', 'META')]


def test_the_create_is_one_token_bound_transaction_of_new_keys_the_guard_first():
    """The token is the id, so a retry of a create whose answer was lost succeeds (DynamoDB's idempotency)."""
    sent: list[dict[str, Any]] = []
    table = SimpleNamespace(name='voc-workspaces', meta=SimpleNamespace(client=SimpleNamespace(
        transact_write_items=lambda **request: sent.append(request))))
    assert create_default(table, FIRST, ws=OURS) == OURS
    [request] = sent
    items = request['TransactItems']
    assert request['ClientRequestToken'] == OURS
    assert (len(items), items[0]['Put']['Item']['pk']) == (4, 'SLUG#default')
    assert all(item['Put'] == {**item['Put'], 'TableName': 'voc-workspaces',
                               'ConditionExpression': 'attribute_not_exists(pk)'} for item in items)
    drawn = create_default(table, FIRST)
    assert drawn.startswith('ws_')
    assert sent[1]['ClientRequestToken'] == drawn


class _Aws:
    """boto3's Session as the store uses it: moto's DynamoDB, a stub caller identity."""

    def __init__(self):
        self.dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

    def resource(self, name: str):
        assert name == 'dynamodb'
        return self.dynamodb

    def client(self, name: str):
        if name == 'sts':
            return SimpleNamespace(get_caller_identity=lambda: {
                'Arn': 'arn:aws:sts::111122223333:assumed-role/Operator/someone@example.com'})
        assert name == 'dynamodb'
        return boto3.client('dynamodb', region_name='us-east-1')


def _deployment(script):
    return script.m1.Deployment(resources=[], tables={'workspaces': 'voc-workspaces'},
                                family_tables={'voc-aggregates': 'voc-aggregates', 'voc-feedback': 'voc-feedback'})


@mock_aws
def test_the_store_creates_default_once_then_reuses_it_and_frees_the_lock(script):
    workspaces, aggregates = create_pk_sk_table('voc-workspaces'), create_pk_sk_table('voc-aggregates')
    create_pk_sk_table('voc-feedback')
    store = script.store_for(_Aws(), _deployment(script), now=lambda: NOW)
    first = _step_on(script, store)
    assert (first['status'], first['outcome']) == ('ready', 'created')
    meta = _items(workspaces)[f"WS#{first['workspace_id']}", 'META']
    assert (first['operator'], meta['created_at']) == (OPERATOR, first['created_at'])  # S0's form: no session name
    assert datetime.fromisoformat(first['created_at']) <= datetime.now(UTC)
    assert migration_lock.holder(aggregates, NOW) is None
    lock = _items(aggregates)[migration_lock.MIGRATION_LOCK_KEY['pk'], migration_lock.MIGRATION_LOCK_KEY['sk']]
    assert (lock['job_id'], 'released_at' in lock) == (HOLDER, True)
    again = _step_on(script, store)
    assert (again['outcome'], again['workspace_id']) == ('reused', first['workspace_id'])
    assert len([key for key in _items(workspaces) if key[0].startswith('WS#')]) == 1


@mock_aws
def test_the_store_refuses_while_another_holder_has_the_lock(script):
    workspaces, aggregates = create_pk_sk_table('voc-workspaces'), create_pk_sk_table('voc-aggregates')
    create_pk_sk_table('voc-feedback')
    migration_lock.take(aggregates, 'erasure-job-1', NOW)
    report = _step_on(script, script.store_for(_Aws(), _deployment(script), now=lambda: NOW))
    assert (report['status'], report['reason']) == ('refused', 'migration_lock')
    assert _items(workspaces) == {}
    assert migration_lock.holder(aggregates, NOW) == 'erasure-job-1'


def _step_on(script, store) -> dict[str, Any]:
    return script.create_default_step(store, lambda: READY, apply=True, holder=HOLDER, now=lambda: NOW)


# ── main ─────────────────────────────────────────────────────────────────────

def test_main_writes_the_report_with_the_context_and_exits_by_status(script, monkeypatch, tmp_path):
    def wired(options, context, **asked):
        assert (options.prefix, context['commit']) == ('b', 'abc123')
        assert asked == {'projects_ttl': False}   # (7.610.00) M2 copies: voc-projects' TTL is M3's precondition
        return {'status': 'refused', 'checks': [{'name': 'migration_lock', 'passed': False}]}

    session = SimpleNamespace(region_name='eu-west-1')
    monkeypatch.setattr(boto3.session, 'Session', lambda **_options: session)
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc123', True))
    monkeypatch.setattr(script.m1, 'read_deployment', lambda aws, prefix: (aws, prefix))
    monkeypatch.setattr(script, 'store_for', lambda _aws, _deployment, **_pages: FakeStore().store(script))
    monkeypatch.setattr(script.m1, 'wired_dry_run', wired)
    path = tmp_path / 'm2.json'
    assert script.main(['create-default', '--prefix', 'b', '--report', str(path)]) == 1
    report = json.loads(path.read_text('utf-8'))
    assert (report['status'], report['reason'], report['step'], report['applied']) == (
        'refused', 'dry_run_refused', 'create-default', False)
    assert (report['commit'], report['region'], report['stacks'][0]) == ('abc123', 'eu-west-1', 'b-VocCoreStack')


def test_main_leaves_an_error_report_on_a_setup_it_cannot_read(script, monkeypatch, tmp_path):
    def fail(_aws, _prefix):
        raise script.m1.SetupError('no FeedbackTable in the core stack')

    monkeypatch.setattr(boto3.session, 'Session', lambda **_options: SimpleNamespace(region_name='eu-west-1'))
    monkeypatch.setattr(script.m1, 'read_deployment', fail)
    monkeypatch.setattr(script.m1, 'checkout_commit', lambda: ('abc123', True))
    path = tmp_path / 'm2.json'
    assert script.main(['create-default', '--apply', '--report', str(path)]) == 2
    report = json.loads(path.read_text('utf-8'))
    assert (report['status'], report['error_code'], report['step'], report['commit']) == (
        'error', 'no FeedbackTable in the core stack', 'create-default', 'abc123')


def test_the_default_report_is_named_by_step_and_time_outside_the_checkout(script, tmp_path):
    report = {'step': 'create-default', 'checked_at': '2026-12-05T07:00:00+00:00'}
    assert script.report_path(report, None, tmp_path) == tmp_path / 'migrate-copy-m2-create-default-2026-12-05T070000+0000.json'
