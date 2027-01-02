"""(7.603.00; voc-lead's 04:41 and 10:16 of 12-15, the owner's A and B) shared/gone_labels.py: why a source M3 found
gone went, ``erased`` or ``gone (no tombstone)``: the one rule M3's naming and voc-retention's ``erase_gone_copies``
share, taken word for word from that mode. The rule on stubs, each part judged on its own; its two reads on moto."""
from __future__ import annotations

from collections.abc import Iterator, Sequence
from collections.abc import Set as AbstractSet
from datetime import UTC, datetime
from typing import Any, Final

import pytest

from shared.app_feedback_tag import FEEDBACK_FORM_SOURCE
from shared.feedback_keys import feedback_item_id
from shared.gone_labels import (
    ERASED,
    MAX_SOURCE_RUNS,
    NO_TOMBSTONE,
    SourceRun,
    SourceRunsTooMany,
    erased_ids,
    label,
    label_of,
    newest_version,
    run_covering,
    source_runs,
    tombstone_covers,
)

SILVER: Final = 'silver/web/f1/20260101T000000000000Z-0a0b0c0d.json'
RAW: Final = 'raw/web/2026/01/01/msg_1/0123456789abcdef.json'
COPIED: Final = datetime(2026, 11, 2, 9, tzinfo=UTC)
#: A tombstone's time after COPIED (rule A's bound: it covers only a copy made before it).
DELETED: Final = '2026-11-20T00:00:00+00:00'
RUN: Final = SourceRun(('raw/web/', 'silver/web/'), datetime(2026, 12, 10, tzinfo=UTC), {'pk': 'AUDIT#retention'})


def _versions(*times: datetime | None) -> list[dict[str, Any]]:
    return [{'Key': 'k', **({'LastModified': at} if at is not None else {})} for at in times]


def _label(named: list[dict[str, str]], *, erased: AbstractSet[tuple[str, str]] = frozenset(),
           runs: Sequence[SourceRun] = (), versions: Sequence[dict[str, Any]] = ()) -> list[dict[str, str]]:
    return label(named, erased=lambda labels: {found: {'deleted_at': DELETED} for found in labels if found in erased},
                 runs=lambda: list(runs), versions=lambda _key: list(versions) or _versions(COPIED))


# ── which item a key names ───────────────────────────────────────────────────

def test_a_silver_key_names_its_item_outright():
    assert label_of('silver', SILVER) == ('web', 'f1')


def test_a_plain_raw_stem_names_the_item_the_processor_keyed():
    assert label_of('raw', RAW) == ('web', feedback_item_id('web', 'msg_1'))


def test_a_feedback_forms_raw_stem_is_its_feedback_id_itself():
    assert label_of('raw', f'raw/{FEEDBACK_FORM_SOURCE}/2026/01/01/fid_1/0123456789abcdef.json') == (
        FEEDBACK_FORM_SOURCE, 'fid_1')


@pytest.mark.parametrize(('family', 'key'), [
    ('silver', 'silver/web/f 1/20260101T000000000000Z-0a0b0c0d.json'),
    ('raw', 'raw/web/2026/01/01/h.' + 'a' * 64 + '/0123456789abcdef.json'),
    ('raw', 'raw/csv_upload/2026/01/01/0b6f6c1e.csv'),
    ('memory-imports', 'memory-imports/imp_0123abcd.json'),
    ('processed', 'processed/reviews_a/2026-11-30.csv'),
    ('engineering', 'ws/default/runs/r1/out.json'),
], ids=['silver-not-plain', 'hashed-stem', 'whole-file', 'memory-imports', 'processed', 'engineering'])
def test_a_key_that_names_no_item_has_no_label(family, key):
    assert label_of(family, key) is None


# ── the rule, on stubs ───────────────────────────────────────────────────────

def test_a_source_a_tombstone_covers_is_erased():
    assert _label([{'family': 'silver', 'key': SILVER}], erased={('web', 'f1')}) == [
        {'family': 'silver', 'key': SILVER, 'kind': ERASED}]


def test_a_source_with_no_tombstone_and_no_run_is_gone_no_tombstone_never_erased():
    assert _label([{'family': 'silver', 'key': SILVER}]) == [{'family': 'silver', 'key': SILVER, 'kind': NO_TOMBSTONE}]


def test_a_whole_source_erasure_after_the_copy_covers_a_raw_key_even_unlabelled():
    hashed = 'raw/web/2026/01/01/h.' + 'a' * 64 + '/0123456789abcdef.json'

    assert _label([{'family': 'raw', 'key': hashed}], runs=[RUN]) == [{'family': 'raw', 'key': hashed, 'kind': ERASED}]


def test_a_whole_source_erasure_covers_a_silver_key_under_its_folder():
    assert _label([{'family': 'silver', 'key': SILVER}], runs=[RUN])[0]['kind'] == ERASED


@pytest.mark.parametrize('versions', [
    _versions(COPIED, datetime(2026, 12, 11, tzinfo=UTC)),
    _versions(COPIED, None),
    [],
], ids=['a-version-after-the-run', 'a-version-undated', 'no-version'])
def test_a_run_the_copys_newest_version_does_not_precede_never_erases(versions):
    """Every version must be older than the run: one made after it (a source made again since) is not under it."""
    assert label([{'family': 'raw', 'key': RAW}], erased=lambda _labels: {}, runs=lambda: [RUN],
                 versions=lambda _key: versions)[0]['kind'] == NO_TOMBSTONE


def test_a_run_of_another_source_never_erases():
    other = SourceRun(('raw/other/',), RUN.started, RUN.cover)

    assert _label([{'family': 'raw', 'key': RAW}], runs=[other])[0]['kind'] == NO_TOMBSTONE


def test_a_run_never_covers_the_families_it_does_not_reach():
    """Beside a raw key, so the runs are read: a run whose folder holds every key covers only raw and Silver ones."""
    processed = 'processed/reviews_a/2026-11-30.csv'
    everything = SourceRun(('',), RUN.started, RUN.cover)

    kinds = _label([{'family': 'raw', 'key': RAW}, {'family': 'processed', 'key': processed}], runs=[everything])

    assert [item['kind'] for item in kinds] == [ERASED, NO_TOMBSTONE]


def test_the_runs_are_read_only_when_a_raw_or_silver_key_no_tombstone_covers_by_time_is_named():
    read: list[int] = []

    label([{'family': 'silver', 'key': SILVER}], erased=lambda labels: {found: {'deleted_at': DELETED} for found in labels},
          runs=lambda: read.append(1) or [], versions=lambda _key: _versions(COPIED))

    assert read == []


def test_a_key_of_another_family_alone_reads_no_runs():
    read: list[int] = []

    kinds = label([{'family': 'processed', 'key': 'processed/reviews_a/2026-11-30.csv'}], erased=lambda _labels: {},
                  runs=lambda: read.append(1) or [RUN], versions=lambda _key: _versions(COPIED))

    assert ([item['kind'] for item in kinds], read) == ([NO_TOMBSTONE], [])


def test_the_copys_versions_are_read_only_for_a_key_some_runs_folder_holds():
    read: list[str] = []
    other = SourceRun(('raw/other/',), RUN.started, RUN.cover)

    label([{'family': 'raw', 'key': RAW}], erased=lambda _labels: {}, runs=lambda: [other],
          versions=lambda key: read.append(key) or [])

    assert read == []


def test_the_first_covering_run_by_its_start_is_the_one_named():
    later = SourceRun(RUN.prefixes, datetime(2026, 12, 12, tzinfo=UTC), {'pk': 'later'})

    assert run_covering([RUN, later], RAW, COPIED) is RUN
    assert run_covering([later, RUN], RAW, COPIED) is RUN


def test_a_run_covers_only_a_key_under_its_folders():
    """As voc-retention's mode calls it, the runs not filtered first."""
    other = SourceRun(('raw/other/',), RUN.started, RUN.cover)

    assert run_covering([other], RAW, COPIED) is None
    assert run_covering([RUN], RAW, COPIED) is RUN


def test_the_newest_version_is_the_latest_dated_and_none_when_any_is_undated():
    assert newest_version(_versions(COPIED, datetime(2026, 12, 1, tzinfo=UTC))) == datetime(2026, 12, 1, tzinfo=UTC)
    assert newest_version(_versions(COPIED, None)) is None


# ── its reads, on moto ───────────────────────────────────────────────────────

@pytest.fixture
def aggregates() -> Iterator[Any]:
    from moto import mock_aws

    from shared.test.moto_tables import create_pk_sk_table

    with mock_aws():
        yield create_pk_sk_table('voc-aggregates-labels')


@pytest.mark.parametrize('mode', ['erase', 'retention'])
def test_an_erasures_or_a_windows_tombstone_records_the_item_erased(aggregates, mode):
    aggregates.put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': mode, 'legal_basis': 'consent',
                              'deleted_at': DELETED})

    assert erased_ids(aggregates, [('web', 'f1')]) == {
        ('web', 'f1'): {'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': mode, 'legal_basis': 'consent',
                        'deleted_at': DELETED}}


def test_an_erased_tombstone_with_no_time_is_read_without_one(aggregates):
    """Rule A's bound reads the time it has: none is no time, never one made up."""
    aggregates.put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase'})

    assert erased_ids(aggregates, [('web', 'f1')]) == {
        ('web', 'f1'): {'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'erase'}}


def test_a_tombstone_of_another_mode_or_none_never_records_it(aggregates):
    aggregates.put_item(Item={'pk': 'AUDIT#tombstone#web', 'sk': 'f1', 'mode': 'deidentify'})

    assert erased_ids(aggregates, [('web', 'f1'), ('web', 'f2')]) == {}


RUN_ROW: Final = {'pk': 'AUDIT#retention', 'sk': '2026-12-10T00:00:00+00:00#r1', 'mode': 'erase', 'field': 'source',
                  'source': 'web', 'status': 'completed', 'started_at': '2026-12-10T00:00:00Z'}


@pytest.mark.parametrize('other', [{'status': 'failed'}, {'field': 'email'}, {'mode': 'retention'},
                                   {'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'},
                                   {'job_workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'}],
                         ids=['not-completed', 'not-whole-source', 'a-window', 'a-workspaces', 'run-as-the-deployment'])
def test_only_a_completed_deployment_wide_whole_source_erasure_is_a_source_run(aggregates, other):
    aggregates.put_item(Item=RUN_ROW)
    aggregates.put_item(Item={**RUN_ROW, 'sk': '2026-12-11T00:00:00+00:00#r2', **other})

    found = source_runs(aggregates)

    assert [(run.prefixes, run.started) for run in found] == [(('raw/web/', 'silver/web/'),
                                                               datetime(2026, 12, 10, tzinfo=UTC))]
    assert found[0].cover == {'pk': 'AUDIT#retention', 'sk': RUN_ROW['sk'], 'mode': 'erase', 'field': 'source'}


def test_more_source_runs_than_the_cap_stop_by_name(aggregates, monkeypatch):
    from shared import gone_labels

    monkeypatch.setattr(gone_labels, 'MAX_SOURCE_RUNS', 1)
    for number in range(2):
        aggregates.put_item(Item={**RUN_ROW, 'sk': f'2026-12-1{number}#r{number}'})

    with pytest.raises(SourceRunsTooMany):
        source_runs(aggregates)


def test_source_runs_exactly_at_the_cap_are_all_kept(aggregates, monkeypatch):
    from shared import gone_labels

    monkeypatch.setattr(gone_labels, 'MAX_SOURCE_RUNS', 2)
    for number in range(2):
        aggregates.put_item(Item={**RUN_ROW, 'sk': f'2026-12-1{number}#r{number}'})

    assert len(source_runs(aggregates)) == 2
    assert MAX_SOURCE_RUNS == 1_000   # the cap as shipped, far above the runs a deployment makes


# ── rule A's time bound (voc-lead's 14:16; voc-mp-d's e57013360, word for word) ────────────────

LATER: Final = datetime(2026, 11, 10, tzinfo=UTC)


@pytest.mark.parametrize('cover', [{'deleted_at': '2026-11-01T00:00:00+00:00'}, {}, {'deleted_at': '2026-11-20T00:00:00'}],
                         ids=['before-the-copy', 'no-time', 'no-offset'])
def test_a_tombstone_before_the_copy_or_with_no_time_keeps_it(cover):
    """A copy made after its item's erasure (ingested again, removed by hand) is not that erasure's."""
    assert label([{'family': 'silver', 'key': SILVER}], erased=lambda labels: dict.fromkeys(labels, cover),
                 runs=list, versions=lambda _key: _versions(COPIED))[0]['kind'] == NO_TOMBSTONE


@pytest.mark.parametrize(('deleted', 'kind'), [(DELETED, ERASED), ('2026-11-05T00:00:00+00:00', NO_TOMBSTONE)],
                         ids=['after-the-newest', 'between-the-two'])
def test_a_tombstone_covers_a_two_version_copy_only_when_after_its_newest_version(deleted, kind):
    assert label([{'family': 'silver', 'key': SILVER}],
                 erased=lambda labels: {found: {'deleted_at': deleted} for found in labels}, runs=list,
                 versions=lambda _key: _versions(COPIED, LATER))[0]['kind'] == kind


@pytest.mark.parametrize('versions', [_versions(COPIED, None), _versions(None)], ids=['one-undated', 'all-undated'])
def test_a_tombstone_never_erases_a_copy_whose_newest_version_is_unknown(versions):
    """voc-mp-d's undated-version row (voc-lead's 16:52 of 12-15): an undated version leaves the newest unknown, so the
    tombstone's time bound cannot hold, however late the tombstone; no run covers it either."""
    assert label([{'family': 'silver', 'key': SILVER}],
                 erased=lambda labels: {found: {'deleted_at': '2099-01-01T00:00:00+00:00'} for found in labels},
                 runs=lambda: [RUN], versions=lambda _key: versions)[0]['kind'] == NO_TOMBSTONE   # a run after the copy


def test_a_tombstone_whose_copy_has_no_versions_left_keeps_it():
    """A copy already deleted after its erasure (voc-retention's erase_gone_copies, a hand delete): no time, so not
    erased by the tombstone, and no run covers a copy with none."""
    assert label([{'family': 'silver', 'key': SILVER}],
                 erased=lambda labels: {found: {'deleted_at': DELETED} for found in labels}, runs=lambda: [RUN],
                 versions=lambda _key: [])[0]['kind'] == NO_TOMBSTONE


def test_a_stale_tombstone_under_a_later_run_leaves_the_copy_to_the_run():
    stale = {'deleted_at': '2026-11-01T00:00:00+00:00'}

    assert label([{'family': 'raw', 'key': RAW}], erased=lambda labels: dict.fromkeys(labels, stale),
                 runs=lambda: [RUN], versions=lambda _key: _versions(COPIED))[0]['kind'] == ERASED


def test_the_copys_versions_are_read_once_for_both_rules():
    read: list[str] = []
    stale = {'deleted_at': '2026-11-01T00:00:00+00:00'}

    label([{'family': 'raw', 'key': RAW}], erased=lambda labels: dict.fromkeys(labels, stale),
          runs=lambda: [RUN], versions=lambda key: read.append(key) or _versions(COPIED))

    assert read == [RAW]


@pytest.mark.parametrize(('cover', 'copied', 'covers'), [
    ({'deleted_at': DELETED}, COPIED, True),
    ({'deleted_at': '2026-11-01T00:00:00+00:00'}, COPIED, False),
    ({'deleted_at': COPIED.isoformat()}, COPIED, False),
    ({'deleted_at': DELETED}, None, False),
    ({}, COPIED, False),
    ({'deleted_at': '2026-11-20T00:00:00'}, COPIED, False),
], ids=['after', 'before', 'at-the-same-time', 'no-versions', 'no-time', 'no-offset'])
def test_tombstone_covers_only_a_copy_made_before_its_time(cover, copied, covers):
    assert tombstone_covers(cover, copied) is covers
