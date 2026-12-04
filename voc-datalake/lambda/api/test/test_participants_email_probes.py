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
- ``accepted`` counts the person ids and the addresses taken, each distinct, never merged with each other.
An administrator's answers are unchanged: the 409, ``added``/``already``/``created``, the counts.
"""
from __future__ import annotations

from typing import Any

import pytest
from engagement_fixtures import USER, call, engagement_world, ok, run_send_job

PROJECT = 'proj-public'
KNOWN, NEW = 'pat@example.com', 'sam@example.com'
#: An ask's body but for its recipients.
ASK = {'subject': 'Your opinion', 'message': 'Tell us more.', 'link': {'kind': 'form', 'form_id': 'form-1'}}


@pytest.fixture
def world():
    with engagement_world() as w:
        yield w


def _known(ctx: Any) -> str:
    """The deployment's one person, Pat, made by the administrator; and a list the user may add to."""
    ok(ctx, 'POST', '/participants/people', 201, body={'email': KNOWN, 'name': 'Pat', 'notes': 'stored notes'})
    return ok(ctx, 'POST', '/participants/lists', 201, body={'name': 'Panel', 'kind': 'paid'})['list']['list_id']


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
    theirs = _known(lambda_context)
    answers = [call(lambda_context, 'POST', '/participants/asks', claims=USER, body={**ASK, 'list_ids': [list_id]})
               for list_id in (theirs, 'lst_0000000000000000')]
    assert answers[0] == answers[1]
    assert answers[0][0] == 404


@pytest.mark.usefixtures('world')
def test_a_person_id_beside_its_own_address_counts_as_beside_another(lambda_context: Any) -> None:
    # (s5: `accepted` merged an id sent with its own address, so one id and one address told whether they matched)
    list_id = _known(lambda_context)
    person_id = ok(lambda_context, 'GET', '/participants/people')['people'][0]['person_id']
    path = f'/participants/lists/{list_id}/members'
    own, other = (call(lambda_context, 'POST', path, claims=USER,
                       body={'person_ids': [person_id], 'people': [{'email': email}]}) for email in (KNOWN, NEW))
    assert own == other == (200, {'accepted': 2, 'rejected': []})


def test_a_skipped_recipient_counts_on_the_senders_cap_as_an_emailed_one(world: Any, lambda_context: Any) -> None:
    # (s2: only the emailed counted, so the sender's next cap told whether their list's one address was unsubscribed)
    _unsubscribed_pat(world, lambda_context)
    for email in (KNOWN, NEW):
        ok(lambda_context, 'POST', '/participants/asks', 202, claims=USER,
           body={**ASK, 'list_ids': [_own_list(lambda_context, email)]})
    run_send_job(lambda_context, world)
    counts = {row['sk']: int(row['count']) for row in world.participants.scan()['Items']
              if row['pk'].startswith('SENDCOUNT#')}
    assert counts == {'COUNT': 1, f'SENDER#{USER["sub"]}': 2}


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
