"""final_review — the reviewer (Opus) checks the run's outputs against a checklist.

Pass → the ``pass`` edge (handoff); fail → the ``fail`` edge, or ``needs_human``
when the workflow has none. The checklist is fixed plus the node's own
instructions; company objectives come in as the ``<company_context>`` block.
"""
from __future__ import annotations

from typing import Final

from agents import artifacts, context_blocks
from agents.conductor.planning import objections_text
from agents.nodes.base import NodeContext, NodeFailure, done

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


#: Characters of each artifact the reviewer reads, its heading included. The PRDs agents write run 17,000-23,000
#: characters (8.00.00: at 12,000 every one ended mid-sentence, and the review failed it as "truncated").
ARTIFACT_CHARS: Final = {'prfaq': 20000, 'prd': 24000, 'prototype': 12000}
#: Said after a clipped artifact (outside its DATA block: it is the platform's, not the document's).
CLIPPED_NOTE: Final = ('(The {label} above is clipped for this review: its first {shown:,} of {total:,} characters. It continues '
                'past that point: do not judge it truncated.)')


def _artifact_block(ctx: NodeContext, kind: str) -> str:
    document_id = ctx.document(kind)
    if not document_id:
        return ''
    try:
        _, text = artifacts.load_text(ctx.require_project(), document_id, ctx.claims)
    except artifacts.ArtifactUnavailable:
        return f'({kind} unavailable)'
    heading, limit = f'{kind.upper()}:\n', ARTIFACT_CHARS[kind]
    block = context_blocks.wrap('artifact', f'{heading}{text}', limit)
    if len(heading) + len(text) <= limit:
        return block
    return f'{block}\n{CLIPPED_NOTE.format(label=kind.upper(), shown=limit - len(heading), total=len(text))}'


def start(ctx: NodeContext) -> dict:
    project_id = ctx.require_project()
    last_verdicts = ctx.context.get('last_verdicts')
    verdicts = last_verdicts if isinstance(last_verdicts, list) else []
    checklist = '\n'.join(f'- {item}' for item in CHECKLIST)
    if ctx.node.instructions:
        checklist += f'\n- {ctx.node.instructions[:2000]}'
    prompt = context_blocks.join_blocks(
        context_blocks.company_context(),
        context_blocks.design_system(),
        # Company memories (the agent principal recalls company scope only).
        context_blocks.memories(ctx.claims, ctx.aggregate_text(800), project_id),
        context_blocks.wrap('reviews', ctx.aggregate_text(),
                            4000),  # pragma: no mutate  aggregate_text() is already clipped to 4000 in base.py
        _artifact_block(ctx, 'prfaq'),
        _artifact_block(ctx, 'prd'),
        _artifact_block(ctx, 'prototype'),
        context_blocks.wrap('artifact', 'Remaining persona objections:\n' + (objections_text(verdicts) or 'none'), 4000),
        f'Checklist:\n{checklist}',
        'Return the JSON object now.',
    )
    answer = ctx.ask_json(prompt, system_prompt=SYSTEM, max_tokens=1500)
    if not answer or not isinstance(answer.get('pass'), bool):
        raise NodeFailure('the final review was not valid JSON')
    passed = answer['pass']
    summary = str(answer.get('summary') or ('Passed' if passed else 'Failed'))[:400]
    return done(ctx, summary, outcome='pass' if passed else 'fail',
                artifacts={'project_id': project_id},
                updates={'final_review': {'pass': passed, 'summary': summary}})
