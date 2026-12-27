"""The company persona library API, ``/company-personas`` (docs/project-workspace.md → Company personas).

Included by ``api/projects_handler.py`` and served by the projects Lambda. Every signed-in user
reads the library; every write is a non-delegated admin's (the library is shared). The writes run the
SAME code the project persona routes run, on the reserved container
(``shared.company_personas.COMPANY_PERSONAS_CONTAINER``): the handler hands those functions in
through ``configure`` (``PersonaOps``), because an API bundle ships only the handler, ``projects.py``
and ``shared/`` — this module cannot import them.

Generation is always ADDITIVE here: replace mode would wipe the library.

In a workspace (3h-S3c, behind the projects seam) the library is that workspace's own
(``WS#{ws}#PROJECT#company_personas``): every member reads it, and every write is that workspace's admin's
(``project_access.admin_bypass``, never the deployment's ``admins`` group, never a delegated credential), as the board's
admin is; on the deployment's library the deployment's ``admins`` as before. Its avatars are the workspace's own
(3h-S6: the regenerate runs in the request's scope, its image under ``ws/{ws}/avatars/``).

The read shows every persona to every reader (an archetype is the library's), but never a review a reader may not
open (8.00.00, G29): for a reader whose category or source access is limited, each persona's review ids are held to
those their access admits in the request's scope (``persona_grounding.visible_ids``, one read per distinct id), a quote
from a review they may not open is left out, and the corpus (``input_feedback_ids``) is not sent. Nothing is read when
no persona names a review, nor for a reader who sees every category (an admin acting for themselves).
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from aws_lambda_powertools.event_handler import Response
from aws_lambda_powertools.event_handler.api_gateway import Router

from shared import category_gate, persona_grounding, project_access
from shared.company_personas import (
    COMPANY_PERSONAS_CONTAINER,
    company_persona_items,
    ensure_company_personas_meta,
    names_evidence,
    shown_evidence_ids,
    without_copier,
    without_hidden_evidence,
)
from shared.document_review_routes import CALLER_CONTEXT_KEY
from shared.exceptions import AuthorizationError, ConfigurationError
from shared.logging import tracer
from shared.project_access import Caller
from shared.project_gate import acts_as_admin, require_admin_caller
from shared.project_request_scope import ProjectScope, held_scope
from shared.request_body import json_object_body
from shared.tables import configured_table, get_aggregates_table, get_feedback_table, get_projects_table

app = Router()

CONTAINER = COMPANY_PERSONAS_CONTAINER


@dataclass(frozen=True)
class PersonaOps:
    """The project persona functions the library reuses, bound by ``projects_handler``.

    Each takes the container id where a project route takes its project id.
    """

    start_generation: Callable[[str, dict], dict]
    start_import: Callable[[str, dict], dict]
    start_avatar: Callable[[str, str], Response]
    job_list: Callable[[str], dict]
    job_status: Callable[[str, str], dict]
    update_persona: Callable[[str, str, dict], dict]
    delete_persona: Callable[[str, str], dict]
    add_note: Callable[[str, str, dict], dict]
    require_persona: Callable[[str, str], None]
    sign_avatars: Callable[[list[dict]], list[dict]]


_bound: list[PersonaOps] = []


def configure(ops: PersonaOps) -> None:
    """Bind the handler's persona functions (once, at import of the handler)."""
    _bound[:] = [ops]


def ops() -> PersonaOps:
    if not _bound:
        raise ConfigurationError('Company persona routes are not configured')
    return _bound[0]


def projects_table() -> Any:
    return configured_table(get_projects_table(), 'Projects')


def caller_of(router: Router) -> Caller:
    """The caller the handler's middleware put in ``router``'s context; 403 when there is none."""
    caller = router.context.get(CALLER_CONTEXT_KEY)
    if not isinstance(caller, Caller):
        raise AuthorizationError('Caller identity could not be determined')
    return caller


def request_caller() -> Caller:
    return caller_of(app)


def request_scope() -> ProjectScope:
    """The request's scope as the projects API's middleware resolved it (the deployment's, or a workspace's)."""
    return held_scope(app.context)


def require_library_admin() -> None:
    """403 unless the library's admin acting for themselves (never a delegated credential or an agent): the
    deployment's ``admins`` on its library, only the workspace's admin role on a workspace's (a two-path gate, pinned by
    test_route_admin_gates.py)."""
    if request_scope().workspace is None:
        require_admin_caller(request_caller())
    else:
        _require_workspace_library_admin()


def _require_workspace_library_admin() -> None:
    """403 unless the caller is the request's workspace's admin, acting for themselves (``admin_bypass``, which audits
    a platform admin's elevation; a delegated credential is never one)."""
    if request_caller().delegated or not project_access.admin_bypass(request_caller(), request_scope().membership):
        raise AuthorizationError('Admin access required')


def _shows_admin(caller: Caller) -> bool:
    """Whether a read shows ``caller`` the library admin's view (``can_edit``, the jobs' starter and errors): what
    ``require_library_admin`` would let through, without auditing a platform admin's elevation on a read."""
    scope = request_scope()
    if scope.workspace is None:
        return acts_as_admin(caller)
    return not caller.delegated and project_access.shows_admin_bypass(caller, scope.membership)


def _writable_library() -> None:
    """The container's META exists in the request's scope before any write or job (persona-save checks it)."""
    ensure_company_personas_meta(projects_table(), workspace=request_scope().workspace)


def _is_storage_key(field: str) -> bool:
    """The table key and index key attributes (``pk``, ``sk``, ``gsi*``): never returned by the library read."""
    return field in ('pk', 'sk') or field.startswith('gsi')


def public_persona(persona: dict, *, admin: bool) -> dict:
    """A library persona as the API returns it: no storage keys; who copied it only for admins."""
    shown = {key: value for key, value in persona.items() if not _is_storage_key(key)}
    provenance = shown.get('copied_from')
    if not admin and isinstance(provenance, dict):
        shown['copied_from'] = without_copier(provenance)
    return shown


def as_reader_sees(personas: list[dict], event: Mapping[str, Any], scope: ProjectScope) -> list[dict]:
    """``personas`` with only the reviews the caller of ``event`` may open in ``scope`` (see the module docstring):
    the library's read, and a copy of library personas into a project (shared/persona_copy_routes.py)."""
    if not any(names_evidence(persona) for persona in personas):
        return personas
    reader = persona_grounding.Reader(
        projects_table=projects_table(),
        feedback_table=configured_table(get_feedback_table(), 'Feedback'),
        scope=category_gate.scope_for_event(event, get_aggregates_table(), context=scope.context),
    )
    if reader.scope.all:
        return personas
    named = sorted({one for persona in personas for one in shown_evidence_ids(persona)})
    visible = set(persona_grounding.visible_ids(reader, named, workspace=scope.workspace))
    return [without_hidden_evidence(persona, visible) for persona in personas]


@app.get("/company-personas")
@tracer.capture_method
def list_company_personas():
    """``{personas, can_edit}``, newest first: every signed-in user reads the library, each persona's reviews held
    to those they may open (``as_reader_sees``)."""
    admin = _shows_admin(request_caller())
    scope = request_scope()
    stored = company_persona_items(projects_table(), workspace=scope.workspace)
    personas = ops().sign_avatars(as_reader_sees(stored, app.current_event.raw_event, scope))
    return {'personas': [public_persona(persona, admin=admin) for persona in personas], 'can_edit': admin}


@app.post("/company-personas/generate")
@tracer.capture_method
def generate_company_personas():
    require_library_admin()
    body = json_object_body(app)
    _writable_library()
    return ops().start_generation(CONTAINER, {**body, 'keep_existing_personas': True})


@app.post("/company-personas/import")
@tracer.capture_method
def import_company_persona():
    require_library_admin()
    body = json_object_body(app)
    _writable_library()
    return ops().start_import(CONTAINER, body)


#: Job fields a non-admin reader of the library's jobs list never gets (the starter's sub, raw errors, results).
ADMIN_ONLY_JOB_FIELDS = frozenset({'error', 'result', 'initiated_by'})


@app.get("/company-personas/jobs")
@tracer.capture_method
def list_company_persona_jobs():
    """Every reader sees job progress; only admins (who start the jobs) see who started one and why it failed."""
    caller = request_caller()
    listing = ops().job_list(CONTAINER)
    if _shows_admin(caller):
        return listing
    jobs = [{key: value for key, value in job.items() if key not in ADMIN_ONLY_JOB_FIELDS}
            for job in listing.get('jobs', [])]
    return {**listing, 'jobs': jobs}


@app.get("/company-personas/jobs/<job_id>")
@tracer.capture_method
def get_company_persona_job(job_id: str):
    require_library_admin()
    return ops().job_status(CONTAINER, job_id)


@app.put("/company-personas/<persona_id>")
@tracer.capture_method
def update_company_persona(persona_id: str):
    require_library_admin()
    body = json_object_body(app)
    ops().require_persona(CONTAINER, persona_id)
    return ops().update_persona(CONTAINER, persona_id, body)


@app.delete("/company-personas/<persona_id>")
@tracer.capture_method
def delete_company_persona(persona_id: str):
    """Hard delete, like a project persona; its avatar objects go with it."""
    require_library_admin()
    ops().require_persona(CONTAINER, persona_id)
    _writable_library()
    return ops().delete_persona(CONTAINER, persona_id)


@app.post("/company-personas/<persona_id>/notes")
@tracer.capture_method
def add_company_persona_note(persona_id: str):
    require_library_admin()
    body = json_object_body(app)
    ops().require_persona(CONTAINER, persona_id)
    return ops().add_note(CONTAINER, persona_id, body)


@app.post("/company-personas/<persona_id>/regenerate-avatar")
@tracer.capture_method
def regenerate_company_persona_avatar(persona_id: str):
    """202 + an assist job; poll ``GET /company-personas/jobs/{job_id}``."""
    require_library_admin()
    ops().require_persona(CONTAINER, persona_id)
    _writable_library()
    return ops().start_avatar(CONTAINER, persona_id)
