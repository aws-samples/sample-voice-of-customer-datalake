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
from datetime import UTC, datetime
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


def _token(world: Any, token_hash: str, kind: str) -> dict | None:
    return world.participants.get_item(Key={'pk': f'TOKEN#{token_hash}', 'sk': kind}).get('Item')


def _statuses(ctx: Any, ask_id: str) -> list[str]:
    return sorted(row['status'] for row in ok(ctx, 'GET', f'/participants/asks/{ask_id}')['recipients'])


def test_a_cancel_before_the_send_sends_nothing(world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS, claims=USER)
    answer = ok(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel', claims=USER)
    assert answer['ask']['status'] == 'cancelled'
    run_send_job(lambda_context, world)
    assert world.ses.send_email.call_count == 0
    assert _statuses(lambda_context, ask_id) == ['cancelled'] * 3
    assert ok(lambda_context, 'GET', f'/participants/asks/{ask_id}')['ask']['status'] == 'cancelled'


def test_a_cancel_mid_send_stops_before_the_next_email_and_stands(world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS)
    from shared.participants_asks import cancel_ask

    def first_then_cancel(**_: Any) -> dict[str, str]:
        cancel_ask(world.participants, ask_id, 'admin-sub')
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


def test_a_finished_ask_cannot_be_cancelled_and_a_sending_one_cannot_be_deleted(world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS)
    deleted = call(lambda_context, 'DELETE', f'/participants/asks/{ask_id}')
    assert (deleted[0], deleted[1]['error']) == (409, 'ask_sending')
    run_send_job(lambda_context, world)
    cancelled = call(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel')
    assert (cancelled[0], cancelled[1]['error']) == (409, 'ask_finished')


def test_a_cancel_after_the_last_send_stands_and_a_second_cancel_is_refused(world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS)
    from shared.participants_asks import cancel_ask
    sent: list[int] = []

    def cancel_at_the_last(**_: Any) -> dict[str, str]:
        sent.append(1)
        if len(sent) == len(EMAILS):
            cancel_ask(world.participants, ask_id, 'admin-sub')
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
    [record] = _ask_delete_records(world, ask_id)
    assert (record['actor']['sub'], record['target']['created_by']) == (USER['sub'], USER['sub'])


def test_a_cancelled_ask_whose_job_never_ran_is_deletable_once_its_job_cannot_be_settling(
        world: Any, lambda_context: Any) -> None:
    # (a job that never ran, or died after its retries, settles nothing: the delete waits CANCEL_SETTLES_WITHIN)
    ask_id = _ask_to(lambda_context, *EMAILS)
    ok(lambda_context, 'POST', f'/participants/asks/{ask_id}/cancel')
    waiting = call(lambda_context, 'DELETE', f'/participants/asks/{ask_id}')
    assert (waiting[0], waiting[1]['error']) == (409, 'ask_sending')
    world.participants.update_item(Key={'pk': f'ASK#{ask_id}', 'sk': 'META'}, UpdateExpression='SET cancelled_at = :t',
                                   ExpressionAttributeValues={':t': '2026-01-01T00:00:00Z'})
    assert ok(lambda_context, 'DELETE', f'/participants/asks/{ask_id}') == {'success': True}
    assert world.ses.send_email.call_count == 0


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
    [record] = _ask_delete_records(world, ask_id)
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


@pytest.mark.parametrize(('status', 'queued', 'cancelled_at', 'deletable'), [
    ('sent', True, None, True),
    ('failed', True, None, True),
    ('cancelled', False, '2026-12-04T10:00:00+00:00', True),
    ('cancelled', True, '2026-12-04T10:00:00+00:00', False),
    ('cancelled', True, '2026-12-04T09:44:59+00:00', True),
    ('cancelled', True, '2026-12-04T09:45:00+00:00', False),
    ('cancelled', True, 'not a time', False),
    ('cancelled', True, None, False),
], ids=['sent', 'failed', 'cancelled-settled', 'cancelled-settling', 'cancelled-past-15-min', 'cancelled-at-15-min',
        'cancelled-bad-time', 'cancelled-no-time'])
def test_whether_a_finished_or_cancelled_ask_may_be_deleted(status: str, queued: bool, cancelled_at: str | None,
                                                            deletable: bool) -> None:
    from shared.participants_asks import settled_or_stale
    ask = {'status': status, **({'cancelled_at': cancelled_at} if cancelled_at else {})}
    rows = [{'status': 'queued' if queued else 'cancelled'}, {'status': 'sent'}]
    assert settled_or_stale(ask, rows, datetime(2026, 12, 4, 10, 0, tzinfo=UTC)) is deletable


def test_nothing_writes_to_a_deleted_ask_and_a_retried_delete_keeps_the_first_tombstone(
        world: Any, lambda_context: Any) -> None:
    from shared.participants_asks import bump_count, delete_ask, finish_ask, get_ask, recipient_rows
    ask_id = _ask_to(lambda_context, EMAILS[0])
    run_send_job(lambda_context, world)
    ask = get_ask(world.participants, ask_id)
    assert ask is not None
    rows = recipient_rows(world.participants, ask_id)
    delete_ask(world.participants, ask, rows, {'sub': 'first-sub', 'kind': 'user'})
    bump_count(world.participants, ask_id, 'sent')
    assert finish_ask(world.participants, ask_id, 'sent') is False
    assert get_ask(world.participants, ask_id) is None
    delete_ask(world.participants, ask, rows, {'sub': 'second-sub', 'kind': 'user'})
    [record] = _ask_delete_records(world, ask_id)
    assert record['actor']['sub'] == 'first-sub'


def test_a_cancel_between_the_jobs_read_and_its_sending_stands(world: Any, lambda_context: Any) -> None:
    from shared.participants_asks import cancel_ask, get_ask, mark_sending
    ask_id = _ask_to(lambda_context, EMAILS[0])
    assert cancel_ask(world.participants, ask_id, 'admin-sub') is True
    assert mark_sending(world.participants, ask_id) is False
    assert (get_ask(world.participants, ask_id) or {}).get('status') == 'cancelled'


def test_a_cancel_stands_when_the_job_runs_with_email_off(lambda_context: Any) -> None:
    with engagement_world() as world:
        ask_id = _ask_to(lambda_context, EMAILS[0])
        from shared.participants_asks import cancel_ask
        cancel_ask(world.participants, ask_id, 'admin-sub')
        with patch.dict(os.environ, {'EMAIL_FROM': ''}):
            run_send_job(lambda_context, world)
        assert ok(lambda_context, 'GET', f'/participants/asks/{ask_id}')['ask']['status'] == 'cancelled'
        assert world.ses.send_email.call_count == 0
