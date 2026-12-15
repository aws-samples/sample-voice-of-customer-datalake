"""(7.603.00, voc-lead's ruling (i) of 12-14) M3's step 7 last check (scripts/workspaces/migration_last_check.py): the
deployment's sources walked again against the delta's records; a one-click unsubscribe since is carried (recorded,
re-copied with the run's time, read back, checked, named; a rerun finds it carried, or carries it again); a review
link step 5 routed is judged by its saved link; a source DynamoDB's sweep took is judged as the verify judges it; any
other difference stops, an edit of the same row included, before anything is written; a row the rules refuse stops by
name; the members read again, nothing written: a member default lost kept so only with the audit row of its
membership ended, anything else a stop. Against moto through the store's real wiring, M2's pass and the delta's
first."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from datetime import UTC, datetime
from types import ModuleType, SimpleNamespace
from typing import Any, Final

import pytest
from boto3.dynamodb.conditions import Key

from shared.test.delta_world import delta_tables
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    answered,
    copy_deployment,
    loaded_script,
    projects_deployment,
    run_copy_step,
    written,
)
from shared.test.repo_paths import repo_root
from shared.workspace_members import Account

_SCRIPT = repo_root() / 'scripts' / 'workspaces' / 'migration_last_check.py'
HOLDER: Final = 'migration-m3-last123'
FREEZE: Final = '2026-12-08T09:00:00+00:00'
#: The check's clock (the run's time after the mark): ahead of the swept list's ``ttl``, behind every other.
AT: Final = '2027-01-02T00:00:00+00:00'
STEPS: Final = {'participants': ('voc-participants', ('participants',))}
PERSON: Final = {'pk': 'PERSON#per_1', 'sk': 'META', 'email': 'pat@example.com', 'status': 'active',
                 'gsi1pk': 'PEOPLE', 'gsi1sk': 'pat@example.com', 'updated_at': '2026-12-01T00:00:00+00:00'}
#: A list whose ``ttl`` passes between the delta and the check (``AT``).
SWEPT: Final = {'pk': 'LIST#lst_2', 'sk': 'META', 'name': 'Old list', 'gsi1pk': 'LISTS', 'gsi1sk': 'old list',
                'ttl': int(datetime(2027, 1, 1, tzinfo=UTC).timestamp())}
ROWS: Final = [PERSON, {'pk': 'LIST#lst_1', 'sk': 'META', 'name': 'Beta testers', 'gsi1pk': 'LISTS',
                        'gsi1sk': 'beta testers'}, SWEPT]
ADA: Final = Account(sub='sub-ada', email='ada@example.com', name='Ada', created=False)
EVE: Final = Account(sub='sub-eve', email='eve@example.com', name='Eve', created=False)
BOB: Final = Account(sub='sub-bob', email='bob@example.com', name='Bob', created=False)
GROUPS: Final = [(ADA, 'admin'), (BOB, 'editor'), (EVE, 'editor')]


@pytest.fixture(scope='module')
def check() -> Iterator[ModuleType]:
    yield from loaded_script('migration_last_check', _SCRIPT, (*LOADED_BY_MIGRATE_COPY, 'migration_last_check',
                                                               'migration_verify', 'migration_routes'))


@pytest.fixture
def world(check) -> Iterator[SimpleNamespace]:
    """M2's participants step, then the delta pass's (its records the last check matches), Ada, Bob and Eve members."""
    m2 = check.m2
    for found in copy_deployment(m2, (), tables={'voc-participants': [dict(row) for row in ROWS]}):
        store = dataclasses.replace(found.store, members=lambda: GROUPS)
        assert run_copy_step(m2, 'participants', store, HOLDER).get('status') == 'ready'
        assert m2.members_step(store, lambda: {'status': 'ready'}, apply=True, holder=HOLDER,
                               now=m2.m1.utc_now).get('outcome') == 'members_added'
        delta = dataclasses.replace(store, delta=FREEZE)
        assert run_copy_step(m2, 'participants', delta, HOLDER).get('status') == 'ready'
        yield SimpleNamespace(store=delta, ws=found.ws, participants=found.tables['voc-participants'],
                              workspaces=found.workspaces)


def _rows(check: ModuleType, world: Any, renew: Any = lambda: True, **more: Any) -> dict[str, Any]:
    store = dataclasses.replace(world.store, **more) if more else world.store
    return check.last_check_rows(store, world.ws, renew, at=AT, steps=STEPS)


def _copy(world: Any) -> dict[str, Any]:
    """Default's copy of the person, held to be there (``written``)."""
    return written(world.participants.get_item(Key={'pk': f'WS#{world.ws}#PERSON#per_1', 'sk': 'META'},
                                               ConsistentRead=True).get('Item'), "default's copy of the person")


def _unsubscribe(world: Any, **also: Any) -> None:
    """The deployment's person as one-click unsubscribe leaves it (participants_store.py ``mark_unsubscribed``)."""
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T10:00:00+00:00',
                                      'updated_at': '2026-12-08T10:00:00+00:00', **also})


# ── the rows ────────────────────────────────────────────────────────────────

def test_with_nothing_changed_since_the_delta_the_rows_check_passes(check, world):
    assert _rows(check, world) == {'status': 'ready', 'summary': {'tables_checked': 1}}


def test_an_unsubscribe_since_the_delta_is_carried_re_copied_checked_and_named(check, world):
    _unsubscribe(world)

    answer = _rows(check, world)

    assert answer.get('status') == 'ready'
    assert answer.get('carried') == [{'kind': 'unsubscribe', 'table': 'voc-participants',
                                  'key': {'pk': 'PERSON#per_1', 'sk': 'META'}, 'recopied': True}]
    assert (_copy(world).get('status'), _copy(world).get('unsubscribed_at')) == ('unsubscribed', '2026-12-08T10:00:00+00:00')
    assert _copy(world).get('migrated_at') == AT   # the carry's own time, as every write of the migration's


def test_a_rerun_after_a_carry_finds_it_carried_and_writes_nothing(check, world):
    _unsubscribe(world)
    assert _rows(check, world).get('status') == 'ready'
    puts: list[str] = []
    replace = world.store.replace_copy

    def counted(table: str, copied: Any, there: Any) -> bool:
        puts.append(table)
        return replace(table, copied, there)

    assert _rows(check, world, replace_copy=counted) == {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [
        {'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'PERSON#per_1', 'sk': 'META'},
         'recopied': True, 'carried_earlier': True}]}   # named again: the report lists every one
    assert puts == []


def test_a_person_who_unsubscribed_again_after_a_carry_is_carried_again_on_the_rerun(check, world):
    """One-click unsubscribe again between two runs of step 7 (its ``updated_at`` alone changes): the record still
    knows the delta's copy, so the rerun carries it again, never a stop."""
    _unsubscribe(world)
    assert _rows(check, world).get('status') == 'ready'
    world.participants.update_item(Key={'pk': PERSON['pk'], 'sk': PERSON['sk']}, UpdateExpression='SET updated_at = :u',
                                   ExpressionAttributeValues={':u': '2026-12-08T11:00:00+00:00'})

    answer = _rows(check, world)

    assert (answer.get('status'), [carry.get('carried_earlier') for carry in answer.get('carried') or ()]) == (
        'ready', [None])
    assert _copy(world).get('updated_at') == '2026-12-08T11:00:00+00:00'
    assert _rows(check, world) == {'status': 'ready', 'summary': {'tables_checked': 1}, 'carried': [   # and again
        {'kind': 'unsubscribe', 'table': 'voc-participants', 'key': {'pk': 'PERSON#per_1', 'sk': 'META'},
         'recopied': True, 'carried_earlier': True}]}   # the record rewritten keeps the delta's copy: no note


def test_a_carry_cut_short_after_its_record_is_carried_again_by_the_next_run(check, world):
    _unsubscribe(world)
    assert _rows(check, world, replace_copy=lambda _table, _copied, _there: False).get('reason') == (
        'last_check_carry_failed')
    assert _copy(world).get('status') == 'active'

    assert (_rows(check, world).get('carried') or [{}])[0].get('kind') == 'unsubscribe'
    assert _copy(world).get('status') == 'unsubscribed'


def test_a_source_the_sweep_took_is_judged_as_the_verify_judges_it(check, world):
    """The list's ttl passed by the check: its source gone, default's copy still there and past its ttl, it is
    DynamoDB's to remove: no stop. Its copy swept too, gone from both sides: a note, no stop."""
    world.participants.delete_item(Key={'pk': SWEPT['pk'], 'sk': SWEPT['sk']})
    assert _rows(check, world) == {'status': 'ready', 'summary': {'tables_checked': 1}}

    world.participants.delete_item(Key={'pk': f"WS#{world.ws}#{SWEPT['pk']}", 'sk': SWEPT['sk']})
    assert _rows(check, world) == {'status': 'ready', 'summary': {'tables_checked': 1},
                                   'gone_both_sides': {'participants': 1}}


def test_an_erasure_during_step_7_that_de_identified_both_sides_is_a_note_matched_in_default(check, world):
    """After the mark an erasure (or a retention window) reaches default's copy with the deployment's row (voc-lead's
    10:16): a row de-identified on both sides is no difference, and no row gone."""
    erased = {'email': 'erased', 'gsi1sk': 'erased'}
    world.participants.put_item(Item={**PERSON, **erased})
    world.participants.put_item(Item={**_copy(world), **erased})

    assert _rows(check, world) == {'status': 'ready', 'summary': {'tables_checked': 1},
                                   'matched_in_default': {'participants': 1}}


def test_an_erasure_that_deleted_both_sides_is_a_note_gone_both_sides(check, world):
    world.participants.delete_item(Key={'pk': 'LIST#lst_1', 'sk': 'META'})
    world.participants.delete_item(Key={'pk': f'WS#{world.ws}#LIST#lst_1', 'sk': 'META'})

    assert _rows(check, world) == {'status': 'ready', 'summary': {'tables_checked': 1},
                                   'gone_both_sides': {'participants': 1}}


def test_an_erasure_that_missed_defaults_copy_stops(check, world):
    """The deployment's row gone while default still holds its copy: the one case D5's copy-aware erasure missed."""
    world.participants.delete_item(Key={'pk': 'LIST#lst_1', 'sk': 'META'})

    assert _rows(check, world) == {'status': 'refused', 'reason': 'last_check_differs', 'differences': [
        {'table': 'voc-participants', 'family': 'participants', 'changed': 0, 'new': 0, 'gone': 1}]}


@pytest.mark.parametrize('broken', [{'from': None}, {'from': 'not-hex' * 9 + 'z'}, {'from': '00' * 32}],
                         ids=['no-from', 'not-hex', 'not-recorded'])
def test_a_carry_record_that_names_no_copy_the_delta_recorded_stops_writing_nothing(check, world, broken):
    """A record edited by hand (its ``to`` default's copy): never taken as an earlier carry."""
    key = {'pk': 'PERSON#per_1', 'sk': 'META'}
    digest_key = world.store.migration_key(world.ws, False)
    held = check.copier.keyed_digest(digest_key, check.copier.canonical(_copy(world)))
    record = check.carry_key(world.ws, 'voc-participants', world.store.delta, digest_key, key)
    world.store.put_checkpoint({**record, 'to': held, **({} if broken['from'] is None else broken)}, ())
    _unsubscribe(world)
    before = _copy(world)

    assert _rows(check, world).get('reason') == 'last_check_differs'
    assert _copy(world) == before


def test_a_row_the_rules_refuse_stops_by_name(check, world, monkeypatch):
    def refused(*_args: Any) -> Any:
        raise check.copier.ItemRefused('participants', 'person_malformed')

    monkeypatch.setattr(check.m2, 'copies_on_page', refused)

    assert answered(lambda: _rows(check, world), check.m2.REFUSALS, 'a refused row') == {
        'status': 'refused', 'reason': 'last_check_row_refused', 'table': 'voc-participants', 'family': 'participants',
        'refused': 'person_malformed'}


@pytest.mark.parametrize(('there', 'copied'), [
    ({'unsubscribed_at': 'first'}, {'unsubscribed_at': 'second'}),
    ({'note': 'kept'}, {}),
    ({}, {'unsubscribed_at': None}),
    ({}, {'status': 'archived'}),
], ids=['unsubscribed-at-changed', 'a-field-removed', 'no-unsubscribed-at', 'another-status'])
def test_an_unsubscribe_is_exactly_what_mark_unsubscribed_writes(check, there, copied):
    """``unsubscribed_at`` kept once set, nothing removed, the status ``unsubscribed`` and no other."""
    base = {'pk': 'WS#d#PERSON#per_1', 'sk': 'META', 'status': 'active', 'updated_at': 'then'}
    held = {**base, **there}
    now = {**held, 'status': 'unsubscribed', 'updated_at': 'now', 'unsubscribed_at': 'second', **copied}
    for name in set(there) - set(copied) - {'status', 'unsubscribed_at'}:
        now.pop(name)

    assert check.removal_kind('voc-participants', 'participants', held, now) is None


@pytest.mark.parametrize('edit', [{'email': 'other@example.com'}, {'status': 'archived'}],
                         ids=['another-field', 'another-status'])
def test_an_edit_of_the_same_row_stops_and_writes_nothing(check, world, edit):
    world.participants.put_item(Item={**PERSON, **edit})
    before = _copy(world)

    answer = _rows(check, world)

    assert answer == {'status': 'refused', 'reason': 'last_check_differs', 'differences': [
        {'table': 'voc-participants', 'family': 'participants', 'changed': 1, 'new': 0, 'gone': 0}]}
    assert _copy(world) == before
    assert 'pat@' not in str(answer)


def test_an_unsubscribe_beside_another_change_stops(check, world):
    _unsubscribe(world, email='other@example.com')

    assert _rows(check, world).get('reason') == 'last_check_differs'


def test_a_source_gone_or_new_since_the_delta_stops(check, world):
    world.participants.delete_item(Key={'pk': 'LIST#lst_1', 'sk': 'META'})
    assert _rows(check, world).get('differences') == [
        {'table': 'voc-participants', 'family': 'participants', 'changed': 0, 'new': 0, 'gone': 1}]

    world.participants.put_item(Item={'pk': 'LIST#lst_1', 'sk': 'META', 'name': 'Beta testers', 'gsi1pk': 'LISTS',
                                      'gsi1sk': 'beta testers'})
    world.participants.put_item(Item={'pk': 'PERSON#per_9', 'sk': 'META', 'email': 'new@example.com'})
    assert _rows(check, world).get('differences') == [
        {'table': 'voc-participants', 'family': 'participants', 'changed': 0, 'new': 1, 'gone': 0}]


def test_a_difference_beside_an_unsubscribe_writes_no_carry(check, world):
    _unsubscribe(world)
    world.participants.delete_item(Key={'pk': 'LIST#lst_1', 'sk': 'META'})

    assert _rows(check, world).get('reason') == 'last_check_differs'
    assert _copy(world).get('status') == 'active'   # judged whole before any carry


def test_a_carry_whose_copy_changed_or_reads_back_otherwise_stops(check, world):
    _unsubscribe(world)
    assert _rows(check, world, replace_copy=lambda _table, _copied, _there: False) == {
        'status': 'refused', 'reason': 'last_check_carry_failed', 'table': 'voc-participants', 'family': 'participants'}

    read = world.store.read_copy
    calls: list[int] = []

    def stale_after_the_put(table: str, item: Any) -> Any:   # the judging read, then a read-back of the old copy
        calls.append(1)
        found = read(table, item)
        return {**found, 'status': 'active'} if len(calls) > 1 and found else found

    assert _rows(check, world, read_copy=stale_after_the_put).get('reason') == 'last_check_carry_failed'


def test_only_a_persons_row_of_the_participants_is_an_unsubscribe(check, world):
    """A list's META row set ``unsubscribed`` is no unsubscribe (mark_unsubscribed writes a person's row alone), nor
    is a META row of another table's family."""
    unsubscribe = {'status': 'unsubscribed', 'unsubscribed_at': 'now', 'updated_at': 'now'}
    world.participants.put_item(Item={**ROWS[1], **unsubscribe})
    assert _rows(check, world).get('reason') == 'last_check_differs'

    person = {'pk': 'WS#d#PERSON#per_1', 'sk': 'META', 'status': 'active', 'updated_at': 'then'}
    assert check.removal_kind('voc-projects', 'projects', person, {**person, **unsubscribe}) is None
    assert check.removal_kind('voc-participants', 'participants', person, {**person, **unsubscribe}) == 'unsubscribe'
    again = {**person, **unsubscribe}   # one-click unsubscribe again: updated_at alone changes
    assert check.removal_kind('voc-participants', 'participants', again, {**again, 'updated_at': 'later'}) == (
        'unsubscribe')


def test_an_unsubscribe_over_a_copy_default_changed_since_the_delta_stops(check, world):
    """Default's copy no longer the one the delta recorded (here its ``updated_at``) nor the source's copy: never
    carried over, the source counted changed."""
    world.participants.put_item(Item={**_copy(world), 'updated_at': '2026-12-08T09:30:00+00:00'})
    _unsubscribe(world)

    answer = _rows(check, world)

    assert (answer.get('reason'), answer.get('differences')) == ('last_check_differs', [
        {'table': 'voc-participants', 'family': 'participants', 'changed': 1, 'new': 0, 'gone': 0}])
    assert _copy(world).get('status') == 'active'


def test_a_carry_whose_conditional_put_lost_stops_though_the_copy_reads_as_put(check, world):
    """The put answers it did not replace the copy read (another write won): a stop, whatever is there now."""
    _unsubscribe(world)
    replace = world.store.replace_copy

    def lost(table: str, copied: Any, there: Any) -> bool:
        replace(table, copied, there)
        return False

    assert _rows(check, world, replace_copy=lost).get('reason') == 'last_check_carry_failed'


def test_the_hold_is_renewed_before_the_walk_and_before_each_carry(check, world):
    """A hold lost once the records are read stops before any source is scanned; one lost after the walk stops
    before the carry is written."""
    records, scan = world.store.records, world.store.scan_page
    read: list[int] = []
    scanned: list[int] = []

    def counted_records(ws: str, prefix: str) -> Any:
        yield from records(ws, prefix)
        read.append(1)

    def counted_scan(table: str, cursor: Any) -> Any:
        found = scan(table, cursor)
        scanned.append(1)
        return found

    assert _rows(check, world, lambda: not read, records=counted_records, scan_page=counted_scan) == {
        'status': 'refused', 'reason': 'lock_lost'}
    assert scanned == []

    _unsubscribe(world)
    assert _rows(check, world, lambda: not scanned, scan_page=counted_scan) == {'status': 'refused',
                                                                                 'reason': 'lock_lost'}
    assert _copy(world).get('status') == 'active'

    scanned.clear()
    world.participants.delete_item(Key={'pk': SWEPT['pk'], 'sk': SWEPT['sk']})   # a copy left over: default read
    defaults: list[int] = []
    scan_default = world.store.scan_default
    assert _rows(check, world, lambda: not scanned, scan_page=counted_scan, scan_default=lambda *args: (
        defaults.append(1), scan_default(*args))[1]) == {'status': 'refused', 'reason': 'lock_lost'}
    assert defaults == []   # the hold renewed before default's copies are read too


SHARE: Final = 'shr_0123456789abcdef0123456789abcdef'
LINK: Final = {'pk': f'DOCSHARE#{SHARE}', 'sk': 'META'}


@pytest.fixture
def links(check, monkeypatch) -> Iterator[SimpleNamespace]:
    """A project's review link and its registry row, M2's docshares step and the delta's, then step 5's route as
    migration_routes.py ``_route_link`` writes it: the link saved whole in default's control partition, its deployment
    row overwritten with default's routing row."""
    m2 = check.m2
    named = {'project_id': 'proj_0123456789ab', 'series_id': 'ser_' + 'b' * 24}
    ttl = int(datetime(2099, 1, 1, tzinfo=UTC).timestamp())
    link = {**LINK, **named, 'share_id': SHARE, 'document_id': 'doc_1', 'audience': 'anyone', 'revoked': False,
            'created_at': '2026-11-02T09:00:00+00:00', 'ttl': ttl}
    rows = [{'pk': 'PROJECT_IDS', 'sk': named['project_id'], 'created_at': '2026-11-02T09:00:00+00:00'},
            {'pk': f"PROJECT#{named['project_id']}", 'sk': 'META', 'name': 'Launch', 'status': 'active'},
            {'pk': 'DOCSHARE_IDS', 'sk': SHARE, **named, 'created_at': '2026-11-02T09:00:00+00:00'}, link]
    for dep in projects_deployment(m2, monkeypatch, delta_tables(m2, {'voc-projects': rows})):
        assert run_copy_step(m2, 'docshares', dep.store, HOLDER).get('status') == 'ready'
        delta = dataclasses.replace(dep.store, delta=FREEZE)
        assert run_copy_step(m2, 'docshares', delta, HOLDER).get('status') == 'ready'
        dep.workspaces.put_item(Item={'pk': f'WS#{dep.ws}', 'sk': f'MIGRATION#docshare#{SHARE}', 'link': link,
                                      'saved_at': FREEZE})
        dep.projects.put_item(Item={**LINK, 'workspace_id': dep.ws, 'routed_at': FREEZE, 'ttl': ttl})
        yield SimpleNamespace(store=delta, ws=dep.ws, workspaces=dep.workspaces, projects=dep.projects)


def _links(check: ModuleType, links: Any) -> dict[str, Any]:
    return check.last_check_rows(links.store, links.ws, lambda: True, at=AT,
                                 steps={'docshares': check.m2.COPY_STEPS['docshares']})


def test_a_review_link_step_5_routed_is_judged_by_the_link_it_saved(check, links):
    assert _links(check, links) == {'status': 'ready', 'summary': {'tables_checked': 1}}


def test_a_link_row_that_is_no_routing_row_is_judged_as_it_is_never_by_its_saved_link(check, links):
    """A late write over the routing row (a link of the deployment's again): the saved link stands for none of it."""
    saved = links.workspaces.get_item(Key={'pk': f'WS#{links.ws}', 'sk': f'MIGRATION#docshare#{SHARE}'})['Item']
    links.projects.put_item(Item={**saved['link'], 'audience': 'reviewers'})

    assert (_links(check, links).get('differences') or [{}])[0].get('changed') == 1


def test_a_routed_link_with_no_saved_row_stops_its_recorded_copy_gone(check, links):
    links.workspaces.delete_item(Key={'pk': f'WS#{links.ws}', 'sk': f'MIGRATION#docshare#{SHARE}'})

    assert _links(check, links).get('differences') == [
        {'table': 'voc-projects', 'family': 'docshares', 'changed': 0, 'new': 0, 'gone': 1}]


def test_outside_a_delta_with_no_key_or_a_delta_not_done_or_the_hold_lost_it_refuses(check, world):
    assert _rows(check, world, delta='').get('reason') == 'delta_only'
    assert answered(lambda: _rows(check, world, migration_key=lambda _ws, _create: b''), ValueError,
                    'no migration key').get('reason') == 'no_migration_key'
    assert _rows(check, world, delta='frz-other') == {'status': 'refused', 'reason': 'delta_not_done',
                                                      'table': 'voc-participants', 'step': 'participants'}
    assert _rows(check, world, lambda: False) == {'status': 'refused', 'reason': 'lock_lost'}


# ── the members ─────────────────────────────────────────────────────────────

def _members(check: ModuleType, world: Any, groups: list[tuple[Account, str]], **more: Any) -> dict[str, Any]:
    store = dataclasses.replace(world.store, members=lambda: groups, **more)
    return check.last_check_members(store, world.ws, lambda: True)


def _held(world: Any) -> dict[str, str]:
    rows = world.workspaces.query(KeyConditionExpression=Key('pk').eq(f'WS#{world.ws}') & Key('sk').begins_with(
        'MEMBER#'), ConsistentRead=True)['Items']
    return {str(row['sk']).removeprefix('MEMBER#'): str(row.get('role')) for row in rows}


def _ended(world: Any, sub: str, *, kind: str = 'member_removed', **more: str) -> None:
    """``sub``'s membership of default ended as a route ends one: its rows deleted, its audit row put (newest)."""
    world.workspaces.delete_item(Key={'pk': f'WS#{world.ws}', 'sk': f'MEMBER#{sub}'})
    world.workspaces.delete_item(Key={'pk': f'USER#{sub}', 'sk': f'WS#{world.ws}'})
    world.workspaces.put_item(Item={'pk': f'AUDIT#WS#{world.ws}', 'sk': '2099-01-01T00:00:00+00:00#zzzz', 'kind': kind,
                                    'actor': 'sub-ada', 'target': sub, 'at': '2099-01-01T00:00:00+00:00', **more})


def test_with_the_members_as_settled_the_members_check_passes(check, world):
    assert _members(check, world, GROUPS) == {'status': 'ready', 'summary': {'members_checked': 3}}


def test_a_user_deleted_during_the_freeze_leaves_both_sides_and_passes(check, world):
    """The user's delete removed their membership of default too (users_handler.py ``delete_user``) and Cognito no
    longer lists them."""
    _ended(world, 'sub-bob', via='user_deleted')

    assert _members(check, world, [(ADA, 'admin'), (EVE, 'editor')]) == {'status': 'ready',
                                                                        'summary': {'members_checked': 2}}


@pytest.mark.parametrize('kind', ['member_removed', 'member_left'])
def test_a_member_default_lost_with_its_audit_row_is_kept_so_and_named_nothing_written(check, world, kind):
    _ended(world, 'sub-eve', kind=kind)
    before = _held(world)

    answer = _members(check, world, GROUPS)

    assert (answer.get('status'), answer.get('members_removed_in_default')) == ('ready', ['sub-eve'])
    assert _held(world) == before   # never added back, nothing written


def test_a_member_default_lost_with_no_such_audit_row_stops(check, world):
    """Gone by hand, or the migration's own the newest row naming them: no membership ended by a route."""
    world.workspaces.delete_item(Key={'pk': f'WS#{world.ws}', 'sk': 'MEMBER#sub-eve'})
    assert _members(check, world, GROUPS) == {'status': 'refused', 'reason': 'last_check_members_differ',
                                              'not_listed': 0, 'missing': 1, 'role_differs': 0}

    _ended(world, 'sub-eve', via='migration')
    assert _members(check, world, GROUPS).get('missing') == 1

    _ended(world, 'sub-eve', kind='member_role_changed')   # an admin's row, but no membership ended
    assert _members(check, world, GROUPS).get('missing') == 1

    zed = Account(sub='sub-zed', email='zed@example.com', name='Zed', created=False)   # no audit row names him
    world.workspaces.put_item(Item={'pk': f'WS#{world.ws}', 'sk': 'MEMBER#sub-eve', 'role': 'editor'})
    assert _members(check, world, [*GROUPS, (zed, 'editor')]).get('missing') == 1


def test_a_member_default_holds_whom_no_group_lists_stops_writing_nothing(check, world):
    """The groups dropped Bob though his membership stands (a hand change: a user's delete removes both)."""
    answer = _members(check, world, [(ADA, 'admin'), (EVE, 'editor')])

    assert answer == {'status': 'refused', 'reason': 'last_check_members_differ', 'not_listed': 1, 'missing': 0,
                      'role_differs': 0}
    assert _held(world) == {'sub-ada': 'admin', 'sub-bob': 'editor', 'sub-eve': 'editor'}


class _AuditPages:
    """voc-workspaces' audit Query answering its pages in turn (a filter may leave a page empty)."""

    def __init__(self, pages: list[dict[str, Any]]) -> None:
        self.pages, self.asked = pages, []

    def query(self, **request: Any) -> dict[str, Any]:
        self.asked.append(request)
        return self.pages[len(self.asked) - 1]


@pytest.mark.parametrize(('pages', 'ended'), [
    ([{'Items': [], 'LastEvaluatedKey': {'pk': 'a'}}, {'Items': [{'kind': 'member_removed', 'via': 'admin'}]}], True),
    ([{'Items': [], 'LastEvaluatedKey': {'pk': 'a'}}, {'Items': []}], False),
    ([{'Items': [{'kind': 'member_added', 'via': 'migration'}], 'LastEvaluatedKey': {'pk': 'a'}},
      {'Items': [{'kind': 'member_removed', 'via': 'admin'}]}], False),
], ids=['on-a-later-page', 'on-no-page', 'the-newest-decides'])
def test_the_audit_read_pages_newest_first_and_the_newest_row_naming_the_member_decides(pages, ended):
    from shared.workspace_members import membership_ended_by_audit

    table = _AuditPages(pages)
    renewed: list[int] = []

    assert membership_ended_by_audit(table, 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sub-eve',
                                     lambda: renewed.append(len(table.asked))) is ended
    assert renewed == list(range(len(table.asked)))   # the hold renewed before each page is asked for
    assert all(request['ScanIndexForward'] is False and request['ConsistentRead'] for request in table.asked)
    assert [request.get('ExclusiveStartKey') for request in table.asked] == [None, {'pk': 'a'}][:len(table.asked)]


def test_the_hold_is_renewed_before_each_page_of_the_members(check, world):
    store = dataclasses.replace(world.store, members=lambda: GROUPS)
    assert check.last_check_members(store, world.ws, lambda: False) == {'status': 'refused', 'reason': 'lock_lost'}

    answers = iter([True, False])
    paged = dataclasses.replace(store, records=lambda ws, prefix: iter([[row] for page in world.store.records(
        ws, prefix) for row in page]))
    assert check.last_check_members(paged, world.ws, lambda: next(answers, False)) == {'status': 'refused',
                                                                                     'reason': 'lock_lost'}

    _ended(world, 'sub-eve')   # a member default lost: the hold renewed before its audit read too
    reads: list[str] = []
    calls = iter([True, True, False])   # the members' one page and its end, then the audit read's
    lost = dataclasses.replace(store, membership_ended=lambda _ws, sub, before_page: (
        before_page(), reads.append(sub), True)[2])
    assert check.last_check_members(lost, world.ws, lambda: next(calls, False)) == {'status': 'refused',
                                                                                  'reason': 'lock_lost'}
    assert reads == []


def test_a_role_that_differs_stops_before_any_write(check, world):
    answer = _members(check, world, [(ADA, 'admin'), (BOB, 'editor'), (EVE, 'admin')])

    assert answer == {'status': 'refused', 'reason': 'last_check_members_differ', 'not_listed': 0, 'missing': 0,
                      'role_differs': 1}
    assert _held(world) == {'sub-ada': 'admin', 'sub-bob': 'editor', 'sub-eve': 'editor'}
