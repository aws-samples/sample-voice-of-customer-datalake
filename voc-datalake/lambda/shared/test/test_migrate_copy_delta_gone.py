"""3h-M3-3b part 3 (first half), the cut-over's delta for sources deleted since M2 (docs/multi-workspace.md, the
cut-over's step 2): ``delta-gone``, M3's delta pass only, walks every copy table's items of default, reads each copy's
source again, and judges what is gone by family (``GONE_POLICY``): a family whose copy is kept (the feedback items)
stops M3 (``delta_source_gone``), a family an owner may delete is refused until its delete is built
(``delta_not_built``), a family no policy names is refused (``delta_gone_unplaced``). It reads only, resumable under
the pass's own checkpoints, and names no key. Against moto (DynamoDB and KMS), through the store's real wiring."""
from __future__ import annotations

import dataclasses
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import READY_DRY_RUN, copy_deployment, migrate_copy_script, rows_by_key

HOLDER: Final = 'migration-m3-abc123'
FREEZE: Final = '2026-12-07T22:00:00+00:00'
#: Every copy table the step walks but voc-aggregates (copy_deployment's own) and the optional engineering tables.
TABLES: Final = ('voc-feedback', 'voc-participants', 'voc-memory', 'voc-conversations', 'voc-watermarks',
                 'voc-projects', 'voc-agents', 'voc-radar')
AT: Final = '2026-12-01T10:00:00+00:00'


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """The migration's default with three copies whose source is still there: a settings kind, a feedback item and a
    conversation."""
    for found in copy_deployment(script, (), tables={name: [] for name in TABLES}):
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


def test_a_gone_conversation_is_refused_until_its_delete_is_built_and_kept(script, deployment):
    _gone(deployment, 'voc-conversations', {'pk': 'USER#u1', 'sk': 'CONV#c1'})
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('gone')) == ('refused', 'delta_not_built',
                                                                             {'conversations': 1})
    assert (f'WS#{deployment.ws}#USER#u1', 'CONV#c1') in rows_by_key(deployment.tables['voc-conversations'])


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


def test_the_walk_resumes_from_the_passs_own_checkpoints(script, deployment):
    store = deployment.store
    scan = store.scan_default

    def one_a_page(table: str, ws: str, cursor: Any) -> Any:
        items, _after = scan(table, ws, None)
        start = int((cursor or {}).get('at', 0))
        return items[start:start + 1], ({'at': start + 1} if start + 1 < len(items) else None)

    paged = dataclasses.replace(store, scan_default=one_a_page)
    second = {'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f2'}
    _with_copy(deployment, 'voc-feedback', second)
    for key in ({'pk': 'SOURCE#s1', 'sk': 'FEEDBACK#f1'}, second):  # two pages of one table, both gone
        _gone(deployment, 'voc-feedback', key)
    first = _run(script, paged, max_pages=1)
    assert (first['status'], first.get('outcome'), first['pages']) == ('ready', 'more_pages', 1)
    last = first
    for _ in range(12):
        last = _run(script, paged, max_pages=1)
        if last.get('outcome') != 'more_pages':
            break
    assert (last.get('reason'), last.get('gone'), last['read']) == ('delta_source_gone', {'feedback': 2}, 4)
    key = script.copier.checkpoint_key(deployment.ws, 'voc-feedback', f'delta-gone#delta#{FREEZE}')
    assert rows_by_key(deployment.workspaces)[key['pk'], key['sk']]['done'] is True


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
    assert set(script.GONE_POLICY.values()) <= {'delete', 'stop'}


@pytest.mark.parametrize(('table', 'key', 'reason', 'family'), [
    ('voc-radar', {'pk': 'RADAR#acme#ITEMS#2026-11', 'sk': '2026-11-30#r1'}, 'delta_source_gone', 'radar_reviews'),
    ('voc-radar', {'pk': 'RELEASE#acme', 'sk': '2026-11-30#rel_1'}, 'delta_source_gone', 'radar'),
    ('voc-agents', {'pk': 'AGENT#ag_1', 'sk': 'META'}, 'delta_not_built', 'agents'),
    ('voc-agents', {'pk': 'AGENT#ag_1', 'sk': 'RUN#ar_1'}, 'delta_not_built', 'agent_runs'),
    ('voc-aggregates', {'pk': 'PRIORITIZATION', 'sk': 'ROW#p1'}, 'delta_gone_unplaced', 'board'),
], ids=['radar-review', 'radar-release', 'agent', 'agent-run', 'board'])
def test_the_families_the_copy_steps_gained_are_judged_by_their_place(script, deployment, table, key, reason,
                                                                      family):
    """The Radar's rows are kept (a gone source stops M3), an agent and its runs wait for 3b's delete, the board waits
    to be placed (7.440.00's carry, the lead's 01:18 table)."""
    _with_copy(deployment, table, key)
    _gone(deployment, table, key)
    report = _run(script, deployment.store)
    assert (report['status'], report.get('reason'), report.get('gone')) == ('refused', reason, {family: 1}), report


def test_a_gone_engineering_agent_row_is_seen_under_its_scoped_head(script, deployment):
    """voc-agents' engineering rows are copied under ``CONNECTIONS#{d}``, not ``WS#{d}#``: the walk reads them too."""
    rows = deployment.tables['voc-agents']
    rows.put_item(Item={'pk': f'CONNECTIONS#{deployment.ws}', 'sk': 'CI#c', 'migrated_at': AT,
                        'migrated_from': {'pk': 'CONNECTIONS#default', 'sk': 'CI#c'}})  # its source gone
    report = _run(script, deployment.store)
    assert (report.get('reason'), report.get('gone')) == ('delta_gone_unplaced', {'engineering': 1})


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
