"""What happens at a run's gate: a person waits, or the AI judge decides or recommends (8.00.00).

The conductor (``handler.py``) asks :func:`consult` wherever a run would end ``needs_human``. The rules are the
server's, never only the SPA's (shared/gate_decider.py):

- the option the gate asks for (the agent's ``gate_decider``, else its workflow's, else ``human``);
- bounded by the agent owner's way of working (shared/ai_writing.py ``owner_way_of_working``): ``ai`` only for an
  AI-driven owner, ``ai_then_human`` for an AI-assisted one, a person for anyone else or an unreadable mode;
- only the gates a person could continue or close (``gate_decider.JUDGED_REASONS``); a spent budget is never given
  another round (``gate_decider.options_for``);
- at most ``gate_decider.MAX_JUDGE_ROUNDS`` ``another_round`` decisions by the judge per run: past them the judge only
  recommends and a person decides;
- an answer that does not parse, a failed call or a spent judge allowance: a person decides.

Every judge call is journalled: a ``node_started`` line for the judge at the gate, then a ``decision`` event that
carries the judge's record (its decision, rationale, the model, the tokens and the documents it read). The record also
goes on the payload a waiting run shows (``needs_human.judge``) and on the run (``judge``).
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final

from agents import judge, store
from agents.fields import dict_field, list_field
from agents.graph import WorkflowGraph
from shared import agent_run_decisions as decisions
from shared import gate_decider
from shared.ai_writing import owner_way_of_working
from shared.aws import get_dynamodb_resource
from shared.tables import optional_aggregates_table

#: What the conductor does after consulting: wait for a person, or carry out the judge's decision.
WAIT: Final = 'wait'
#: The gates where any decision the judge takes closes the run: a spent budget (never more budget) and an end step that
#: asks for a person (nothing is left to run there).
CLOSING_REASONS: Final = frozenset({decisions.REASON_BUDGET, decisions.REASON_END_NODE})

_VERBS: Final = {
    decisions.DECISION_ACCEPT: 'accept',
    decisions.DECISION_ANOTHER_ROUND: 'one more round',
    decisions.DECISION_STOP: 'stop',
}


@dataclass(frozen=True)
class GateCall:
    """``action``: :data:`WAIT`, or the judge's decision (``accept``, ``another_round``, ``stop``) to carry out.
    ``payload``: the needs_human payload (with ``judge`` once the judge's option applied); ``record``: the judge's."""

    action: str
    payload: dict[str, Any]
    record: dict[str, Any] | None = None


def _wait(payload: Mapping[str, Any], record: dict[str, Any] | None) -> GateCall:
    return GateCall(WAIT, {**payload, **({'judge': record} if record is not None else {})}, record)


def summary(record: Mapping[str, Any]) -> str:
    """The journal line of a judge's call (its rationale after the decision)."""
    verb = _VERBS.get(str(record.get('decision')), '')
    rationale = str(record.get('rationale') or '')
    status = record.get('status')
    if status == gate_decider.STATUS_DECIDED:
        return f'Decided by the AI judge: {verb} — {rationale}'
    if status == gate_decider.STATUS_RECOMMENDED:
        return f'The AI judge recommends: {verb} — {rationale} A person decides.'
    return 'The AI judge gave no usable answer; a person decides.'


def closing_line(action: str, record: Mapping[str, Any]) -> str:
    """The last line of a run the judge closed: its decision, its rationale and, when it accepted at an end step, the
    final review's objections it leaves open (tenet 2: never silent)."""
    verb = 'accepted the work as it is' if action == decisions.DECISION_ACCEPT else 'closed the run'
    line = f"The AI judge {verb}: {record.get('rationale') or ''}".strip()
    still_open = [str(text) for text in record.get('open_objections') or [] if str(text).strip()]
    if action == decisions.DECISION_ACCEPT and still_open:
        line += f" Open objections from the final review: {'; '.join(still_open)}."
    return line


def _open_objections(run: Mapping[str, Any], payload: Mapping[str, Any]) -> list[str] | None:
    """At an end step that asks for a person, the final review's failed checks (agents/nodes/final_review.py)."""
    if payload.get('reason') != decisions.REASON_END_NODE:
        return None
    review = dict_field(dict_field(dict(run), 'context'), 'final_review')
    return [text for text in list_field(review, 'objections') if isinstance(text, str) and text.strip()]


def consult(agent: dict, run: dict, graph: WorkflowGraph, payload: Mapping[str, Any]) -> GateCall:
    """Who decides at the gate ``payload`` names, and what they decided."""
    if payload.get('reason') not in gate_decider.JUDGED_REASONS:
        return _wait(payload, None)
    option = gate_decider.requested(agent, {gate_decider.FIELD: graph.gate_decider})
    if option == gate_decider.HUMAN:
        return _wait(payload, None)
    # The owner's way of working (USERFLAGS#{sub}, a person's, every workspace's); no aggregates table: unreadable, so a
    # person decides.
    owner_mode = owner_way_of_working(optional_aggregates_table(get_dynamodb_resource), agent.get('owner_sub'))
    applied = gate_decider.applied(option, owner_mode)
    facts = {'option': option, 'applied_option': applied, 'owner_mode': owner_mode}
    if applied == gate_decider.HUMAN:
        return _wait(payload, gate_decider.record(None, status=gate_decider.STATUS_NOT_ASKED, evidence={}, **facts))
    options = gate_decider.options_for(payload)
    rounds_spent = (int(run.get('judge_rounds') or 0) >= gate_decider.MAX_JUDGE_ROUNDS
                    and decisions.DECISION_ANOTHER_ROUND in options)
    judgement = judge.judge(agent, run, graph, payload, options)
    answer = judgement.answer
    deciding = answer is not None and applied == gate_decider.AI and not rounds_spent
    record = gate_decider.record(answer, status=_status(answer, deciding), evidence=judgement.evidence,
                                 rounds_spent=rounds_spent, open_objections=_open_objections(run, payload), **facts)
    _journal(agent, run, payload, record)
    if answer is None or not deciding:
        return _wait(payload, record)
    return GateCall(answer.decision, dict(payload), record)


def _status(answer: gate_decider.JudgeAnswer | None, deciding: bool) -> str:
    if answer is None:
        return gate_decider.STATUS_NO_ANSWER
    return gate_decider.STATUS_DECIDED if deciding else gate_decider.STATUS_RECOMMENDED


def _journal(agent: dict, run: dict, payload: Mapping[str, Any], record: Mapping[str, Any]) -> None:
    """The judge at the gate, as any step: its start, then its decision with the record (the evidence)."""
    node_id = str(payload.get('node_id') or '')
    agent_id, run_id = agent['agent_id'], str(run.get('run_id') or '')
    store.append_event(agent_id, run_id, 'node_started', f"AI judge at {payload.get('node_title') or node_id}",
                       node_id=node_id, role='reviewer')
    store.append_event(agent_id, run_id, 'decision', summary(record), node_id=node_id, role='reviewer', judge=record)
