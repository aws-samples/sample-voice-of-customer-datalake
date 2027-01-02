"""``scripts/workspaces/migrate_copy.py``'s ``plugins`` and ``design-tools`` steps held at their edges (3h-M2): the
opening refusals and the lock's paths of design-tools, default read again under the lock before either step writes
(an opened or deleted default is never written into), an AWS fault part-way kept in the report and the run's record
with what was already written, and a dry run of design-tools that reads what default holds. Stub stores, no AWS."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from shared.migration_lock import MigrationLockHeld
from shared.test.migrate_scripts import migrate_copy_script

WS = 'ws_01JD2Q8ZK6V7W9X2Y4A5B6C7D8'
HOLDER = 'migration-m2-grd123'
TOKENS = {'figma_token': 'example-figma-token-0123', 'github_token': 'example-github-token'}
READY = {'status': 'ready', 'checks': []}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


class World:
    """What a stub store read and wrote: default's META (its status can change under the lock), its tokens, the
    plugins' writes and enables, the runs recorded, and the lock's takes and releases."""

    def __init__(self, script) -> None:
        self.meta: dict[str, Any] | None = {'status': script.m1.MIGRATING, 'created_by': script.MIGRATION_ACTOR}
        self.tokens: dict[str, Any] = {}
        self.writes: list[str] = []
        self.runs: list[dict[str, Any]] = []
        self.taken: list[str] = []
        self.released: list[str] = []
        self.on_take: list[Any] = []

    def take(self, holder: str) -> None:
        self.taken.append(holder)
        for happen in self.on_take:
            happen()

    def record(self, _holder: str, report: dict[str, Any]) -> bool:
        self.runs.append(dict(report))
        return True

    def save_tokens(self, _ws: str, tokens: dict[str, Any]) -> None:
        self.writes.append('design-tools')
        self.tokens = dict(tokens)


def _store(script, world: World, **more: Any):
    return script.Store(
        default_holder=lambda: WS, meta=lambda _ws: world.meta, first_item_time=lambda: None,
        operator=lambda: 'role/operator', take_lock=world.take, release_lock=world.released.append,
        create=lambda _at: WS, record_run=world.record, migration_key=lambda _ws, _create: b'k' * 32,
        design_secret=lambda: dict(TOKENS), default_design_tools=lambda _ws: dict(world.tokens),
        save_design_tools=world.save_tokens, **more)


def _design_tools(script, store, *, apply: bool = True, dry_run=READY) -> dict[str, Any]:
    return script.STEP_RUNS['design-tools'](store, lambda: dry_run, apply=apply, holder=HOLDER, now=script.m1.utc_now)


@pytest.fixture
def world(script):
    return World(script)


# ── design-tools: the opening refusals ──────────────────────────────────────


def test_design_tools_with_no_default_refuses_and_writes_nothing(script, world):
    report = _design_tools(script, replace(_store(script, world), default_holder=lambda: None))

    assert (report['reason'], world.writes, world.taken) == ('no_default', [], [])


def test_design_tools_with_anothers_default_refuses_naming_it(script, world):
    world.meta = {'status': 'active', 'created_by': 'sub-admin'}
    report = _design_tools(script, _store(script, world))

    assert (report['reason'], report['workspace_id'], world.writes) == ('default_taken', WS, [])


def test_design_tools_refuses_when_m1_is_not_ready(script, world):
    report = _design_tools(script, _store(script, world),
                           dry_run={'status': 'refused', 'checks': [{'name': 'quiescent', 'passed': False}]})

    assert (report['reason'], report['dry_run']['refused'], world.writes) == ('dry_run_refused', ['quiescent'], [])


# ── design-tools: the lock's paths ──────────────────────────────────────────


def test_design_tools_yields_to_an_erasure_that_waits_before_taking_the_lock(script, world):
    report = _design_tools(script, replace(_store(script, world), erasure_waiting=lambda: True))

    assert (report['reason'], world.taken, world.writes) == ('erasure_waiting', [], [])


def test_design_tools_refuses_when_another_holds_the_lock(script, world):
    def held(_holder: str) -> None:
        raise MigrationLockHeld('migration-m2-other')

    report = _design_tools(script, replace(_store(script, world), take_lock=held))

    assert (report['reason'], world.writes) == ('migration_lock', [])


def test_design_tools_releases_the_lock_it_took(script, world):
    _design_tools(script, _store(script, world))

    assert (world.taken, world.released) == ([HOLDER], [HOLDER])


def test_a_failed_release_is_said_and_the_copy_stands(script, world):
    def failing(_holder: str) -> None:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'UpdateItem')

    report = _design_tools(script, replace(_store(script, world), release_lock=failing))

    assert (report['outcome'], report['lock_released'], world.tokens) == ('design_tools_copied', False, TOKENS)


# ── default read again under the lock ───────────────────────────────────────


def test_design_tools_writes_nothing_into_a_default_opened_before_the_lock(script, world):
    world.on_take.append(lambda: world.meta.update(status='active'))
    report = _design_tools(script, _store(script, world))

    assert (report['status'], report['reason'], world.writes) == ('refused', 'default_not_migrating', [])


def test_design_tools_writes_nothing_into_a_default_deleted_before_the_lock(script, world):
    def gone() -> None:
        world.meta = None

    world.on_take.append(gone)
    report = _design_tools(script, _store(script, world))

    assert (report['reason'], world.writes) == ('default_not_migrating', [])


def _plugins_store(script, world: World, **more: Any):
    values = {'acme_reviews': {'api_key': 'example-key'}}

    def save(_ws: str, plugin: str, _values: dict[str, Any]) -> None:
        world.writes.append(plugin)

    def enable(_ws: str, plugin: str) -> str:
        world.writes.append(f'enable:{plugin}')
        return script.MIGRATION_PLUGIN_ENABLED

    return _store(script, world, ceiling=lambda: ['acme_reviews', 'other_feed'],
                  shared_secret=lambda: {f'acme_reviews_{k}': v for k, v in values['acme_reviews'].items()},
                  save_plugin_values=save, enable_plugin=enable, **more)


def _plugins(script, store) -> dict[str, Any]:
    return script.STEP_RUNS['plugins'](store, lambda: READY, apply=True, holder=HOLDER, now=script.m1.utc_now)


def test_plugins_writes_nothing_into_a_default_opened_before_the_lock(script, world):
    """Default is read again before the first plugin's settings are written, not only by each enable."""
    world.on_take.append(lambda: world.meta.update(status='active'))
    report = _plugins(script, _plugins_store(script, world))

    assert (report['reason'], world.writes) == ('default_not_migrating', [])


def test_plugins_writes_nothing_into_a_default_deleted_before_the_lock(script, world):
    def gone() -> None:
        world.meta = None

    world.on_take.append(gone)
    report = _plugins(script, _plugins_store(script, world))

    assert (report['reason'], world.writes) == ('default_not_migrating', [])


# ── an AWS fault part-way ───────────────────────────────────────────────────


def _throttled(*_args: Any) -> None:
    raise ClientError({'Error': {'Code': 'ThrottlingException'}}, 'PutParameter')


def test_a_fault_part_way_through_plugins_reports_what_was_already_written(script, world):
    """The settings were copied, then the first enable faulted: the report says so, by count and the fault's code."""
    store = _plugins_store(script, world)
    report = _plugins(script, replace(store, enable_plugin=_throttled))

    assert (report['status'], report['error_code'], report['plugins']['copied'], report['plugins']['enabled']) == (
        'error', 'ThrottlingException', 1, 0)


def test_a_fault_part_way_through_plugins_is_recorded_with_its_counts(script, world):
    store = _plugins_store(script, world)
    _plugins(script, replace(store, enable_plugin=_throttled))

    assert [(run['status'], run['plugins']['copied']) for run in world.runs] == [('error', 1)]


def test_a_fault_on_the_design_tools_write_is_reported_and_recorded(script, world):
    report = _design_tools(script, replace(_store(script, world), save_design_tools=_throttled))

    assert (report['status'], report['error_code'], report['copied'], [run['status'] for run in world.runs]) == (
        'error', 'ThrottlingException', False, ['error'])


def test_a_connection_fault_is_reported_by_its_type(script, world):
    def unreachable(*_args: Any) -> None:
        raise EndpointConnectionError(endpoint_url='https://ssm.example.invalid')

    report = _design_tools(script, replace(_store(script, world), save_design_tools=unreachable))

    assert (report['status'], report['error_code'], world.released) == ('error', 'EndpointConnectionError', [HOLDER])


def test_a_fault_still_releases_the_lock(script, world):
    _design_tools(script, replace(_store(script, world), save_design_tools=_throttled))

    assert world.released == [HOLDER]


# ── the dry run reads default ───────────────────────────────────────────────


def test_a_dry_run_refuses_when_default_holds_other_tokens(script, world):
    world.tokens = {'figma_token': 'theirs'}
    report = _design_tools(script, _store(script, world), apply=False)

    assert (report['status'], report['reason'], world.taken) == ('refused', 'design_tools_differs', [])


def test_a_dry_run_says_nothing_would_be_written_when_default_holds_the_same(script, world):
    world.tokens = dict(TOKENS)
    report = _design_tools(script, _store(script, world), apply=False)

    assert (report['outcome'], report['would_write']) == ('would_copy_design_tools', False)


def test_a_dry_run_says_the_tokens_would_be_written_into_an_empty_default(script, world):
    report = _design_tools(script, _store(script, world), apply=False)

    assert (report['outcome'], report['would_write'], world.writes) == ('would_copy_design_tools', True, [])
