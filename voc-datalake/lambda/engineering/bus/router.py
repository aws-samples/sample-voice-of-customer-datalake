"""The inbox router: the one Lambda every event on the engineering bus goes to (one fixed rule, never one per run).

For each event it checks the schema, that the event's ``detail-type`` is its message's own type (7.51.02: a
publisher's grant may be held to its detail types, as the Agents API's is, so a message may never say another type
than the one its grant was checked on) and the sender (``senders.judge``), writes the message to the run's
conversation, then fans it out (``routing.route``): a posted task, and a message for an agent or the run conductor, to
the delivery function, with the message's conversation seq (``{"message": …, "seq": N}``: the delivery function keeps
it on its ``INBOX#`` row and refuses a payload without one). Anything refused is dropped and journalled with its reason (never its
content): a malformed message, one whose detail type is another, a sender that may not send it, a run that does not
exist, an event id reused for other content. A redelivered message (the bus is at-least-once) is fanned out again under the seq it was first written with, since
the first attempt may have stopped before its fan-out; the delivery function's once-per-event marker makes it write
nothing (only the wake repeats).

(8.00.00) Once a NEW message is written (and fanned out), the run's starter is told the run changed, on their ``runs``
channel (``notices.run_changed``: the run monitor re-reads at once; best effort, never raised). A redelivery tells no
one: it changed nothing.
"""
from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from engineering.bus.notices import KIRO_LISTING_ENDED_ACTION, RunStarters, kiro_listing_ended, run_changed
from engineering.bus.routing import DELIVERY, route
from engineering.bus.schema import Message, MessageError, parse
from engineering.bus.senders import judge
from engineering.conversation.store import NEW, REDELIVERED, REUSED, UNKNOWN_RUN, ConversationStore
from shared.engineering_scope import use_scope
from shared.logging import logger

DROP_REASONS = {REUSED: 'the event id is already in the conversation with other content',
                UNKNOWN_RUN: 'the run does not exist'}
#: Why an event whose detail type is not its message's own is dropped (every publisher puts one as the other:
#: bus/publish.py).
OTHER_DETAIL_TYPE = "the event's detail-type is not its message's type"
#: (8.00.00) Why a message naming another workspace than its run's own is dropped (its routing row's:
#: shared/engineering_run_scopes.py), so no sender's message lands in another workspace's conversation.
OTHER_WORKSPACE = "the message's ws is not its run's workspace"



@dataclass(frozen=True)
class Routed:
    status: str
    reason: str = ''
    seq: int | None = None


def _dropped(source: str, reason: str, message: Message | None = None) -> Routed:
    extra = {'source': source, 'reason': reason}
    if message is not None:
        extra |= {'type': message.type, 'run_id': message.run_id, 'event_id': message.event_id}
    logger.warning('engineering bus: dropped a message', extra=extra)
    return Routed('dropped', reason)


class Router:
    def __init__(self, conversation: ConversationStore, *, deliver: Callable[[Message, int], None],
                 scope_of: Callable[[str], str] | None = None,
                 notify: Callable[[Message], object] | None = None) -> None:
        """``deliver(message, seq)`` hands a message to the delivery function under its conversation seq;
        ``scope_of(run_id)`` the run's own workspace (its routing row; None: every message's ``ws`` is taken as its
        run's, a router with one scope only, the tests'); ``notify(message)`` (8.00.00) tells the run's starter that a
        NEW message changed the run (``notices.run_changed``; None: nobody is told, the tests')."""
        self.conversation = conversation
        self.deliver = deliver
        self.scope_of = scope_of
        self.notify = notify

    def route_event(self, source: str, detail: Any, *, detail_type: str) -> Routed:
        """``detail_type``: the event's own (EventBridge's ``detail-type``), which must be the message's type."""
        try:
            message = parse(detail)
        except MessageError as exc:
            return _dropped(source, str(exc))
        if detail_type != message.type:
            return _dropped(source, OTHER_DETAIL_TYPE, message)
        verdict = judge(message, source)
        if not verdict.allowed:
            return _dropped(source, verdict.reason, message)
        if self.scope_of is not None and self.scope_of(message.run_id) != message.ws:
            return _dropped(source, OTHER_WORKSPACE, message)
        with use_scope(message.ws):
            return self._append(source, message)

    def _append(self, source: str, message: Message) -> Routed:
        appended = self.conversation.append_to_conversation(message)
        if appended.status not in {NEW, REDELIVERED}:
            return _dropped(source, DROP_REASONS[appended.status], message)
        seq = appended.seq
        if seq is None:   # (NEW and REDELIVERED always carry one)
            raise RuntimeError('the conversation answered without a seq')
        if any(destination.kind == DELIVERY for destination in route(message)):
            self.deliver(message, seq)
        if appended.status == NEW and self.notify is not None:
            self.notify(message)
        return Routed('routed' if appended.status == NEW else REDELIVERED, seq=appended.seq)


def _from_environment() -> Router:
    from shared.aws import get_dynamodb_client, invoke_lambda_async
    from shared.engineering_run_scopes import scope_of_run_here

    delivery = os.environ['ENGINEERING_DELIVERY_FUNCTION']

    def deliver(message: Message, seq: int) -> None:
        invoke_lambda_async(delivery, {'message': message.to_dict(), 'seq': seq})

    client, table = get_dynamodb_client(), os.environ['ENGINEERING_TABLE']
    starters = RunStarters(client, table)
    return Router(ConversationStore(client, table), deliver=deliver, scope_of=scope_of_run_here,
                  notify=lambda message: run_changed(starters, message))


_router: Router | None = None


def handler(event: Mapping[str, Any], context: Any) -> dict[str, Any]:
    """EventBridge target: ``{source, detail-type, detail}``. (8.00.00) Also the runtime's direct invoke when a Kiro
    models listing ended (``{action: 'kiro_listing_ended', …}``, which no bus event carries: notices.py)."""
    if event.get('action') == KIRO_LISTING_ENDED_ACTION:
        return {'status': 'told' if kiro_listing_ended(event) else 'not_told'}
    global _router   # the warm container's clients, built once
    if _router is None:
        _router = _from_environment()
    routed = _router.route_event(str(event.get('source', '')), event.get('detail'),
                                 detail_type=str(event.get('detail-type', '')))
    return {'status': routed.status, 'reason': routed.reason, 'seq': routed.seq}
