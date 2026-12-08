"""``scripts/workspaces/migrate_copy.py email-intake`` and ``email-intake-dedupe``: the email inbox's rows copied into
default (docs/multi-workspace.md, "Email intake per workspace"; the Mac's 19:43 blocker families), against moto.

The inbox's workspace forms exist since E1 (7.319.00: its caps ``WS#{ws}#SETTINGS#email_intake`` / ``config``, its
counters ``WS#{ws}#EMAIL_INTAKE#stats`` / ``{day}``) and E2 (7.331.00: its dedupe rows ``WS#{ws}#email_intake#…`` in
voc-watermarks, each listed in voc-aggregates' ``WS#{ws}#WATERMARK_KEYS``); it was a blocker only for want of an M2
step. The deployment's rows move under default's prefix to exactly those keys, their ttl kept; the copied caps never
turn default's address on (``address_enabled`` is a workspace's own field). The script is loaded by path."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import boto3
import pytest

from shared.email_intake_settings import DEFAULT_CAPS, caps_from_row, workspace_config_key, workspace_stats_key
from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import copies_of, copy_deployment, migrate_copy_script, rows_by_key, run_copy_step
from shared.ws_repo import WorkspaceScope, watermark_directory_key, watermark_key

HOLDER = 'migration-m2-ei1234'
#: The caps as the settings route saves them (shared/email_intake_settings.py ``CAP_BOUNDS``), none the default.
CAPS = {'pk': 'SETTINGS#email_intake', 'sk': 'config', 'daily_cap': 350, 'sender_daily_cap': 35,
        'daily_model_calls': 600, 'updated_at': '2026-11-20T09:00:00Z'}
#: Each day's counters as the worker adds them (state.py: ``received``, ``model_calls``), each with its ttl.
STATS = [{'pk': 'EMAIL_INTAKE#stats', 'sk': '2026-12-05', 'received': 12, 'model_calls': 10, 'ttl': 1772500000},
         {'pk': 'EMAIL_INTAKE#stats', 'sk': '2026-12-06', 'received': 3, 'model_calls': 3, 'ttl': 1772586400}]
#: Another family in voc-aggregates (the settings step's): never this step's.
BRAND = {'pk': 'SETTINGS#brand', 'sk': 'config', 'name': 'Acme Widgets'}
#: The inbox's dedupe rows, one of each kind the worker writes (lambda/email_intake/state.py's docstring), with the
#: fields it writes (string sets among them) and each its ttl.
DEDUPE = [{'source': 'email_intake#thread#t-1', 'hashes': {'h1', 'h2'}, 'messages': 2, 'last_seen': '2026-12-05T10:00:00Z',
           'ttl': 1772500000},
          {'source': 'email_intake#subject#sj-1', 'thread_id': 't-1', 'last_seen': '2026-12-05T10:00:00Z',
           'ttl': 1766200000},
          {'source': 'email_intake#content#c-1', 'thread_id': 't-1', 'ttl': 1766200000},
          {'source': 'email_intake#message#m-1', 'seen_at': '2026-12-05T10:00:00Z', 'ttl': 1770000000},
          {'source': 'email_intake#forward#f-1', 'forwards': 1, 'forwarded_by': {'example.com'}, 'item_id': 'fb_9',
           'ttl': 1780000000},
          {'source': 'email_intake#sender#s-1#2026-12-06', 'count': 2, 'ttl': 1765000000}]
#: A plugin's watermark in the same table: the ``watermarks`` step's, never this one's.
PLUGIN = {'source': 'webscraper#example-site', 'value': '2026-11-30T08:00:00Z'}
#: Another workspace's dedupe row: never the deployment's, filtered out of the copy's Scan.
THEIRS = {'source': 'WS#ws_7ZZZZZZZZZZZZZZZZZZZZZZZZZ#email_intake#thread#t-9', 'ttl': 1772500000}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def inbox(script):
    yield from copy_deployment(script, (CAPS, *STATS, BRAND))


def _dedupe_store(rows: list[Mapping[str, Any]]) -> Any:
    """voc-watermarks keyed on ``source`` alone, holding ``rows`` (inside moto): copy_deployment's pk + sk stand-in
    is dropped first."""
    resource = boto3.resource('dynamodb', region_name='us-east-1')
    resource.Table('voc-watermarks').delete()
    made = resource.create_table(  # voc-watermarks' one key, as the core stack makes it: ``source``, no sort key
        TableName='voc-watermarks', BillingMode='PAY_PER_REQUEST',
        AttributeDefinitions=[{'AttributeName': 'source', 'AttributeType': 'S'}],
        KeySchema=[{'AttributeName': 'source', 'KeyType': 'HASH'}])
    with made.batch_writer() as batch:
        for row in rows:
            batch.put_item(Item=dict(row))
    return made


def _pk_sk(key: Mapping[str, str]) -> tuple[str, str]:
    return key['pk'], key['sk']


@pytest.fixture
def dedupe(script):
    for found in copy_deployment(script, (), tables={'voc-watermarks': ()}):
        found.watermarks = _dedupe_store([*DEDUPE, PLUGIN, THEIRS])
        yield found


def _sources(table: Any) -> dict[str, dict[str, Any]]:
    return {item['source']: item for item in table.scan()['Items']}


def _copied_dedupe(found) -> dict[str, dict[str, Any]]:
    prefix = f'WS#{found.ws}#'
    return {source: row for source, row in _sources(found.watermarks).items() if source.startswith(prefix)}


def _recorded(put: Any, puts: list[tuple[str, str]]) -> Any:
    """``put`` that first notes each (table, the row's ``source`` or ``sk``) it is given, in order."""
    return lambda table, item: puts.append((table, str(item.get('source') or item['sk']))) or put(table, item)


# ---- the caps and counters (voc-aggregates) ----

def test_the_step_is_the_families_own_on_voc_aggregates(script):
    assert script.COPY_STEPS['email-intake'] == ('voc-aggregates', ('email_intake',))
    assert ('voc-aggregates', 'email_intake') in script.m1.families.STEPPED


def test_a_dry_run_counts_the_inbox_rows_and_writes_nothing(script, inbox):
    before = rows_by_key(inbox.aggregates)
    report = run_copy_step(script, 'email-intake', inbox.store, HOLDER, apply=False)

    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy', {'email_intake': 3})
    assert rows_by_key(inbox.aggregates) == before


def test_the_caps_and_each_days_counters_land_on_the_keys_the_inbox_reads_in_default(script, inbox):
    """E1's settings route and E2's worker read default's inbox at ``workspace_config_key`` and
    ``workspace_stats_key``: the copies are there, and nothing else of this step's is."""
    report = run_copy_step(script, 'email-intake', inbox.store, HOLDER)
    ws = inbox.ws

    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert set(copies_of(inbox)) == {_pk_sk(workspace_config_key(ws)),
                                     _pk_sk(workspace_stats_key(ws, '2026-12-05')),
                                     _pk_sk(workspace_stats_key(ws, '2026-12-06'))}


def test_the_copies_keep_their_fields_and_ttl_and_name_their_source(script, inbox):
    """Default's inbox enforces the deployment's caps (read as the worker reads them, ``caps_from_row``; none is the
    default) and shows its counters, each day's ttl kept."""
    run_copy_step(script, 'email-intake', inbox.store, HOLDER)
    copies = copies_of(inbox)
    caps = copies[_pk_sk(workspace_config_key(inbox.ws))]
    day = copies[_pk_sk(workspace_stats_key(inbox.ws, '2026-12-05'))]

    assert caps_from_row(caps) == {'daily_cap': 350, 'sender_daily_cap': 35, 'daily_model_calls': 600} != DEFAULT_CAPS
    assert (caps['migrated_from'], MIGRATED_AT in caps) == ({'pk': 'SETTINGS#email_intake', 'sk': 'config'}, True)
    assert (day['received'], day['model_calls'], day['ttl']) == (12, 10, 1772500000)


def test_the_copied_caps_leave_defaults_address_off(script, inbox):
    """``address_enabled`` is a workspace's own field (E1), absent in the deployment's row: the copy adds none, so
    default's address stays off until its admins turn it on (and claim its slug)."""
    run_copy_step(script, 'email-intake', inbox.store, HOLDER)
    caps = copies_of(inbox)[_pk_sk(workspace_config_key(inbox.ws))]

    assert 'address_enabled' not in caps
    assert not any(str(pk).startswith(('EMAIL_INBOX#', f'WS#{inbox.ws}#EMAIL_INBOX#')) for pk, _sk in
                   rows_by_key(inbox.aggregates))


def test_other_families_and_the_deployments_rows_stay(script, inbox):
    run_copy_step(script, 'email-intake', inbox.store, HOLDER)
    rows = rows_by_key(inbox.aggregates)

    assert (f'WS#{inbox.ws}#SETTINGS#brand', 'config') not in rows   # the settings step's family
    assert all((row['pk'], row['sk']) in rows for row in (CAPS, *STATS, BRAND))   # nothing deleted


def test_a_rerun_writes_nothing_twice(script, inbox):
    """A second walk of the same rows (its finished checkpoint removed) finds every copy already there."""
    run_copy_step(script, 'email-intake', inbox.store, HOLDER)
    inbox.workspaces.delete_item(Key={'pk': f'WS#{inbox.ws}', 'sk': 'MIGRATION#voc-aggregates#email-intake'})
    again = run_copy_step(script, 'email-intake', inbox.store, HOLDER)

    assert again['families']['email_intake'] == {'read': 3, 'copied': 0, 'already': 3, 'changed': 0, 'listed': 0,
                                                 'listed_already': 0}


# ---- the dedupe rows (voc-watermarks) ----

def test_the_dedupe_step_is_the_families_own_on_voc_watermarks(script):
    assert script.COPY_STEPS['email-intake-dedupe'] == ('voc-watermarks', ('email_intake',))
    assert ('voc-watermarks', 'email_intake') in script.m1.families.STEPPED


def test_each_dedupe_row_lands_on_the_key_the_worker_reads_in_default_with_its_ttl(script, dedupe):
    """lambda/email_intake/state.py ``IntakeState._key`` in a workspace: ``watermark_key(scope, 'email_intake',
    tail)``."""
    report = run_copy_step(script, 'email-intake-dedupe', dedupe.store, HOLDER)
    scope = WorkspaceScope(dedupe.ws)
    copied = _copied_dedupe(dedupe)

    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert set(copied) == {watermark_key(scope, 'email_intake', row['source'].removeprefix('email_intake#'))
                           for row in DEDUPE}
    thread = copied[watermark_key(scope, 'email_intake', 'thread#t-1')]
    forward = copied[watermark_key(scope, 'email_intake', 'forward#f-1')]
    assert (thread['hashes'], thread['messages'], thread['ttl'], thread['migrated_from']) == (
        {'h1', 'h2'}, 2, 1772500000, {'source': 'email_intake#thread#t-1'})
    assert (forward['forwarded_by'], forward['item_id']) == ({'example.com'}, 'fb_9')   # the string sets kept


def test_each_dedupe_row_is_listed_in_defaults_watermark_directory_before_it(script, dedupe):
    """Default's hard delete finds a workspace's watermarks through ``WS#{d}#WATERMARK_KEYS`` (the worker lists each
    first, ``IntakeState._listed``): every copy is listed, and its listing is put before it."""
    puts: list[tuple[str, str]] = []
    report = run_copy_step(script, 'email-intake-dedupe', replace(dedupe.store, put_copy=_recorded(
        dedupe.store.put_copy, puts)), HOLDER)
    scope = WorkspaceScope(dedupe.ws)
    listed = {(row['pk'], row['sk']) for row in copies_of(dedupe).values()}

    assert listed == {_pk_sk(watermark_directory_key(scope, 'email_intake', row['source'].removeprefix(
        'email_intake#'))) for row in DEDUPE}
    assert report['families'] == {'email_intake': {'read': 6, 'copied': 6, 'already': 0, 'changed': 0, 'listed': 6,
                                                   'listed_already': 0}}
    assert puts.index(('voc-aggregates', 'email_intake#thread#t-1')) < puts.index(
        ('voc-watermarks', watermark_key(scope, 'email_intake', 'thread#t-1')))


def test_each_directory_row_expires_the_workers_margin_after_its_row(script, dedupe):
    """E2's worker puts each directory row with ``ttl`` = its row's + ``DIRECTORY_MARGIN`` (state.py ``_listed``), so
    the directory never outgrows the rows that can still exist: the copy's listings expire the same way."""
    from email_intake.state import DIRECTORY_MARGIN

    run_copy_step(script, 'email-intake-dedupe', dedupe.store, HOLDER)
    scope = WorkspaceScope(dedupe.ws)
    rows = copies_of(dedupe)
    margin = int(DIRECTORY_MARGIN.total_seconds())

    for row in DEDUPE:
        key = _pk_sk(watermark_directory_key(scope, 'email_intake', row['source'].removeprefix('email_intake#')))
        assert rows[key]['ttl'] == row['ttl'] + margin, key


def test_the_plugins_watermark_and_another_workspaces_row_are_left_alone(script, dedupe):
    run_copy_step(script, 'email-intake-dedupe', dedupe.store, HOLDER)
    sources = _sources(dedupe.watermarks)

    assert watermark_key(WorkspaceScope(dedupe.ws), 'webscraper', 'example-site') not in sources
    assert sources[THEIRS['source']] == THEIRS
    assert all(row['source'] in sources for row in (*DEDUPE, PLUGIN))   # nothing deleted


# ---- default's delete reaches every copy ----

def test_defaults_delete_sweeps_the_inbox_copies_as_its_settings_and_watermarks():
    """A pin, not a red-first test (it holds without this change): M1's both-ways test maps ``email_intake`` to the delete's ``settings`` (SWEPT_AS): the delete sweeps a
    workspace's ``SETTINGS#email_intake`` partition and its stats partition (sweeps.py ``_settings``), and its dedupe
    rows through the watermark directory every copy above is listed in."""
    from jobs.workspace_delete import sweeps
    from shared.test.repo_paths import repo_root

    assert 'email_intake' in sweeps.WORKSPACE_SETTINGS_KINDS
    source = (repo_root() / 'lambda' / 'jobs' / 'workspace_delete' / 'sweeps.py').read_text(encoding='utf-8')
    settings = source[source.index('def _settings('):]
    assert 'inbox.workspace_stats_key(ctx.scope.ws' in settings[:settings.index('\ndef ', 1)]


def test_a_dedupe_row_whose_ttl_is_not_a_number_refuses_the_step_named_and_writes_nothing(script):
    """A directory row's expiry is its row's ttl + the worker's margin: a ttl that is not a number (a string, a bool)
    cannot give one, so the step refuses, named, rather than list a row that never expires or crash unnamed."""
    for found in copy_deployment(script, (), tables={'voc-watermarks': ()}):
        found.watermarks = _dedupe_store([{'source': 'email_intake#thread#t-2', 'ttl': '1772500000'}])
        dry = run_copy_step(script, 'email-intake-dedupe', found.store, HOLDER, apply=False)
        report = run_copy_step(script, 'email-intake-dedupe', found.store, HOLDER)

        for run in (dry, report):
            assert (run.get('status'), run.get('reason'), run.get('family')) == (
                'refused', script.copier.INTAKE_TTL_NOT_A_NUMBER, 'email_intake')
        assert _copied_dedupe(found) == {}
        assert copies_of(found) == {}


@pytest.mark.parametrize('ttl', ['1772500000', True, 1.5e9])
def test_the_listing_itself_refuses_a_ttl_that_is_not_a_number(script, ttl):
    """The listing's own guard, behind the transform's (which refuses such a row first in a step): ``listing_of`` never
    gives a directory row whose expiry is not the row's number plus the margin."""
    item = {'source': 'email_intake#thread#t-3', 'ttl': ttl}
    with pytest.raises(script.copier.ItemRefused, match=script.copier.INTAKE_TTL_NOT_A_NUMBER):
        script.copier.listing_of('voc-watermarks', 'email_intake', item, 'ws_01ARZ3NDEKTSV4RRFFQ69G5FAV')
