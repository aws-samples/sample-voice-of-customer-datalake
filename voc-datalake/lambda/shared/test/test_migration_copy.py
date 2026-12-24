"""``scripts/workspaces/migration_copy.py``: 3h-M2d, the copy's engine (docs/multi-workspace.md, "Counts, digests
and checkpoints"): the rewrite, the canonical form, the keyed digests, a page's conditional copy and its compare,
the checkpoint and the digest records. Pure: every store is a stub."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from decimal import Decimal
from typing import Any

import pytest
from boto3.dynamodb.types import Binary

from shared.migration_writes import MIGRATED_AT, is_migration_write
from shared.test.migrate_scripts import loaded_script, unpacked
from shared.test.repo_paths import repo_root

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_copy.py'
WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
AT = '2026-12-05T08:30:00+00:00'
KEY = b'k' * 32
AGG = 'voc-aggregates'


@pytest.fixture(scope='module')
def copy():
    yield from loaded_script('migration_copy', _SCRIPT, ('migration_copy',))


RUN = {'pk': 'SOURCE_RUN#src_1', 'sk': 'RUN#2026-12-01', 'status': 'done', 'items': Decimal('12'),
       'metric_type': 'runs', 'tags': {'a', 'b'}, 'note': None}


def _copied(copy, item=RUN, at=AT):
    return copy.copied_item(item, AGG, 'source_runs', WS, at)


# ── The rewrite ──────────────────────────────────────────────────────────────

def test_the_tables_partition_attributes_move_under_defaults_prefix_and_nothing_else(copy):
    copied = _copied(copy)
    assert (copied['pk'], copied['metric_type'], copied['sk']) == (
        f'WS#{WS}#SOURCE_RUN#src_1', f'WS#{WS}#runs', 'RUN#2026-12-01')
    assert {name: copied[name] for name in ('status', 'items', 'tags', 'note')} == {
        'status': 'done', 'items': Decimal('12'), 'tags': {'a', 'b'}, 'note': None}
    assert (copied['migrated_from'], copied[MIGRATED_AT]) == ({'pk': 'SOURCE_RUN#src_1', 'sk': 'RUN#2026-12-01'}, AT)


def test_a_source_attribute_is_data_in_voc_aggregates_never_a_key(copy):
    """The review's must-fix: an import run's ``source`` (csv_upload) is voc-watermarks' key name, never this table's."""
    copied = copy.copied_item({'pk': 'IMPORT_RUN', 'sk': 'imp_1', 'source': 'csv_upload', 'gsi1pk': 'DATE#x'}, AGG,
                              'import_runs', WS, AT)
    assert (copied['source'], copied['gsi1pk']) == ('csv_upload', 'DATE#x')


def test_a_table_without_its_attributes_listed_is_never_copied(copy):
    with pytest.raises(KeyError):
        # voc-projects is listed since 7.408.00 (P1), voc-agents since 7.417.00 (E3), voc-radar since 7.427.00,
        # voc-feature-requests since B5 (the feature-boards step); voc-jobs is never copied (its rows expire)
        copy.copied_item(RUN, 'voc-jobs', 'jobs', WS, AT)


def test_the_copy_is_the_migrations_own_write_to_the_stream_consumers(copy):
    assert is_migration_write('INSERT', _copied(copy), None)


def test_a_copy_never_carries_an_earlier_copys_marker_and_never_copies_a_workspaces_item(copy):
    copied = _copied(copy, {**RUN, MIGRATED_AT: 'old', 'migrated_from': {'pk': 'x'}})
    assert (copied[MIGRATED_AT], copied['migrated_from']['pk']) == (AT, 'SOURCE_RUN#src_1')
    with pytest.raises(copy.ItemNamesWorkspace, match='source_runs'):
        _copied(copy, {**RUN, 'metric_type': f'WS#{WS}#runs'})


# ── The canonical form and the digests ───────────────────────────────────────

def test_the_canonical_form_ignores_the_migrations_attributes_and_order(copy):
    copied = _copied(copy)
    assert copy.canonical(copied) == copy.canonical(_copied(copy, at='2026-12-06T00:00:00+00:00'))
    assert copy.canonical(dict(reversed(list(copied.items())))) == copy.canonical(copied)
    assert copy.canonical({**copied, 'items': Decimal('13')}) != copy.canonical(copied)
    assert copy.canonical({**copied, 'items': Decimal('12.0')}) != copy.canonical(copied)  # exact text, never a float
    assert copy.canonical({'pk': 'p', 'nums': {Decimal('2'), Decimal('10')}}) == copy.canonical(
        {'pk': 'p', 'nums': {Decimal('10'), Decimal('2')}})


@pytest.mark.parametrize(('one', 'other'), [
    ({'N': '12'}, Decimal('12')),
    ('12', Decimal('12')),
    ({'B': '01'}, Binary(b'\x01')),
    (['a'], {'a'}),
    (True, Decimal('1')),
    (None, {'NULL': True}),
], ids=['map-vs-number', 'string-vs-number', 'map-vs-binary', 'list-vs-set', 'bool-vs-number', 'null-vs-map'])
def test_two_different_values_never_share_a_canonical_form(copy, one, other):
    assert copy.canonical({'pk': 'p', 'v': one}) != copy.canonical({'pk': 'p', 'v': other})


def test_binary_values_as_boto3_returns_them_have_a_form(copy):
    assert copy.canonical({'pk': 'p', 'b': Binary(b'\x01')}) == copy.canonical({'pk': 'p', 'b': b'\x01'})
    assert copy.canonical({'pk': 'p', 'b': Binary(b'\x01')}) != copy.canonical({'pk': 'p', 'b': Binary(b'\x02')})
    json.loads(copy.canonical({'pk': 'p', 'b': Binary(b'\x01'), 's': {Binary(b'\x02')}}))


def test_a_digest_is_keyed_never_a_plain_hash(copy):
    text = copy.canonical(_copied(copy))
    digest = copy.keyed_digest(KEY, text)
    assert digest != hashlib.sha256(text.encode()).hexdigest()
    assert digest != copy.keyed_digest(b'other' * 8, text)
    assert digest == copy.keyed_digest(KEY, text)
    with pytest.raises(ValueError, match='needs the migration key'):
        copy.keyed_digest(b'', text)


# ── A page ───────────────────────────────────────────────────────────────────

class Default:
    """Default's table as the copy sees it: a conditional put and a strongly consistent read."""

    def __init__(self, rows: Mapping[tuple[str, str], Mapping[str, Any]] | None = None):
        self.rows = dict(rows or {})

    def put_new(self, item: Mapping[str, Any]) -> bool:
        key = (item['pk'], item['sk'])
        if key in self.rows:
            return False
        self.rows[key] = dict(item)
        return True

    def existing(self, item: Mapping[str, Any]) -> Mapping[str, Any] | None:
        return self.rows.get((item['pk'], item['sk']))


def _page(copy, items, default: Default, counts=None):
    counts = counts or copy.Counts()
    copy.copy_page(items, AGG, 'source_runs', WS, AT, KEY, counts, put_new=default.put_new, existing=default.existing)
    return counts


def test_a_page_copies_each_item_once_and_a_rerun_finds_them_already_there(copy):
    items = [RUN, {**RUN, 'sk': 'RUN#2026-12-02'}]
    default = Default()
    first = _page(copy, items, default)
    assert (first.as_row(), len(first.digests), len(default.rows)) == (
        {'read': 2, 'copied': 2, 'already': 0, 'changed': 0}, 2, 2)
    again = _page(copy, items, default)
    assert again.as_row() == {'read': 2, 'copied': 0, 'already': 2, 'changed': 0}
    assert again.digests == first.digests  # the same digests: default holds what the copy wrote


def test_a_source_item_changed_since_an_earlier_copy_is_counted_changed_never_a_stop(copy):
    """The review's should-fix: the deployment keeps serving during M2, so a redone page meets its own earlier copy of
    a row that changed since; M3's delta copies it again."""
    default = Default()
    _page(copy, [RUN], default)
    earlier = dict(default.rows[(f'WS#{WS}#SOURCE_RUN#src_1', 'RUN#2026-12-01')])
    counts = _page(copy, [{**RUN, 'status': 'running'}], default)
    assert counts.as_row() == {'read': 1, 'copied': 0, 'already': 0, 'changed': 1}
    assert default.rows[(f'WS#{WS}#SOURCE_RUN#src_1', 'RUN#2026-12-01')] == earlier  # left as it is
    assert counts.digests == [copy.keyed_digest(KEY, copy.canonical(earlier))]  # what default holds


def test_another_item_at_defaults_key_stops_the_family_and_is_never_overwritten(copy):
    theirs = {'pk': f'WS#{WS}#SOURCE_RUN#src_1', 'sk': 'RUN#2026-12-01', 'status': 'running'}
    for there in (theirs, {**theirs, 'migrated_from': {'pk': 'SOURCE_RUN#other', 'sk': 'RUN#2026-12-01'},
                           MIGRATED_AT: AT}, {**theirs, 'migrated_from': {'pk': 'SOURCE_RUN#src_1', 'sk': 'RUN#2026-12-01'}}):
        default = Default({(there['pk'], there['sk']): there})
        with pytest.raises(copy.FamilyDiffers, match='source_runs') as stopped:
            _page(copy, [RUN], default)
        assert stopped.value.family == 'source_runs'
        assert default.rows[(there['pk'], there['sk'])] == there


def test_a_familys_transform_is_what_default_holds_compares_and_digests(copy):
    def drop_status(item: dict[str, Any]) -> dict[str, Any]:
        return {name: value for name, value in item.items() if name != 'status'}

    default = Default()
    counts = copy.Counts()
    copy.copy_page([RUN], AGG, 'source_runs', WS, AT, KEY, counts, put_new=default.put_new,
                   existing=default.existing, transform=drop_status)
    [held] = default.rows.values()
    assert 'status' not in held
    assert counts.digests == [copy.keyed_digest(KEY, copy.canonical(held))]
    again = copy.Counts()  # a rerun compares the transformed copy, so it is already there, never changed
    copy.copy_page([RUN], AGG, 'source_runs', WS, AT, KEY, again, put_new=default.put_new,
                   existing=default.existing, transform=drop_status)
    assert again.as_row() == {'read': 1, 'copied': 0, 'already': 1, 'changed': 0}

    def refuse(_item: dict[str, Any]) -> dict[str, Any]:
        raise copy.ItemRefused('source_runs', 'some_rule')

    with pytest.raises(copy.ItemRefused, match='some_rule') as refused:
        copy.copy_page([RUN], AGG, 'source_runs', WS, AT, KEY, copy.Counts(), put_new=Default().put_new,
                       existing=default.existing, transform=refuse)
    assert (refused.value.family, refused.value.reason) == ('source_runs', 'some_rule')


def test_a_taken_key_whose_item_cannot_be_read_back_stops_too(copy):
    with pytest.raises(copy.FamilyDiffers):
        copy.copy_page([RUN], AGG, 'source_runs', WS, AT, KEY, copy.Counts(), put_new=lambda _item: False,
                       existing=lambda _item: None)


# ── The checkpoint and the digest records ────────────────────────────────────

def test_a_checkpoint_resumes_where_it_stopped_with_int_counts(copy):
    families = {'source_runs': copy.Counts(read=7, copied=4, already=1, changed=2), 'circuits': copy.Counts()}
    row = copy.checkpoint_row(WS, AGG, 'runs', families, {'pk': 'SOURCE_RUN#x', 'sk': 'y'}, pages=3,
                              release='7.345.0', at=AT)
    assert (row['pk'], row['sk'], row['done'], row['pages'], 'operator' in row) == (
        f'WS#{WS}', 'MIGRATION#voc-aggregates#runs', False, 3, False)  # who ran it: the run record, never here
    as_dynamodb = json.loads(json.dumps(row), parse_int=Decimal)  # DynamoDB answers numbers as Decimal
    back = copy.resumed(as_dynamodb, ('source_runs', 'circuits', 'import_runs'))
    assert (back.families['source_runs'].as_row(), back.cursor, back.pages, back.done) == (
        {'read': 7, 'copied': 4, 'already': 1, 'changed': 2}, {'pk': 'SOURCE_RUN#x', 'sk': 'y'}, 3, False)
    resumed_runs = back.families['source_runs']
    assert resumed_runs.read == resumed_runs.copied + resumed_runs.already + resumed_runs.changed
    assert all(type(value) is int for counts in back.families.values() for value in counts.as_row().values())
    assert back.families['import_runs'].as_row() == {'read': 0, 'copied': 0, 'already': 0, 'changed': 0}
    json.dumps({name: counts.as_row() for name, counts in back.families.items()})  # a report can be written
    finished = copy.checkpoint_row(WS, AGG, 'runs', families, None, pages=4, release='7.345.0', at=AT)
    assert ('cursor' in finished, finished['done']) == (False, True)
    assert copy.resumed(finished, ('source_runs',)).done
    assert copy.resumed(None, ('source_runs',)).pages == 0


def test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item(copy):
    """One record per page and family, never split in parts: a page redone overwrites exactly its own records."""
    full = copy.Counts(digests=[f'{n:064x}' for n in range(copy.SCAN_LIMIT)])
    records = copy.digest_records(WS, AGG, 'runs', 7, {'source_runs': full, 'circuits': copy.Counts(digests=['ab' * 32]),
                                                       'import_runs': copy.Counts()})
    assert [(record['sk'], record['count']) for record in records] == [
        ('MIGRATION#voc-aggregates#runs#digests#000007#source_runs', copy.SCAN_LIMIT),
        ('MIGRATION#voc-aggregates#runs#digests#000007#circuits', 1),
        ('MIGRATION#voc-aggregates#runs#digests#000007#import_runs', 0)]  # an empty one too: overwrites a redone page's
    assert unpacked(records[2]) == []
    assert unpacked(records[0]) == full.digests
    assert unpacked({'digests': Binary(records[1]['digests'])}) == ['ab' * 32]
    assert len(records[0]['digests']) == copy.SCAN_LIMIT * 32 < 400_000 - 1_000  # under DynamoDB's item size
    assert copy.SCAN_LIMIT == 5000
    with pytest.raises(ValueError, match='HMAC-SHA-256 digests only'):  # a shorter one would shift every digest after it
        copy.digest_records(WS, AGG, 'runs', 1, {'source_runs': copy.Counts(digests=['ab' * 16])})


def test_the_canonical_text_is_pinned_for_m3s_digests(copy):
    """The exact form M3's verify recomputes: any change to it breaks every recorded digest."""
    item = {'pk': 'p', 's': 'x', 'n': Decimal('1.5'), 'b': Binary(b'\x01'), 't': True, 'z': None,
            'm': {'k': 'v'}, 'l': ['a'], 'ss': {'b', 'a'}}
    assert copy.canonical(item) == (
        '{"b":{"B":"01"},"l":{"L":[{"S":"a"}]},"m":{"M":{"k":{"S":"v"}}},"n":{"N":"1.5"},"pk":{"S":"p"},'
        '"s":{"S":"x"},"ss":{"SET":[{"S":"a"},{"S":"b"}]},"t":{"BOOL":true},"z":{"NULL":true}}')


def test_a_string_and_a_binary_of_the_same_text_differ_and_an_unknown_type_refuses(copy):
    assert copy.canonical({'pk': 'p', 'v': '01'}) != copy.canonical({'pk': 'p', 'v': Binary(b'\x01')})
    with pytest.raises(TypeError, match='no canonical form'):
        copy.canonical({'pk': 'p', 'v': object()})


def test_a_partition_attribute_that_is_not_text_is_copied_as_it_is(copy):
    copied = copy.copied_item({**RUN, 'metric_type': Decimal('3')}, AGG, 'source_runs', WS, AT)
    assert copied['metric_type'] == Decimal('3')


def test_defaults_prefix_comes_from_the_workspace_layer(copy):
    assert copy.default_prefix(WS) == f'WS#{WS}#'
    with pytest.raises(ValueError, match='not a workspace id'):
        copy.default_prefix('default')


def test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition(copy):
    """``FamilyRefused``: a rules module's ``Refused`` gives its reason only, the family from ``of``; a subclass that
    forgets ``of`` is a TypeError where it is defined, never a refusal of the family ``''``."""
    refused = type('Refused', (copy.FamilyRefused,), {'of': 'board'})('malformed_ballot')
    assert (refused.family, refused.reason, isinstance(refused, copy.ItemRefused)) == ('board', 'malformed_ballot', True)
    with pytest.raises(TypeError, match='names no family'):
        type('Unnamed', (copy.FamilyRefused,), {})
