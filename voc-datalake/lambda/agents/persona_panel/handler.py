"""Persona panel Lambda (Step Functions task ``PersonaPanel``; surface ``agent_persona``).

A Python port of the stream assistant's ``consult_personas``
(``lambda/stream/src/assistant/tools/server/consult-personas.ts``): at most
``MAX_PANEL_PERSONAS`` personas, ``PERSONA_CONCURRENCY`` at a time, one
non-streaming call each, no tools, bounded tokens — but instead of free text
each persona returns a VERDICT::

    {persona_id, name, score: 1-5, objections: [str], blocking: bool, would_use: bool}

Agreement = mean score ≥ 4 and no blocking objection; the
loop's max_rounds and the needs_human escalation are the conductor's.

Panel = the agent's verified fixed personas (any project) + the run project's
own personas (incl. generated), in that order. The artifact is read through
the projects route as the agent (``agents.artifacts``) and reaches the model as
an ``<artifact>`` DATA block in the user prompt. (8.00.00) Every persona's call
has the same system prompt and starts with the same brief and artifact, the
prompt-cache prefix (shared/converse.py ``user_content``); the persona's own
description follows it, so the first call writes the artifact to the cache and
the others read it.
"""
from __future__ import annotations

from agents import artifacts, context_blocks, llm, runtime
from agents.failure_reason import document_label
from agents.fields import list_field
from agents.nodes.base import NodeContext, NodeFailure, done
from shared.concurrency import ordered_map
from shared.logging import logger
from shared.persona_context import persona_prompt_block
from shared.workflow_schema import REVIEW_TARGETS

MAX_PANEL_PERSONAS = 6
PERSONA_CONCURRENCY = 3
PERSONA_MAX_TOKENS = 1200
AGREEMENT_MEAN = 4.0
MAX_OBJECTIONS = 5

_VERDICT_INSTRUCTIONS = (
    'Review the artifact as yourself — your goals, frustrations and context — and say honestly '
    'whether you would use it. Answer with ONE JSON object only: {"score": 1-5, "objections": '
    '[short strings], "blocking": true|false, "would_use": true|false}. "blocking" means you would '
    'not adopt it unless that objection is fixed. ' + context_blocks.DATA_NOTICE
)
#: Said last in every persona's prompt.
_VERDICT_NOW = 'Give your verdict as the JSON object now.'


#: The panel's one system prompt (8.00.00): the same for every persona, so the artifact after it is one prompt-cache
#: prefix the whole panel reads; each persona's description comes after the artifact (``persona_prompt``).
PANEL_SYSTEM_PROMPT = (
    'You are a synthetic customer persona from a research project, described at the end of the user message. '
    f'Stay in character.\n\n{_VERDICT_INSTRUCTIONS}'
)


def persona_prompt(project_name: str, persona: dict) -> str:
    """What one persona's call adds after the shared artifact: who it is, then the call for its verdict."""
    return (f'You are this synthetic customer persona from the "{project_name}" research project.\n\n'
            f'{persona_prompt_block(persona)}\n\n{_VERDICT_NOW}')


def parse_verdict(text: str, persona: dict) -> dict | None:
    answer = llm.parse_json_object(text)
    if not answer:
        return None
    score = answer.get('score')
    if isinstance(score, bool) or not isinstance(score, (int, float)) or not 1 <= score <= 5:
        return None
    objections = [o.strip()[:400] for o in answer.get('objections') or [] if isinstance(o, str) and o.strip()]
    return {
        'persona_id': persona['persona_id'],
        'name': str(persona.get('name') or 'Persona')[:120],
        'score': round(float(score), 1),
        'objections': objections[:MAX_OBJECTIONS],
        'blocking': answer.get('blocking') is True,
        'would_use': answer.get('would_use') is True,
    }


def agreement(verdicts: list[dict]) -> bool:
    if not verdicts:
        return False
    mean = sum(v['score'] for v in verdicts) / len(verdicts)
    return mean >= AGREEMENT_MEAN and not any(v['blocking'] for v in verdicts)


def _panel(ctx: NodeContext, project_id: str) -> list[tuple[str, dict]]:
    """``[(project_name, persona)]``, fixed first, deduplicated, capped."""
    panel: list[tuple[str, dict]] = []
    seen: set[str] = set()
    fixed = list_field(ctx.context, 'fixed_personas')
    sources: dict[str, tuple[str, list[dict]]] = {}
    for ref in [*fixed, {'project_id': project_id}]:
        source = ref.get('project_id') if isinstance(ref, dict) else None
        if not isinstance(source, str):
            continue
        if source not in sources:
            try:
                sources[source] = artifacts.personas_of(source, ctx.claims)
            except Exception:  # noqa: BLE001 - an unreadable source drops its personas only
                sources[source] = ('', [])  # pragma: no mutate  the name is never read: an unreadable source has no personas
        project_name, personas = sources[source]
        wanted = ref.get('persona_id')
        for persona in personas:
            pid = persona['persona_id']
            if (wanted is None or pid == wanted) and pid not in seen:
                seen.add(pid)
                panel.append((project_name, persona))
    return panel[:MAX_PANEL_PERSONAS]


def _consult(agent: dict, artifact_prompt: str, entry: tuple[str, dict]) -> dict | None:
    project_name, persona = entry
    try:
        text = llm.invoke(agent, 'persona', persona_prompt(project_name, persona), system_prompt=PANEL_SYSTEM_PROMPT,
                          max_tokens=PERSONA_MAX_TOKENS, step_name='agent_persona_review',
                          cache_prefix=artifact_prompt)
    except Exception as exc:  # noqa: BLE001 - one persona failing must not sink the panel
        logger.warning('Persona consultation failed', extra={'error_type': type(exc).__name__})
        return None
    return parse_verdict(text, persona)


def _artifact_prompt(ctx: NodeContext, target: str, text: str, panel: list[tuple[str, dict]]) -> str:
    """The prompt every persona reads first, the same bytes (the panel's prompt-cache prefix): the conductor's brief,
    then the artifact whole within what the persona model's window leaves (8.00.00: it was cut at 30,000 characters),
    a cut one followed by its note outside the fence. The budget leaves room for the longest persona part of the
    panel."""
    message = context_blocks.wrap('conductor_message', ctx.envelope, 3000)
    longest_persona = max(len(persona_prompt(name, persona)) for name, persona in panel)
    heading, label = f'{target.upper()}:\n', target.upper()
    budget = (llm.prompt_budget(ctx.agent, 'persona', max_tokens=PERSONA_MAX_TOKENS) - len(PANEL_SYSTEM_PROMPT)
              - longest_persona - len(message) - 2 * len(context_blocks.BLOCK_SEPARATOR)
              - context_blocks.document_room(label))
    block = context_blocks.document_block(label, heading, text, budget)
    return context_blocks.join_blocks(message, block) + context_blocks.BLOCK_SEPARATOR


def _consult_panel(agent: dict, artifact_prompt: str, panel: list[tuple[str, dict]]) -> list[dict | None]:
    """Every persona's verdict, in panel order. The first persona runs alone: its call writes the artifact to the prompt
    cache, which a call in flight at the same moment could not read yet; the rest then read it (about a tenth of the
    input price), ``PERSONA_CONCURRENCY`` at a time, each in a copy of this thread's context (its call reads the
    run's workspace picks and is counted to it)."""
    first = _consult(agent, artifact_prompt, panel[0])
    rest = ordered_map(lambda entry: _consult(agent, artifact_prompt, entry), panel[1:], PERSONA_CONCURRENCY)
    return [first, *rest]


def review(ctx: NodeContext) -> dict:
    target = ctx.param('target', 'prfaq')
    if target not in REVIEW_TARGETS:
        raise NodeFailure('persona_review target must be prfaq, prd or prototype')
    project_id = ctx.require_project()
    document_id = ctx.document(target)
    if not document_id:
        raise NodeFailure(f'there is no {target} to review yet')
    try:
        _, text = artifacts.load_text(project_id, document_id, ctx.claims)
    except artifacts.ArtifactUnavailable as exc:
        raise NodeFailure(str(exc)) from exc
    panel = _panel(ctx, project_id)
    if not panel:
        raise NodeFailure('no personas are available for the review')
    artifact_prompt = _artifact_prompt(ctx, target, text, panel)
    for _ in panel:  # reserve on this thread: the budget write is not thread-safe
        llm.reserve(ctx.agent, ctx.run_id)
    answers = _consult_panel(ctx.agent, artifact_prompt, panel)
    verdicts = [v for v in answers if v]
    if not verdicts:
        raise NodeFailure('no persona returned a usable verdict')
    agreed = agreement(verdicts)
    mean = sum(v['score'] for v in verdicts) / len(verdicts)
    blocking = sum(1 for v in verdicts if v['blocking'])
    summary = (f"{'Agreed' if agreed else 'Not agreed'} on the {document_label(target)}: mean {mean:.1f} from "
               f"{len(verdicts)} persona(s), {blocking} blocking")
    return done(ctx, summary, outcome='agreed' if agreed else 'not_agreed',
                artifacts={'project_id': project_id, 'document_id': document_id, 'document_type': target},
                updates={'last_verdicts': verdicts, 'last_review_target': target})


def execute(event: dict) -> dict:
    return runtime.run_step(event, review)


lambda_handler = runtime.step_lambda_handler(execute, 'Persona panel finished')
