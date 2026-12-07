"""``scripts/workspaces/migrate_copy.py radar``: M2's copy of the deployment's Radar into default
(docs/multi-workspace.md, the row families' "Radar"), against moto (DynamoDB and KMS).

The family ``radar`` in voc-radar: the scan's rows (``RADARSCAN`` / ``LOCK`` and ``LAST``), each brand's scan state
(``RADARSCAN#{brand}`` / ``STATE``) and release timeline (``RELEASE#{brand}`` / ``{date}#{id}``), and the settings a
workspace has of its own (``SETTINGS#radar`` / ``config``, ``brands``, ``version``). Each moves under default's prefix,
every attribute as it is. Default's hard delete reaches a brand's partitions only through the workspace's owner list
(``WS#{d}#RADAR_OWNED`` / ``{partition}``), so each is listed before its rows. A brand key not shaped like one, a row
form the family does not have, or a scan that holds its lock refuses the step. The reviews' rows and the other
settings rows are other families' (blockers). The script is loaded by path."""
from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from boto3.dynamodb.conditions import Key

from shared.radar_keys import radar_owned_pk
from shared.test.migrate_scripts import (
    dry_run_on,
    migrate_copy_script,
    one_row_a_page,
    redone_families,
    rows_by_key,
    run_copy_step,
    table_deployment,
)
from shared.ws_repo import WorkspaceScope

HOLDER = 'migration-m2-radar1'
TABLE = 'voc-radar'
STEP = 'radar'
NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
EXPIRED = int(NOW.timestamp()) - 60
ROWS = [
    {'pk': 'RADARSCAN', 'sk': 'LOCK', 'expires_at': EXPIRED},
    {'pk': 'RADARSCAN', 'sk': 'LAST', 'status': 'done', 'finished_at': '2026-12-06T09:00:00+00:00',
     'requested_by': 'sub-ada'},
    {'pk': 'RADARSCAN#acme', 'sk': 'STATE', 'last_scan_at': '2026-12-06T09:00:00+00:00', 'query_cursor': 3},
    {'pk': 'RELEASE#acme', 'sk': '2026-11-30#rel_1', 'feature': 'Offline mode', 'urls': ['https://example.com/a']},
    {'pk': 'RELEASE#acme', 'sk': '2026-12-02#rel_2', 'feature': 'Dark theme', 'urls': ['https://example.com/b']},
    {'pk': 'SETTINGS#radar', 'sk': 'config', 'cadence': 'weekly', 'max_brands': 10, 'query_cap': 30,
     'updated_by': 'ada'},
    {'pk': 'SETTINGS#radar', 'sk': 'brands', 'brands': [{'key': 'acme', 'label': 'Acme'}], 'updated_by': 'ada'},
    {'pk': 'SETTINGS#radar', 'sk': 'version', 'v': 7},
]
#: Not this step's: a review (radar_reviews, a blocker), another settings row (radar_settings_other, a blocker).
LEFT = [
    {'pk': 'RADAR#acme#2026-12', 'sk': 'REVIEW#r1', 'text': 'a review'},
    {'pk': 'SETTINGS#radar', 'sk': 'keys', 'provider': 'search'},
]


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    yield from table_deployment(script, TABLE, [*ROWS, *LEFT])


def _run(script, store, *, apply: bool = True, now: datetime = NOW) -> dict[str, Any]:
    return run_copy_step(script, STEP, store, HOLDER, apply=apply, now=lambda: now)


def _copies(dep) -> dict[tuple[str, str], dict[str, Any]]:
    return {key: row for key, row in rows_by_key(dep.tables[TABLE]).items() if key[0].startswith(f'WS#{dep.ws}#')}


def test_a_dry_run_counts_the_family_and_writes_nothing_and_a_rerun_writes_nothing_twice(script, deployment):
    report, unchanged = dry_run_on(script, deployment, TABLE, STEP, HOLDER)
    assert unchanged
    assert report.get('families') == {'radar': len(ROWS)}
    families = redone_families(script, deployment, TABLE, STEP, HOLDER)
    assert (families['radar']['copied'], families['radar']['already']) == (0, len(ROWS))


def test_every_row_moves_under_defaults_prefix_as_it_is(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome')) == ('ready', 'copied'), report
    ws = deployment.ws
    copies = _copies(deployment)
    moved = {(f'WS#{ws}#{row["pk"]}', row['sk']) for row in ROWS}
    assert moved <= set(copies)
    release = copies[f'WS#{ws}#RELEASE#acme', '2026-11-30#rel_1']
    assert (release['feature'], release['urls'], release['migrated_from']) == (
        'Offline mode', ['https://example.com/a'], {'pk': 'RELEASE#acme', 'sk': '2026-11-30#rel_1'})
    assert all((row['pk'], row['sk']) in rows_by_key(deployment.tables[TABLE]) for row in [*ROWS, *LEFT])
    sources = {(row['migrated_from']['pk'], row['migrated_from']['sk']) for row in copies.values()
               if 'migrated_from' in row and 'sk' in row['migrated_from']}
    assert not sources & {(row['pk'], row['sk']) for row in LEFT}  # the blockers' rows are not this step's


def test_each_brands_partition_is_listed_in_defaults_owner_list(script, deployment):
    _run(script, deployment.store)
    ws = deployment.ws
    owned = {sk for (pk, sk) in _copies(deployment) if pk == radar_owned_pk(WorkspaceScope(ws))}
    assert owned == {f'WS#{ws}#RADARSCAN#acme', f'WS#{ws}#RELEASE#acme'}


def test_default_s_hard_delete_reaches_every_copied_row(script, deployment):
    """jobs/workspace_delete/sweeps.py ``_radar_partitions``: the fixed partitions, each one the owner list names, the
    list: every copy is in one of them."""
    from jobs.workspace_delete import sweeps

    _run(script, deployment.store)
    table = deployment.tables[TABLE]

    def iter_query(name: str, value: str, **_kwargs: Any):
        yield from table.query(KeyConditionExpression=Key(name).eq(value))['Items']

    ctx = SimpleNamespace(scope=WorkspaceScope(deployment.ws), radar=SimpleNamespace(iter_query=iter_query))
    reached = set(sweeps._radar_partitions(ctx))
    assert {pk for pk, _sk in _copies(deployment)} <= reached


def test_each_partition_is_listed_before_any_of_its_rows_is_written(script, deployment):
    written: list[tuple[str, str]] = []
    real = deployment.store.put_copy

    def put_copy(table: str, item: dict[str, Any]) -> bool:
        written.append((str(item['pk']), str(item['sk'])))
        return real(table, item)

    _run(script, replace(deployment.store, put_copy=put_copy))
    ws = deployment.ws
    owner_list = radar_owned_pk(WorkspaceScope(ws))
    for brand_pk in (f'WS#{ws}#RADARSCAN#acme', f'WS#{ws}#RELEASE#acme'):
        first_row = min(index for index, (pk, _sk) in enumerate(written) if pk == brand_pk)
        listed = written.index((owner_list, brand_pk))
        assert listed < first_row


@pytest.mark.parametrize('apply', [True, False])
def test_a_scan_holding_its_lock_refuses_the_step_and_writes_nothing(script, deployment, apply):
    """A running scan writes the brands' state and releases while the copy walks them: the step refuses until it has
    ended (its lock expired), in the dry run too."""
    deployment.tables[TABLE].put_item(Item={'pk': 'RADARSCAN', 'sk': 'LOCK', 'expires_at': int(NOW.timestamp()) + 600})
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'radar_scan_running',
                                                                              'radar'), report
    assert _copies(deployment) == {}


@pytest.mark.parametrize('apply', [True, False])
def test_a_scan_holding_its_lock_stops_the_step_on_its_first_page_whichever_page_holds_the_lock(script, deployment,
                                                                                               apply):
    """The lock is read on every page, never only on the page the Scan returns it in: one row a page, no row is copied
    while a scan holds its lock."""
    deployment.tables[TABLE].put_item(Item={'pk': 'RADARSCAN', 'sk': 'LOCK', 'expires_at': int(NOW.timestamp()) + 600})
    store = replace(deployment.store, scan_page=one_row_a_page(deployment.store.scan_page))
    report = _run(script, store, apply=apply)
    assert (report['status'], report.get('reason')) == ('refused', 'radar_scan_running'), report
    assert _copies(deployment) == {}


def test_a_scan_that_claims_its_lock_during_the_walk_stops_the_next_page(script, deployment):
    """A scan started after the step's first page: the next page reads its lock and stops, its rows unwritten."""
    real = deployment.store.read_source
    asked: list[Any] = []
    live = {'pk': 'RADARSCAN', 'sk': 'LOCK', 'expires_at': int(NOW.timestamp()) + 600}

    def read_source(table: str, key: Any) -> Any:
        if table == TABLE and dict(key) == {'pk': 'RADARSCAN', 'sk': 'LOCK'}:
            asked.append(key)
            return live if len(asked) > 1 else real(table, key)
        return real(table, key)

    store = replace(deployment.store, read_source=read_source, scan_page=one_row_a_page(deployment.store.scan_page))
    report = _run(script, store)
    assert (report['status'], report.get('reason')) == ('refused', 'radar_scan_running'), report
    assert len(asked) == 2
    assert len({key for key in _copies(deployment) if key[0] != radar_owned_pk(WorkspaceScope(deployment.ws))}) <= 1


@pytest.mark.parametrize(('row', 'reason'), [
    ({'pk': 'RELEASE#Not A Brand', 'sk': '2026-12-01#rel_9'}, 'radar_brand_malformed'),
    ({'pk': 'RADARSCAN#acme', 'sk': 'OTHER'}, 'unknown_radar_row'),
    ({'pk': 'RADARSCAN', 'sk': 'OTHER'}, 'unknown_radar_row'),
])
@pytest.mark.parametrize('apply', [True, False])
def test_a_row_the_family_does_not_have_refuses_the_step(script, deployment, row, reason, apply):
    deployment.tables[TABLE].put_item(Item=row)
    report = _run(script, deployment.store, apply=apply)
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'radar'), report


def test_the_copies_are_defaults_rows_to_m1(script, deployment):
    _run(script, deployment.store)
    for pk, sk in _copies(deployment):
        assert script.m1.families.classify(TABLE, pk, sk) is None
