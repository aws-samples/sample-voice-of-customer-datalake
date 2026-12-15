"""(7.603.00) M3's verify, its read-back of default's rows (scripts/workspaces/migration_verify.py ``verify_rows``):
default's copies, read back under the freeze, are exactly what the delta pass recorded it put there, per table and
family; a copy changed, missing or extra since refuses, named by family and count; a walk the delta did not finish
refuses; the hold renewed on every page. Against moto, on M2's settings step and its delta pass."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    copies_of,
    copy_deployment,
    loaded_script,
    run_copy_step,
    written,
)
from shared.test.repo_paths import repo_root

HOLDER: Final = 'migration-m3-abc123'
FREEZE: Final = 'frz-2026-12-15T03.00.00'
BRAND: Final = {'pk': 'SETTINGS#brand', 'sk': 'config', 'name': 'Old name', 'colors': ['#111111']}
CATEGORIES: Final = {'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': [{'name': 'billing'}]}
STEP: Final = 'settings'
_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_verify.py'


@pytest.fixture(scope='module')
def verify() -> Iterator[ModuleType]:
    yield from loaded_script('migration_verify', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_verify',
                                                           'migration_routes'))


@pytest.fixture
def deployment(verify: ModuleType) -> Iterator[Any]:
    """M2's settings walk, the brand renamed since, then M3's delta pass of the step under the freeze."""
    m2 = verify.m2
    for found in copy_deployment(m2, (BRAND, CATEGORIES)):
        run_copy_step(m2, STEP, found.store, HOLDER)
        found.aggregates.put_item(Item={**BRAND, 'name': 'New name'})
        found.store = dataclasses.replace(found.store, delta=FREEZE)
        assert ((run_copy_step(m2, STEP, found.store, HOLDER).get('families') or {}).get(STEP) or {}).get('recopied') == 1
        yield found


AT: Final = '2026-12-15T03:30:00+00:00'   # the verify's clock: after the delta


def _verify(verify: ModuleType, deployment: Any, renew: Any = lambda: True) -> dict[str, Any]:
    return verify.verify_rows(deployment.store, deployment.ws, renew, at=AT, steps={STEP: verify.m2.COPY_STEPS[STEP]})


def _brand_key(deployment: Any) -> dict[str, str]:
    return {'pk': f'WS#{deployment.ws}#SETTINGS#brand', 'sk': 'config'}


def test_defaults_copies_are_exactly_what_the_delta_recorded(verify, deployment):
    assert _verify(verify, deployment) == {'status': 'ready', 'summary': {'rows_verified': 2, 'tables_verified': 1}}


def test_a_copy_changed_since_the_delta_refuses_named_by_family_never_by_key(verify, deployment):
    brand = written(copies_of(deployment).get((_brand_key(deployment)['pk'], 'config')), 'the brand copy')
    deployment.aggregates.put_item(Item={**brand, 'name': 'Changed under the freeze'})
    answer = _verify(verify, deployment)
    assert (answer.get('status'), answer.get('reason')) == ('refused', 'rows_differ')
    assert answer.get('differences') == [{'table': 'voc-aggregates', 'family': STEP, 'missing': 1, 'extra': 1}]
    assert 'Changed' not in str(answer)
    assert 'SETTINGS#brand' not in str(answer)


def test_a_copy_gone_or_one_more_refuses_by_count(verify, deployment):
    deployment.aggregates.delete_item(Key=_brand_key(deployment))
    assert _verify(verify, deployment).get('differences') == [
        {'table': 'voc-aggregates', 'family': STEP, 'missing': 1, 'extra': 0}]
    categories = written(copies_of(deployment).get((f'WS#{deployment.ws}#SETTINGS#categories', 'config')),
                         'the categories copy')
    deployment.aggregates.put_item(Item={**categories, 'sk': 'config-2',
                                         'migrated_from': {'pk': 'SETTINGS#categories', 'sk': 'config-2'}})
    assert (_verify(verify, deployment).get('differences') or [{}])[0].get('extra') == 1


def test_an_item_the_migration_did_not_copy_is_not_one_of_its_copies(verify, deployment):
    """A row of default's with no full ``migrated_from`` (a listing row, the workspace's own): left out."""
    deployment.aggregates.put_item(Item={'pk': f'WS#{deployment.ws}#SETTINGS#sources', 'sk': 'config', 'sources': []})
    assert _verify(verify, deployment).get('status') == 'ready'


def test_a_walk_the_delta_did_not_finish_refuses(verify, deployment):
    later = dataclasses.replace(deployment.store, delta='frz-2026-12-15T04.00.00')   # a pass never walked
    answer = verify.verify_rows(later, deployment.ws, lambda: True, at=AT, steps={STEP: verify.m2.COPY_STEPS[STEP]})
    assert answer == {'status': 'refused', 'reason': 'delta_not_done', 'table': 'voc-aggregates', 'step': STEP}


def test_on_moto_the_hold_is_renewed_before_the_records_page_and_each_scan_page(verify, deployment):
    renewals: list[int] = []
    assert _verify(verify, deployment, lambda: (renewals.append(1), True)[1]).get('status') == 'ready'
    assert renewals == [1, 1, 1]   # before the records' one Query page, before asking for a next, then the Scan page
    assert _verify(verify, deployment, lambda: False) == {'status': 'refused', 'reason': 'lock_lost'}


def test_a_deployment_with_no_migration_key_for_default_refuses_by_name(verify):
    store = _Store(verify, [], [COPY])
    store.migration_key = lambda _ws, _create: b''
    answer = verify.verify_rows(store, WS, lambda: True, at=AT, steps={STEP: verify.m2.COPY_STEPS[STEP]})
    assert answer == {'status': 'refused', 'reason': 'no_migration_key'}


class _Store:
    """A store with one step's done delta checkpoint and its records, and default's one page of items."""

    def __init__(self, verify: ModuleType, records: list[dict[str, Any]], items: list[dict[str, Any]]) -> None:
        self.delta, self.verify, self._records, self._items = FREEZE, verify, records, items

    def checkpoint(self, _key: Any) -> dict[str, Any]:
        return {'done': True}

    def records(self, _ws: str, _prefix: str) -> list[list[dict[str, Any]]]:
        return [self._records]   # one Query page

    def scan_default(self, _table: str, _ws: str, cursor: Any) -> tuple[list[dict[str, Any]], Any]:
        """The items in pages of one (each page's cursor its index)."""
        start = int(cursor['at']) if cursor else 0
        rest = start + 1 < len(self._items)
        return self._items[start:start + 1], ({'at': start + 1} if rest else None)

    def has_table(self, _table: str) -> bool:
        return True

    def migration_key(self, _ws: str, _create: bool) -> bytes:
        return b'k' * 32


WS: Final = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
COPY: Final = {'pk': f'WS#{WS}#SETTINGS#brand', 'sk': 'config', 'name': 'Name',
               'migrated_from': {'pk': 'SETTINGS#brand', 'sk': 'config'}, 'migrated_at': '2026-12-15T00:00:00+00:00'}


def _record(digests: list[str], **more: Any) -> dict[str, Any]:
    return {'family': STEP, 'count': len(digests), 'digests': b''.join(bytes.fromhex(d) for d in digests), **more}


def _digest(verify: ModuleType) -> str:
    return verify.copier.keyed_digest(b'k' * 32, verify.copier.canonical(COPY))


def test_a_row_object_familys_parts_are_not_row_digests(verify):
    """A family whose rows name objects keeps its object and missing digests in part records of their own (``kind``):
    never counted as rows."""
    digest = _digest(verify)
    part = _record(['00' * 32], kind='objects')
    store = _Store(verify, [_record([digest]), part], [COPY])
    assert verify.verify_rows(store, WS, lambda: True, at=AT, steps={STEP: verify.m2.COPY_STEPS[STEP]}).get('status') == 'ready'


def test_a_digest_recorded_twice_and_held_once_differs(verify):
    """The multiset, not the set: each copy recorded is a copy held."""
    digest = _digest(verify)
    store = _Store(verify, [_record([digest, digest])], [COPY])
    answer = verify.verify_rows(store, WS, lambda: True, at=AT, steps={STEP: verify.m2.COPY_STEPS[STEP]})
    assert answer.get('differences') == [{'table': 'voc-aggregates', 'family': STEP, 'missing': 1, 'extra': 0}]


def test_outside_a_delta_pass_the_verify_refuses(verify, deployment):
    """M2's own records predate the freeze: never the yardstick."""
    m2_only = dataclasses.replace(deployment.store, delta='')
    answer = verify.verify_rows(m2_only, deployment.ws, lambda: True, at=AT, steps={STEP: verify.m2.COPY_STEPS[STEP]})
    assert answer == {'status': 'refused', 'reason': 'delta_only'}


def test_the_hold_is_renewed_before_every_page_and_lost_on_a_later_one(verify):
    other = {**COPY, 'sk': 'config-2', 'migrated_from': {'pk': 'SETTINGS#brand', 'sk': 'config-2'}}
    digests = [verify.copier.keyed_digest(b'k' * 32, verify.copier.canonical(item)) for item in (COPY, other)]
    store = _Store(verify, [_record(digests)], [COPY, other])
    calls: list[int] = []
    assert verify.verify_rows(store, WS, lambda: (calls.append(1), True)[1], at=AT,
                              steps={STEP: verify.m2.COPY_STEPS[STEP]}).get('status') == 'ready'
    assert len(calls) == 4   # before the records' page and the next ask, then the table's two Scan pages
    answers = iter([True, True, True, False])
    assert verify.verify_rows(store, WS, lambda: next(answers), at=AT, steps={STEP: verify.m2.COPY_STEPS[STEP]}) == {
        'status': 'refused', 'reason': 'lock_lost'}


def test_a_copy_whose_ttl_has_passed_is_not_judged_either_way(verify):
    """DynamoDB's sweep removes it whenever it comes: held or not, recorded or not, it never refuses."""
    expired = {**COPY, 'sk': 'old', 'ttl': 1_000, 'migrated_from': {'pk': 'SETTINGS#brand', 'sk': 'old'}}
    digest, gone = (verify.copier.keyed_digest(b'k' * 32, verify.copier.canonical(item)) for item in (COPY, expired))
    for records, items in (([digest, gone], [COPY, expired]), ([digest], [COPY, expired])):
        store = _Store(verify, [_record(records)], items)
        answer = verify.verify_rows(store, WS, lambda: True, at=AT, steps={STEP: verify.m2.COPY_STEPS[STEP]})
        assert answer == {'status': 'ready', 'summary': {'rows_verified': 1, 'tables_verified': 1}}


RUN: Final = {'pk': 'SOURCE_RUN#webscraper', 'sk': '2026-12-01T00:00:00Z', 'status': 'completed'}


def test_two_steps_on_one_table_verify_as_one_tally_and_each_family_is_named_apart(verify):
    """settings and runs both copy into voc-aggregates: their records join, their families stay apart."""
    m2 = verify.m2
    steps = {name: m2.COPY_STEPS[name] for name in (STEP, 'runs')}
    for found in copy_deployment(m2, (BRAND, CATEGORIES, RUN)):
        for name in steps:
            run_copy_step(m2, name, found.store, HOLDER)
        found.store = dataclasses.replace(found.store, delta=FREEZE)
        for name in steps:
            run_copy_step(m2, name, found.store, HOLDER)
        answer = verify.verify_rows(found.store, found.ws, lambda: True, at=AT, steps=steps)
        assert answer == {'status': 'ready', 'summary': {'rows_verified': 3, 'tables_verified': 1}}
        run_copy = next(row for key, row in copies_of(found).items() if 'SOURCE_RUN' in key[0])
        found.aggregates.put_item(Item={**run_copy, 'sk': '2026-12-02T00:00:00Z', 'migrated_from': {
            'pk': RUN['pk'], 'sk': '2026-12-02T00:00:00Z'}})
        answer = verify.verify_rows(found.store, found.ws, lambda: True, at=AT, steps=steps)
        assert answer.get('differences') == [{'table': 'voc-aggregates', 'family': 'source_runs', 'missing': 0,
                                          'extra': 1}]


class _Workspaces:
    """voc-workspaces' Query answering two pages (the first with a ``LastEvaluatedKey``)."""

    def __init__(self) -> None:
        self.asked: list[dict[str, Any]] = []

    def query(self, **request: Any) -> dict[str, Any]:
        self.asked.append(request)
        if 'ExclusiveStartKey' not in request:
            return {'Items': [{'sk': 'a'}], 'LastEvaluatedKey': {'pk': 'p', 'sk': 'a'}}
        return {'Items': [{'sk': 'b'}]}


def test_the_records_are_read_a_query_page_at_a_time_following_the_last_key(verify):
    table = _Workspaces()
    pages = list(verify.m2.records_pages(table, WS, 'MIGRATION#'))
    assert pages == [[{'sk': 'a'}], [{'sk': 'b'}]]
    assert table.asked[1]['ExclusiveStartKey'] == {'pk': 'p', 'sk': 'a'}
    assert all(request['ConsistentRead'] for request in table.asked)
