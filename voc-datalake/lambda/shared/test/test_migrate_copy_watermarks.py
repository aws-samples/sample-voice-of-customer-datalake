"""``scripts/workspaces/migrate_copy.py watermarks``: 3h-M2, the plugins' watermarks copied into default
(docs/multi-workspace.md, the row families' "Plugins, credentials and watermarks"), against moto (DynamoDB and KMS).

voc-watermarks is keyed on ``source`` alone (no sort key): a deployment watermark ``{plugin}#{key}`` moves to
``WS#{d}#{plugin}#{key}`` (shared/ws_repo.py ``watermark_key``), each listed first in voc-aggregates'
``WS#{d}#WATERMARK_KEYS`` / ``{plugin}#{key}`` (``watermark_directory_key``), the directory default's hard delete reads.
The email intake's dedupe rows in the same table are another family (a blocker until its own step) and stay. The
script is loaded by path."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import boto3
import pytest

from shared.migration_writes import MIGRATED_AT
from shared.test.migrate_scripts import copies_of, copy_deployment, migrate_copy_script, run_copy_step
from shared.ws_repo import WorkspaceScope, watermark_directory_key, watermark_key

HOLDER = 'migration-m2-wm1234'
WATERMARKS = [
    {'source': 'webscraper#example-site', 'value': '2026-11-30T08:00:00Z', 'updated_at': '2026-11-30T08:01:00Z'},
    {'source': 'app_reviews_ios#a1#reviews', 'value': '2026-11-29T00:00:00Z'},
]
#: The email intake's dedupe row (migration_families.py: its own family, a blocker): never this step's.
INTAKE = {'source': 'email_intake#message-1', 'value': 'seen'}
#: Another workspace's watermark: never the deployment's, filtered out of the copy's Scan.
THEIRS = {'source': 'WS#ws_7ZZZZZZZZZZZZZZZZZZZZZZZZZ#webscraper#example-site', 'value': '2026-11-01T00:00:00Z'}


def _watermarks_table(rows: list[Mapping[str, Any]]) -> Any:
    """voc-watermarks as the core stack makes it: ``source`` its one key. Called inside moto."""
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    dynamodb.Table('voc-watermarks').delete()  # copy_deployment's pk + sk stand-in, replaced by the real shape
    table = dynamodb.create_table(TableName='voc-watermarks', BillingMode='PAY_PER_REQUEST',
                                  KeySchema=[{'AttributeName': 'source', 'KeyType': 'HASH'}],
                                  AttributeDefinitions=[{'AttributeName': 'source', 'AttributeType': 'S'}])
    for row in rows:
        table.put_item(Item=dict(row))
    return table


def _sources(table: Any) -> dict[str, dict[str, Any]]:
    return {item['source']: item for item in table.scan()['Items']}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


def _deployment(script, rows):
    for found in copy_deployment(script, (), tables={'voc-watermarks': ()}):
        found.watermarks = _watermarks_table(rows)
        yield found


@pytest.fixture
def deployment(script):
    yield from _deployment(script, (*WATERMARKS, INTAKE, THEIRS))


def _run(script, store, *, apply: bool = True) -> dict[str, Any]:
    return run_copy_step(script, 'watermarks', store, HOLDER, apply=apply)


def _copied(deployment) -> dict[str, dict[str, Any]]:
    prefix = f'WS#{deployment.ws}#'
    return {source: row for source, row in _sources(deployment.watermarks).items() if source.startswith(prefix)}


def test_a_dry_run_counts_the_watermarks_only_and_writes_nothing(script, deployment):
    before = _sources(deployment.watermarks)
    report = _run(script, deployment.store, apply=False)

    assert (report['status'], report['outcome'], report['families']) == ('ready', 'would_copy', {'watermarks': 2})
    assert _sources(deployment.watermarks) == before


def test_each_watermark_is_copied_under_defaults_key(script, deployment):
    report = _run(script, deployment.store)

    assert (report['status'], report['outcome']) == ('ready', 'copied')
    assert set(_copied(deployment)) == {f'WS#{deployment.ws}#webscraper#example-site',
                                        f'WS#{deployment.ws}#app_reviews_ios#a1#reviews'}


def test_the_copy_keeps_the_value_and_names_its_source(script, deployment):
    _run(script, deployment.store)
    copy = _copied(deployment)[f'WS#{deployment.ws}#webscraper#example-site']

    assert (copy['value'], copy['migrated_from'], MIGRATED_AT in copy) == (
        '2026-11-30T08:00:00Z', {'source': 'webscraper#example-site'}, True)


def test_the_copied_key_is_the_one_a_workspaces_ingestor_reads(script, deployment):
    """plugins/_shared/base_ingestor.py ``_watermark_source`` in default: ``watermark_key(scope, plugin, key)``."""
    _run(script, deployment.store)

    assert watermark_key(WorkspaceScope(deployment.ws), 'webscraper', 'example-site') in _copied(deployment)


def test_each_watermark_is_listed_in_defaults_directory(script, deployment):
    _run(script, deployment.store)
    scope = WorkspaceScope(deployment.ws)
    listed = {(row['pk'], row['sk']) for row in copies_of(deployment).values()}

    assert listed == {tuple(watermark_directory_key(scope, 'webscraper', 'example-site').values()),
                      tuple(watermark_directory_key(scope, 'app_reviews_ios', 'a1#reviews').values())}


def test_the_directory_row_names_its_source_and_nothing_else(script, deployment):
    _run(script, deployment.store)
    (row, *_) = [row for row in copies_of(deployment).values() if row['sk'] == 'webscraper#example-site']

    assert (set(row), row['migrated_from']) == ({'pk', 'sk', 'migrated_from', MIGRATED_AT},
                                                {'source': 'webscraper#example-site'})


def test_the_report_counts_the_listings(script, deployment):
    report = _run(script, deployment.store)

    assert report['families'] == {'watermarks': {'read': 2, 'copied': 2, 'already': 0, 'changed': 0, 'listed': 2,
                                                 'listed_already': 0}}


def test_the_directory_row_goes_in_before_the_watermark_it_lists(script, deployment):
    """The ingestor's order (``set_watermark`` lists, then writes): a stop between the two leaves a listed key with
    no watermark, never a copied watermark default's hard delete cannot find."""
    written: list[tuple[str, str]] = []
    real = deployment.store.put_copy

    def recording(table: str, item: Mapping[str, Any]) -> bool:
        written.append((table, str(item.get('source') or item['sk'])))
        return real(table, item)

    _run(script, replace(deployment.store, put_copy=recording))
    ws = deployment.ws

    assert written.index(('voc-aggregates', 'webscraper#example-site')) < written.index(
        ('voc-watermarks', f'WS#{ws}#webscraper#example-site'))


def test_the_email_intakes_rows_are_not_copied(script, deployment):
    _run(script, deployment.store)

    assert not any('email_intake' in source for source in _copied(deployment))


def test_another_workspaces_watermark_is_left_as_it_is(script, deployment):
    _run(script, deployment.store)

    assert _sources(deployment.watermarks)[THEIRS['source']] == THEIRS


def test_nothing_is_deleted_from_the_deployments_keys(script, deployment):
    _run(script, deployment.store)
    sources = _sources(deployment.watermarks)

    assert all(row['source'] in sources for row in (*WATERMARKS, INTAKE))


def _checkpoint_lost(*_args: Any) -> None:
    """A checkpoint write that fails: the run stops after its page's puts."""
    raise RuntimeError('the checkpoint write failed')


def test_a_rerun_of_a_page_writes_nothing_twice(script, deployment):
    """A run that stops after its page's puts, before its checkpoint: the rerun finds each listing and each copy
    already there and writes nothing twice."""
    cut = replace(deployment.store, put_checkpoint=_checkpoint_lost)
    with pytest.raises(RuntimeError, match='checkpoint'):
        _run(script, cut)
    again = _run(script, deployment.store)

    assert again['families']['watermarks'] == {'read': 2, 'copied': 0, 'already': 2, 'changed': 0, 'listed': 0,
                                               'listed_already': 2}


#: Five watermarks of one plugin, read one item a Scan page (the page size patched to 1): the walk's cursor is keyed
#: on ``source`` alone, the table's one key, and the checkpoint keeps it between runs.
MANY = [{'source': f'webscraper#site-{n}', 'value': f'2026-11-2{n}T00:00:00Z'} for n in range(5)]


@pytest.fixture
def many(script, monkeypatch):
    monkeypatch.setattr(script.copier, 'SCAN_LIMIT', 1)
    yield from _deployment(script, (*MANY, THEIRS))


def test_a_walk_over_many_pages_copies_and_lists_every_watermark_once(script, many):
    report = _run(script, many.store)

    assert (report['outcome'], report['families']['watermarks']) == (
        'copied', {'read': 5, 'copied': 5, 'already': 0, 'changed': 0, 'listed': 5, 'listed_already': 0})


def test_a_walk_stopped_by_its_page_cap_resumes_from_its_cursor(script, many):
    first = run_copy_step(script, 'watermarks', many.store, HOLDER, max_pages=2)
    rest = _run(script, many.store)

    assert (first['outcome'], rest['outcome'], len(_copied(many)), len(copies_of(many))) == (
        'more_pages', 'copied', 5, 5)


@pytest.fixture
def unnamed(script):
    """A watermark whose ``source`` names no plugin (no ``#``): no ingestor writes one, and default has no key for it."""
    yield from _deployment(script, ({'source': 'orphan', 'value': 'x'},))


def test_a_watermark_naming_no_plugin_stops_the_step_by_name(script, unnamed):
    report = _run(script, unnamed.store)

    assert (report.get('status'), report.get('reason'), report.get('family')) == (
        'refused', 'watermark_without_plugin', 'watermarks')


def test_a_watermark_naming_no_plugin_is_refused_by_the_dry_run_too(script, unnamed):
    report = _run(script, unnamed.store, apply=False)

    assert (report.get('status'), report.get('reason')) == ('refused', 'watermark_without_plugin')


def test_a_watermark_naming_no_plugin_leaves_nothing_written(script, unnamed):
    _run(script, unnamed.store)

    assert (_copied(unnamed), copies_of(unnamed)) == ({}, {})
