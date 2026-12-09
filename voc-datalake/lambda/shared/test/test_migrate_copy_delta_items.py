"""3h-M3-3b, the cut-over's delta for a copy step's rows (docs/multi-workspace.md, the cut-over's step 2): in M3's
delta pass (``Store.delta``, the pass's name: the freeze it runs under, set by the cut-over's one process) a copy step
walks its table again from the first page under a checkpoint of that pass's own
(``MIGRATION#{table}#{step}#delta#{pass}``), puts the migration's own copy of a source item changed since M2 again
over itself (``recopied``), only while that copy is still the one read, and copies what was added since. M2's own
walk, checkpoint and counts are as they were. What part 1 does not put again yet refuses by name
(``delta_not_built``). Against moto (DynamoDB and KMS), through the store's real wiring (``replace_ours``)."""
from __future__ import annotations

import dataclasses
from typing import Any, Final

import pytest

from shared.test.migrate_scripts import (
    copies_of,
    copy_deployment,
    migrate_copy_script,
    rows_by_key,
    run_copy_step,
    unpacked,
)

HOLDER: Final = 'migration-m3-abc123'
BRAND: Final = {'pk': 'SETTINGS#brand', 'sk': 'config', 'name': 'Old name', 'colors': ['#111111']}
CATEGORIES: Final = {'pk': 'SETTINGS#categories', 'sk': 'config', 'categories': [{'name': 'billing'}]}
STEP: Final = 'settings'
#: The freeze each delta pass runs under (its name in the pass's checkpoint).
FREEZE: Final = 'frz-2026-12-07T22.00.00'
LATER_FREEZE: Final = 'frz-2026-12-08T09.00.00'


@pytest.fixture(scope='module')
def script():
    yield from migrate_copy_script()


@pytest.fixture
def deployment(script):
    """M2's settings walk done on the deployment's two kinds, then the brand renamed in the deployment (M2 kept
    serving while it ran)."""
    for found in copy_deployment(script, (BRAND, CATEGORIES)):
        assert run_copy_step(script, STEP, found.store, HOLDER)['families'][STEP]['copied'] == 2
        found.aggregates.put_item(Item={**BRAND, 'name': 'New name'})
        yield found


def _delta(store: Any, freeze: str = FREEZE) -> Any:
    return dataclasses.replace(store, delta=freeze)


def _brand(deployment) -> dict[str, Any]:
    return copies_of(deployment)[f'WS#{deployment.ws}#SETTINGS#brand', 'config']


def _checkpoint(script, deployment, step: str) -> dict[str, Any] | None:
    key = script.copier.checkpoint_key(deployment.ws, 'voc-aggregates', step)
    return rows_by_key(deployment.workspaces).get((key['pk'], key['sk']))


def test_m2_run_again_after_its_walk_is_done_walks_nothing_and_leaves_the_change(script, deployment):
    """Why the delta needs a pass of its own: M2's done walk reports its checkpoint, the renamed brand unseen."""
    report = run_copy_step(script, STEP, deployment.store, HOLDER)
    assert (report['status'], report.get('outcome')) == ('ready', 'copied'), report
    assert report['families'][STEP] == {'read': 2, 'copied': 2, 'already': 0, 'changed': 0}
    assert _brand(deployment)['name'] == 'Old name'


def test_m2_walking_again_counts_the_change_and_never_puts_it(script, deployment):
    """M2 (no delta pass) leaves the migration's own copy of a changed source as it is, ``changed``."""
    key = script.copier.checkpoint_key(deployment.ws, 'voc-aggregates', STEP)
    deployment.workspaces.delete_item(Key=key)
    report = run_copy_step(script, STEP, deployment.store, HOLDER)
    assert report['families'][STEP] == {'read': 2, 'copied': 0, 'already': 1, 'changed': 1}
    assert _brand(deployment)['name'] == 'Old name'


def test_the_delta_pass_puts_a_changed_source_again_over_the_migrations_own_copy(script, deployment):
    before = _brand(deployment)

    report = run_copy_step(script, STEP, _delta(deployment.store), HOLDER)

    assert (report['status'], report.get('outcome')) == ('ready', 'copied')
    assert report['families'][STEP] == {'read': 2, 'copied': 0, 'already': 1, 'changed': 0, 'recopied': 1}
    after = _brand(deployment)
    assert after['name'] == 'New name'
    assert after['migrated_from'] == before['migrated_from'] == {'pk': 'SETTINGS#brand', 'sk': 'config'}
    assert after['migrated_at'] > before['migrated_at']  # the copy is the delta's own now


def test_the_delta_pass_keeps_its_own_checkpoint_and_leaves_m2s(script, deployment):
    m2 = _checkpoint(script, deployment, STEP)

    run_copy_step(script, STEP, _delta(deployment.store), HOLDER)

    assert _checkpoint(script, deployment, STEP) == m2  # M2's record as it was
    delta = _checkpoint(script, deployment, f'{STEP}#delta#{FREEZE}')  # the key's form, pinned
    assert delta is not None
    assert delta['done'] is True
    assert delta['families'][STEP]['recopied'] == 1


def test_a_rerun_under_the_same_freeze_resumes_its_pass_and_puts_nothing_again(script, deployment):
    run_copy_step(script, STEP, _delta(deployment.store), HOLDER)
    copied = _brand(deployment)
    report = run_copy_step(script, STEP, _delta(deployment.store), HOLDER)
    assert report['families'][STEP]['recopied'] == 1  # its own checkpoint's count, nothing walked again
    assert _brand(deployment) == copied


def test_a_later_freezes_delta_walks_again_and_puts_what_changed_since_the_first(script, deployment):
    """M3 stopped and unfrozen, the deployment written again, then M3 run anew: its delta is a pass of its own."""
    run_copy_step(script, STEP, _delta(deployment.store), HOLDER)
    deployment.aggregates.put_item(Item={**BRAND, 'name': 'Newer name'})

    report = run_copy_step(script, STEP, _delta(deployment.store, LATER_FREEZE), HOLDER)

    assert report['families'][STEP] == {'read': 2, 'copied': 0, 'already': 1, 'changed': 0, 'recopied': 1}
    assert _brand(deployment)['name'] == 'Newer name'


def test_the_delta_digests_the_copy_it_put(script, deployment):
    run_copy_step(script, STEP, _delta(deployment.store), HOLDER)
    base = script.copier.checkpoint_key(deployment.ws, 'voc-aggregates', f'{STEP}#delta#{FREEZE}')
    record = rows_by_key(deployment.workspaces)[base['pk'], f"{base['sk']}#digests#000001#{STEP}"]
    key = deployment.store.migration_key(deployment.ws, False)
    copier = script.copier
    held = sorted(copier.keyed_digest(key, copier.canonical(row)) for row in copies_of(deployment).values())
    assert sorted(unpacked(record)) == held


def test_the_delta_copies_an_item_added_since_m2(script, deployment):
    deployment.aggregates.put_item(Item={'pk': 'SETTINGS#sources', 'sk': 'config', 'sources': []})
    report = run_copy_step(script, STEP, _delta(deployment.store), HOLDER)
    assert report['families'][STEP] == {'read': 3, 'copied': 1, 'already': 1, 'changed': 0, 'recopied': 1}
    assert (f'WS#{deployment.ws}#SETTINGS#sources', 'config') in copies_of(deployment)


def test_a_copy_changed_after_the_delta_read_it_stops_the_family_and_is_not_overwritten(script, deployment):
    """The put is conditional on the copy read: one put again between the read and the put (here: the read answers
    an older copy) is refused as ``family_differs``, naming the family, and the copy there stays."""
    store = deployment.store
    there = _brand(deployment)

    def read_older(table: str, item: Any) -> Any:
        found = store.read_copy(table, item)
        return {**found, 'migrated_at': '2000-01-01T00:00:00+00:00'} if found and 'name' in found else found

    report = run_copy_step(script, STEP, dataclasses.replace(_delta(store), read_copy=read_older), HOLDER)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs', STEP)
    assert _brand(deployment) == there


def test_a_copy_whose_source_keys_changed_after_the_read_is_not_put_over(script, deployment):
    """Both halves of the condition count: default's copy keeps the ``migrated_at`` read, but its ``migrated_from``
    is no longer the one read (here: the read answers the right one, the copy there names another source)."""
    store = deployment.store
    key = (f'WS#{deployment.ws}#SETTINGS#brand', 'config')
    there = {**_brand(deployment), 'migrated_from': {'pk': 'SETTINGS#other', 'sk': 'config'}}
    deployment.aggregates.put_item(Item=there)

    def read_as_ours(table: str, item: Any) -> Any:
        found = store.read_copy(table, item)
        return {**found, 'migrated_from': item['migrated_from']} if found and 'name' in found else found

    report = run_copy_step(script, STEP, dataclasses.replace(_delta(store), read_copy=read_as_ours), HOLDER)

    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'family_differs', STEP)
    assert copies_of(deployment)[key] == there


def test_an_item_at_defaults_key_that_is_not_the_migrations_copy_is_never_put_over(script, deployment):
    key = (f'WS#{deployment.ws}#SETTINGS#brand', 'config')
    deployment.aggregates.put_item(Item={'pk': key[0], 'sk': key[1], 'name': 'Written in default'})
    report = run_copy_step(script, STEP, _delta(deployment.store), HOLDER)
    assert (report['status'], report.get('reason')) == ('refused', 'family_differs')
    assert copies_of(deployment)[key]['name'] == 'Written in default'


@pytest.mark.parametrize('step', ['radar-exa', 'memory-imports', 'import-processed'])  # radar-exa: 7.488.00, its delta next; plugins and design tools: 7.487.00
def test_a_step_the_delta_does_not_put_again_yet_refuses_by_name_and_writes_nothing(script, deployment, step):
    """Never a walk reported done that did not walk (M2's done checkpoint taken for the delta's): refused."""
    before = rows_by_key(deployment.workspaces)
    report = script.STEP_RUNS[step](_delta(deployment.store), lambda: {'status': 'ready'}, apply=True, holder=HOLDER,
                                    now=script.m1.utc_now)
    assert (report['status'], report.get('reason')) == ('refused', 'delta_not_built')
    assert rows_by_key(deployment.workspaces) == before


def test_the_delta_puts_a_changed_row_object_again_before_its_rows_and_m2_leaves_it(script):
    """A row put again must never name the old copy of its object: the delta's row objects go through the copy that
    puts a changed one again (M3-3b part 2); M2's leave it ``changed``."""
    move = script.row_objects.Move('avatars/per_a/a.png', 'ws/x/avatars/per_a/a.png')
    store = script.Store(**{**_bare(script), 'copy_row_object': lambda *_args: ('changed', 'digest'),
                            'recopy_row_object': lambda *_args: ('recopied', 'digest')})
    counts = script.copier.Counts(objects=True)
    script._move_objects(store, 'x', [move], b'', counts, lambda: None)
    assert (counts.objects_changed, counts.objects_recopied) == (1, 0)  # M2: counted, left for the delta
    script._move_objects(dataclasses.replace(store, delta=FREEZE), 'x', [move], b'', counts, lambda: None)
    assert (counts.objects_changed, counts.objects_recopied) == (1, 1)
    assert counts.object_digests == ['digest', 'digest']


def _bare(script) -> dict[str, Any]:
    """A Store's required fields, each refusing to be called (the test needs only the row object's copy)."""
    def never(*_args: Any) -> Any:
        raise AssertionError('not called')

    return {field.name: never for field in dataclasses.fields(script.Store)
            if field.default is dataclasses.MISSING and field.default_factory is dataclasses.MISSING}


@pytest.mark.parametrize('bad', [f'{STEP}#delta#{FREEZE}', f'{STEP}#delta'])
def test_a_step_name_holding_the_delta_mark_is_refused(script, bad):
    assert script.copier.walk_step(STEP, '') == STEP
    assert script.copier.walk_step(STEP, FREEZE) == f'{STEP}#delta#{FREEZE}'
    with pytest.raises(ValueError, match='never holds the delta pass mark'):
        script.copier.walk_step(bad, FREEZE)


@pytest.mark.parametrize('name', ['2026-12-07T22:00:00+00:00', 'migration-m3_abc.1', 'x' * 128])
def test_a_freezes_id_names_its_pass(script, name):
    """A freeze's id as M3 writes it (an ISO time, a holder's name), up to 128 characters."""
    assert script.copier.walk_step(STEP, name) == f'{STEP}#delta#{name}'


@pytest.mark.parametrize('name', ['a#b', 'a/b', 'a b', 'x' * 129])
def test_a_pass_name_that_is_not_one_plain_token_is_refused(script, name):
    with pytest.raises(ValueError, match='one plain token'):
        script.copier.walk_step(STEP, name)
