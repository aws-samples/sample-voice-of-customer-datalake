"""
Persona Generator Job Lambda Handler

Generates UX research personas from customer feedback using multi-step LLM chain.
"""

# Import from api/projects.py - the business logic stays there
from api.projects import generate_personas
from shared.invocation_cost import instrumented_handler
from shared.jobs import JobContext, every_work, job_handler
from shared.logging import logger
from shared.persona_knowledge import persona_grounding


# All of the generation's work is per workspace (3h-S8, part 5): the feedback, the project's personas (read, replaced,
# saved and counted) and its grounding are the job's scope's; a workspace's personas get no avatar until 3h-S6 and its
# generation never reads the feedback boards (api/projects.py ``generate_personas``).
@job_handler(error_message='Persona generation failed', per_workspace=every_work)
def handle_job(ctx: JobContext, project_id: str, _job_id: str, filters: dict) -> dict:
    """Handle async persona generation job.

    Args:
        ctx: Job context for progress updates (``ctx.workspace``: the job's scope, None the deployment's; every read
            and write of the generation is that scope's)
        project_id: Project ID
        _job_id: Job ID (unused; part of the job_handler callback signature)
        filters: Generation filters (sources, categories, sentiments, days, persona_count, custom_instructions)

    Returns:
        Result dict with generated personas
    """
    def progress_callback(progress: int, step: str):
        ctx.update_progress(progress, step)

    # Company knowledge (SHARED policy, product/customer memories only) — a
    # persona is a project record other members read.
    workspace = ctx.workspace
    return generate_personas(project_id, filters, progress_callback=progress_callback,
                             knowledge=persona_grounding(filters, workspace=workspace), workspace=workspace)
@instrumented_handler
def lambda_handler(event: dict, context) -> dict:
    """Lambda entry point."""
    logger.info(f"Persona generator invoked with event keys: {list(event.keys())}")
    return handle_job(event, context)
