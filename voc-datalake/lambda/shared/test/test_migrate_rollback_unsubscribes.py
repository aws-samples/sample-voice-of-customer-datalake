"""(7.603.00, piece 5d-2b-2; voc-lead's (a) of 12-15 18:06) M4's rollback and an opt-out made in default during the
hold. From step 5's ``participant-tokens`` route until its undo, a one-click unsubscribe writes default's copy of the
person. The comparison (scripts/workspaces/migration_rollback_compare.py) reads that difference as a note,
``unsubscribed_in_default``, and names the person for the write-back; any other change to the same row still refuses.
The rollback (migrate_rollback.py ``write_back_for``) writes ``mark_unsubscribed``'s fields to the deployment's row,
only while it is subscribed, with an audit row holding no address. After the M2 participants step and M3's delta pass,
against moto (test_migration_rollback_rows.py's world)."""
from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from types import ModuleType, SimpleNamespace
from typing import Any, Final

import pytest
from botocore.exceptions import ClientError

from shared.participants_store import mark_unsubscribed
from shared.test.migrate_scripts import (
    LOADED_BY_MIGRATE_COPY,
    answered,
    copy_deployment,
    loaded_script,
    rows_by_key,
    run_copy_step,
)
from shared.test.repo_paths import repo_root
from shared.test.test_migration_rollback_rows import AT, FREEZE, HOLDER, PERSON, ROWS, _copy_key, _rows
from shared.ws_repo import WorkspaceScope

AUDIT_PK: Final = 'AUDIT#migration_unsubscribe'
MIGRATION_KEY: Final = b'm' * 32


@pytest.fixture(scope='module')
def script() -> Iterator[ModuleType]:
    yield from loaded_script('migrate_rollback', repo_root() / 'scripts' / 'workspaces' / 'migrate_rollback.py',
                             (*LOADED_BY_MIGRATE_COPY, 'migrate_cutover', 'migrate_rollback', 'migration_unroute',
                              'migration_routes', 'migration_rollback_compare', 'migration_last_check',
                              'migration_verify', 'migration_people', 'migration_quiet'))


@pytest.fixture(scope='module')
def rollback(script: ModuleType) -> ModuleType:
    """The comparison, as the rollback loaded it (one module, so its M2 store is the world's)."""
    return script.comparing


@pytest.fixture
def world(rollback: ModuleType) -> Iterator[SimpleNamespace]:
    """M2's participants step, then the delta pass's (test_migration_rollback_rows.py's world, its rows)."""
    m2 = rollback.m2
    for found in copy_deployment(m2, (), tables={'voc-participants': [dict(row) for row in ROWS]}):
        assert run_copy_step(m2, 'participants', found.store, HOLDER).get('status') == 'ready'
        delta = dataclasses.replace(found.store, delta=FREEZE)
        assert run_copy_step(m2, 'participants', delta, HOLDER).get('status') == 'ready'
        yield SimpleNamespace(store=delta, ws=found.ws, participants=found.tables['voc-participants'])


def _opted_out_in_default(state: Any) -> dict[str, Any]:
    """The person's one-click unsubscribe by a token step 5 stamped: default's copy, through the route's own write."""
    assert mark_unsubscribed(state.participants, 'per_1', workspace=WorkspaceScope(state.ws))
    return state.participants.get_item(Key=_copy_key(state, PERSON), ConsistentRead=True)['Item']


def _written_back(script: ModuleType, state: Any, entries: list[Any]) -> dict[str, int]:
    write_back = script.write_back_for(state.participants.meta.client.transact_write_items,
                                       participants_table=state.participants.name, now=script.m1.utc_now,
                                       key=lambda _ws: MIGRATION_KEY)
    return write_back(entries, state.ws, HOLDER, lambda: True)


def _deployment_person(state: Any) -> dict[str, Any]:
    return state.participants.get_item(Key={'pk': PERSON['pk'], 'sk': PERSON['sk']}, ConsistentRead=True)['Item']


def _audit_rows(state: Any) -> list[dict[str, Any]]:
    return [row for (pk, _sk), row in rows_by_key(state.participants).items() if pk == AUDIT_PK]


def test_an_opt_out_in_default_during_the_hold_is_a_note_and_named_for_the_write_back(rollback, world):
    copy = _opted_out_in_default(world)

    answer = _rows(rollback, world)

    assert (answer.get('status'), answer.get('erased_in_default')) == (
        'ready', {'unsubscribed_in_default': {'participants': 1}})
    assert answer.get('unsubscribed_back') == [
        {'table': 'voc-participants', 'pk': PERSON['pk'], 'sk': PERSON['sk'],
         'unsubscribed_at': copy['unsubscribed_at'], 'updated_at': copy['updated_at']}]


def test_any_other_change_to_the_opted_out_row_in_default_refuses(rollback, world):
    copy = _opted_out_in_default(world)
    world.participants.put_item(Item={**copy, 'name': 'Renamed in default'})

    answer = _rows(rollback, world)

    assert (answer.get('status'), answer.get('reason'), answer.get('unsubscribed_back')) == (
        'refused', 'rollback_rows_differ', None)


def test_an_opt_out_during_the_hold_then_a_rollback_leaves_the_person_unsubscribed_on_the_deployments_row(
        script, rollback, full_world):
    world = full_world
    copy = _opted_out_in_default(world)
    held = dataclasses.replace(world.store, renew_lock=lambda holder: holder == HOLDER)   # the rollback's live hold
    again = rollback.participants_again(held, HOLDER, world.ws, at=AT)
    assert again.get('status') == 'ready', again

    counts = _written_back(script, world, list(again.get('unsubscribed_back') or []))

    assert counts == {'unsubscribes_written_back': 1, 'unsubscribes_already': 0}
    person = _deployment_person(world)
    assert {name: person.get(name) for name in ('status', 'unsubscribed_at', 'updated_at')} == {
        name: copy.get(name) for name in ('status', 'unsubscribed_at', 'updated_at')}
    assert {name: value for name, value in person.items() if name not in ('status', 'unsubscribed_at', 'updated_at')} \
        == {name: value for name, value in PERSON.items() if name not in ('status', 'updated_at')}
    audit = _audit_rows(world)
    assert len(audit) == 1
    assert not any('per_1' in str(value) or '@' in str(value) for value in audit[0].values())   # no id, no address
    # a rerun's comparison finds both sides alike: a note, never a refusal, and nobody named to write back again
    rerun = rollback.participants_again(held, HOLDER, world.ws, at=AT)
    assert (rerun.get('status'), rerun.get('unsubscribed_back')) == ('ready', None)
    assert (rerun.get('erased_in_default') or {}).get('matched_in_default') == {'participants': 1}


def test_the_write_back_never_touches_a_row_already_unsubscribed(script, world):
    copy = _opted_out_in_default(world)
    earlier = {**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-11-30T08:00:00+00:00',
               'updated_at': '2026-11-30T08:00:00+00:00'}
    world.participants.put_item(Item=earlier)
    entry = {'table': 'voc-participants', 'pk': PERSON['pk'], 'sk': PERSON['sk'],
             'unsubscribed_at': copy['unsubscribed_at'], 'updated_at': copy['updated_at']}

    counts = _written_back(script, world, [entry])

    assert counts == {'unsubscribes_written_back': 0, 'unsubscribes_already': 1}
    assert _deployment_person(world) == earlier
    assert _audit_rows(world) == []


def test_the_comparison_hands_the_rollback_the_opt_outs_its_rows_part_names(rollback, world, monkeypatch):
    """``compare``'s ready answer carries the rows part's list on to the rollback (which keeps it out of its report)."""
    named = [{'table': 'voc-participants', 'pk': PERSON['pk'], 'sk': PERSON['sk'], 'unsubscribed_at': 'a',
              'updated_at': 'a'}]
    monkeypatch.setattr(rollback, 'parts', lambda rows: (('rows', rows),))

    answer = rollback.compare(world.store, HOLDER, world.ws,
                              rows=lambda _held, _ws, _renew: {'status': 'ready', 'unsubscribed_back': named})

    assert (answer.get('status'), answer.get('unsubscribed_back')) == ('ready', named)


def test_two_opt_outs_one_on_each_side_are_a_note_with_nothing_to_write_back(rollback, world):
    """An opt-out in default during the hold, then the person's one-click sent again after the undo (the deployment's
    row): both unsubscribed, their times apart. Nothing is lost, so a note, never a stop that no rerun could clear."""
    _opted_out_in_default(world)
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T11:00:00+00:00',
                                      'updated_at': '2026-12-08T11:00:00+00:00'})

    answer = _rows(rollback, world)

    assert answer.get('status') == 'ready', answer
    assert (answer.get('erased_in_default') or {}).get('unsubscribed_both_sides') == {'participants': 1}
    assert 'gone_both_sides' not in (answer.get('erased_in_default') or {})   # the row is there, on both sides
    assert answer.get('unsubscribed_back') is None


def test_both_sides_unsubscribed_with_another_change_still_refuses(rollback, world):
    copy = _opted_out_in_default(world)
    world.participants.put_item(Item={**copy, 'name': 'Renamed in default'})
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T11:00:00+00:00',
                                      'updated_at': '2026-12-08T11:00:00+00:00'})

    assert (_rows(rollback, world).get('status'), _rows(rollback, world).get('reason')) == (
        'refused', 'rollback_rows_differ')


def test_an_audit_row_already_there_is_never_overwritten(script, world):
    """The audit row is put only if new: a transaction meeting one (its condition) stops with its code, the person's
    row left as it was."""

    copy = _opted_out_in_default(world)
    entry = {'table': 'voc-participants', 'pk': PERSON['pk'], 'sk': PERSON['sk'],
             'unsubscribed_at': copy['unsubscribed_at'], 'updated_at': copy['updated_at']}
    digest = script.m2.copier.keyed_digest(MIGRATION_KEY, PERSON['pk'] + '#' + PERSON['sk'])
    earlier = {'pk': AUDIT_PK, 'sk': f'{world.ws}#{digest}#{HOLDER}', 'kind': 'rollback_unsubscribe', 'at': 'earlier'}
    world.participants.put_item(Item=earlier)

    counts = answered(lambda: _written_back(script, world, [entry]), ClientError, 'an audit row already there')

    assert counts == {'unsubscribes_written_back': 0, 'unsubscribes_already': 0,
                      'error_code': 'TransactionCanceledException'}
    assert _deployment_person(world).get('status') == 'active'
    assert _audit_rows(world) == [earlier]


def test_a_hold_lost_before_the_write_back_writes_nothing_and_says_so(script, world):
    copy = _opted_out_in_default(world)
    entry = {'table': 'voc-participants', 'pk': PERSON['pk'], 'sk': PERSON['sk'],
             'unsubscribed_at': copy['unsubscribed_at'], 'updated_at': copy['updated_at']}
    write_back = script.write_back_for(world.participants.meta.client.transact_write_items,
                                       participants_table=world.participants.name, now=script.m1.utc_now,
                                       key=lambda _ws: MIGRATION_KEY)

    counts = write_back([entry], world.ws, HOLDER, lambda: False)

    assert counts == {'unsubscribes_written_back': 0, 'unsubscribes_already': 0, 'lock_lost': True}
    assert _deployment_person(world).get('status') == 'active'
    assert _audit_rows(world) == []


def test_the_write_back_renews_its_hold_every_few_people_and_keeps_what_it_wrote(script, world):
    """Twenty-six opt-outs, the hold lost at the second renewal: the first ``RENEW_EVERY`` written, then the stop."""
    for index in range(26):
        world.participants.put_item(Item={'pk': f'PERSON#per_r{index}', 'sk': 'META', 'status': 'active'})
    entries = [{'table': 'voc-participants', 'pk': f'PERSON#per_r{index}', 'sk': 'META', 'unsubscribed_at': 't',
                'updated_at': 't'} for index in range(26)]
    renewals: list[int] = []

    def renew() -> bool:
        renewals.append(1)
        return len(renewals) < 2

    write_back = script.write_back_for(world.participants.meta.client.transact_write_items,
                                       participants_table=world.participants.name, now=script.m1.utc_now,
                                       key=lambda _ws: MIGRATION_KEY)

    counts = write_back(entries, world.ws, HOLDER, renew)

    assert counts == {'unsubscribes_written_back': script.m2.RENEW_EVERY, 'unsubscribes_already': 0, 'lock_lost': True}
    assert len(_audit_rows(world)) == script.m2.RENEW_EVERY


def test_a_person_gone_from_the_deployment_is_counted_with_the_already_unsubscribed(script, world):
    world.participants.delete_item(Key={'pk': PERSON['pk'], 'sk': PERSON['sk']})
    entry = {'table': 'voc-participants', 'pk': PERSON['pk'], 'sk': PERSON['sk'], 'unsubscribed_at': 't',
             'updated_at': 't'}

    counts = _written_back(script, world, [entry])

    assert counts == {'unsubscribes_written_back': 0, 'unsubscribes_already': 1}
    assert (PERSON['pk'], PERSON['sk']) not in rows_by_key(world.participants)   # never made again


#: Default's engagement settings (``SETTINGS`` / ``engagement``), another copy step of the participants' table.
SETTINGS: Final = {'pk': 'SETTINGS', 'sk': 'engagement', 'sender_name': 'Research team', 'updated_at': 't'}


@pytest.fixture
def full_world(rollback: ModuleType) -> Iterator[SimpleNamespace]:
    """The people and the engagement settings, every copy step of the participants' table copied and its delta pass
    recorded (as a real rollback finds them): default's copies of the table come from more than one step."""
    m2 = rollback.m2
    rows = [*(dict(row) for row in ROWS), dict(SETTINGS)]
    for found in copy_deployment(m2, (), tables={'voc-participants': rows}):
        steps = ['participants', 'participant-settings', 'participant-asks', 'project_links']   # as COPY_STEPS has them
        for step in steps:
            assert run_copy_step(m2, step, found.store, HOLDER).get('status') == 'ready', step
        delta = dataclasses.replace(found.store, delta=FREEZE)
        for step in steps:
            assert run_copy_step(m2, step, delta, HOLDER).get('status') == 'ready', step
        yield SimpleNamespace(store=delta, ws=found.ws, participants=found.tables['voc-participants'])


def test_the_read_after_the_undo_judges_every_copy_step_of_the_participants_table(rollback, full_world):
    """Default's settings copy is judged with its own step's records: read with the people's step alone it would be a
    copy no source makes (``new_in_default``), and no rollback of a deployment with settings could finish."""
    _opted_out_in_default(full_world)
    held = dataclasses.replace(full_world.store, renew_lock=lambda holder: holder == HOLDER)
    copies = sorted(key for key in rows_by_key(full_world.participants) if key[0].startswith(f'WS#{full_world.ws}#'))
    assert (f'WS#{full_world.ws}#SETTINGS', 'engagement') in copies, copies   # another step's copy in default

    again = rollback.participants_again(held, HOLDER, full_world.ws, at=AT)

    assert again.get('status') == 'ready', again
    assert [entry.get('pk') for entry in again.get('unsubscribed_back') or ()] == [PERSON['pk']]


def test_each_write_back_carries_a_token_of_the_run_and_the_row(script, world):
    """A retry of a transaction that landed (its answer lost) is idempotent under the same token, never read as a
    row unsubscribed already; another row, or another run, has its own."""
    copy = _opted_out_in_default(world)
    entry = {'table': 'voc-participants', 'pk': PERSON['pk'], 'sk': PERSON['sk'],
             'unsubscribed_at': copy['unsubscribed_at'], 'updated_at': copy['updated_at']}
    tokens: list[str] = []

    def transact(**request: Any) -> None:
        tokens.append(str(request.get('ClientRequestToken')))

    write_back = script.write_back_for(transact, participants_table=world.participants.name, now=script.m1.utc_now,
                                       key=lambda _ws: MIGRATION_KEY)
    write_back([entry, entry], world.ws, HOLDER, lambda: True)
    write_back([{**entry, 'pk': 'PERSON#per_2'}], world.ws, HOLDER, lambda: True)
    write_back([entry], world.ws, 'migration-m3-other', lambda: True)

    assert tokens[0] == tokens[1]
    assert len({tokens[0], tokens[2], tokens[3]}) == 3
    assert all(0 < len(token) <= 36 and token != 'None' for token in tokens)


def test_a_lost_connection_mid_write_back_keeps_its_counts(script, world):
    """A connection lost on the second person (no ClientError: botocore's own): stopped with its code, the first
    counted."""
    from botocore.exceptions import EndpointConnectionError

    sent: list[int] = []

    def transact(**request: Any) -> None:
        sent.append(1)
        if len(sent) > 1:
            raise EndpointConnectionError(endpoint_url='https://dynamodb.example.invalid')
        world.participants.meta.client.transact_write_items(**request)

    copy = _opted_out_in_default(world)
    entry = {'table': 'voc-participants', 'pk': PERSON['pk'], 'sk': PERSON['sk'],
             'unsubscribed_at': copy['unsubscribed_at'], 'updated_at': copy['updated_at']}
    write_back = script.write_back_for(transact, participants_table=world.participants.name, now=script.m1.utc_now,
                                       key=lambda _ws: MIGRATION_KEY)

    counts = answered(lambda: write_back([entry, {**entry, 'pk': 'PERSON#per_2'}], world.ws, HOLDER, lambda: True),
                      Exception, 'a lost connection')

    assert counts == {'unsubscribes_written_back': 1, 'unsubscribes_already': 0,
                      'error_code': 'EndpointConnectionError'}


def test_both_sides_unsubscribed_with_an_empty_time_still_refuses(rollback, world):
    """Both sides read as unsubscribed only as ``mark_unsubscribed`` writes it: a blanked time on either side is no
    opt-out, so the row refuses."""
    copy = _opted_out_in_default(world)
    world.participants.put_item(Item={**copy, 'unsubscribed_at': ''})
    world.participants.put_item(Item={**PERSON, 'status': 'unsubscribed', 'unsubscribed_at': '2026-12-08T11:00:00+00:00',
                                      'updated_at': '2026-12-08T11:00:00+00:00'})

    answer = _rows(rollback, world)

    assert (answer.get('status'), answer.get('reason')) == ('refused', 'rollback_rows_differ')
