"""A document's lineage route (8.00.00, G138; docs/project-workspace.md → Lineage), on the projects API.

Included by ``api/projects_handler.py``; its project-access middleware has already gated the project in the path
(``shared.project_access.required_level``: a GET is view, so every person who may read the document may trace it):

- ``GET /projects/{id}/documents/{document_id}/lineage[?ids=a,b]`` — each sentence's ``[fb:<id>]`` citations, and
  each cited review resolved to its Silver row and its raw bucket keys (shared/document_lineage.py).

It acts in the request's scope, the one the middleware resolved (shared/project_request_scope.py ``held_scope``; the
deployment's until the flip, 3h-S12): the document is that scope's project's, the reviews that scope's feedback, and
the caller's category and source access is read against that workspace's configuration. The MCP tool
``documents_get`` with ``lineage: true`` reads this route as the token's minter.

IAM: none new. The projects API's role already reads voc-feedback and its indexes, and holds ``s3:ListBucket`` on the
raw bucket (its workspace-object statement, lib/utils/workspace-object-deletes.ts); the read lists keys only, and
reads no object.
"""
from __future__ import annotations

import os
from typing import Any

from aws_lambda_powertools.event_handler.api_gateway import Router

from shared import category_gate, document_lineage, document_series, persona_grounding
from shared.aws import get_s3_client
from shared.logging import tracer
from shared.project_request_scope import ProjectScope, held_scope
from shared.tables import configured_table, get_aggregates_table, get_feedback_table, get_projects_table

app = Router()


def _reader(scope: ProjectScope) -> persona_grounding.Reader:
    """The tables, and the caller's category scope in the request's ``scope`` (shared/persona_grounding_routes.py)."""
    return persona_grounding.Reader(
        projects_table=configured_table(get_projects_table(), 'Projects'),
        feedback_table=configured_table(get_feedback_table(), 'Feedback'),
        scope=category_gate.scope_for_event(app.current_event.raw_event, get_aggregates_table(), context=scope.context),
    )


def _lake() -> document_lineage.Lake:
    return document_lineage.Lake(s3=get_s3_client(), bucket=os.environ.get('RAW_DATA_BUCKET', ''))


@app.get("/projects/<project_id>/documents/<document_id>/lineage")
@tracer.capture_method
def document_lineage_read(project_id: str, document_id: str) -> dict[str, Any]:
    scope = held_scope(app.context)
    reader = _reader(scope)
    document = document_series.find_document(reader.projects_table, project_id, document_id,
                                             workspace=scope.workspace)
    query = app.current_event.query_string_parameters or {}
    return document_lineage.lineage(reader, _lake(), document, query.get('ids'), workspace=scope.workspace)
