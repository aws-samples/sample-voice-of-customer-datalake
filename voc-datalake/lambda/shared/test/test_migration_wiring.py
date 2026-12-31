"""(7.603.00, piece 5d-3a) scripts/workspaces/migration_wiring.py: the cut-over's real steps built on boto3 for its
command line. The plugins the ``plugins`` route records are every plugins step's list for default (the union of
``enabled`` over every ready run record of the step, M2's and each M3 delta pass's), the participant tokens' Scan has a page cap of its own sized from the table, and the
opening's steps, the verify and the re-read are built with the run's holder and clock. Against moto where a table is
read, fakes for the AWS session elsewhere; the module is loaded by path."""
from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from types import ModuleType, SimpleNamespace
from typing import Any, Final
from unittest.mock import MagicMock

import pytest

from shared.test.migrate_scripts import LOADED_BY_MIGRATE_COPY, loaded_script
from shared.test.repo_paths import repo_root

DEFAULT: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
OTHER: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'
NOW: Final = datetime(2026, 12, 15, 20, 30, tzinfo=UTC)
LATER: Final = datetime(2026, 12, 15, 21, 45, tzinfo=UTC)


class Clock:
    """The run's clock: NOW until ``later()``, then LATER."""

    def __init__(self) -> None:
        self.at = NOW

    def __call__(self) -> datetime:
        return self.at

    def later(self) -> None:
        self.at = LATER


@pytest.fixture(scope='module')
def wiring() -> Iterator[ModuleType]:
    yield from loaded_script('migration_wiring', repo_root() / 'scripts' / 'workspaces' / 'migration_wiring.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migration_wiring', 'migrate_cutover', 'migrate_opening',
                              'migrate_open_writes', 'migration_counters', 'migration_m3_checks', 'migration_routes',
                              'migration_last_check', 'migration_last_check_tokens', 'migration_verify',
                              'migration_readback', 'migration_people', 'migration_quiet'))


@pytest.fixture
def aggregates() -> Iterator[Any]:
    from moto import mock_aws

    from shared.test.moto_tables import create_pk_sk_table

    with mock_aws():
        yield create_pk_sk_table('voc-aggregates')


def _run(aggregates: Any, at: str, step: str, status: str, ws: str, enabled: Any) -> None:
    aggregates.put_item(Item={'pk': 'MIGRATION#runs', 'sk': f'{at}#migration-m2-run', 'step': step, 'status': status,
                              'workspace_id': ws, 'enabled': enabled})


def test_the_plugins_are_every_ready_plugins_runs_for_default_m3s_deltas_included(wiring, aggregates):
    _run(aggregates, '2026-12-01T00:00:00+00:00', 'plugins', 'ready', DEFAULT, ['plugin_a'])                # M2's
    _run(aggregates, '2026-12-08T00:00:00+00:00', 'plugins', 'ready', DEFAULT, ['plugin_a', 'plugin_b'])    # a delta
    _run(aggregates, '2026-12-09T00:00:00+00:00', 'plugins', 'refused', DEFAULT, ['plugin_c'])   # not ready
    _run(aggregates, '2026-12-10T00:00:00+00:00', 'plugins', 'ready', OTHER, ['plugin_d'])      # another workspace
    _run(aggregates, '2026-12-11T00:00:00+00:00', 'members', 'ready', DEFAULT, ['plugin_e'])    # another step

    assert wiring.enabled_plugins(aggregates, DEFAULT) == ['plugin_a', 'plugin_b']


@pytest.mark.parametrize('enabled', [None, 'plugin_a', ['plugin_a', 3], ['../plugin']],
                         ids=['none', 'a-text', 'a-number', 'not-a-plugin-id'])
def test_no_plugins_run_or_a_list_that_is_not_plugin_ids_reads_as_none(wiring, aggregates, enabled):
    _run(aggregates, '2026-12-01T00:00:00+00:00', 'plugins', 'ready', DEFAULT, ['plugin_a'])
    if enabled is not None:
        _run(aggregates, '2026-12-02T00:00:00+00:00', 'plugins', 'ready', DEFAULT, enabled)
    else:
        aggregates.delete_item(Key={'pk': 'MIGRATION#runs', 'sk': '2026-12-01T00:00:00+00:00#migration-m2-run'})

    assert wiring.enabled_plugins(aggregates, DEFAULT) is None


def test_the_run_records_are_read_strongly_consistent_every_page_and_never_past_the_cap(wiring):
    pages = [{'Items': [{'step': 'plugins', 'status': 'ready', 'workspace_id': DEFAULT, 'enabled': ['plugin_a']}],
              'LastEvaluatedKey': {'pk': 'MIGRATION#runs', 'sk': 'a'}},
             {'Items': [{'step': 'plugins', 'status': 'ready', 'workspace_id': DEFAULT, 'enabled': ['plugin_b']}]}]
    table = MagicMock()
    table.query.side_effect = lambda **_request: pages[table.query.call_count - 1]

    assert wiring.enabled_plugins(table, DEFAULT) == ['plugin_a', 'plugin_b']
    requests = [call.kwargs for call in table.query.call_args_list]
    assert [request.get('ConsistentRead') for request in requests] == [True, True]
    assert requests[1].get('ExclusiveStartKey') == {'pk': 'MIGRATION#runs', 'sk': 'a'}


def test_run_records_past_the_page_cap_stop_by_their_own_name_never_as_none_recorded(wiring):
    """(7.610.00) More run-record pages than the cap is not "no plugins recorded": it stops by its own name
    (``plugin_page_cap_reached``), after exactly the cap's pages."""
    page = {'Items': [{'step': 'plugins', 'status': 'ready', 'workspace_id': DEFAULT, 'enabled': ['plugin_a']}],
            'LastEvaluatedKey': {'pk': 'MIGRATION#runs', 'sk': 'a'}}   # never a last page
    table = MagicMock()
    table.query.side_effect = lambda **_request: page
    stopped = None
    try:
        wiring.enabled_plugins(table, DEFAULT, max_pages=3)
    except wiring.routes.RouteStopped as error:
        stopped = error.reason
    assert (stopped, table.query.call_count) == ('plugin_page_cap_reached', 3)


@pytest.mark.parametrize(('items', 'size', 'floor', 'pages'), [
    (0, 0, 100, 110), (1000, 0, 5, 30), (100_000, 0, 100, 2010), (10, 500 * 1024 * 1024, 5, 1010),
    (10, 0, 100, 110)], ids=['floor', 'items', 'many-items', 'bytes', 'floor-over-items'])
def test_the_participant_tokens_page_cap_is_the_largest_of_the_floor_the_items_and_the_bytes(wiring, items, size,
                                                                                            floor, pages):
    assert wiring.scan_pages(items, size, floor=floor) == pages


@pytest.mark.parametrize(('described', 'size'), [({'Table': {'ItemCount': 4200, 'TableSizeBytes': 9000}}, (4200, 9000)),
                                                 ({'Table': {}}, (0, 0)),
                                                 ({'Table': {'ItemCount': True, 'TableSizeBytes': 'x'}}, (0, 0))],
                         ids=['counts', 'none', 'not-numbers'])
def test_the_participants_size_is_describe_tables(wiring, described, size):
    aws = MagicMock()
    aws.client.return_value.describe_table.return_value = described

    assert wiring.participants_size(aws, 'voc-participants-deployed') == size
    assert aws.client.return_value.describe_table.call_args.kwargs == {'TableName': 'voc-participants-deployed'}


def _deployment() -> SimpleNamespace:
    return SimpleNamespace(resources=[], tables={'workspaces': 'voc-workspaces-deployed'},
                           family_tables={name: f'{name}-deployed' for name in (
                               'voc-projects', 'voc-aggregates', 'voc-participants', 'voc-agents', 'voc-feedback')})


def test_the_opening_steps_carry_the_runs_plugins_caps_clock_and_one_unwrapped_key(wiring, monkeypatch):
    calls: dict[str, list[Any]] = {'key': [], 'last_check': [], 'reread': [], 'parts_at': [], 'tables': []}
    real_store = wiring.writes.dynamodb_store
    monkeypatch.setattr(wiring.writes, 'dynamodb_store', lambda resource, tables, workspaces, **more: (
        calls['tables'].append((dict(tables), workspaces, more.get('clock'))), real_store(resource, tables, workspaces,
                                                                                         **more))[1])
    real_parts = wiring.checks.last_check_parts
    monkeypatch.setattr(wiring.checks, 'last_check_parts', lambda store, key, *, at, max_pages: (
        calls['parts_at'].append((at, max_pages)), real_parts(store, key, at=at, max_pages=max_pages))[1])
    monkeypatch.setattr(wiring.cutover, 'store_for', lambda _aws, _deployment: 'the-cutover-store')
    monkeypatch.setattr(wiring.m2, 'migration_key', lambda *args: (calls['key'].append(args[3]), b'k' * 32)[1])
    monkeypatch.setattr(wiring.checks, 'last_check_all', lambda _held, holder, default, *, parts: (
        calls['last_check'].append((holder, default, len(parts))), {'status': 'ready'})[1])
    monkeypatch.setattr(wiring.checks, 'reread_participants', lambda _held, holder, default, *, at: (
        calls['reread'].append((holder, default, at)), {'status': 'ready'})[1])
    for name in ('AGGREGATES_TABLE', 'WORKSPACES_TABLE', 'AWS_DEFAULT_REGION'):
        monkeypatch.setenv(name, 'before')   # recorded, so the test's end restores it
    clock = Clock()

    steps = wiring.opening_steps_for(MagicMock(region_name='eu-west-3'), _deployment(), holder='migration-m3-run1',
                                     now=clock, max_pages=40, scan=90)
    clock.later()   # every step reads the clock when it runs, never when it is built

    assert (steps.store, steps.max_pages, steps.scan_pages, steps.now()) == ('the-cutover-store', 40, 90, LATER)
    assert calls['tables'] == [({name: f'{name}-deployed' for name in (
        'voc-projects', 'voc-aggregates', 'voc-participants', 'voc-agents')}, 'voc-workspaces-deployed', clock)]
    assert steps.key(DEFAULT) == steps.key(DEFAULT) == b'k' * 32
    assert calls['key'] == [DEFAULT]   # unwrapped once a run
    assert steps.last_check(None, 'migration-m3-run1', DEFAULT) == {'status': 'ready'}
    assert calls['last_check'] == [('migration-m3-run1', DEFAULT, 3)]   # rows, members, tokens
    # at the time it runs, and (8.00.00 review) the tokens part walking with the routes' own page cap
    assert calls['parts_at'] == [(LATER.isoformat(), 40)]
    assert steps.reread(None, 'migration-m3-run1', DEFAULT) == {'status': 'ready'}
    assert calls['reread'] == [('migration-m3-run1', DEFAULT, LATER.isoformat())]
    assert (os.environ.get('AGGREGATES_TABLE'), os.environ.get('WORKSPACES_TABLE')) == (
        'voc-aggregates-deployed', 'voc-workspaces-deployed')   # the counters' aggregator reads them at import
    assert os.environ.get('AWS_DEFAULT_REGION') == 'eu-west-3'   # and the session's region
    given = wiring.opening_steps_for(MagicMock(region_name='eu-west-3'), _deployment(), holder='migration-m3-run1',
                                     now=clock, max_pages=40, scan=90, store='the-runs-own-store')
    assert given.store == 'the-runs-own-store'   # the run's store, never one built here


def test_the_verify_runs_every_part_at_the_time_it_runs(wiring, monkeypatch):
    seen: list[Any] = []
    monkeypatch.setattr(wiring.checks, 'verify_all', lambda _held, holder, default, *, at: (
        seen.append((holder, default, at)), {'status': 'ready'})[1])
    clock = Clock()

    verify = wiring.verify_for(clock)
    clock.later()

    assert verify(None, 'migration-m3-run1', DEFAULT) == {'status': 'ready'}
    assert seen == [('migration-m3-run1', DEFAULT, LATER.isoformat())]


def test_the_opening_reads_defaults_plugins_from_the_run_records_when_asked(wiring, monkeypatch, aggregates):
    monkeypatch.setattr(wiring.cutover, 'store_for', lambda _aws, _deployment: 'the-cutover-store')
    aws = MagicMock()
    aws.resource.return_value.Table.side_effect = lambda name: aggregates if name == 'voc-aggregates-deployed' else \
        MagicMock()
    for name in ('AGGREGATES_TABLE', 'WORKSPACES_TABLE'):
        monkeypatch.setenv(name, 'before')
    steps = wiring.opening_steps_for(aws, _deployment(), holder='migration-m3-run1', now=Clock(), max_pages=40,
                                     scan=90)
    before = steps.plugins(DEFAULT)
    _run(aggregates, '2026-12-08T00:00:00+00:00', 'plugins', 'ready', DEFAULT, ['plugin_b'])   # this run's delta

    assert (before, steps.plugins(DEFAULT)) == (None, ['plugin_b'])
