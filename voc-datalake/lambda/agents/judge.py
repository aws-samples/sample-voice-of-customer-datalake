"""The AI judge: one model call that decides (or recommends) at a run's gate (8.00.00, shared/gate_decider.py).

The conductor (``agents/conductor/handler.py``) calls :func:`judge` where a run would stop for a person, when the
gate's option and its owner's way of working let the AI take part. The judge reads, as DATA:

- the gate: why it stopped, at which step, the loop and its rounds;
- the artifacts under review, whole within what the reviewer model's window leaves (``llm.prompt_budget``,
  shared/prompt_budget.py), the one reviewed last first;
- the open objections (the last persona verdicts) and every round's history (the journal's verdicts and decisions);
- the agent's instructions and the workflow's goal (its name and description).

It runs on the agent's reviewer surface (``agent_reviewer``, Opus 5.5 by default; the agent's own reviewer model
when it names one), never a model id of its own. Each call is taken from the run's judge allowance
(``store.reserve_judge_call``), not the crew's budget, so a spent budget can still be judged.

It answers ``{decision, rationale, objections_addressed, confidence}``, validated by ``gate_decider.parse_answer``;
anything else, a failed call or a spent allowance is no answer, and the gate waits for a person. The evidence it
returns (the model that answered, its tokens, and each document it read with a digest of the exact text) goes on
the decision event and the run (tenet 2).
"""
from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from agents import artifacts, context_blocks, llm, principal, store
from agents.conductor.planning import objections_text
from agents.fields import dict_field, list_field
from agents.graph import WorkflowGraph
from shared import agent_run_decisions as decisions
from shared import gate_decider
from shared.converse import BedrockThrottlingError
from shared.logging import logger
from shared.mcp_delegate import DelegationUnavailable
from shared.model_pick import NoModelAvailable
from shared.timestamps import now_iso
from shared.workspace_token_cap import WorkspaceTokenCapReached

#: The judge's answer, in tokens (its thinking headroom is added by agents/llm.py).
ANSWER_TOKENS: Final = 1500
#: The journal events read as the run's history, and how much of it the prompt keeps.
HISTORY_EVENTS: Final = 500
HISTORY_KINDS: Final = frozenset({'verdict', 'decision', 'node_failed'})
MAX_HISTORY_CHARS: Final = 12_000
MAX_INSTRUCTIONS_CHARS: Final = 8000
#: The workflow's goal as WorkflowGraph keeps it (its name, 120, and description, 2,000) with the block's labels.
MAX_GOAL_CHARS: Final = 2200
#: The final review's verdict at an end step: its summary (400) and its failed checks (8 of 400) with their labels.
MAX_FINAL_REVIEW_CHARS: Final = 4000
#: What the history and objection blocks add to their text (their headings).
_HEADING_CHARS: Final = 40
#: The call failures that are no answer (the gate waits for a person), never a failed run.
_CALL_FAILURES: Final = (BedrockThrottlingError, ClientError, BotoCoreError, NoModelAvailable, WorkspaceTokenCapReached)
#: The read failures (the projects Lambda unreachable, timed out or failing; the journal unreadable) that are no
#: answer too: the judge never decides on work it could not read, and the run waits for a person, never fails.
_READ_FAILURES: Final = (DelegationUnavailable, ClientError, BotoCoreError)

_DECISION_MEANINGS: Final = {
    'accept': 'accept the work as it is and go on past the gate (or, when the budget is spent or the gate is an end '
              'step, complete the run with it, its open objections recorded)',
    'another_round': 'run the loop once more: revise, then review again',
    'stop': 'close the run with no further work',
}

SYSTEM: Final = (
    "You are the AI judge of an autonomous product crew. A step stopped at a gate, where a person would decide "
    "what happens next. Decide it as a careful product lead would: weigh the open objections against the work, the "
    "agent's instructions and the workflow's goal, and the history of every round. Prefer 'accept' when the "
    "remaining objections are minor or have been addressed; 'another_round' only when one more revision can "
    "realistically fix what blocks; 'stop' when the work should not go on. Answer with ONE JSON object: "
    '{"decision": <one of the allowed decisions>, "rationale": str (why, in two to five sentences, naming the '
    'objections), "objections_addressed": [str] (the objections the work already answers), "confidence": number '
    'from 0 to 1}. ' + context_blocks.DATA_NOTICE
)


@dataclass(frozen=True)
class Judgement:
    """The judge's answer (None: no answer, a person decides) and the evidence of its call."""

    answer: gate_decider.JudgeAnswer | None
    evidence: dict[str, Any] = field(default_factory=dict)


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]


def _reviewed_first(context: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The run's documents ``(kind, document_id)``, the one its last review read first."""
    documents = dict_field(dict(context), 'documents')
    pairs = [(str(kind), doc) for kind, doc in sorted(documents.items()) if isinstance(doc, str) and doc]
    target = context.get('last_review_target')
    return sorted(pairs, key=lambda pair: pair[0] != target)


def _read_documents(agent: dict, context: Mapping[str, Any]) -> tuple[dict[str, str | None], list[dict[str, Any]]]:
    """Each document's text by kind (None: unreadable) and what the evidence names of each."""
    project_id = context.get('project_id')
    texts: dict[str, str | None] = {}
    read: list[dict[str, Any]] = []
    if not isinstance(project_id, str) or not project_id:
        return texts, read
    claims = principal.agent_claims(agent, workspace=store.bound_scope())
    for kind, document_id in _reviewed_first(context)[:gate_decider.MAX_ARTIFACTS]:
        try:
            text = artifacts.load_text(project_id, document_id, claims)[1]
        except (artifacts.ArtifactUnavailable, principal.RouteError):
            texts[kind] = None
            read.append({'type': kind, 'document_id': document_id, 'read': False})
            continue
        texts[kind] = text
        read.append({'type': kind, 'document_id': document_id, 'read': True, 'sha256': _digest(text),
                     'chars': len(text)})
    return texts, read


def _history(run_id: str) -> str:
    """Every round so far, as the journal tells it: the verdicts, the decisions and the failed steps (the newest
    ``HISTORY_EVENTS`` events, in time order: a long run's latest rounds are the ones the judge must see)."""
    lines = [f"- [{event.get('kind')}] {str(event.get('summary') or '')[:400]}"
             for event in store.list_events(run_id, HISTORY_EVENTS, newest=True)
             if event.get('kind') in HISTORY_KINDS]
    text = '\n'.join(lines)
    return text[-MAX_HISTORY_CHARS:] if len(text) > MAX_HISTORY_CHARS else text


def _gate_text(payload: Mapping[str, Any], options: tuple[str, ...]) -> str:
    lines = [f"Gate: {payload.get('node_title') or payload.get('node_id')} — reason: {payload.get('reason')}."]
    if payload.get('max_rounds') is not None:
        lines.append(f"The loop has run its {payload.get('max_rounds')} round(s).")
    lines.append('Allowed decisions (any other is refused):')
    lines += [f'- {option}: {_DECISION_MEANINGS[option]}' for option in options]
    return '\n'.join(lines)


def _final_review_text(context: Mapping[str, Any], payload: Mapping[str, Any]) -> str:
    """At an end step that asks for a person: the final review's verdict, its summary and the checks it failed."""
    review = dict_field(dict(context), 'final_review')
    if payload.get('reason') != decisions.REASON_END_NODE or not review:
        return ''
    verdict = 'passed' if review.get('pass') is True else 'failed'
    failed = [f'- {text}' for text in list_field(review, 'objections') if isinstance(text, str)]
    text = f"Final review: {verdict}. {review.get('summary') or ''}".strip()
    text += '\nChecks it failed:\n' + ('\n'.join(failed) if failed else 'none named')
    return context_blocks.wrap('artifact', text, MAX_FINAL_REVIEW_CHARS)


def build_prompt(agent: dict, run: dict, graph: WorkflowGraph, payload: Mapping[str, Any],
                 options: tuple[str, ...], texts: dict[str, str | None]) -> str:
    """The judge's prompt: the gate, the agent's instructions, the goal, the objections and the history first, then
    the documents in what the window leaves (whole when they fit together)."""
    context = dict_field(run, 'context')
    verdicts = list_field(context, 'last_verdicts') or list_field(dict(payload), 'verdicts')
    instructions = agent.get('instructions') if isinstance(agent.get('instructions'), str) else ''
    before = (
        _gate_text(payload, options),
        context_blocks.wrap('conductor_message', f'Agent instructions:\n{instructions}\n\nWorkflow goal:\n{graph.goal}',
                            MAX_INSTRUCTIONS_CHARS + MAX_GOAL_CHARS),
        context_blocks.wrap('artifact', 'Open objections:\n' + (objections_text(verdicts) or 'none'), 6000),
        _final_review_text(context, payload),
        context_blocks.wrap('artifact', 'History of the rounds:\n' + (_history(str(run.get('run_id'))) or 'none'),
                            MAX_HISTORY_CHARS + _HEADING_CHARS),
    )
    after = ('Return the JSON object now.',)
    budget = llm.prompt_budget(agent, 'reviewer', max_tokens=ANSWER_TOKENS)
    others = len(context_blocks.join_blocks(*before, *after)) + len(context_blocks.BLOCK_SEPARATOR)
    blocks = context_blocks.artifact_blocks(texts, budget - others)
    return context_blocks.join_blocks(*before, *(blocks[kind] for kind in texts), *after)


def judge(agent: dict, run: dict, graph: WorkflowGraph, payload: Mapping[str, Any],
          options: tuple[str, ...]) -> Judgement:
    """One judge call at the gate ``payload`` names; never raises for a call that failed or answered badly."""
    run_id = str(run.get('run_id') or '')
    try:
        store.reserve_judge_call(agent, run_id)
    except store.BudgetExhausted:
        logger.info('The AI judge has no call left in this run; a person decides', extra={'run_id': run_id})
        return Judgement(None, {'at': now_iso()})
    try:
        texts, read = _read_documents(agent, dict_field(run, 'context'))
        evidence: dict[str, Any] = {'artifacts': read, 'at': now_iso()}
        prompt = build_prompt(agent, run, graph, payload, options, texts)
    except _READ_FAILURES:
        logger.exception('The AI judge could not read the run; a person decides', extra={'run_id': run_id})
        return Judgement(None, {'at': now_iso()})
    try:
        result = llm.invoke_detailed(agent, 'reviewer', prompt, system_prompt=SYSTEM, max_tokens=ANSWER_TOKENS,
                                     step_name='agent_ai_judge')
    except _CALL_FAILURES:
        logger.exception('The AI judge call failed; a person decides', extra={'run_id': run_id})
        return Judgement(None, evidence)
    evidence.update(model_id=result.model_id, input_tokens=result.input_tokens, output_tokens=result.output_tokens)
    answer = gate_decider.parse_answer(llm.parse_json_object(result.text), options)
    if answer is None:
        logger.warning('The AI judge answer did not parse; a person decides', extra={'run_id': run_id})
    return Judgement(answer, evidence)
