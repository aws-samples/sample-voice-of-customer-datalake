"""An ask sent in a workspace (8.00.00, docs/participants.md -> Workspaces): the ask, its recipients, the people it
emails, its settings and the tokens it mints are that workspace's; its send job carries the workspace in its event
(``workspace_id``) to every continuation; a form answer is attributed only by a form of the same scope.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from engagement_fixtures import World, engagement_world, run_send_job
from test_participants_routes_workspace import WS_A, A, B, _resolve, ok_in

from shared import feedback_form_participants, participants_access, participants_routes, participants_send
from shared.participants_asks import list_asks, recipient_rows
from shared.participants_settings import settings_key
from shared.ws_repo import WORKSPACE_FIELD

FORM = 'form-ws'


@pytest.fixture
def world() -> Iterator[World]:
    with engagement_world() as w, \
            patch.object(participants_access, 'request_workspace', _resolve), \
            patch.object(participants_routes, 'request_workspace', _resolve), \
            patch.object(feedback_form_participants, '_participants_table', return_value=w.participants):
        w.aggregates.put_item(Item={'pk': f'WS#{WS_A}#FEEDBACK_FORM', 'sk': f'FORM#{FORM}', 'name': 'A survey'})
        w.participants.put_item(Item={**settings_key(workspace=A), 'sender_name': 'A research'})
        yield w


def _ask_in_a(ctx: Any) -> str:
    ok_in(ctx, WS_A, 'POST', '/participants/people', 201, body={'email': 'ann@example.com', 'name': 'Ann'})
    person_id = ok_in(ctx, WS_A, 'GET', '/participants/people')['people'][0]['person_id']
    ask = ok_in(ctx, WS_A, 'POST', '/participants/asks', 202, body={
        'subject': 'Your opinion', 'message': 'Tell us more.', 'link': {'kind': 'form', 'form_id': FORM},
        'person_ids': [person_id]})['ask']
    return str(ask['ask_id'])


def test_an_ask_sent_in_a_workspace_emails_that_workspaces_person_in_its_scope(world: World,
                                                                               lambda_context: Any) -> None:
    ask_id = _ask_in_a(lambda_context)
    events = run_send_job(lambda_context, world)

    assert [event.get(WORKSPACE_FIELD) for event in events] == [WS_A]
    [email] = world.ses.send_email.call_args_list
    assert email.kwargs['Destination']['ToAddresses'] == ['ann@example.com']
    assert 'A research' in email.kwargs['FromEmailAddress']   # the workspace's own sender name
    assert [row['status'] for row in recipient_rows(world.participants, ask_id, workspace=A)] == ['sent']
    assert [list_asks(world.participants, workspace=scope) for scope in (None, B)] == [[], []]
    tokens = [item for item in world.participants.scan()['Items'] if str(item['pk']).startswith('TOKEN#')]
    assert tokens
    assert {item.get(WORKSPACE_FIELD) for item in tokens} == {WS_A}


def test_an_ask_naming_a_deployment_form_is_refused_in_a_workspace(lambda_context: Any, world: World) -> None:
    from engagement_fixtures import FORM_ID
    ok_in(lambda_context, WS_A, 'POST', '/participants/people', 201, body={'email': 'ann@example.com'})
    person_id = ok_in(lambda_context, WS_A, 'GET', '/participants/people')['people'][0]['person_id']
    answer = ok_in(lambda_context, WS_A, 'POST', '/participants/asks', 400, body={
        'subject': 'Hi', 'message': 'Tell us.', 'link': {'kind': 'form', 'form_id': FORM_ID},
        'person_ids': [person_id]})
    assert answer['error'] == 'form_not_found'
    assert world.invoke.call_count == 0


def test_a_send_event_naming_no_workspace_it_may_be_used_in_sends_nothing(world: World, lambda_context: Any) -> None:
    ask_id = _ask_in_a(lambda_context)
    answer = participants_send.run({'engagement_job': 'send_ask', 'ask_id': ask_id, WORKSPACE_FIELD: 'nope'},
                                   lambda_context)
    assert answer == {'status': 'ignored'}
    assert world.ses.send_email.call_count == 0


def test_a_send_event_naming_no_workspace_finds_no_workspaces_ask(world: World, lambda_context: Any) -> None:
    ask_id = _ask_in_a(lambda_context)
    answer = participants_send.run({'engagement_job': 'send_ask', 'ask_id': ask_id}, lambda_context)
    assert answer == {'status': 'ignored'}
    assert world.ses.send_email.call_count == 0


def _response_token(world: World) -> str:
    """The response token the job emailed (the link's ``?r=``)."""
    from urllib.parse import parse_qs, urlparse
    [email] = world.ses.send_email.call_args_list
    body = email.kwargs['Content']['Simple']['Body']['Text']['Data']
    link = next(word for word in body.split() if '/iframe?r=' in word)
    return parse_qs(urlparse(link).query)['r'][0]


def test_a_form_answer_is_attributed_only_by_a_form_of_the_asks_workspace(world: World, lambda_context: Any) -> None:
    ask_id = _ask_in_a(lambda_context)
    run_send_job(lambda_context, world)
    body = {'participant_token': _response_token(world)}

    assert feedback_form_participants.resolve_form_participant(body, workspace=None) is None
    assert feedback_form_participants.resolve_form_participant(body, workspace=B) is None
    ref = feedback_form_participants.resolve_form_participant(body, workspace=A)
    assert ref is not None
    assert ref['ask_id'] == ask_id
    feedback_form_participants.record_form_response(ref, workspace=A)
    assert [row['status'] for row in recipient_rows(world.participants, ask_id, workspace=A)] == ['responded']
