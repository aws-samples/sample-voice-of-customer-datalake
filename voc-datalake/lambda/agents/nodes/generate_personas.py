"""generate_personas — new personas from the triggering reviews (existing job route).

Avatars follow the product default: on, unless the step's ``generate_avatars`` param is
``false``; a deployment with ``AVATARS_ENABLED=false`` (EU) skips them in the persona
generator itself. An agent run never removes personas: it sends
``keep_existing_personas``, so a project's personas (and any edit a person made to
them) are kept and the new ones are added beside them.

A rerun does not pile them up (8.00.00): the step's ``max_new`` (or ``count``) is the panel's target. When the project
already holds that many personas (not archived), the step reuses them, makes no model call and says so ("Reused N
persona(s)", tenet 2); with fewer it generates only the missing ones. The step's ``fresh_panel: true`` generates the
whole target as before.
"""
from __future__ import annotations

from agents import artifacts, principal
from agents.fields import dict_field, list_field
from agents.nodes.base import (
    DEFAULT_REVIEW_DAYS,
    NodeContext,
    NodeFailure,
    done,
    scope_selection,
    started_job,
)
from shared.logging import logger

DEFAULT_COUNT = 3
DEFAULT_DAYS = DEFAULT_REVIEW_DAYS


def _allowed(agent: dict) -> bool:
    personas = dict_field(agent, 'personas')
    return personas.get('allow_generate', True) is not False


def _target(ctx: NodeContext) -> int:
    # ``max_new`` is what the built-in workflow sets; ``count`` the older spelling.
    count = ctx.param('max_new', ctx.param('count', DEFAULT_COUNT))
    return count if isinstance(count, int) else DEFAULT_COUNT


def _existing_ids(ctx: NodeContext, project_id: str) -> list[str]:
    """The ids of the project's personas the agent can view and nobody archived; [] when they cannot be read (the
    step then generates the whole target, as before)."""
    try:
        personas = artifacts.personas_of(project_id, ctx.claims)[1]
    except principal.RouteError as exc:
        logger.warning('The project personas could not be read; generating the whole panel',
                       extra={'error_type': type(exc).__name__})
        return []
    return [str(p['persona_id']) for p in personas if p.get('archived') is not True]


def _merged(ctx: NodeContext, ids: list[str]) -> list[str]:
    known = list_field(ctx.context, 'persona_ids')
    return [*known, *[i for i in ids if i not in known]]


def start(ctx: NodeContext) -> dict:
    if not _allowed(ctx.agent):
        return done(ctx, 'Persona generation is off for this agent; skipped.')
    project_id = ctx.require_project()
    target = _target(ctx)
    existing = [] if ctx.param('fresh_panel') is True else _existing_ids(ctx, project_id)
    if existing and len(existing) >= target:
        return done(ctx, f'Reused {len(existing)} persona(s) already in the project; none generated.',
                    artifacts={'project_id': project_id, 'persona_ids': existing},
                    updates={'persona_ids': _merged(ctx, existing)})
    days = ctx.param('days', DEFAULT_DAYS)
    missing = target - len(existing)
    payload = ctx.projects('POST', f'/projects/{project_id}/personas/generate', body={
        **scope_selection(ctx.agent),
        'days': days if isinstance(days, int) else DEFAULT_DAYS,
        'persona_count': missing,
        'custom_instructions': ctx.envelope[:2000],
        'generate_avatars': ctx.param('generate_avatars', True) is not False,
        'keep_existing_personas': True,
    }, path_parameters={'project_id': project_id})
    summary = 'Persona generation started'
    if existing:
        summary += f' (reused {len(existing)} persona(s), generating {missing})'
    return started_job(ctx, payload, project_id, summary)


def finish(ctx: NodeContext, job: dict) -> dict:
    result = dict_field(job, 'result')
    ids = [persona_id for p in result.get('personas') or []
           if isinstance(p, dict) and isinstance(persona_id := p.get('persona_id'), str)]
    if not ids:
        raise NodeFailure('persona generation finished without personas')
    return done(ctx, f'{len(ids)} persona(s) generated',
                artifacts={'project_id': ctx.require_project(), 'persona_ids': ids},
                updates={'persona_ids': _merged(ctx, ids)})
