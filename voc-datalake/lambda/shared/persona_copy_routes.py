"""Copying personas into and out of a project (docs/project-workspace.md → Company personas).

Included by ``api/projects_handler.py``; its project-access middleware has already gated the
project in the path (``shared.project_access.required_level``: copy-sources GET = view, copy and
promote POST = edit):

- ``POST /projects/{id}/personas/{persona_id}/promote`` — an admin copies a project persona into
  the company library (201 ``{success, persona}``);
- ``GET /projects/{id}/personas/copy-sources`` — the library, and the OTHER projects the caller
  owns or is a member of that have personas;
- ``POST /projects/{id}/personas/copy`` — copy personas in from the library or from one of those
  projects (201 ``{success, personas}``).

A source project the caller neither owns nor is a member of is a 404 like a missing one, also when
it is public and for an admin (by design: membership, not visibility, makes a source).

In a workspace (3h-S3c part 5, behind the projects seam) all three act in the request's scope: the library is that
workspace's own, the source projects are that workspace's projects the caller owns or is a member of, and a copy never
crosses a scope (``persona_copy.copy_personas`` refuses it); the promote is that workspace's admin's
(``company_personas_routes.require_library_admin``, the library's own gate), never the deployment's ``admins``.
"""
from __future__ import annotations

import json
import os
from collections.abc import Iterator
from decimal import Decimal
from typing import Final

from aws_lambda_powertools.event_handler import Response, content_types
from aws_lambda_powertools.event_handler.api_gateway import Router
from boto3.dynamodb.conditions import Key

from shared import company_personas_routes, persona_copy
from shared.api import decimal_default
from shared.aws import get_s3_client
from shared.company_personas import (
    COMPANY_PERSONAS_CONTAINER,
    company_persona_items,
    ensure_company_personas_meta,
    is_company_container,
    persona_summary,
)
from shared.dynamo_paging import iter_query
from shared.exceptions import NotFoundError, ValidationError
from shared.indexes import PROJECTS_BY_TYPE_INDEX
from shared.logging import tracer
from shared.persona_save import count_personas
from shared.project_access import Caller, project_members
from shared.project_gate import PROJECT_NOT_FOUND
from shared.project_keys import project_type_pk
from shared.project_writes import is_project_tombstone, is_verification_fixture, project_meta_key
from shared.request_body import json_object_body
from shared.workspace_config import get_scoped_item
from shared.ws_repo import WorkspaceScope

app = Router()

MAX_COPY_PERSONAS: Final = 20
MAX_PERSONA_ID_CHARS: Final = 200
MAX_COPY_SOURCE_PROJECTS: Final = 100


_table = company_personas_routes.projects_table


def _caller() -> Caller:
    return company_personas_routes.caller_of(app)


def _workspace() -> WorkspaceScope | None:
    """The request's workspace (None for the deployment's), as the projects API's middleware resolved it."""
    return company_personas_routes.request_scope().workspace


def _created_response(body: dict) -> Response:
    return Response(status_code=201, content_type=content_types.APPLICATION_JSON,
                    body=json.dumps(body, default=decimal_default))


def _signed(personas: list[dict]) -> list[dict]:
    return company_personas_routes.ops().sign_avatars(personas)


def _live_meta(project_id: str, *, workspace: WorkspaceScope | None) -> dict:
    """The project's META (the workspace's project when given), or a 404 when it is missing or being deleted."""
    item = get_scoped_item(_table(), project_meta_key(project_id, workspace=workspace), workspace, ConsistentRead=True)
    if not item or is_project_tombstone(item):
        raise NotFoundError(PROJECT_NOT_FOUND)
    return item


def _is_owner_or_member(meta: dict, caller: Caller) -> bool:
    subject = caller.subject
    return bool(subject) and (meta.get('owner_sub') == subject or subject in project_members(meta))


def _copy(*, source: str, scope: persona_copy.SourceScope, name: str, ids: list[str], target: str,
          workspace: WorkspaceScope | None) -> list[dict]:
    """The copy within one scope: the source and the target both in ``workspace`` (the deployment's when None). A
    copy from the company library carries only the reviews the copier may open (G29, ``as_reader_sees``)."""
    return persona_copy.copy_personas(
        _table(), get_s3_client(), os.environ.get('RAW_DATA_BUCKET', ''),
        source_container=source, source_scope=scope, source_project_name=name,
        persona_ids=ids, target_container=target, copied_by=_caller().subject,
        workspace=workspace, source_workspace=workspace, as_seen=_as_copier_sees if scope == 'company' else None,
    )


def _as_copier_sees(personas: list[dict]) -> list[dict]:
    """Library personas as this request's caller may see them (``company_personas_routes.as_reader_sees``)."""
    return company_personas_routes.as_reader_sees(personas, app.current_event.raw_event,
                                                  company_personas_routes.request_scope())


def promote(project_id: str, persona_id: str) -> list[dict]:
    """An admin's copy of one project persona into the request's scope's company library (a workspace's: its rows and
    its avatar under ``ws/{ws}/``, docs/multi-workspace.md, the project plan, 3d); the new rows. 403 before anything is
    read unless the caller is the library's admin acting for themselves (``require_library_admin``: the deployment's
    ``admins`` on its library, only the workspace's admin role on a workspace's, 3h-S3c part 5). The gate and the keys
    read the one scope, the request's."""
    company_personas_routes.require_library_admin()
    workspace = _workspace()
    meta = _live_meta(project_id, workspace=workspace)
    ensure_company_personas_meta(_table(), workspace=workspace)
    return _copy(source=project_id, scope='project', name=str(meta.get('name') or ''),
                 ids=[persona_id], target=COMPANY_PERSONAS_CONTAINER, workspace=workspace)


@app.post("/projects/<project_id>/personas/<persona_id>/promote")
@tracer.capture_method
def promote_persona(project_id: str, persona_id: str):
    """An admin copies one project persona into the company library (notes stay behind; ``promote`` checks the
    admin)."""
    copies = promote(project_id, persona_id)
    return _created_response({'success': True, 'persona': _signed(copies)[0]})


def _member_projects(caller: Caller, exclude: str) -> Iterator[dict]:
    """Live project METAs (index order) of the request's scope that ``caller`` owns or is a member of, except
    ``exclude`` (a workspace's own project list, ``WS#{ws}#TYPE#PROJECT``, in a workspace)."""
    for item in iter_query(_table(), {
        'IndexName': PROJECTS_BY_TYPE_INDEX,
        'KeyConditionExpression': Key('gsi1pk').eq(project_type_pk(workspace=_workspace())),
    }):
        project_id = item.get('project_id')
        if (
            isinstance(project_id, str) and project_id != exclude
            and not is_project_tombstone(item) and not is_verification_fixture(item)
            and _is_owner_or_member(item, caller)
        ):
            yield item


def _persona_count(item: dict) -> int:
    """The META's stored ``persona_count`` (kept by ``store_persona_count``); counted only when absent (legacy)."""
    stored = item.get('persona_count')
    if isinstance(stored, (int, Decimal)) and not isinstance(stored, bool):
        return int(stored)
    return count_personas(_table(), str(item['project_id']), workspace=_workspace())


def _source_projects(caller: Caller, exclude: str) -> list[dict]:
    """``[{project_id, name, persona_count}]`` with personas, by name, at most 100."""
    sources = []
    for item in _member_projects(caller, exclude):
        count = _persona_count(item)
        if count > 0:
            sources.append({'project_id': item['project_id'], 'name': str(item.get('name') or ''),
                            'persona_count': count})
    sources.sort(key=lambda source: (source['name'].casefold(), source['project_id']))
    return sources[:MAX_COPY_SOURCE_PROJECTS]


@app.get("/projects/<project_id>/personas/copy-sources")
@tracer.capture_method
def persona_copy_sources(project_id: str):
    company = [persona_summary(p) for p in _signed(company_persona_items(_table(), workspace=_workspace()))]
    return {'company': company, 'projects': _source_projects(_caller(), project_id)}


def _persona_ids(raw: object) -> list[str]:
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_COPY_PERSONAS:
        raise ValidationError(f'persona_ids must list between 1 and {MAX_COPY_PERSONAS} persona ids')
    ids = [value for value in raw if isinstance(value, str) and value.strip()
           and value == value.strip() and len(value) <= MAX_PERSONA_ID_CHARS]
    if len(ids) != len(raw) or len(set(ids)) != len(ids):
        raise ValidationError('persona_ids must be unique, non-empty persona ids')
    return ids


def _source_of(raw: object, target: str) -> tuple[persona_copy.SourceScope, str]:
    """``(scope, source project id)`` of the body's ``source`` ('' for the library); 400 when malformed."""
    if not isinstance(raw, dict) or raw.get('scope') not in ('company', 'project'):
        raise ValidationError("source.scope must be 'company' or 'project'")
    if raw['scope'] == 'company':
        return 'company', ''
    source_id = raw.get('project_id')
    if not isinstance(source_id, str) or not source_id.strip() or source_id != source_id.strip():
        raise ValidationError('source.project_id is required')
    if source_id == target:
        raise ValidationError('Choose another project to copy personas from')
    return 'project', source_id


def _source_project_name(source_id: str) -> str:
    """The source project's name; 404 unless the caller owns it or is a member (no existence leak)."""
    if is_company_container(source_id):
        raise NotFoundError(PROJECT_NOT_FOUND)
    meta = _live_meta(source_id, workspace=_workspace())
    if not _is_owner_or_member(meta, _caller()):
        raise NotFoundError(PROJECT_NOT_FOUND)
    return str(meta.get('name') or '')


@app.post("/projects/<project_id>/personas/copy")
@tracer.capture_method
def copy_personas_in(project_id: str):
    """Copy personas into this project from the library or another project of the caller's."""
    body = json_object_body(app)
    source_kind, source_id = _source_of(body.get('source'), project_id)
    ids = _persona_ids(body.get('persona_ids'))
    if source_kind == 'company':
        copies = _copy(source=COMPANY_PERSONAS_CONTAINER, scope='company', name='', ids=ids, target=project_id,
                       workspace=_workspace())
    else:
        name = _source_project_name(source_id)
        copies = _copy(source=source_id, scope='project', name=name, ids=ids, target=project_id,
                       workspace=_workspace())
    return _created_response({'success': True, 'personas': _signed(copies)})
