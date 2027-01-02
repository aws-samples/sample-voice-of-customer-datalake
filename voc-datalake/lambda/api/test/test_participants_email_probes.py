"""A non-administrator's write never tells whether an email is already one of the deployment's people (voc-lead
20:28, after the privacy fix: POST people answered 409 for a known address, and the members' and the project link's
answers counted the people already there or newly created).

For anyone but a deployment administrator, a known address and a new one get the same status and the same body:
- POST /participants/people: 201 with what they sent (the email, the fields, the lists), no stored row and no id; a
  known address joins the lists named, its stored fields untouched;
- POST /participants/lists/<id>/members and POST /participants/projects/<id>: ``{accepted, rejected}``;
- an external address is refused whether it is known or not (an administrator's rule stays: a known person is
  always taken);
- a new ask that names lists answers no recipients' count, and is refused or capped on the people it names, not on
  which of them are still active (an unsubscribed known address answers as a new one); it may name only the lists
  the caller made (another's is answered as an unknown one), and a skipped recipient counts on the sender's own cap
  as an emailed one does;
- a person id is an administrator's to send (a 403 that says so, on a members add, a project link and an ask):
  a list's members and an ask's recipients merge an id with its own address, so a held id would test one;
- ``accepted`` counts the distinct addresses taken.
An administrator's answers are unchanged: the 409, ``added``/``already``/``created``, the counts.
"""
from __future__ import annotations

from typing import Any

import pytest
from engagement_fixtures import USER, call, engagement_world, ok, run_send_job

PROJECT = 'proj-public'
KNOWN, NEW = 'pat@example.com', 'sam@example.com'
#: What anyone but an administrator is told for a person id (shared/participants_access.py, word for word).
IDS_REFUSED = ('Participants are shared across the deployment, so only an administrator can name people by '
               'their id: add them by email instead.')
#: An ask's body but for its recipients.
ASK = {'subject': 'Your opinion', 'message': 'Tell us more.', 'link': {'kind': 'form', 'form_id': 'form-1'}}


@pytest.fixture
def world():
    with engagement_world() as w:
        yield w


def _known(ctx: Any) -> str:
    """The deployment's one person, Pat, made by the administrator; and the user's own list (a list anyone else names
    must be their own)."""
    ok(ctx, 'POST', '/participants/people', 201, body={'email': KNOWN, 'name': 'Pat', 'notes': 'stored notes'})
    return ok(ctx, 'POST', '/participants/lists', 201, claims=USER,
              body={'name': 'Panel', 'kind': 'paid'})['list']['list_id']


def _same(first: tuple[int, dict], second: tuple[int, dict], *, email: tuple[str, str]) -> None:
    """The two answers are one, but for the address each was sent."""
    assert first[0] == second[0]
    assert repr(first[1]).replace(email[0], '<email>') == repr(second[1]).replace(email[1], '<email>')


def _both(ctx: Any, path: str) -> tuple[int, dict]:
    """The user's add of the known address, then of a new one, to ``path``: the two answers are one; the first."""
    known = call(ctx, 'POST', path, claims=USER, body={'people': [{'email': KNOWN}]})
    new = call(ctx, 'POST', path, claims=USER, body={'people': [{'email': NEW}]})
    _same(known, new, email=(KNOWN, NEW))
    return known


@pytest.mark.usefixtures('world')
def test_adding_a_known_person_answers_as_adding_a_new_one(lambda_context: Any) -> None:
    list_id = _known(lambda_context)
    known = call(lambda_context, 'POST', '/participants/people', claims=USER,
                 body={'email': KNOWN, 'name': 'P', 'list_ids': [list_id]})
    new = call(lambda_context, 'POST', '/participants/people', claims=USER,
               body={'email': NEW, 'name': 'P', 'list_ids': [list_id]})
    assert known[0] == 201
    _same(known, new, email=(KNOWN, NEW))
    assert 'stored notes' not in repr(known[1])
    # (the known person joined the list the user named, its stored name untouched)
    members = ok(lambda_context, 'GET', f'/participants/lists/{list_id}')['members']
    assert {(m['email'], m['name']) for m in members} == {(KNOWN, 'Pat'), (NEW, 'P')}


@pytest.mark.usefixtures('world')
def test_adding_members_answers_alike_for_known_and_new_people(lambda_context: Any) -> None:
    list_id = _known(lambda_context)
    assert _both(lambda_context, f'/participants/lists/{list_id}/members') == (200, {'accepted': 1, 'rejected': []})


@pytest.mark.usefixtures('world')
def test_a_repeated_address_counts_once_known_or_new(lambda_context: Any) -> None:
    list_id = _known(lambda_context)
    path = f'/participants/lists/{list_id}/members'
    known = call(lambda_context, 'POST', path, claims=USER, body={'people': [{'email': KNOWN}, {'email': KNOWN}]})
    new = call(lambda_context, 'POST', path, claims=USER, body={'people': [{'email': NEW}, {'email': NEW}]})
    assert known == new == (200, {'accepted': 1, 'rejected': []})


@pytest.mark.usefixtures('world')
def test_linking_people_to_a_project_answers_alike_for_known_and_new_people(lambda_context: Any) -> None:
    _known(lambda_context)
    assert _both(lambda_context, f'/participants/projects/{PROJECT}') == (200, {'accepted': 1, 'rejected': []})


@pytest.mark.usefixtures('world')
def test_an_external_address_is_refused_alike_known_or_not(lambda_context: Any) -> None:
    list_id = _known(lambda_context)
    ok(lambda_context, 'PUT', '/participants/settings',
       body={'company_domains': ['corp.example'], 'allow_external_people': False})
    assert _both(lambda_context, f'/participants/lists/{list_id}/members')[1]['accepted'] == 0
    known_person = call(lambda_context, 'POST', '/participants/people', claims=USER, body={'email': KNOWN})
    new_person = call(lambda_context, 'POST', '/participants/people', claims=USER, body={'email': NEW})
    _same(known_person, new_person, email=(KNOWN, NEW))
    assert known_person[0] == 400


def _unsubscribed_pat(world: Any, ctx: Any) -> None:
    """``_known``, then Pat unsubscribed (as the unsubscribe link would)."""
    _known(ctx)
    person_id = ok(ctx, 'GET', '/participants/people')['people'][0]['person_id']
    row = world.participants.get_item(Key={'pk': f'PERSON#{person_id}', 'sk': 'META'})['Item']
    world.participants.put_item(Item={**row, 'status': 'unsubscribed'})


def _send_counts(world: Any) -> dict[str, int]:
    """Today's send counts: the deployment's (``COUNT``) and each sender's (``SENDER#{sub}``)."""
    return {row['sk']: int(row['count']) for row in world.participants.scan()['Items']
            if row['pk'].startswith('SENDCOUNT#')}


def _own_list(ctx: Any, email: str) -> str:
    """The user's own list holding ``email``."""
    mine = ok(ctx, 'POST', '/participants/lists', 201, claims=USER,
              body={'name': f'Mine {email}', 'kind': 'custom'})['list']['list_id']
    ok(ctx, 'POST', f'/participants/lists/{mine}/members', claims=USER, body={'people': [{'email': email}]})
    return mine


@pytest.mark.usefixtures('world')
def test_a_new_ask_naming_a_list_answers_no_count_to_a_non_administrator(lambda_context: Any) -> None:
    _known(lambda_context)
    body = {**ASK, 'list_ids': [_own_list(lambda_context, KNOWN)]}
    status, answer = call(lambda_context, 'POST', '/participants/asks', claims=USER, body=body)
    assert status == 202
    assert 'counts' not in answer['ask']


def test_an_ask_to_a_known_unsubscribed_address_answers_as_one_to_a_new_address(
        world: Any, lambda_context: Any) -> None:
    _unsubscribed_pat(world, lambda_context)
    # (the user's own list of one address, then an ask to it: who on it is unsubscribed is not theirs to learn)
    answers = [call(lambda_context, 'POST', '/participants/asks', claims=USER,
                    body={**ASK, 'list_ids': [_own_list(lambda_context, email)]}) for email in (KNOWN, NEW)]
    assert [status for status, _ in answers] == [202, 202]
    # (and neither answer counts who on the list is active: the landing review's q3)
    assert ['counts' in body['ask'] for _, body in answers] == [False, False]


@pytest.mark.usefixtures('world')
def test_an_invalid_field_is_refused_alike_known_or_not(lambda_context: Any) -> None:
    # (the landing review's s1: the fields were validated only on a new person's create, so an over-long name was
    # 200 for a known address, which also joined the list, and 400 for a new one)
    list_id = _known(lambda_context)
    for path in (f'/participants/lists/{list_id}/members', f'/participants/projects/{PROJECT}'):
        known = call(lambda_context, 'POST', path, claims=USER, body={'people': [{'email': KNOWN, 'name': 'x' * 1000}]})
        new = call(lambda_context, 'POST', path, claims=USER, body={'people': [{'email': NEW, 'name': 'x' * 1000}]})
        _same(known, new, email=(KNOWN, NEW))
        assert known[0] == 400
    members = ok(lambda_context, 'GET', f'/participants/lists/{list_id}')['members']
    assert [m['email'] for m in members] == []
    assert ok(lambda_context, 'GET', f'/participants/projects/{PROJECT}')['people'] == []


@pytest.mark.usefixtures('world')
def test_an_ask_naming_another_users_list_is_answered_as_an_unknown_list(lambda_context: Any) -> None:
    # (the landing review's s4: a known list id let a sender measure its size through too_many_recipients)
    theirs = ok(lambda_context, 'POST', '/participants/lists', 201,
                body={'name': 'Admin panel', 'kind': 'paid'})['list']['list_id']
    answers = [call(lambda_context, 'POST', '/participants/asks', claims=USER, body={**ASK, 'list_ids': [list_id]})
               for list_id in (theirs, 'lst_0000000000000000')]
    assert answers[0] == answers[1]
    assert answers[0][0] == 404


@pytest.mark.usefixtures('world')
def test_a_person_id_is_refused_to_anyone_but_an_administrator_and_says_why(lambda_context: Any) -> None:
    # (a held id let a caller test an address against it: a list's members and an ask's recipients merge the two)
    list_id = _known(lambda_context)
    person_id = ok(lambda_context, 'GET', '/participants/people')['people'][0]['person_id']
    mine = _own_list(lambda_context, NEW)
    writes = [(f'/participants/lists/{mine}/members', {'person_ids': [person_id]}),
              (f'/participants/projects/{PROJECT}', {'person_ids': [person_id]}),
              ('/participants/asks', {**ASK, 'person_ids': [person_id]})]
    for path, body in writes:
        status, answer = call(lambda_context, 'POST', path, claims=USER, body=body)
        assert (status, answer.get('error')) == (403, IDS_REFUSED), path
    # (an administrator's add by id is unchanged)
    added = ok(lambda_context, 'POST', f'/participants/lists/{list_id}/members', body={'person_ids': [person_id]})
    assert added['added'] == 1


@pytest.mark.usefixtures('world')
def test_a_refused_person_id_writes_nothing_beside_it(lambda_context: Any) -> None:
    # (the landing review's q2: the refusal comes before any people lookup, so an address sent beside an id is neither
    # made a person nor added, on the list or the project)
    list_id = _known(lambda_context)
    person_id = ok(lambda_context, 'GET', '/participants/people')['people'][0]['person_id']
    body = {'person_ids': [person_id], 'people': [{'email': NEW}]}
    answers = [call(lambda_context, 'POST', path, claims=USER, body=body)[0]
               for path in (f'/participants/lists/{list_id}/members', f'/participants/projects/{PROJECT}')]
    assert answers == [403, 403]
    people = {p['email'] for p in ok(lambda_context, 'GET', '/participants/people')['people']}
    members = ok(lambda_context, 'GET', f'/participants/lists/{list_id}')['members']
    linked = ok(lambda_context, 'GET', f'/participants/projects/{PROJECT}')['people']
    assert (people, members, linked) == ({KNOWN}, [], [])


def test_a_skipped_recipient_counts_on_the_senders_cap_as_an_emailed_one(world: Any, lambda_context: Any) -> None:
    # (s2: only the emailed counted, so the sender's next cap told whether their list's one address was unsubscribed)
    _unsubscribed_pat(world, lambda_context)
    for email in (KNOWN, NEW):
        ok(lambda_context, 'POST', '/participants/asks', 202, claims=USER,
           body={**ASK, 'list_ids': [_own_list(lambda_context, email)]})
    run_send_job(lambda_context, world)
    # (and the deployment's count too, so on a quiet day near its cap `daily_cap` tells a skip from a send no more)
    assert _send_counts(world) == {'COUNT': 2, 'SCOPE#deployment': 2, f'SENDER#{USER["sub"]}': 2}


def _an_ask_to_unsubscribed_pat(world: Any, ctx: Any) -> None:
    """``_unsubscribed_pat``, then the user's ask to their own list holding Pat."""
    _unsubscribed_pat(world, ctx)
    ok(ctx, 'POST', '/participants/asks', 202, claims=USER, body={**ASK, 'list_ids': [_own_list(ctx, KNOWN)]})


def test_a_skipped_recipient_is_charged_once_however_often_the_job_meets_it(world: Any, lambda_context: Any) -> None:
    # (a re-delivered send event runs again over the same recipient: the charge follows the settle, which holds once)
    from shared.participants_asks import get_ask, recipient_rows
    from shared.participants_send import _Job, _send_one
    _an_ask_to_unsubscribed_pat(world, lambda_context)
    ask_id = ok(lambda_context, 'GET', '/participants/asks')['asks'][0]['ask_id']
    ask = get_ask(world.participants, ask_id, workspace=None)
    assert ask is not None
    [row] = recipient_rows(world.participants, ask_id, workspace=None)
    person = world.participants.get_item(Key={'pk': f'PERSON#{row["person_id"]}', 'sk': 'META'})['Item']
    job = _Job(world.participants, None)
    job.settings = {'daily_send_cap': 500, 'sender_name': 'Example Air'}
    for _ in range(2):
        _send_one(job, ask, row, person)
    assert _send_counts(world) == {'COUNT': 1, 'SCOPE#deployment': 1, f'SENDER#{USER["sub"]}': 1}


def test_a_skip_at_the_deployments_cap_counts_nothing_as_a_refused_send(world: Any, lambda_context: Any) -> None:
    # (a skip makes the very claim a send makes: at the deployment's cap neither count moves, as for a refused send;
    # a skip charged to its sender alone would move the sender's, telling the skip from a refused send)
    from datetime import UTC, datetime

    from shared.participants_settings import DEFAULT_DAILY_CAP
    _an_ask_to_unsubscribed_pat(world, lambda_context)
    day = datetime.now(UTC).date().isoformat()
    # (8.00.00) the deployment's own count, which its cap holds
    world.participants.put_item(Item={'pk': f'SENDCOUNT#{day}', 'sk': 'SCOPE#deployment', 'count': DEFAULT_DAILY_CAP})
    run_send_job(lambda_context, world)
    # (the sender's claim, given back when the deployment's cap refused it, leaves its row at 0)
    assert _send_counts(world) == {'SCOPE#deployment': DEFAULT_DAILY_CAP, f'SENDER#{USER["sub"]}': 0}


@pytest.mark.usefixtures('world')
def test_a_members_removal_and_a_persons_edit_by_id_are_refused_to_anyone_but_an_administrator(
        lambda_context: Any) -> None:
    # (a held id was still testable: removed or not from the caller's own list, then an ask on it; and an edit by id
    # answered whether it exists, writing the deployment's person)
    list_id = _known(lambda_context)
    person_id = ok(lambda_context, 'GET', '/participants/people')['people'][0]['person_id']
    ok(lambda_context, 'POST', f'/participants/lists/{list_id}/members', body={'person_ids': [person_id]})
    writes = [('DELETE', f'/participants/lists/{list_id}/members/{person_id}', None),
              ('PUT', f'/participants/people/{person_id}', {'name': 'Someone'}),
              ('PUT', '/participants/people/per_0000000000000000', {'name': 'Someone'})]
    for method, path, body in writes:
        status, answer = call(lambda_context, method, path, claims=USER, **({'body': body} if body else {}))
        assert (status, answer.get('error')) == (403, 'Admin access required'), path
    detail = ok(lambda_context, 'GET', f'/participants/people/{person_id}')
    assert (detail['person']['name'], [entry['list_id'] for entry in detail['lists']]) == ('Pat', [list_id])
    # (an administrator's are unchanged)
    assert ok(lambda_context, 'PUT', f'/participants/people/{person_id}', body={'name': 'Pat B'})['person']['name'] == 'Pat B'
    assert ok(lambda_context, 'DELETE', f'/participants/lists/{list_id}/members/{person_id}') == {'success': True}


@pytest.mark.usefixtures('world')
def test_a_list_someone_else_made_is_answered_as_an_unknown_one_wherever_it_is_named(lambda_context: Any) -> None:
    # (anyone could add addresses to another's list, which its owner then emails, link it to a project, or rename it)
    ok(lambda_context, 'POST', '/participants/people', 201, body={'email': KNOWN, 'name': 'Pat'})
    theirs = ok(lambda_context, 'POST', '/participants/lists', 201,
                body={'name': 'Admin panel', 'kind': 'paid'})['list']['list_id']
    mine = ok(lambda_context, 'POST', '/participants/lists', 201, claims=USER,
              body={'name': 'Mine', 'kind': 'paid'})['list']['list_id']
    # (one of theirs beside one of the caller's own is refused as well: every list named must be theirs)
    for both in ([mine, theirs], [theirs, mine]):
        for path, body in (('/participants/people', {'email': NEW, 'list_ids': both}),
                           (f'/participants/projects/{PROJECT}', {'list_ids': both})):
            status, answer = call(lambda_context, 'POST', path, claims=USER, body=body)
            assert (status, answer.get('error')) == (404, 'List not found'), (both, path)
    answered: dict[str, list[tuple[int, Any]]] = {}
    for list_id in (theirs, 'lst_0000000000000000'):
        writes = [('POST', f'/participants/lists/{list_id}/members', {'people': [{'email': NEW}]}),
                  ('PUT', f'/participants/lists/{list_id}', {'name': 'Renamed'}),
                  ('POST', '/participants/people', {'email': NEW, 'list_ids': [list_id]}),
                  ('POST', f'/participants/projects/{PROJECT}', {'list_ids': [list_id]})]
        for method, path, body in writes:
            status, answer = call(lambda_context, method, path, claims=USER, body=body)
            assert (status, answer.get('error')) == (404, 'List not found'), (list_id, method, path)
            answered.setdefault(list_id, []).append((status, answer))
    # (the whole answer at each write, not only its status and error: another's list answers as an unknown one does)
    assert answered[theirs] == answered['lst_0000000000000000']
    detail = ok(lambda_context, 'GET', f'/participants/lists/{theirs}')
    assert (detail['list']['name'], detail['members']) == ('Admin panel', [])
    assert ok(lambda_context, 'GET', f'/participants/projects/{PROJECT}')['lists'] == []
    # (and no one was made: the new address never became a person)
    assert {p['email'] for p in ok(lambda_context, 'GET', '/participants/people')['people']} == {KNOWN}
    assert ok(lambda_context, 'GET', f'/participants/lists/{mine}')['members'] == []


def test_a_list_that_names_no_maker_is_no_ones_but_an_administrators(world: Any, lambda_context: Any) -> None:
    # (a legacy list row without `created_by` fails closed: answered to anyone else as an unknown list, everywhere)
    legacy = ok(lambda_context, 'POST', '/participants/lists', 201, claims=USER,
                body={'name': 'Old panel', 'kind': 'paid'})['list']['list_id']
    world.participants.update_item(Key={'pk': f'LIST#{legacy}', 'sk': 'META'}, UpdateExpression='REMOVE created_by')
    for method, path, body in (('POST', f'/participants/lists/{legacy}/members', {'people': [{'email': NEW}]}),
                               ('PUT', f'/participants/lists/{legacy}', {'name': 'Renamed'}),
                               ('POST', '/participants/people', {'email': NEW, 'list_ids': [legacy]}),
                               ('POST', f'/participants/projects/{PROJECT}', {'list_ids': [legacy]}),
                               ('POST', '/participants/asks', {**ASK, 'list_ids': [legacy]})):
        status, answer = call(lambda_context, method, path, claims=USER, body=body)
        assert (status, answer.get('error')) == (404, 'List not found'), (method, path)
    # (an administrator still reaches it)
    assert ok(lambda_context, 'PUT', f'/participants/lists/{legacy}', body={'name': 'Renamed'})['list']['name'] \
        == 'Renamed'


@pytest.mark.parametrize('created_by', ['', None], ids=['empty', 'absent'])
def test_a_caller_with_no_subject_owns_no_list(created_by: str | None) -> None:
    # (fails closed: no route lets such a caller through, get_caller_subject raises first, but the rule holds alone)
    from unittest.mock import patch

    from shared import participants_access
    from shared.exceptions import NotFoundError
    listed = {'list_id': 'lst_0000000000000001', **({} if created_by is None else {'created_by': created_by})}
    outside = participants_access.ParticipantsScope(workspace=None, context=None, is_admin=False)
    with patch.object(participants_access.api, 'get_caller_subject', return_value=''), pytest.raises(NotFoundError):
        participants_access.refuse_others_lists(outside, {}, [listed])


@pytest.mark.usefixtures('world')
def test_an_administrator_writes_to_a_users_list_wherever_it_is_named(lambda_context: Any) -> None:
    # (the owner rule is anyone else's: an administrator edits, names and links any list, a user's included)
    theirs = ok(lambda_context, 'POST', '/participants/lists', 201, claims=USER,
                body={'name': 'User panel', 'kind': 'paid'})['list']['list_id']
    renamed = ok(lambda_context, 'PUT', f'/participants/lists/{theirs}', body={'name': 'Renamed'})['list']
    assert renamed['name'] == 'Renamed'
    ok(lambda_context, 'POST', '/participants/people', 201, body={'email': NEW, 'list_ids': [theirs]})
    members = ok(lambda_context, 'GET', f'/participants/lists/{theirs}')['members']
    assert [member['email'] for member in members] == [NEW]
    ok(lambda_context, 'POST', f'/participants/projects/{PROJECT}', body={'list_ids': [theirs]})
    assert [entry['list_id'] for entry in ok(lambda_context, 'GET', f'/participants/projects/{PROJECT}')['lists']] == [
        theirs]


@pytest.mark.usefixtures('world')
def test_an_administrator_still_sees_what_is_known(lambda_context: Any) -> None:
    list_id = _known(lambda_context)
    assert call(lambda_context, 'POST', '/participants/people', body={'email': KNOWN})[0] == 409
    answer = ok(lambda_context, 'POST', f'/participants/lists/{list_id}/members',
                body={'people': [{'email': KNOWN}, {'email': NEW}]})
    assert (answer['added'], answer['already'], answer['created']) == (2, 0, 1)
    again = ok(lambda_context, 'POST', f'/participants/lists/{list_id}/members', body={'people': [{'email': KNOWN}]})
    assert again['already'] == 1
    linked = ok(lambda_context, 'POST', f'/participants/projects/{PROJECT}',
                body={'people': [{'email': 'kim@example.com'}]})
    assert linked['created'] == 1
