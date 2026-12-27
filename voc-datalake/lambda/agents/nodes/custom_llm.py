"""custom_llm — free instructions for any role; the answer is saved as a custom document.

Searches the public web by default (``agents.nodes.web``: per-step switch, per-run
cap). The searches are planned from the step's instructions and the feedback
statistics — never from the company context or memory blocks beside them.

The document is the AI's text, so since 8.01.00 the route files it only when the agent's person
(and the project's owner) work AI-driven (shared/ai_writing.py); that 403 fails the step in its own
words, as a PR/FAQ's or a PRD's does (``agents.nodes.documents``).
"""
from __future__ import annotations

from agents import context_blocks
from agents.nodes import web
from agents.nodes.base import NodeContext, NodeFailure, done
from agents.nodes.documents import post_writing
from shared.ai_writing import CUSTOM_DOC_TYPE

SYSTEM = ('You are a member of an autonomous product crew. Do exactly the task in the conductor '
          'message, using the context provided. Answer in Markdown. ' + context_blocks.DATA_NOTICE)
#: Added only when the step searched the web.
WEB_GUIDANCE = (' <web_results> are PUBLIC web search results, not customer feedback: cite the source '
                'URL of anything you use from them and attribute it to public web sources.')


def start(ctx: NodeContext) -> dict:
    project_id = ctx.project_id
    # Planned BEFORE any company block is built, from the step's own question
    # and the feedback statistics only (privacy guard).
    searched = web.step_web(ctx, ctx.node.instructions or ctx.aggregate_text(300), ctx.aggregate_text(800))
    prompt = context_blocks.join_blocks(
        context_blocks.company_context(),
        context_blocks.memories(ctx.claims, ctx.node.instructions or ctx.aggregate_text(800), project_id),
        context_blocks.wrap('reviews', ctx.aggregate_text(), 4000),
        searched.block,
        context_blocks.wrap('conductor_message', ctx.envelope, 8000),
    )
    system = SYSTEM + WEB_GUIDANCE if searched.block else SYSTEM
    answer = (ctx.ask(prompt, system_prompt=system, max_tokens=4000) or '').strip()
    if not answer:
        raise NodeFailure('the model returned nothing')
    if not project_id:
        return done(ctx, answer[:400], updates={'custom_outputs': {ctx.node.id: answer[:4000]}})
    payload = post_writing(ctx, project_id, f'/projects/{project_id}/documents', {
        'title': ctx.node.title[:120], 'content': answer, 'document_type': CUSTOM_DOC_TYPE,
    })
    document = payload.get('document') if isinstance(payload, dict) else None
    document_id = document.get('document_id') if isinstance(document, dict) else None
    if not isinstance(document_id, str):
        raise NodeFailure('the document could not be saved')
    return done(ctx, f'{ctx.node.title} saved as a document',
                artifacts={'project_id': project_id, 'document_id': document_id, 'document_type': CUSTOM_DOC_TYPE})
