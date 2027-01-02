"""A person's hand start of a flow's cross-run Learn pass (8.00.00, G204): voc-engineering-start's ``learn_now``, the
Agents API's ``POST /agents/engineering/learn``.

The pass (learning/cross_run.py) runs weekly on its schedule; here an administrator starts this week's pass of one flow
now. The start function checks the request and hands ``{"action": "learn_cross_run", "flow"}`` on to
voc-engineering-runtime asynchronously (its role may invoke it, the Agents API's never), exactly the invocation the
schedule's hand-on makes, so the pass is the same one: once a week per flow (its week's create-only claim: a second
start that week, by hand or by the schedule, writes and asks nothing), skipped when the flow's ``learn.enabled`` is
false, its one model call booked to Learn's share of the flow's monthly budget (``CrossRunBudget``) and not made when
that share is spent. The Agents API refuses it when the deployment's pass is off (``-c engineeringCrossRunLearn=off``)
and when this week's record exists. Answers ``{"flow", "week", "status": "asked"}``; a hand-on that fails is raised.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any, Final

from engineering.learning.cross_run import week_of
from engineering.learning.cross_run_input import check_flow
from engineering.runtime.interface import RuntimeRefused

__all__ = ['ACTION', 'learn_now']

ACTION: Final = 'learn_now'
MAX_ACTOR: Final = 200


def learn_now(event: Mapping[str, Any], *, hand_on: Callable[[dict[str, Any]], None],
              now: datetime) -> dict[str, Any]:
    """The hand start (the module's doc)."""
    actor = str(event.get('actor') or '')[:MAX_ACTOR]
    if not actor:
        raise RuntimeRefused('a hand start names the person who asked')
    try:
        flow = check_flow(event.get('flow'))
    except ValueError as refused:
        raise RuntimeRefused(str(refused)) from refused
    hand_on({'action': 'learn_cross_run', 'flow': flow})
    return {'flow': flow, 'week': week_of(now), 'status': 'asked'}
