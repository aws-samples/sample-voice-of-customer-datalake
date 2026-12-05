"""An ask still sending when an erasure removes its sender's address (voc-lead's (d), 11:35).

The send job reads the ask's status and its sender's address before each email (shared/participants_send.py,
shared/participants_asks.py ``send_state``), so once the erasure by email removed the address
(jobs/retention/participants.py) no later email of the ask has a Reply-To; the ones sent before keep theirs.
"""
from __future__ import annotations

from typing import Any

import pytest
from engagement_fixtures import engagement_world, ok, run_send_job

#: The ask, and the three people it is sent to (one email each, the first before the erasure).
ASK = {'subject': 'Still sending', 'message': 'One question.', 'link': {'kind': 'form', 'form_id': 'form-1'}}
EMAILS = tuple(f'{name}@example.com' for name in ('dee', 'eli', 'fay'))


@pytest.fixture
def world():
    with engagement_world() as w:
        yield w


def _ask_to(ctx: Any, *emails: str) -> str:
    """An ask the administrator (ada@example.com, verified) sends to a list of ``emails``; its id."""
    list_id = ok(ctx, 'POST', '/participants/lists', 201, body={'name': 'Panel', 'kind': 'custom'})['list']['list_id']
    ok(ctx, 'POST', f'/participants/lists/{list_id}/members', body={'people': [{'email': e} for e in emails]})
    return ok(ctx, 'POST', '/participants/asks', 202, body={**ASK, 'list_ids': [list_id]})['ask']['ask_id']


def _reply_tos(world: Any) -> list[list[str] | None]:
    return [call.kwargs.get('ReplyToAddresses') for call in world.ses.send_email.call_args_list]


def test_an_ask_still_sending_sends_without_a_reply_to_once_its_senders_address_is_removed(
        world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS)

    def first_then_erased(**_: Any) -> dict[str, str]:
        if world.ses.send_email.call_count == 1:
            # (the erasure's removal, as jobs/retention/participants.py sends it, between the first email and the next)
            world.participants.update_item(Key={'pk': f'ASK#{ask_id}', 'sk': 'META'},
                                           UpdateExpression='REMOVE created_by_email')
        return {'MessageId': f'm-{world.ses.send_email.call_count}'}

    world.ses.send_email.side_effect = first_then_erased
    run_send_job(lambda_context, world)

    assert _reply_tos(world) == [['ada@example.com'], None, None]
    assert ok(lambda_context, 'GET', f'/participants/asks/{ask_id}')['ask']['status'] == 'sent'


def test_an_ask_whose_senders_address_went_before_its_job_ran_sends_without_a_reply_to(
        world: Any, lambda_context: Any) -> None:
    ask_id = _ask_to(lambda_context, *EMAILS[:1])
    world.participants.update_item(Key={'pk': f'ASK#{ask_id}', 'sk': 'META'},
                                   UpdateExpression='REMOVE created_by_email')

    run_send_job(lambda_context, world)

    assert _reply_tos(world) == [None]
