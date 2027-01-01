"""3h-M3-3b part 3 (first half), the cut-over's delta for sources deleted since M2 (docs/multi-workspace.md, the
cut-over's step 2): ``delta-gone``, M3's delta pass only, walks every copy table's items of default, reads each copy's
source again, and judges what is gone by family (``GONE_POLICY``): a family whose copy is kept (the feedback items)
stops M3 (``delta_source_gone``), a family an owner may delete is refused until its delete is built
(``delta_not_built``: since 7.543.00 every placed one is, so it guards one placed later), a family no policy
names is refused (``delta_gone_unplaced``). It reads only, resumable under
the pass's own checkpoints, and names no key. Against moto (DynamoDB and KMS), through the store's real wiring."""
from __future__ import annotations

import dataclasses
import json
from datetime import datetime
from typing import Any, Final

import pytest
from botocore.exceptions import ClientError

from shared.test.delta_world import delta_tables
from shared.test.migrate_scripts import READY_DRY_RUN, copy_deployment, migrate_copy_script, rows_by_key

HOLDER: Final = 'migration-m3-abc123'
FREEZE: Final = '2026-12-07T22:00:00+00:00'
AT: Final = '2026-12-01T10:00:00+00:00'
MEMORY: Final = {'pk': 'MEM#company', 'sk': 'm1'}


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """The migration's default with three copies whose source is still there: a settings kind, a feedback item and a
    conversation."""
    for found in copy_deployment(script, (), tables=delta_tables(script)):
        found.tables['voc-aggregates'] = found.aggregates
        for table, key in (('voc-aggregates', {'pk': 'SETTINGS#brand', 'sk': 'config'}),
                           ('voc-feedback', {'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f1'}),
                           ('voc-conversations', {'pk': 'USER#u1', 'sk': 'CONV#c1'})):
            _with_copy(found, table, key)
        yield found


def _with_copy(deployment, table: str, key: dict[str, str]) -> None:
    """``key``'s source item in the deployment, and the migration's copy of it in default."""
    rows = deployment.tables[table]
    rows.put_item(Item={**key, 'text': 'source'})
    rows.put_item(Item={'pk': f"WS#{deployment.ws}#{key['pk']}", 'sk': key['sk'], 'text': 'source',
                        'migrated_from': dict(key), 'migrated_at': AT})


def _gone(deployment, table: str, key: dict[str, str]) -> None:
    deployment.tables[table].delete_item(Key=key)


def _run(script, store: Any, *, delta: str = FREEZE, apply: bool = True, max_pages: int = 100) -> dict[str, Any]:
    return script.STEP_RUNS['delta-gone'](dataclasses.replace(store, delta=delta), lambda: READY_DRY_RUN, apply=apply,
                                          holder=HOLDER, now=script.m1.utc_now, max_pages=max_pages)


def test_outside_the_delta_the_step_refuses_before_any_read(script, deployment):
    report = _run(script, deployment.store, delta='')
    assert (report['status'], report.get('reason')) == ('refused', 'delta_only')


def test_with_every_source_still_there_the_walk_passes_and_counts_the_copies(script, deployment):
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome'), report['read']) == ('ready', 'checked', 3)


def test_a_gone_feedback_item_stops_m3_by_family_and_names_no_key(script, deployment):
    """The feedback items' copies are never deleted by the delta: a source gone there is a difference, a stop."""
    _gone(deployment, 'voc-feedback', {'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f1'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('gone')) == ('refused', 'delta_source_gone',
                                                                             {'feedback': 1})
    assert 'SOURCE#s1' not in str(report)
    assert rows_by_key(deployment.tables['voc-feedback'])  # the copy kept


def test_a_gone_memory_stops_m3_and_is_kept(script, deployment):
    """No writer in the deployment deletes a memory (7.517.00): a gone one is a hand edit, stopping M3, its copy
    kept."""
    _with_copy(deployment, 'voc-memory', MEMORY)
    _gone(deployment, 'voc-memory', MEMORY)
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('gone')) == ('refused', 'delta_source_gone',
                                                                             {'memory': 1})
    assert (f'WS#{deployment.ws}#MEM#company', 'm1') in rows_by_key(deployment.tables['voc-memory'])


def test_a_gone_source_in_a_family_no_policy_names_is_refused_first(script, deployment):
    """A family with no policy is never guessed, and it is named before any other family's refusal."""
    _gone(deployment, 'voc-aggregates', {'pk': 'SETTINGS#brand', 'sk': 'config'})
    _gone(deployment, 'voc-feedback', {'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f1'})
    report = _run(script, deployment.store)
    assert (report.get('reason'), report.get('gone')) == ('delta_gone_unplaced', {'feedback': 1, 'settings': 1})


def test_an_item_the_migration_did_not_copy_and_a_listing_row_are_not_judged(script, deployment):
    rows = deployment.aggregates
    rows.put_item(Item={'pk': f'WS#{deployment.ws}#SETTINGS#own', 'sk': 'config'})  # written in default
    rows.put_item(Item={'pk': f'WS#{deployment.ws}#LIST', 'sk': 'x', 'migrated_from': {'pk': 'GONE'},
                        'migrated_at': AT})  # a listing row: its partition only
    report = _run(script, deployment.store)
    assert (report['status'], report['read']) == ('ready', 3)


def _paged(store: Any, size: int) -> Any:
    """``store`` with its default scan answering ``size`` copies a page, keyed as DynamoDB's own cursor is (the last
    key read, so deletes behind it move nothing; moto's small tables come back whole)."""
    scan = store.scan_default

    def page(table: str, ws: str, cursor: Any) -> Any:
        items, _after = scan(table, ws, None)
        rest = sorted((item for item in items
                       if cursor is None or (item['pk'], item['sk']) > (cursor['pk'], cursor['sk'])),
                      key=lambda item: (item['pk'], item['sk']))
        found = rest[:size]
        return found, ({'pk': found[-1]['pk'], 'sk': found[-1]['sk']} if len(rest) > size else None)

    return dataclasses.replace(store, scan_default=page)


def test_the_walk_resumes_from_the_passs_own_checkpoints(script, deployment):
    paged = _paged(deployment.store, 1)
    second = {'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f2'}
    _with_copy(deployment, 'voc-feedback', second)
    for key in ({'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f1'}, second):  # two pages of one table, both gone
        _gone(deployment, 'voc-feedback', key)
    first = _run(script, paged, max_pages=1)
    assert (first['status'], first.get('outcome'), first['pages']) == ('ready', 'more_pages', 1)
    last = first
    for _ in range(24):   # the tables' pages, then the object half's (7.603.00: one empty page per bucket's walk)
        last = _run(script, paged, max_pages=1)
        if last.get('outcome') != 'more_pages':
            break
    assert (last.get('reason'), last.get('gone'), last['read']) == ('delta_source_gone', {'feedback': 2}, 4)
    key = script.copier.checkpoint_key(deployment.ws, 'voc-feedback', f'delta-gone#delta#{FREEZE}')
    # refused, the walk's checkpoint is back at its start (7.532.00): the next run judges again
    row = rows_by_key(deployment.workspaces)[key['pk'], key['sk']]
    assert (row['done'], row['gone'], row['read'], 'cursor' in row) == (False, {}, 0, False)


def test_a_dry_run_names_the_tables_and_writes_nothing(script, deployment):
    before = rows_by_key(deployment.workspaces)
    report = _run(script, deployment.store, apply=False)
    assert (report['status'], report.get('outcome')) == ('ready', 'would_copy')
    assert set(report['tables']) >= {'voc-feedback', 'voc-conversations', 'voc-aggregates'}
    assert rows_by_key(deployment.workspaces) == before


def test_every_copied_family_is_placed_or_named_unplaced_and_never_both(script):
    """A family a copy step gains is refused until it is placed: the two lists hold every copied family, once."""
    copied = {name for _table, names in script.COPY_STEPS.values() for name in names}
    assert set(script.GONE_POLICY) | script.GONE_UNPLACED == copied
    assert not set(script.GONE_POLICY) & script.GONE_UNPLACED
    assert set(script.GONE_POLICY.values()) <= {'delete', 'expire', 'stop'}
    assert {family for family, rule in script.GONE_POLICY.items() if rule != 'stop'} >= script.GONE_APPLIED


@pytest.mark.parametrize(('table', 'key', 'reason', 'family'), [
    ('voc-radar', {'pk': 'RADAR#acme#ITEMS#2026-11', 'sk': '2026-11-30#r1'}, 'delta_source_gone', 'radar_reviews'),
    ('voc-radar', {'pk': 'RELEASE#acme', 'sk': '2026-11-30#rel_1'}, 'delta_source_gone', 'radar'),
    ('voc-agents', {'pk': 'AGENT#ag_1', 'sk': 'META'}, 'delta_source_gone', 'agents'),  # never deleted: archived
    ('voc-agents', {'pk': 'AGENT#ag_1', 'sk': 'RUN#ar_1'}, 'delta_source_gone', 'agent_runs'),
    ('voc-aggregates', {'pk': 'PRIORITIZATION', 'sk': 'ROW#p1'}, 'delta_gone_unplaced', 'board'),
], ids=['radar-review', 'radar-release', 'agent', 'agent-run', 'board'])
def test_the_families_the_copy_steps_gained_are_judged_by_their_place(script, deployment, table, key, reason,
                                                                      family):
    """The Radar's rows are kept (a gone source stops M3), and so are an agent and its runs (the deployment never
    deletes one, it archives it: 7.517.00); the board waits to be placed (7.440.00's carry, the lead's 01:18
    table)."""
    _with_copy(deployment, table, key)
    _gone(deployment, table, key)
    report = _run(script, deployment.store)
    if reason is None:
        assert (report['status'], report.get('outcome'), report.get('deleted')) == ('ready', 'applied',
                                                                                   {family: 1}), report
    else:
        assert (report['status'], report.get('reason'), report.get('gone')) == ('refused', reason, {family: 1}), report


def test_a_gone_engineering_agent_row_is_seen_under_its_scoped_head(script, deployment):
    """voc-agents' engineering rows are copied under ``CONNECTIONS#{d}``, not ``WS#{d}#``: the walk reads them too."""
    rows = deployment.tables['voc-agents']
    rows.put_item(Item={'pk': f'CONNECTIONS#{deployment.ws}', 'sk': 'CI#c', 'migrated_at': AT,
                        'migrated_from': {'pk': 'CONNECTIONS#default', 'sk': 'CI#c'}})  # its source gone
    report = _run(script, deployment.store)
    assert (report.get('reason'), report.get('gone')) == ('delta_source_gone', {'engineering': 1})  # stop (01:18 (b))


def test_a_gone_watermark_is_read_by_its_own_key(script, deployment):
    """voc-watermarks is keyed on ``source`` alone: its copies are found and their sources read by it."""
    import boto3

    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    deployment.tables['voc-watermarks'].delete()
    marks = dynamodb.create_table(TableName='voc-watermarks', BillingMode='PAY_PER_REQUEST',
                                  KeySchema=[{'AttributeName': 'source', 'KeyType': 'HASH'}],
                                  AttributeDefinitions=[{'AttributeName': 'source', 'AttributeType': 'S'}])
    marks.put_item(Item={'source': 'webscraper#k1'})
    marks.put_item(Item={'source': f'WS#{deployment.ws}#webscraper#k1', 'migrated_at': AT,
                         'migrated_from': {'source': 'webscraper#k1'}})
    marks.put_item(Item={'source': f'WS#{deployment.ws}#webscraper#k2', 'migrated_at': AT,
                         'migrated_from': {'source': 'webscraper#k2'}})  # its source gone
    report = _run(script, deployment.store)
    assert (report.get('reason'), report.get('gone'), report['read']) == ('delta_gone_unplaced', {'watermarks': 1}, 5)


def test_a_kept_familys_gone_source_is_named_before_the_deletes_not_built(script, deployment):
    _gone(deployment, 'voc-feedback', {'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f1'})
    _gone(deployment, 'voc-conversations', {'pk': 'USER#u1', 'sk': 'CONV#c1'})
    report = _run(script, deployment.store)
    assert (report.get('reason'), report.get('gone')) == ('delta_source_gone', {'conversations': 1, 'feedback': 1})


def test_a_throttle_mid_walk_is_the_steps_named_error(script, deployment):
    from botocore.exceptions import ClientError

    def throttled(_table: str, _keys: Any) -> bool:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'GetItem')

    report = _run(script, dataclasses.replace(deployment.store, source_exists=throttled))
    assert (report['status'], report.get('error_code')) == ('error', 'ProvisionedThroughputExceededException')


class _Recording:
    """A table recording each request it is asked and answering ``answer`` (moto does not show how a read was asked)."""

    def __init__(self, answer: dict[str, Any]) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.answer = answer

    def scan(self, **request: Any) -> dict[str, Any]:
        self.calls.append(('scan', request))
        return self.answer

    def get_item(self, **request: Any) -> dict[str, Any]:
        self.calls.append(('get_item', request))
        return self.answer


def test_the_default_scan_reads_strongly_consistent_a_page_at_a_time_under_every_prefix(script):
    table = _Recording({'Items': [], 'LastEvaluatedKey': {'pk': 'next'}})
    _items, after = script.scan_default_page(table, 'ws_x', {'pk': 'from'}, 25, prefixes=['WS#ws_x#', 'CONNECTIONS#ws_x'])
    assert table.calls == [('scan', {
        'ConsistentRead': True, 'Limit': 25, 'ExclusiveStartKey': {'pk': 'from'},
        'FilterExpression': 'begins_with(#partition, :p0) OR begins_with(#partition, :p1)',
        'ExpressionAttributeNames': {'#partition': 'pk'},
        'ExpressionAttributeValues': {':p0': 'WS#ws_x#', ':p1': 'CONNECTIONS#ws_x'}})]
    assert after == {'pk': 'next'}


def test_m2s_scan_asks_what_it_asked_before_the_shared_scan(script):
    table = _Recording({'Items': []})
    script.scan_page(table, None, 10)
    assert table.calls == [('scan', {
        'ConsistentRead': True, 'FilterExpression': 'NOT begins_with(#partition, :ws)',
        'ExpressionAttributeNames': {'#partition': 'pk'}, 'ExpressionAttributeValues': {':ws': 'WS#ws_'},
        'Limit': 10})]
    watermarks = _Recording({'Items': []})
    script.scan_page(watermarks, {'source': 'from'}, keys=('source',))  # its own partition attribute, a cursor
    assert watermarks.calls == [('scan', {
        'ConsistentRead': True, 'FilterExpression': 'NOT begins_with(#partition, :ws)',
        'ExpressionAttributeNames': {'#partition': 'source'}, 'ExpressionAttributeValues': {':ws': 'WS#ws_'},
        'ExclusiveStartKey': {'source': 'from'}})]


def test_a_sources_read_is_strongly_consistent_by_its_tables_keys(script):
    table = _Recording({})
    assert script.read_item(table, {'source': 'webscraper#k1', 'other': 'x'}, keys=('source',)) is None
    assert table.calls == [('get_item', {'Key': {'source': 'webscraper#k1'}, 'ConsistentRead': True})]


# ── 3b-1: the apply (the expiring families), once nothing that stops M3 is gone ─

CIRCUIT: Final = {'pk': 'CIRCUIT#webscraper', 'sk': 'TRIPPED'}
CIRCUIT_TWO: Final = {'pk': 'CIRCUIT#appstore', 'sk': 'TRIPPED'}
METHOD: Final = {'pk': 'WEB_REVIEWS#METHODS', 'sk': 'example.com'}
IMPORT_RUN: Final = {'pk': 'IMPORT_RUN#s1', 'sk': 'RUN#1'}
IMPORT_RUN_TWO: Final = {'pk': 'IMPORT_RUN#s1', 'sk': 'RUN#2'}


def _gone_copy(deployment, key: dict[str, str], **fields: Any) -> None:
    """``key``'s copy in default (with ``fields``), its source gone from the deployment."""
    _with_copy(deployment, 'voc-aggregates', key)
    if fields:
        copy_key = {'pk': f"WS#{deployment.ws}#{key['pk']}", 'sk': key['sk']}
        deployment.aggregates.update_item(
            Key=copy_key, UpdateExpression='SET ' + ', '.join(f'#{n} = :{n}' for n in fields),
            ExpressionAttributeNames={f'#{n}': n for n in fields},
            ExpressionAttributeValues={f':{n}': value for n, value in fields.items()})
    _gone(deployment, 'voc-aggregates', key)


def _copy_key(deployment, key: dict[str, str]) -> tuple[str, str]:
    return f"WS#{deployment.ws}#{key['pk']}", key['sk']


def _held(deployment, key: dict[str, str]) -> bool:
    return _copy_key(deployment, key) in rows_by_key(deployment.aggregates)


@pytest.mark.parametrize('key', [CIRCUIT, METHOD])
def test_a_copy_whose_source_goes_by_design_expires(script, deployment, key):
    """A breaker that closes, a method re-checked: the copy goes too, with no tombstone, counted ``expired``."""
    _gone_copy(deployment, key)

    report = _run(script, deployment.store)

    family = 'circuits' if key is CIRCUIT else 'web_review_methods'
    assert (report['status'], report.get('outcome'), report['expired']) == ('ready', 'applied', {family: 1})
    assert not _held(deployment, key)
    tombstones = [row for row in rows_by_key(deployment.aggregates) if 'AUDIT#tombstone' in row[0]]
    assert not tombstones


def test_an_import_run_with_its_ttl_expires_and_one_without_stops(script, deployment):
    """A legacy run expired on its ttl: its copy expires too (3b-3); one with no ttl gone is no expiry: M3 stops, both
    the ttl'd one (already expired by the first freeze) and that one kept as they are."""
    _gone_copy(deployment, IMPORT_RUN, ttl=1700000000)
    report = _run(script, deployment.store)
    assert (report['status'], report.get('outcome'), report['expired']) == ('ready', 'applied', {'import_runs': 1})
    assert not _held(deployment, IMPORT_RUN)

    _gone_copy(deployment, IMPORT_RUN_TWO)
    report = _run(script, deployment.store, delta='frz-2')
    assert (report.get('reason'), report.get('gone')) == ('delta_source_gone', {'import_runs#no_ttl': 1})
    assert _held(deployment, IMPORT_RUN_TWO)


@pytest.mark.parametrize('ttl', ['0', True], ids=['string', 'bool'])
def test_an_import_run_whose_ttl_is_no_number_is_no_expiry_and_stops(script, deployment, ttl):
    """A gone import run whose copy's ``ttl`` is a string or a bool, which DynamoDB's sweep ignores: no expiry could
    have taken it, so it counts as one with no ttl and M3 stops, the copy kept, never deleted untombstoned."""
    _gone_copy(deployment, IMPORT_RUN_TWO, ttl=ttl)
    report = _run(script, deployment.store)
    assert (report.get('reason'), report.get('gone')) == ('delta_source_gone', {'import_runs#no_ttl': 1})
    assert _held(deployment, IMPORT_RUN_TWO)


def test_a_ttld_and_a_no_ttl_import_run_gone_in_one_freeze_stop_and_keep_both(script, deployment):
    """Both gone in the same freeze: the walk's verdict comes before any apply, so M3 stops on the one with no ttl, the
    ttl'd one kept too, nothing expired (the refusal has no ``expired`` count at all)."""
    _gone_copy(deployment, IMPORT_RUN, ttl=1700000000)
    _gone_copy(deployment, IMPORT_RUN_TWO)

    report = _run(script, deployment.store)

    assert (report['status'], report.get('reason'), report.get('gone')) == (
        'refused', 'delta_source_gone', {'import_runs': 1, 'import_runs#no_ttl': 1})
    assert 'expired' not in report
    assert (_held(deployment, IMPORT_RUN), _held(deployment, IMPORT_RUN_TWO)) == (True, True)


SUMMARY: Final = {'pk': 'IMPORT_RUN', 'sk': '2026-01-05T10:00:00+00:00#run_a1'}
DETAIL: Final = {'pk': 'IMPORT_RUN#run_a1', 'sk': 'RUN'}
#: A ttl far after any run's time: a row still live.
LATER_TTL: Final = 4102444800


def _set_ttl(deployment, key: dict[str, str], ttl: int) -> None:
    """``key``'s copy in default given ``ttl``."""
    deployment.aggregates.update_item(Key=dict(zip(('pk', 'sk'), _copy_key(deployment, key), strict=True)),
                                      UpdateExpression='SET #t = :t', ExpressionAttributeNames={'#t': 'ttl'},
                                      ExpressionAttributeValues={':t': ttl})


def test_an_import_runs_summary_expires_with_its_detail(script, deployment):
    """The summary is how default's hard delete and export find the detail: both go, the detail first."""
    _gone_copy(deployment, SUMMARY, ttl=1700000000)
    _gone_copy(deployment, DETAIL, ttl=1700000000)

    report = _run(script, deployment.store)

    assert (report['status'], report['expired']) == ('ready', {'import_runs': 2})
    assert (_held(deployment, SUMMARY), _held(deployment, DETAIL)) == (False, False)


def test_a_summary_whose_detail_is_still_in_the_deployment_waits_and_keeps_both(script, deployment):
    """The ttl sweep took the summary's source, not the detail's yet: the summary is never removed before its detail
    (an orphan the hard delete and the export could not find), counted ``waiting``; its own ttl removes it later."""
    _gone_copy(deployment, SUMMARY, ttl=1700000000)
    _with_copy(deployment, 'voc-aggregates', DETAIL)
    _set_ttl(deployment, DETAIL, LATER_TTL)  # a live detail, as a real one: its 90 days not yet over

    report = _run(script, deployment.store)

    assert (report['status'], report['expired'], report['waiting']) == ('ready', {}, {'import_runs': 1})
    assert (_held(deployment, SUMMARY), _held(deployment, DETAIL)) == (True, True)
    run = next(row for key, row in rows_by_key(deployment.aggregates).items() if key[0] == 'MIGRATION#runs'
               and row.get('step') == 'delta-gone' and row.get('outcome') == 'applied')
    assert run['waiting'] == {'import_runs': 1}


def test_a_detail_whose_ttl_has_passed_goes_with_its_summary_while_its_source_lingers(script, deployment):
    """The sweep's lag: the run's two rows share their ttl, so a detail past it is the same expiry, its source's row
    not swept yet; both go, nothing waits."""
    _gone_copy(deployment, SUMMARY, ttl=1700000000)
    _with_copy(deployment, 'voc-aggregates', DETAIL)
    _set_ttl(deployment, DETAIL, 1700000000)

    report = _run(script, deployment.store)

    assert (report['expired'], 'waiting' in report) == ({'import_runs': 2}, False)
    assert (_held(deployment, SUMMARY), _held(deployment, DETAIL)) == (False, False)


def test_a_stop_between_the_details_delete_and_its_summarys_keeps_the_details_count(script, deployment):
    """The detail's expiry is noted at once: a fault on the summary's delete, then the rerun, counts both."""
    from botocore.exceptions import ClientError

    _gone_copy(deployment, SUMMARY, ttl=1700000000)
    _gone_copy(deployment, DETAIL, ttl=1700000000)
    real = deployment.store.delete_copy
    summary_pk, _sk = _copy_key(deployment, SUMMARY)

    def faults_on_the_summary(table: str, copy: Any) -> Any:
        if copy['pk'] == summary_pk:
            raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'x'}}, 'DeleteItem')
        return real(table, copy)

    stopped = _run(script, dataclasses.replace(deployment.store, delete_copy=faults_on_the_summary))
    report = _run(script, deployment.store)

    assert (stopped['status'], report['expired']) == ('error', {'import_runs': 2})
    assert (_held(deployment, SUMMARY), _held(deployment, DETAIL)) == (False, False)


def test_a_summary_with_no_detail_in_default_and_a_detail_alone_each_expire(script, deployment):
    other = {'pk': 'IMPORT_RUN#run_b2', 'sk': 'RUN'}
    _gone_copy(deployment, SUMMARY, ttl=1700000000)
    _gone_copy(deployment, other, ttl=1700000000)

    report = _run(script, deployment.store)

    assert report['expired'] == {'import_runs': 2}
    assert (_held(deployment, SUMMARY), _held(deployment, other)) == (False, False)


def test_a_detail_changed_between_its_read_and_its_delete_stops_the_family_and_is_kept(script, deployment):
    """The detail expired through its summary only while it is the migration's copy read: one changed in between (the
    read answering marks the copy no longer holds) fails the delete's condition and stops the family."""
    _gone_copy(deployment, SUMMARY, ttl=1700000000)
    _gone_copy(deployment, DETAIL, ttl=1700000000)
    detail_pk, _sk = _copy_key(deployment, DETAIL)
    real = deployment.store.read_copy

    def stale(table: str, key: Any) -> Any:
        found = real(table, key)
        if found is not None and found['pk'] == detail_pk:
            return {**found, 'migrated_at': '2000-01-01T00:00:00+00:00'}
        return found

    report = _run(script, dataclasses.replace(deployment.store, read_copy=stale))

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs',
                                                                             'import_runs')
    assert (_held(deployment, SUMMARY), _held(deployment, DETAIL)) == (True, True)


def _in_order(deployment, keys: list[dict[str, str]]) -> Any:
    """``scan_default`` answering voc-aggregates' copies of ``keys`` one a page, in that order (moto's own order is
    its own); every other table as it is."""
    real = deployment.store.scan_default
    wanted = [_copy_key(deployment, key) for key in keys]

    def scan(table: str, ws: str, cursor: Any) -> Any:
        if table != 'voc-aggregates':
            return real(table, ws, cursor)
        index = int((cursor or {}).get('i', 0))
        rows = rows_by_key(deployment.aggregates)
        while index < len(wanted) and wanted[index] not in rows:
            index += 1
        if index >= len(wanted):
            return [], None
        return [rows[wanted[index]]], ({'i': str(index + 1)} if index + 1 < len(wanted) else None)

    return scan


@pytest.mark.parametrize('detail_first', [False, True], ids=['summary-first', 'detail-first'])
def test_the_detail_on_a_page_of_its_own_expires_once_whichever_the_walk_meets_first(script, deployment,
                                                                                     detail_first):
    _gone_copy(deployment, SUMMARY, ttl=1700000000)
    _gone_copy(deployment, DETAIL, ttl=1700000000)
    order = [DETAIL, SUMMARY] if detail_first else [SUMMARY, DETAIL]

    report = _run(script, dataclasses.replace(deployment.store, scan_default=_in_order(deployment, order)))

    assert report['expired'] == {'import_runs': 2}
    assert (_held(deployment, SUMMARY), _held(deployment, DETAIL)) == (False, False)


def test_a_redone_page_counts_its_waiting_summary_once(script, deployment):
    """A stop after the waiting summary, then the rerun: ``waiting`` is the page's, counted at its end, once."""
    from botocore.exceptions import ClientError

    passing = {'pk': 'IMPORT_RUN#run_b2', 'sk': 'RUN'}  # its delete checkpoints the page's counts mid-page
    other = {'pk': 'IMPORT_RUN#run_c3', 'sk': 'RUN'}
    _gone_copy(deployment, SUMMARY, ttl=1700000000)
    _with_copy(deployment, 'voc-aggregates', DETAIL)
    _set_ttl(deployment, DETAIL, LATER_TTL)
    _gone_copy(deployment, passing, ttl=1700000000)
    _gone_copy(deployment, other, ttl=1700000000)
    order = _in_order(deployment, [SUMMARY, passing, other])
    real = deployment.store.delete_copy
    other_pk, _sk = _copy_key(deployment, other)
    calls: list[int] = []

    def faults_once(table: str, copy: Any) -> Any:
        if copy['pk'] == other_pk and not calls:
            calls.append(1)
            raise ClientError({'Error': {'Code': 'InternalServerError', 'Message': 'x'}}, 'DeleteItem')
        return real(table, copy)

    def one_page(table: str, ws: str, cursor: Any) -> Any:
        if table != 'voc-aggregates':
            return order(table, ws, cursor)
        rows: list[Any] = []
        for index in range(3):
            found, _next = order(table, ws, {'i': str(index)})
            rows.extend(row for row in found if row not in rows)
        return rows, None

    store = dataclasses.replace(deployment.store, scan_default=one_page, delete_copy=faults_once)
    stopped = _run(script, store)
    report = _run(script, store)

    assert (stopped['status'], report['waiting'], report['expired']) == ('error', {'import_runs': 1},
                                                                         {'import_runs': 2})


def test_a_row_at_the_details_key_that_is_not_the_migrations_copy_stops_the_family(script, deployment):
    _gone_copy(deployment, SUMMARY, ttl=1700000000)
    deployment.aggregates.put_item(Item={'pk': f'WS#{deployment.ws}#{DETAIL["pk"]}', 'sk': 'RUN', 'own': True})

    report = _run(script, deployment.store)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs',
                                                                             'import_runs')
    assert _held(deployment, SUMMARY)


@pytest.mark.parametrize('item', [{'ttl': 'soon'}, {'ttl': None}, {}, {'ttl': '0'}, {'ttl': True}],
                         ids=['not-a-number', 'null', 'absent', 'a-string-number', 'a-bool'])
def test_a_ttl_that_is_no_epoch_is_never_taken_for_passed(script, item):
    assert script.ttl_passed(item, '2026-12-08T00:00:00+00:00') is False


def test_a_ttl_passes_at_its_own_second_and_not_before(script):
    """As the import history's readers take a row for gone (shared/import_runs.py: live while ``ttl > now``)."""
    at = '2026-12-08T00:00:00+00:00'
    epoch = int(datetime.fromisoformat(at).timestamp())
    assert (script.ttl_passed({'ttl': epoch}, at), script.ttl_passed({'ttl': epoch + 1}, at)) == (True, False)


def test_a_summary_names_its_runs_detail_and_no_other_row_does(script):
    assert script.run_detail_of(SUMMARY) == DETAIL
    assert script.run_detail_of(DETAIL) is None
    assert script.run_detail_of({'pk': 'IMPORT_RUN', 'sk': 'no-run-id#'}) is None


@pytest.mark.parametrize(('table', 'key', 'reason'), [
    ('voc-projects', {'pk': 'DOCSHARE#sh_1', 'sk': 'META'}, 'delta_source_gone'),  # a review link of no deleted project
    ('voc-projects', {'pk': 'PROJECT#p1', 'sk': 'PERSONA#pp1'}, 'delta_source_gone'),  # of a project with no META
    ('voc-feedback', {'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f1'}, 'delta_source_gone'),  # kept: stop
])
def test_nothing_expires_while_any_gone_source_stops_m3(script, deployment, table, key, reason):
    """Fail-closed over the whole walk: one gone source the apply cannot carry stops it before any delete."""
    _gone_copy(deployment, CIRCUIT)
    if table == 'voc-projects':  # a delete family's copy, which the apply would delete
        _with_copy(deployment, table, key)
    _gone(deployment, table, key)

    report = _run(script, deployment.store)

    assert report.get('reason') == reason
    assert _held(deployment, CIRCUIT)


def test_a_refused_judgement_is_judged_again_by_the_next_run_once_its_cause_is_gone(script, deployment):
    """A refused walk leaves no done checkpoint behind: once the operator has dealt with what stopped it (here the
    gone source back), the next run of the same freeze walks and judges again and applies, rather than refusing for
    good on the counts it kept."""
    key = {'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f1'}
    _with_copy(deployment, 'voc-feedback', key)
    _gone(deployment, 'voc-feedback', key)
    assert _run(script, deployment.store).get('reason') == 'delta_source_gone'
    deployment.tables['voc-feedback'].put_item(Item={**key, 'text': 'source'})  # the operator's restore

    again = _run(script, deployment.store)

    assert (again['status'], again.get('outcome')) == ('ready', 'checked')


def test_a_reset_that_stops_keeps_the_refused_verdict_in_its_report(script, deployment):
    """A fault while the refused walk's checkpoints are written back to their start ends the run as an error with
    the verdict still in its report (``judged``, the counts): the cause of M3's stop is never lost."""
    key = {'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f1'}
    _with_copy(deployment, 'voc-feedback', key)
    _gone(deployment, 'voc-feedback', key)
    store = deployment.store

    def put_checkpoint(row: Any, records: Any) -> Any:
        if row.get('gone') == {} and row.get('done') is False and 'cursor' not in row:  # the reset's write
            raise ClientError({'Error': {'Code': 'ThrottlingException', 'Message': 'slow down'}}, 'PutItem')
        return store.put_checkpoint(row, records)

    report = _run(script, dataclasses.replace(store, put_checkpoint=put_checkpoint))

    assert (report['status'], report.get('judged'), report.get('gone')) == (
        'error', 'delta_source_gone', {'feedback': 1})


def test_a_rerun_after_the_apply_expires_nothing_more_and_reports_the_same(script, deployment):
    _gone_copy(deployment, CIRCUIT)
    first = _run(script, deployment.store)
    again = _run(script, deployment.store)
    assert (again.get('outcome'), again['expired']) == (first.get('outcome'), first['expired']) == (
        'applied', {'circuits': 1})


def test_a_source_back_by_the_apply_keeps_its_copy(script, deployment):
    """The apply reads every source again: one there again is not deleted."""
    _gone_copy(deployment, CIRCUIT)
    store = deployment.store
    seen: list[Any] = []

    def back_on_the_second_read(table: str, keys: Any) -> bool:
        seen.append(dict(keys))
        if dict(keys) == CIRCUIT and seen.count(CIRCUIT) == 2:
            deployment.aggregates.put_item(Item={**CIRCUIT, 'text': 'source'})
        return store.source_exists(table, keys)

    report = _run(script, dataclasses.replace(store, source_exists=back_on_the_second_read))

    assert report['expired'] == {}
    assert _held(deployment, CIRCUIT)


@pytest.mark.parametrize('changed', [{'migrated_at': '2000-01-01T00:00:00+00:00'},
                                     {'migrated_from': {'pk': 'CIRCUIT#other', 'sk': 'TRIPPED'}}])
def test_a_copy_changed_since_the_walk_read_it_stops_the_family_and_is_kept(script, deployment, changed):
    """Both halves of the delete's condition: the copy read must still be the migration's copy at its key."""
    _gone_copy(deployment, CIRCUIT)
    scan = deployment.store.scan_default

    def read_changed(table: str, ws: str, cursor: Any) -> Any:
        items, after = scan(table, ws, cursor)
        return [{**item, **changed} if item.get('pk', '').endswith('CIRCUIT#webscraper') else item
                for item in items], after

    store = dataclasses.replace(deployment.store, scan_default=read_changed,
                                source_exists=lambda _table, keys: dict(keys) != CIRCUIT
                                and deployment.store.source_exists(_table, keys))
    report = _run(script, store)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs',
                                                                             'circuits')
    assert _held(deployment, CIRCUIT)


def test_a_hold_lost_before_a_delete_stops_the_apply_with_the_copy_kept(script, deployment):
    _gone_copy(deployment, CIRCUIT)
    renewals: list[str] = []

    def lost_on_the_apply(holder: str) -> bool:
        renewals.append(holder)
        return False

    store = dataclasses.replace(deployment.store, renew_lock=lost_on_the_apply)
    report = _run(script, store)

    assert (report['status'], report.get('reason')) == ('refused', 'migration_lock')
    assert renewals
    assert _held(deployment, CIRCUIT)


def test_a_page_redone_after_a_stop_keeps_the_counts_of_what_it_already_deleted(script, deployment):
    """Two expiring copies on one page, the second's delete refused: the first's count is checkpointed at once, so
    the rerun (the page redone, the first copy no longer there) still counts both."""
    _gone_copy(deployment, CIRCUIT)
    _gone_copy(deployment, CIRCUIT_TWO)
    store = deployment.store
    calls: list[int] = []

    def once_then_refuse(table: str, copy: Any) -> bool:
        calls.append(1)
        return store.delete_copy(table, copy) if len(calls) == 1 else False

    first = _run(script, dataclasses.replace(store, delete_copy=once_then_refuse))
    assert first.get('reason') == 'family_differs'
    report = _run(script, store)
    assert (report.get('outcome'), report['expired']) == ('applied', {'circuits': 2})


def test_the_apply_keeps_its_own_checkpoints_and_its_page_cap(script, deployment):
    _gone_copy(deployment, CIRCUIT)
    walk = _run(script, deployment.store, max_pages=len(script.gone_tables()))  # the walk's pages: one a table
    assert walk.get('outcome') == 'more_pages'  # the apply's first page is past the cap
    _run(script, deployment.store)
    key = script.copier.checkpoint_key(deployment.ws, 'voc-aggregates', f'delta-gone-apply#delta#{FREEZE}')
    row = rows_by_key(deployment.workspaces)[key['pk'], key['sk']]
    assert (row['done'], row['applied']) == (True, {'circuits#expired': 1})


def test_the_run_record_keeps_what_expired(script):
    assert {'gone', 'read', 'expired', 'deleted'} <= set(script.RUN_FIELDS)


def test_the_policy_places_the_expiring_and_the_kept_runs_families(script):
    policy = script.GONE_POLICY
    assert {family: policy[family] for family in ('circuits', 'import_runs', 'web_review_methods', 'source_runs',
                                                 'scraper_runs', 'engineering', 'feedback_forms')} == {
        'circuits': 'expire', 'import_runs': 'expire', 'web_review_methods': 'expire', 'source_runs': 'stop',
        'scraper_runs': 'stop', 'engineering': 'stop', 'feedback_forms': 'delete'}
    assert {'circuits', 'web_review_methods', 'conversations', 'import_runs', 'participant_asks',
            'feedback_forms', 'library', 'company_personas', 'docshares', 'projects',
            'briefs', 'brief_subscribers', 'brief_preferences', 'brief_citations'} == script.GONE_APPLIED
    assert {'import_runs'} == script.EXPIRES_BY_TTL


def test_a_copy_its_own_ttl_swept_before_the_delete_counts_expired(script, deployment):
    """The delete's condition fails on a copy no longer there (DynamoDB's sweep came first): expired, not a stop."""
    _gone_copy(deployment, CIRCUIT)
    store = deployment.store

    def swept_first(table: str, copy: Any) -> bool:
        deployment.aggregates.delete_item(Key={'pk': copy['pk'], 'sk': copy['sk']})
        return store.delete_copy(table, copy)

    report = _run(script, dataclasses.replace(store, delete_copy=swept_first))
    assert (report.get('outcome'), report['expired']) == ('applied', {'circuits': 1})


def test_a_stop_mid_page_redoes_that_page_and_keeps_every_count(script, deployment):
    """Pages of two copies, the first page's second delete refused once after its first went: the rerun redoes that
    page from its own cursor (not the next page's), so all three expire and are counted."""
    third = {'pk': 'CIRCUIT#third', 'sk': 'TRIPPED'}
    for key in (CIRCUIT, CIRCUIT_TWO, third):
        _gone_copy(deployment, key)
    store = deployment.store
    deletes: list[int] = []

    def refuse_the_second(table: str, copy: Any) -> bool:
        deletes.append(1)
        return False if len(deletes) == 2 else store.delete_copy(table, copy)

    paged = _paged(store, 2)
    first = _run(script, dataclasses.replace(paged, delete_copy=refuse_the_second))
    assert first.get('reason') == 'family_differs'
    report = _run(script, paged)
    assert (report.get('outcome'), report['expired']) == ('applied', {'circuits': 3})


def test_a_throttled_delete_is_raised_not_taken_for_a_changed_copy(script):
    """Only a failed condition answers False; any other error of the delete goes up, to the step's named error."""
    from botocore.exceptions import ClientError

    class Throttled:
        def delete_item(self, **_request: Any) -> None:
            raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'DeleteItem')

    copy = {'pk': 'WS#ws_x#CIRCUIT#webscraper', 'sk': 'TRIPPED', 'migrated_at': AT,
            'migrated_from': {'pk': 'CIRCUIT#webscraper', 'sk': 'TRIPPED'}}
    with pytest.raises(ClientError):
        script.delete_ours(Throttled(), copy)


# ── 3b-2: the listing families, each copy with its tombstone and its listing row ─

CONVERSATION: Final = {'pk': 'USER#u1', 'sk': 'CONV#c1'}
CONVERSATION_TWO: Final = {'pk': 'USER#u1', 'sk': 'CONV#c2'}


def _listed(script, deployment, table: str, family: str, source: dict[str, str]) -> tuple[str, str]:
    """The listing row the copy step put for ``source``'s partition in default (with its marks), and its key."""
    listing = script.copier.listing_of(table, family, source, deployment.ws)
    listed_in = script.copier.listing_table(table, family)
    deployment.tables[listed_in].put_item(Item={**listing, 'migrated_at': AT})
    return listing['pk'], listing['sk']


def _tombstones_of(deployment) -> dict[str, dict[str, Any]]:
    return {row['sk']: row for (pk, sk), row in rows_by_key(deployment.workspaces).items()
            if pk == f'WS#{deployment.ws}' and sk.startswith('MIGRATION#tombstone#')}


def test_a_gone_conversation_goes_with_its_tombstone_and_its_users_listing(script, deployment):
    source = CONVERSATION
    listing = _listed(script, deployment, 'voc-conversations', 'conversations', source)
    _gone(deployment, 'voc-conversations', source)

    report = _run(script, deployment.store)

    assert (report['status'], report.get('outcome'), report['deleted']) == ('ready', 'applied', {'conversations': 1})
    rows = rows_by_key(deployment.tables['voc-conversations'])
    assert (f'WS#{deployment.ws}#USER#u1', 'CONV#c1') not in rows
    assert listing not in rows  # the user's partition is empty in default: its conversant row goes too
    [(sk, tombstone)] = _tombstones_of(deployment).items()
    assert sk.startswith('MIGRATION#tombstone#conversations#')
    assert 'USER#u1' not in sk  # the source's keys only by a keyed digest
    assert 'CONV#c1' not in sk
    assert (tombstone['state'], set(tombstone)) == ('deleted', {'pk', 'sk', 'family', 'holder', 'release', 'at',
                                                                'reason', 'state'})
    assert (tombstone['holder'], tombstone['reason'], tombstone['release']) == (
        HOLDER, 'source_gone_since_m2', script.m1.checkout_version())


def test_a_listing_whose_partition_still_holds_a_copy_is_kept(script, deployment):
    """One of the user's two conversations gone: its copy goes, the user's conversant row stays."""
    _with_copy(deployment, 'voc-conversations', CONVERSATION_TWO)
    listing = _listed(script, deployment, 'voc-conversations', 'conversations', CONVERSATION)
    _gone(deployment, 'voc-conversations', CONVERSATION)

    report = _run(script, deployment.store)

    assert report['deleted'] == {'conversations': 1}
    rows = rows_by_key(deployment.tables['voc-conversations'])
    assert listing in rows
    assert (f'WS#{deployment.ws}#USER#u1', 'CONV#c2') in rows


def test_a_refused_delete_leaves_no_tombstone(script, deployment):
    """A copy changed since it was read stops the family; its pending tombstone is removed, so none stands for a delete
    that did not happen."""
    _gone(deployment, 'voc-conversations', CONVERSATION)
    store = deployment.store
    report = _run(script, dataclasses.replace(store, delete_copy=lambda _table, _copy: False))
    assert (report.get('reason'), report.get('family')) == ('family_differs', 'conversations')
    assert not _tombstones_of(deployment)


def test_a_pending_tombstone_left_by_a_stop_is_confirmed_by_the_completed_apply(script, deployment):
    """The copy deleted, then a stop before its tombstone's confirmation: the rerun no longer sees the copy, and the
    completed apply confirms every pending tombstone left (each is a delete that went through)."""
    _gone(deployment, 'voc-conversations', CONVERSATION)
    store = deployment.store
    from botocore.exceptions import ClientError

    def lost(_row: Any) -> None:
        raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'PutItem')

    first = _run(script, dataclasses.replace(store, save_tombstone=lost))
    assert first['status'] == 'error'
    assert [row['state'] for row in _tombstones_of(deployment).values()] == ['pending']

    report = _run(script, store)

    assert report.get('outcome') == 'applied'
    assert [row['state'] for row in _tombstones_of(deployment).values()] == ['deleted']


def test_a_listing_row_the_migration_did_not_write_is_never_dropped(script, deployment):
    """A conversant row with no migration marks (default wrote it itself) stays, its partition empty or not."""
    listing = script.copier.listing_of('voc-conversations', 'conversations', CONVERSATION,
                                       deployment.ws)
    deployment.tables['voc-conversations'].put_item(Item={'pk': listing['pk'], 'sk': listing['sk']})
    _gone(deployment, 'voc-conversations', CONVERSATION)
    report = _run(script, deployment.store)
    assert report['deleted'] == {'conversations': 1}
    assert (listing['pk'], listing['sk']) in rows_by_key(deployment.tables['voc-conversations'])


def test_a_refused_listing_delete_stops_the_family(script, deployment):
    listing = _listed(script, deployment, 'voc-conversations', 'conversations', CONVERSATION)
    _gone(deployment, 'voc-conversations', CONVERSATION)
    store = deployment.store

    def refuse_the_listing(table: str, copy: Any) -> bool:
        return False if copy['sk'] == listing[1] else store.delete_copy(table, copy)

    report = _run(script, dataclasses.replace(store, delete_copy=refuse_the_listing))
    assert (report.get('reason'), report.get('family')) == ('family_differs', 'conversations')
    assert listing in rows_by_key(deployment.tables['voc-conversations'])


def _throttled_delete(_table: str, _copy: Any) -> bool:
    raise ClientError({'Error': {'Code': 'ProvisionedThroughputExceededException'}}, 'DeleteItem')


def _stopped_before_the_delete(script: Any, deployment: Any) -> Any:
    """A gone conversation whose delete is throttled: the run stops with its tombstone pending. The store, to run
    again."""
    _gone(deployment, 'voc-conversations', CONVERSATION)
    store = deployment.store
    assert _run(script, dataclasses.replace(store, delete_copy=_throttled_delete))['status'] == 'error'
    assert [row['state'] for row in _tombstones_of(deployment).values()] == ['pending']
    return store


def test_a_stop_before_the_delete_leaves_a_pending_tombstone_the_rerun_deletes_and_confirms(script, deployment):
    store = _stopped_before_the_delete(script, deployment)
    report = _run(script, store)
    assert report['deleted'] == {'conversations': 1}
    assert (f'WS#{deployment.ws}#USER#u1', 'CONV#c1') not in rows_by_key(deployment.tables['voc-conversations'])
    assert [row['state'] for row in _tombstones_of(deployment).values()] == ['deleted']


def test_a_pending_tombstone_whose_source_came_back_is_removed_never_confirmed(script, deployment):
    """8.00.00 review (workspace-07): a stop before the delete leaves a pending tombstone; an operator restores the
    source before the rerun. The copy is kept, so its tombstone is removed, never confirmed as a delete (D5)."""
    store = _stopped_before_the_delete(script, deployment)
    deployment.tables['voc-conversations'].put_item(Item={**CONVERSATION, 'text': 'source'})

    report = _run(script, store)

    assert (report.get('outcome'), report['deleted']) == ('applied', {})
    assert (f'WS#{deployment.ws}#USER#u1', 'CONV#c1') in rows_by_key(deployment.tables['voc-conversations'])
    assert not _tombstones_of(deployment)


def test_only_a_pending_tombstone_is_ever_removed(script, deployment):
    row = {'pk': f'WS#{deployment.ws}', 'sk': 'MIGRATION#tombstone#conversations#d', 'state': 'deleted'}
    deployment.workspaces.put_item(Item=row)
    script.drop_pending(deployment.workspaces, row)
    assert rows_by_key(deployment.workspaces)[row['pk'], row['sk']]['state'] == 'deleted'
    deployment.workspaces.put_item(Item={**row, 'state': 'pending'})
    script.drop_pending(deployment.workspaces, row)
    assert (row['pk'], row['sk']) not in rows_by_key(deployment.workspaces)


def test_the_tombstone_digest_is_keyed_and_names_no_key(script):
    one = script.gone_tombstone('ws_x', 'conversations', CONVERSATION, b'k' * 32, ('h', 'r', 'a'))
    other = script.gone_tombstone('ws_x', 'conversations', CONVERSATION, b'j' * 32,
                                  ('h', 'r', 'a'))
    assert one['sk'] != other['sk']  # under another key, another digest: no one can test guesses against it
    assert 'USER#u1' not in one['sk']
    assert 'CONV#c1' not in one['sk']


def test_two_gone_conversations_leave_two_tombstones_each_keyed_on_its_own_source(script, deployment):
    """One tombstone a deleted copy, its name the keyed digest of that copy's source under the migration's own key."""
    _with_copy(deployment, 'voc-conversations', CONVERSATION_TWO)
    first = CONVERSATION
    for key in (first, CONVERSATION_TWO):
        _gone(deployment, 'voc-conversations', key)

    report = _run(script, deployment.store)

    assert report['deleted'] == {'conversations': 2}
    data_key = deployment.store.migration_key(deployment.ws, False)
    copier = script.copier

    def named(source: dict[str, str]) -> str:
        text = json.dumps(source, sort_keys=True, separators=(',', ':'))
        return f"MIGRATION#tombstone#conversations#{copier.keyed_digest(data_key, text)}"

    assert set(_tombstones_of(deployment)) == {named(first), named(CONVERSATION_TWO)}


def test_the_delta_world_is_every_walked_table_but_the_optional_ones_and_refuses_another(script):
    """The worlds are built from the walk itself (shared/test/delta_world.py): every table but voc-aggregates and, unless
    asked, the optional ones a deployment may leave out; a seeded table the world does not hold is refused."""
    walked = set(script.gone_tables()) - {'voc-aggregates'}
    assert set(delta_tables(script)) == walked - set(script.m1.OPTIONAL_FAMILY_TABLES)
    assert set(delta_tables(script, optional=True)) == walked
    with pytest.raises(ValueError, match='voc-engineering'):
        delta_tables(script, {'voc-engineering': []})
