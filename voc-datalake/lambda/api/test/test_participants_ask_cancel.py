"""An ask's cancel, delete and dry run (the Mac's 08:33 finding, 12-04: an ask could not be stopped or removed through
the API, for a mistake or for erasure; voc-lead's yes to the shape, 09:50).

- ``POST /participants/asks/<id>/cancel``: its sender or an administrator (anyone else: the unknown ask's 404), while
  queued or sending (409 ``ask_finished`` after). The send job reads the ask before each email, so it stops before the
  next one; what is still queued settles ``cancelled``, and a cancel is never overwritten by the job's finish.
- ``DELETE /participants/asks/<id>``: the same callers, once finished or cancelled (409 ``ask_sending`` before). The
  ask, its recipients, their mirrors and their response tokens go; every unsubscribe token stays, and a tombstone
  keeps who deleted it, when, and its counts.
- ``"dry_run": true`` on ``POST /participants/asks``: every check, nothing written, nothing sent; 200 with the ask.
"""
from __future__ import annotations

import os
from typing import Any
from unittest.mock import patch

import pytest
from engagement_fixtures import ADMIN, USER, call, engagement_world, ok, run_send_job

ASK = {'subject': 'Your opinion', 'message': 'Tell us more.', 'link': {'kind': 'form', 'form_id': 'form-1'}}
EMAILS = ('ana@example.com', 'ben@example.com', 'cy@example.com')


@pytest.fixture
def world():
    with engagement_world() as w:
        yield w


def _ask_delete_records(world: Any, ask_id: str) -> list[dict[str, Any]]:
    """The AUDIT#delete rows of ``ask_id``'s delete."""
    return [row for row in world.participants.query(
        KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': 'AUDIT#delete'})['Items']
            if row['sk'] == f'participant_ask#{ask_id}']


def _ask_to(ctx: Any, *emails: str, claims: dict | None = None) -> str:
    """An ask, sent by ``claims`` (the administrator when None) to a list of ``emails`` that caller made; its id."""
    who = ADMIN if claims is None else claims
    list_id = ok(ctx, 'POST', '/participants/lists', 201, body={'name': f'To {emails[0]}', 'kind': 'custom'},
                 claims=who)['list']['list_id']
    ok(ctx, 'POST', f'/participants/lists/{list_id}/members', body={'people': [{'email': e} for e in emails]}, claims=who)
    return ok(ctx, 'POST', '/participants/asks', 202, body={**ASK, 'list_ids': [list_id]}, claims=who)['ask']['ask_id']


def _hash(token: str) -> str:
    from shared.digests import sha256_hex
    return sha256_hex(token)


def _token(world: Any, token_hash: str, kind: str) -> dict | None:
    return world.participants.get_item(Key={'pk': f'TOKEN#{token_hash}', 'sk': kind}).get('Item')


def _statuses(ctx: Any, ask_id: str) -> list[str]:
    return sorted(row['status'] for row in ok(ctx, 'GET', f'/participants/asks/{ask_id}')['recipients'])


def _nothing_sent_and_all_cancelled(world: Any, ctx: Any, ask_id: str) -> None:
    """No email went, and the ask and its three recipients read cancelled."""
    assert world.ses.send_email.call_count == 0
    assert _statuses(ctx, ask_id) == ['cancelled'] * 3
    assert ok(ctx, 'GET', f'/participants/asks/{ask_id}')['ask']['status'] == 'cancelled'


def test_a_cancel_before_the_send_sends_nothing(world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS, claims=USER)
    answer = ok(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel', claims=USER)
    assert answer['ask']['status'] == 'cancelled'
    run_send_job(lambda_context, world)
    _nothing_sent_and_all_cancelled(world, lambda_context, ask_id)


def test_a_cancel_mid_send_stops_before_the_next_email_and_stands(world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS)
    from shared.participants_asks import cancel_ask

    def first_then_cancel(**_: Any) -> dict[str, str]:
        cancel_ask(world.participants, ask_id, 'admin-sub', workspace=None)
        return {'MessageId': 'm-1'}

    world.ses.send_email.side_effect = first_then_cancel
    run_send_job(lambda_context, world)
    assert world.ses.send_email.call_count == 1
    assert _statuses(lambda_context, ask_id) == ['cancelled', 'cancelled', 'sent']
    assert ok(lambda_context, 'GET', f'/participants/asks/{ask_id}')['ask']['status'] == 'cancelled'


@pytest.mark.usefixtures('world')
def test_only_the_sender_or_an_administrator_may_cancel_or_delete(lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS, claims=USER)
    other = {**USER, 'sub': 'someone-else'}
    for method, suffix in (('POST', '/cancel'), ('DELETE', '')):
        theirs = call(lambda_context, method, f'/participants/asks/{ask_id}{suffix}', claims=other)
        unknown = call(lambda_context, method, f'/participants/asks/ask_0000000000000000{suffix}', claims=other)
        assert theirs == unknown
        assert (theirs[0], theirs[1]['error']) == (404, 'Ask not found')
    # (an administrator may cancel any ask)
    assert ok(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel')['ask']['status'] == 'cancelled'


def test_a_queued_or_sending_ask_cannot_be_deleted_and_a_finished_one_cannot_be_cancelled(
        world: Any, lambda_context: Any) -> None:
    from shared.participants_asks import finish_ask
    ask_id = _ask_to(lambda_context, *EMAILS)
    queued = call(lambda_context, 'DELETE', f'/participants/asks/{ask_id}')
    assert (queued[0], queued[1].get('error')) == (409, 'ask_sending')
    assert finish_ask(world.participants, ask_id, 'sending', workspace=None) is True
    sending = call(lambda_context, 'DELETE', f'/participants/asks/{ask_id}')
    assert (sending[0], sending[1].get('error')) == (409, 'ask_sending')
    run_send_job(lambda_context, world)
    cancelled = call(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel')
    assert (cancelled[0], cancelled[1].get('error')) == (409, 'ask_finished')


def test_a_cancel_after_the_last_send_stands_and_a_second_cancel_is_refused(world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS)
    from shared.participants_asks import cancel_ask
    sent: list[int] = []

    def cancel_at_the_last(**_: Any) -> dict[str, str]:
        sent.append(1)
        if len(sent) == len(EMAILS):
            cancel_ask(world.participants, ask_id, 'admin-sub', workspace=None)
        return {'MessageId': f'm-{len(sent)}'}

    world.ses.send_email.side_effect = cancel_at_the_last
    run_send_job(lambda_context, world)
    assert _statuses(lambda_context, ask_id) == ['sent'] * 3
    assert ok(lambda_context, 'GET', f'/participants/asks/{ask_id}')['ask']['status'] == 'cancelled'
    again = call(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel')
    assert (again[0], again[1]['error']) == (409, 'ask_finished')


def test_the_sender_deletes_their_own_cancelled_ask(world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS, claims=USER)
    ok(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel', claims=USER)
    run_send_job(lambda_context, world)
    assert ok(lambda_context, 'DELETE', f'/participants/asks/{ask_id}', claims=USER) == {'success': True}
    records = _ask_delete_records(world, ask_id)
    assert len(records) == 1, records
    record = records[0]
    assert (record['actor']['sub'], record['target']['created_by']) == (USER['sub'], USER['sub'])


def test_a_cancelled_ask_is_deletable_at_once_and_its_job_then_writes_nothing(world: Any, lambda_context: Any) -> None:
    # (voc-lead's f2: no settle window; its job, run after the delete, finds no ask and recreates no row; a job
    # running at the delete: test_a_delete_during_a_send_lets_one_email_go_logs_it_and_recreates_nothing)
    ask_id = _ask_to(lambda_context, *EMAILS)
    ok(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel')
    assert ok(lambda_context, 'DELETE', f'/participants/asks/{ask_id}') == {'success': True}
    run_send_job(lambda_context, world)
    assert world.ses.send_email.call_count == 0
    left = world.participants.query(KeyConditionExpression='pk = :p',
                                    ExpressionAttributeValues={':p': f'ASK#{ask_id}'})['Items']
    assert left == []


def test_a_delete_during_a_send_lets_one_email_go_logs_it_and_recreates_nothing(world: Any, lambda_context: Any) -> None:
    # (the job checked the ask, then the delete ran while that email went: the next check finds the ask gone)
    from shared.participants_asks import cancel_ask, delete_ask, get_ask, recipient_rows
    from shared.participants_send import logger as send_logger
    ask_id = _ask_to(lambda_context, *EMAILS)
    ask = get_ask(world.participants, ask_id, workspace=None)
    assert ask is not None
    rows = recipient_rows(world.participants, ask_id, workspace=None)

    cancelled: list[bool] = []

    def delete_while_sending(**_: Any) -> dict[str, str]:
        if world.ses.send_email.call_count == 1:
            # (as the route does: a queued or sending ask is cancelled before it can be deleted)
            cancelled.append(cancel_ask(world.participants, ask_id, 'admin-sub', workspace=None))
            delete_ask(world.participants, ask, rows, {'sub': 'admin-sub', 'kind': 'user'}, workspace=None)
        return {'MessageId': 'm-1'}

    world.ses.send_email.side_effect = delete_while_sending
    with patch.object(send_logger, 'warning') as warned:
        run_send_job(lambda_context, world)
    assert cancelled == [True]
    assert world.ses.send_email.call_count == 1
    left = world.participants.query(KeyConditionExpression='pk = :p',
                                    ExpressionAttributeValues={':p': f'ASK#{ask_id}'})['Items']
    assert left == []
    assert [c.args[0] for c in warned.call_args_list] == ['Ask email sent to a recipient no longer queued (settled meanwhile, or its ask deleted)']
    assert EMAILS[0] not in str(warned.call_args_list)


def test_a_response_token_its_job_minted_while_the_ask_was_deleted_attributes_nothing(
        world: Any, lambda_context: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    # (a delete removes the tokens its recipient rows named when it read them: one put after that read outlives the
    # ask, and must attribute no answer to it)
    from shared import feedback_form_participants
    from shared.participants_asks import delete_ask, get_ask, mint_response_token, recipient_rows
    monkeypatch.setattr(feedback_form_participants, '_participants_table', lambda: world.participants)
    ask_id = _ask_to(lambda_context, EMAILS[0])
    ok(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel')
    ask = get_ask(world.participants, ask_id, workspace=None)
    assert ask is not None
    [row] = recipient_rows(world.participants, ask_id, workspace=None)
    live = mint_response_token(world.participants, ask, str(row['person_id']), workspace=None)
    assert feedback_form_participants.resolve_form_participant({'participant_token': live}, workspace=None) is not None
    # (the delete read the rows first; the job minted the token, then the delete ran on what it had read)
    delete_ask(world.participants, ask, [dict(row)], {'sub': 'admin-sub', 'kind': 'user'}, workspace=None)
    late = mint_response_token(world.participants, ask, str(row['person_id']), workspace=None)
    assert _token(world, _hash(late), 'RESPONSE') is not None
    # (both outlive the ask, the one minted between the delete's read and its run and the one minted after it, and
    # neither attributes an answer)
    assert _token(world, _hash(live), 'RESPONSE') is not None
    for token in (live, late):
        assert feedback_form_participants.resolve_form_participant({'participant_token': token}, workspace=None) is None


def test_a_delete_removes_the_ask_and_its_response_tokens_and_keeps_the_unsubscribe_link(
        world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, EMAILS[0])
    run_send_job(lambda_context, world)
    rows = {row['sk']: row for row in world.participants.query(
        KeyConditionExpression='pk = :p', ExpressionAttributeValues={':p': f'ASK#{ask_id}'})['Items']}
    [rcpt] = [row for sk, row in rows.items() if sk.startswith('RCPT#')]
    person_id = rcpt['person_id']
    person = world.participants.get_item(Key={'pk': f'PERSON#{person_id}', 'sk': 'META'})['Item']
    assert ok(lambda_context, 'DELETE', f'/participants/asks/{ask_id}') == {'success': True}
    assert call(lambda_context, 'GET', f'/participants/asks/{ask_id}')[0] == 404
    left = world.participants.query(KeyConditionExpression='pk = :p',
                                    ExpressionAttributeValues={':p': f'ASK#{ask_id}'})['Items']
    assert left == []
    records = _ask_delete_records(world, ask_id)
    assert len(records) == 1, records
    record = records[0]
    assert (record['kind'], record['actor']['sub'], record['target']['ask_id']) == ('participant_ask', 'admin-sub', ask_id)
    assert EMAILS[0] not in str(record)
    assert ok(lambda_context, 'GET', f'/participants/people/{person_id}')['asks'] == []
    assert _token(world, rcpt['response_token_hash'], 'RESPONSE') is None
    assert _token(world, person['unsub_token_hash'], 'UNSUB') is not None


def test_a_dry_run_checks_everything_and_writes_and_sends_nothing(world: Any, lambda_context: Any) -> None:
    list_id = ok(lambda_context, 'POST', '/participants/lists', 201, body={'name': 'Dry', 'kind': 'custom'})['list']['list_id']
    ok(lambda_context, 'POST', f'/participants/lists/{list_id}/members', body={'people': [{'email': EMAILS[0]}]})
    answer = ok(lambda_context, 'POST', '/participants/asks', body={**ASK, 'list_ids': [list_id], 'dry_run': True})
    assert answer['dry_run'] is True
    assert (answer['ask']['status'], answer['ask']['counts']['recipients']) == ('queued', 1)
    assert 'ask_id' not in answer['ask']
    assert ok(lambda_context, 'GET', '/participants/asks')['asks'] == []
    assert world.invoke.call_count == 0
    # (it refuses as the real ask would)
    empty = ok(lambda_context, 'POST', '/participants/lists', 201, body={'name': 'Empty', 'kind': 'custom'})['list']['list_id']
    status, body = call(lambda_context, 'POST', '/participants/asks', body={**ASK, 'list_ids': [empty], 'dry_run': True})
    assert (status, body['error']) == (400, 'no_recipients')
    status, body = call(lambda_context, 'POST', '/participants/asks', body={**ASK, 'list_ids': [list_id], 'dry_run': 'yes'})
    assert (status, body['error']) == (400, 'dry_run must be true or false')


@pytest.mark.usefixtures('world')
def test_a_non_administrators_dry_run_is_refused_and_writes_nothing(world: Any, lambda_context: Any) -> None:
    # (the landing review's s1: a free, traceless dry run would let anyone repeat an ask's answers at no cost)
    mine = ok(lambda_context, 'POST', '/participants/lists', 201, claims=USER,
              body={'name': 'Mine', 'kind': 'custom'})['list']['list_id']
    ok(lambda_context, 'POST', f'/participants/lists/{mine}/members', claims=USER, body={'people': [{'email': EMAILS[0]}]})
    status, answer = call(lambda_context, 'POST', '/participants/asks', claims=USER,
                          body={**ASK, 'list_ids': [mine], 'dry_run': True})
    refused = 'Only an administrator can run an ask as a dry run: send it to see its answer.'
    assert (status, answer.get('error')) == (403, refused)
    assert not [row for row in world.participants.scan()['Items'] if row['pk'].startswith('ASK#')]


def test_nothing_writes_to_a_deleted_ask_and_a_retried_delete_keeps_the_first_tombstone(
        world: Any, lambda_context: Any) -> None:
    from shared.participants_asks import bump_count, delete_ask, finish_ask, get_ask, recipient_rows
    ask_id = _ask_to(lambda_context, EMAILS[0])
    run_send_job(lambda_context, world)
    ask = get_ask(world.participants, ask_id, workspace=None)
    assert ask is not None
    rows = recipient_rows(world.participants, ask_id, workspace=None)
    delete_ask(world.participants, ask, rows, {'sub': 'first-sub', 'kind': 'user'}, workspace=None)
    bump_count(world.participants, ask_id, 'sent', workspace=None)
    assert finish_ask(world.participants, ask_id, 'sent', workspace=None) is False
    assert get_ask(world.participants, ask_id, workspace=None) is None
    delete_ask(world.participants, ask, rows, {'sub': 'second-sub', 'kind': 'user'}, workspace=None)
    records = _ask_delete_records(world, ask_id)
    assert len(records) == 1, records
    record = records[0]
    assert record['actor']['sub'] == 'first-sub'


def _cancelled_after_the_jobs_read(world: Any, ask_id: str) -> Any:
    """The send job's ``get_ask``, cancelling the ask right after the job's first read of it (a cancel between that
    read and the job's next write)."""
    from shared import participants_send
    from shared.participants_asks import cancel_ask
    real = participants_send.get_ask

    def read_then_cancel(table: Any, wanted: str, *, workspace: Any) -> dict[str, Any] | None:
        ask = real(table, wanted, workspace=workspace)
        cancel_ask(world.participants, ask_id, 'admin-sub', workspace=None)
        return ask

    return patch.object(participants_send, 'get_ask', read_then_cancel)


def test_a_cancel_between_the_jobs_read_and_its_sending_stands(world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS)
    with _cancelled_after_the_jobs_read(world, ask_id):
        run_send_job(lambda_context, world)
    _nothing_sent_and_all_cancelled(world, lambda_context, ask_id)


def test_a_cancel_stands_when_the_job_runs_with_email_off(world: Any, lambda_context: Any) -> None:
    # (voc-eval's 11:50 note: the cancel comes between the job's read and its email-off check, so it reaches that
    # branch; what is still queued settles cancelled there too)
    ask_id = _ask_to(lambda_context, *EMAILS)
    with patch.dict(os.environ, {'EMAIL_FROM': ''}), _cancelled_after_the_jobs_read(world, ask_id):
        run_send_job(lambda_context, world)
    assert ok(lambda_context, 'GET', f'/participants/asks/{ask_id}')['ask']['status'] == 'cancelled'
    assert world.ses.send_email.call_count == 0
    assert _statuses(lambda_context, ask_id) == ['cancelled'] * 3
