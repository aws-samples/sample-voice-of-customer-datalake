"""Who decides at an agent run's gate: a person, the AI judge, or the AI judge first (pure, no AWS).

A gate is where the conductor (``agents/conductor/handler.py``) would end a run as ``needs_human``
(``shared.agent_run_decisions``). The option is ``gate_decider``:

- ``human``          today's behaviour: the run waits for a person (the default, for every workflow saved before 8.00.00);
- ``ai``             the AI judge (``agents/judge.py``) decides and the run goes on, or closes, without waiting;
- ``ai_then_human``  the AI judge recommends; the run waits for a person, who sees it pre-selected and may change it.

It is set on the workflow definition (``workflow_schema``: ``gate_decider``, kept only when set; the built-in
"Reviews → Prototype" that the Autonomous Product agent runs sets ``ai``) and an agent may override it (its own
``gate_decider``; None = the workflow's). The conductor then applies the agent OWNER's way of working
(shared/ai_writing.py ``owner_way_of_working``): ``ai`` only for an owner working AI-driven; AI-assisted gets
``ai_then_human``; Human-driven, an unreadable mode or no owner gets ``human``.

The judge decides only the gates a person could continue or close: an exhausted loop, a failed gate with no fail
path, a spent budget (where it may only accept what exists or stop: it never grants more budget) and, since the
owner's "the AI decides before a human", an end step that asks for a human (accept: the run completes with the final
review's open objections recorded; stop: it closes; no loop, so never another round). A result that could not be
verified always waits for a person. At most
:data:`MAX_JUDGE_ROUNDS` ``another_round`` decisions by the judge per run; past them its recommendation waits for a
person. An answer that does not parse is no decision: the gate waits for a person.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from shared import agent_run_decisions as decisions
from shared.ai_mode import MODE_AI_ASSISTED, MODE_AI_DRIVEN

HUMAN: Final = 'human'
AI: Final = 'ai'
AI_THEN_HUMAN: Final = 'ai_then_human'
GATE_DECIDERS: Final = (HUMAN, AI, AI_THEN_HUMAN)
DEFAULT_GATE_DECIDER: Final = HUMAN
FIELD: Final = 'gate_decider'

#: The gate reasons the judge decides; the others always wait for a person.
JUDGED_REASONS: Final = frozenset({decisions.REASON_LOOP_EXHAUSTED, decisions.REASON_NO_FAIL_PATH,
                                   decisions.REASON_BUDGET, decisions.REASON_END_NODE})
#: ``another_round`` decisions the judge may take in one run; past them a person decides.
MAX_JUDGE_ROUNDS: Final = 2
#: Judge calls one run may make (its own allowance, beside the crew's budget, so a spent budget can still be
#: judged); every one is also counted in the run's ``model_calls`` and the agent's month.
MAX_JUDGE_CALLS_PER_RUN: Final = MAX_JUDGE_ROUNDS + 2
#: Who a judge's decision is by (the run's ``decision.by``, the journal event's ``judge.by``).
JUDGE_BY: Final = decisions.DECIDED_BY_AI_JUDGE
JUDGE_USERNAME: Final = 'AI judge'

#: Why the run waits for a person although the option asked for the judge (the payload's ``judge.status``).
STATUS_DECIDED: Final = 'decided'          # the judge decided (``ai``): the run went on or closed
STATUS_RECOMMENDED: Final = decisions.JUDGE_RECOMMENDED  # the judge recommends (``ai_then_human``, or past its rounds)
STATUS_NO_ANSWER: Final = 'no_answer'      # the answer did not parse, or the call failed
STATUS_NOT_ASKED: Final = 'not_asked'      # the owner's way of working leaves the gate to a person

MAX_RATIONALE_CHARS: Final = 2000
MAX_ADDRESSED: Final = 12
MAX_ADDRESSED_CHARS: Final = decisions.MAX_OBJECTION_CHARS
MAX_ARTIFACTS: Final = 6
#: The final review's failed checks a record keeps as the open objections of an end step the judge accepted.
MAX_OPEN_OBJECTIONS: Final = 12

_Decision = Literal['accept', 'another_round', 'stop']


def parse_option(value: object) -> tuple[str | None, str | None]:
    """``(gate_decider, refusal)``: None for an unset option; a refusal for anything but one of the three."""
    if value is None:
        return None, None
    if isinstance(value, str) and value in GATE_DECIDERS:
        return value, None
    return None, f"gate_decider must be one of {', '.join(GATE_DECIDERS)}"


def requested(agent: Mapping[str, Any], definition: Mapping[str, Any] | None) -> str:
    """The option a gate asks for: the agent's override, else its workflow's, else ``human``."""
    for source in (agent, definition or {}):
        value = source.get(FIELD)
        if isinstance(value, str) and value in GATE_DECIDERS:
            return value
    return DEFAULT_GATE_DECIDER


def applied(option: str, owner_mode: str | None) -> str:
    """The option the owner's way of working allows (``owner_mode`` None: unreadable, or no owner)."""
    if option == HUMAN or owner_mode not in (MODE_AI_ASSISTED, MODE_AI_DRIVEN):
        return HUMAN
    return AI_THEN_HUMAN if owner_mode == MODE_AI_ASSISTED else option


def options_for(payload: Mapping[str, Any]) -> tuple[str, ...]:
    """What the judge may decide at the gate ``payload`` names: never ``another_round`` on a spent budget (that would
    be more budget) nor outside a loop (an end step included)."""
    if payload.get('reason') == decisions.REASON_BUDGET:
        return decisions.DECISION_ACCEPT, decisions.DECISION_STOP
    if payload.get('reason') == decisions.REASON_LOOP_EXHAUSTED and payload.get('loop_index') is not None:
        return decisions.DECISIONS
    return decisions.DECISION_ACCEPT, decisions.DECISION_STOP


class JudgeAnswer(BaseModel):
    """The judge's JSON answer. Anything else (another key's type, a decision it may not take) is no answer."""

    model_config = ConfigDict(extra='ignore')

    decision: _Decision
    rationale: str = Field(min_length=1)
    objections_addressed: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)

    @field_validator('rationale')
    @classmethod
    def _rationale(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError('rationale is empty')
        return text[:MAX_RATIONALE_CHARS]

    @field_validator('objections_addressed')
    @classmethod
    def _addressed(cls, value: list[str]) -> list[str]:
        return [text.strip()[:MAX_ADDRESSED_CHARS] for text in value if text.strip()][:MAX_ADDRESSED]


def parse_answer(raw: object, options: tuple[str, ...]) -> JudgeAnswer | None:
    """The validated answer when it decides one of ``options``, else None (the gate falls back to a person)."""
    if not isinstance(raw, Mapping):
        return None
    try:
        answer = JudgeAnswer.model_validate(dict(raw))
    except ValidationError:
        return None
    return answer if answer.decision in options else None


def record(answer: JudgeAnswer | None, *, status: str, option: str, applied_option: str, owner_mode: str | None,
           evidence: Mapping[str, Any], rounds_spent: bool = False,
           open_objections: list[str] | None = None) -> dict[str, Any]:
    """The judge's record (the needs_human payload's ``judge``, the journal event's and the run's ``judge``).

    ``evidence``: ``{model_id, input_tokens, output_tokens, artifacts, at}`` of the call (empty when none ran).
    ``rounds_spent``: the judge took its :data:`MAX_JUDGE_ROUNDS` ``another_round`` decisions, so it only recommends.
    ``open_objections``: at an end step, the final review's failed checks (what an accept leaves open).
    """
    body: dict[str, Any] = {
        'by': JUDGE_BY, 'status': status, 'requested': option, 'applied': applied_option,
        'owner_mode': owner_mode,
        **{key: evidence.get(key) for key in ('model_id', 'input_tokens', 'output_tokens', 'artifacts', 'at')
           if evidence.get(key) is not None},
    }
    if rounds_spent:
        body['rounds_spent'] = True
    if open_objections:
        body['open_objections'] = [str(text)[:MAX_ADDRESSED_CHARS] for text in open_objections][:MAX_OPEN_OBJECTIONS]
    if answer is not None:
        body.update(decision=answer.decision, rationale=answer.rationale,
                    objections_addressed=list(answer.objections_addressed), confidence=answer.confidence)
    return body


_VIEW_KEYS: Final = ('by', 'status', 'requested', 'applied', 'owner_mode', 'rounds_spent', 'decision', 'rationale',
                     'objections_addressed', 'open_objections', 'confidence', 'model_id', 'input_tokens',
                     'output_tokens', 'artifacts', 'at')


def view(raw: object) -> dict[str, Any] | None:
    """A stored judge record as the API shows it, else None."""
    if not isinstance(raw, Mapping) or raw.get('by') != JUDGE_BY:
        return None
    return {key: raw.get(key) for key in _VIEW_KEYS if key in raw}
