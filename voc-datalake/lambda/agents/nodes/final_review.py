"""final_review — the reviewer (Opus) checks the run's outputs against a checklist.

Pass → the ``pass`` edge (handoff); fail → the ``fail`` edge, or ``needs_human``
when the workflow has none. The checklist is fixed plus the node's own
instructions; company objectives come in as the ``<company_context>`` block.
"""
from __future__ import annotations

from typing import Final

from agents import artifacts, context_blocks, llm
from agents.conductor.planning import objections_text
from agents.nodes.base import NodeContext, NodeFailure, done
from shared.prompt_budget import document_shares
from shared.workflow_schema import REVIEW_TARGETS as REVIEWED  # the artifacts the reviewer reads, in prompt order

CHECKLIST = (
    'The PR/FAQ addresses the aggregated customer problems and cites evidence.',
    'The personas agreed (or their remaining objections are minor and non-blocking).',
    'The prototype implements the PR/FAQ\u2019s core customer experience.',
    'The prototype follows the company design system (tokens and guidelines), when one is provided.',
    'The work serves at least one company objective and contradicts none.',
    'No customer personal data or raw review quotes from restricted categories are exposed.',
)
SYSTEM = (
    'You are the final reviewer of an autonomous product crew. Judge the outputs strictly against '
    'the checklist. Answer with ONE JSON object: {"pass": bool, "summary": str, "checklist": '
    '[{"item": str, "ok": bool, "note": str}]}. ' + context_blocks.DATA_NOTICE
)


#: The reviewer's answer, in tokens (its thinking headroom is added by agents/llm.py).
ANSWER_TOKENS: Final = 1500


def _artifact_texts(ctx: NodeContext) -> dict[str, str | None]:
    """Each reviewed artifact the run has: its whole text, or None when it cannot be read."""
    texts: dict[str, str | None] = {}
    for kind in REVIEWED:
        document_id = ctx.document(kind)
        if not document_id:
            continue
        try:
            texts[kind] = artifacts.load_text(ctx.require_project(), document_id, ctx.claims)[1]
        except artifacts.ArtifactUnavailable:
            texts[kind] = None
    return texts


def _artifact_blocks(texts: dict[str, str | None], budget: int) -> dict[str, str]:
    """Each artifact's block (8.00.00): whole within ``budget``, shared fairly only when they pass it together, a cut
    one followed by its note outside the fence (agents/context_blocks.py ``document_block``)."""
    readable = {kind: text for kind, text in texts.items() if text is not None}
    headings = {kind: f'{kind.upper()}:\n' for kind in readable}
    blocks = {kind: f'({kind} unavailable)' for kind, text in texts.items() if text is None}
    room = (sum(context_blocks.document_room(kind.upper()) for kind in readable)
            + sum(len(placeholder) + len(context_blocks.BLOCK_SEPARATOR) for placeholder in blocks.values()))
    shares = document_shares([context_blocks.fenced_length(headings[k], t) for k, t in readable.items()],
                             budget - room)
    for (kind, text), share in zip(readable.items(), shares, strict=True):
        blocks[kind] = context_blocks.document_block(kind.upper(), headings[kind], text, share)
    return blocks


def start(ctx: NodeContext) -> dict:
    project_id = ctx.require_project()
    last_verdicts = ctx.context.get('last_verdicts')
    verdicts = last_verdicts if isinstance(last_verdicts, list) else []
    checklist = '\n'.join(f'- {item}' for item in CHECKLIST)
    if ctx.node.instructions:
        checklist += f'\n- {ctx.node.instructions[:2000]}'
    before = (
        context_blocks.company_context(),
        context_blocks.design_system(),
        # Company memories (the agent principal recalls company scope only).
        context_blocks.memories(ctx.claims, ctx.aggregate_text(800), project_id),
        context_blocks.wrap('reviews', ctx.aggregate_text(),
                            4000),  # pragma: no mutate  aggregate_text() is already clipped to 4000 in base.py
    )
    after = (
        context_blocks.wrap('artifact', 'Remaining persona objections:\n' + (objections_text(verdicts) or 'none'), 4000),
        f'Checklist:\n{checklist}',
        'Return the JSON object now.',
    )
    # (8.00.00) The artifacts come whole, within what the model's window leaves beside the other blocks: they were
    # cut at 20,000 / 12,000 (then 24,000) / 12,000 characters, and a cut PRD was failed as "truncated mid-sentence".
    budget = llm.prompt_budget(ctx.agent, ctx.node.role, max_tokens=ANSWER_TOKENS)
    others = len(context_blocks.join_blocks(*before, *after)) + len(context_blocks.BLOCK_SEPARATOR)
    blocks = _artifact_blocks(_artifact_texts(ctx), budget - others)
    prompt = context_blocks.join_blocks(*before, *(blocks.get(kind, '') for kind in REVIEWED), *after)
    answer = ctx.ask_json(prompt, system_prompt=SYSTEM, max_tokens=ANSWER_TOKENS)
    if not answer or not isinstance(answer.get('pass'), bool):
        raise NodeFailure('the final review was not valid JSON')
    passed = answer['pass']
    summary = str(answer.get('summary') or ('Passed' if passed else 'Failed'))[:400]
    return done(ctx, summary, outcome='pass' if passed else 'fail',
                artifacts={'project_id': project_id},
                updates={'final_review': {'pass': passed, 'summary': summary}})
