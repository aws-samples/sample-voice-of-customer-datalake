"""The company persona library: a reserved persona container (docs/project-workspace.md → Company personas).

Company personas reuse the project persona machinery (generation, import, avatars, job rows,
counts) under ONE reserved container id, ``COMPANY_PERSONAS_CONTAINER``, in each scope: the
deployment's personas are ``PROJECT#company_personas`` / ``PERSONA#{id}`` rows, a workspace's
``WS#{ws}#PROJECT#company_personas`` (behind the projects seam since 3h-S3c part 4,
shared/project_keys.py); jobs live in voc-jobs under the same partition, and avatar objects (under
``avatars/``, a workspace's under ``ws/{ws}/avatars/``) are stamped with the container as their
owner.

The container is NOT a project. Its META row has no ``gsi1pk``, so no project list ever shows
it, and the projects API refuses the id on every ``/projects/{id}/...`` route, for admins too
(``projects_handler._project_access_for``). It is reached only through ``/company-personas``
(``shared.company_personas_routes``), where every write is the library's admin's: the
deployment's ``admins`` on its library, only the workspace's admin role on a workspace's
(``require_library_admin``).
"""
from __future__ import annotations

from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.project_access import VISIBILITY_PRIVATE
from shared.project_tables import iter_project_rows
from shared.project_writes import project_meta_key
from shared.timestamps import now_iso
from shared.ws_repo import WorkspaceScope

COMPANY_PERSONAS_CONTAINER: Final = 'company_personas'
CONTAINER_KIND: Final = 'company_personas'
CONTAINER_NAME: Final = 'Company personas'
#: Never a Cognito sub (a UUID) and synthetic-looking, so it can never match a caller.
CONTAINER_OWNER: Final = 'system:company'


def is_company_container(project_id: object) -> bool:
    """True for the reserved container id (refused wherever a project id is expected)."""
    return project_id == COMPANY_PERSONAS_CONTAINER


def ensure_company_personas_meta(table: Any, *, workspace: WorkspaceScope | None) -> None:
    """Create the container's META row on the first company write; a no-op afterwards.

    Conditional (``attribute_not_exists``), so two first writes racing each other both
    succeed and the row is written once. The persona-save writable check and
    ``store_persona_count`` need the row to exist. ``workspace``: the workspace's own
    library (None, the deployment's; a workspace's own in a workspace, 3h-S3c part 4).
    """
    now = now_iso()
    try:
        table_view(workspace, table).put_item(
            {
                **project_meta_key(COMPANY_PERSONAS_CONTAINER, workspace=workspace),
                'project_id': COMPANY_PERSONAS_CONTAINER,
                'kind': CONTAINER_KIND,
                'name': CONTAINER_NAME,
                'visibility': VISIBILITY_PRIVATE,
                'owner_sub': CONTAINER_OWNER,
                'persona_count': 0,
                'created_at': now,
                'updated_at': now,
            },
            ConditionExpression='attribute_not_exists(pk)',
        )
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        return
    logger.info('[COMPANY_PERSONAS] Created the company persona library container')


def _created_at(item: dict) -> str:
    return str(item.get('created_at') or '')


def company_persona_items(table: Any, *, workspace: WorkspaceScope | None) -> list[dict]:
    """Every company persona row, newest ``created_at`` first (the workspace's library when given)."""
    rows = list(iter_project_rows(table, COMPANY_PERSONAS_CONTAINER, workspace=workspace, sort_prefix='PERSONA#'))
    return sorted(rows, key=_created_at, reverse=True)


def without_copier(provenance: dict) -> dict:
    """``copied_from`` without ``copied_by`` (a user id), for readers other than admins."""
    return {key: value for key, value in provenance.items() if key != 'copied_by'}


def persona_summary(persona: dict) -> dict:
    """``{persona_id, name, tagline, avatar_url, copied_from?}`` of an (already signed) persona."""
    summary = {
        'persona_id': persona.get('persona_id'),
        'name': persona.get('name') or '',
        'tagline': persona.get('tagline') or '',
        'avatar_url': persona.get('avatar_url') or None,
    }
    if isinstance(persona.get('copied_from'), dict):
        summary['copied_from'] = without_copier(persona['copied_from'])
    return summary
