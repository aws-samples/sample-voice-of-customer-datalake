"""What a persona's delete removes and marks beside its row (8.01.00, G117, TENETS.md D5).

api/projects.py ``delete_persona`` (a project's persona, or a company persona in the scope's reserved container,
shared/company_personas.py) calls this module twice:

1. ``delete_persona_objects``, BEFORE the persona's row goes: every version of each avatar object the persona's
   container owns (its owner stamp, shared/avatar.py ``AVATAR_OWNER_METADATA_KEY``; persona ids are not unique across
   projects, so an object stamped by another project is kept, and so is an unstamped one the row does not name, as
   the project's own delete keeps them; the image the row names is the container's even unstamped, as
   ``delete_superseded_avatars`` reads it), under the scope's avatar prefix, then the persona's saved revisions
   (shared/persona_history.py). Before 8.01.00 both were swept after the row, best effort: a failure was logged and the
   objects stayed for good (the raw bucket has no lifecycle expiration, and no row named them for a retry). Now any
   object the bucket refuses (a version's delete, or the HEAD that reads its owner: 403) stops the delete with a
   ``ServiceError`` before the row goes, so the route answers 500 and its retry finds the persona and deletes again.
   The persona's ``AUDIT#delete`` row (kind ``persona`` or ``company_persona``) records the delete, objects included.
2. ``mark_persona_threads``, after the row: a persona review files comment threads authored by the persona
   (shared/document_review.py, ``author`` ``{kind: persona, persona_id, name}``); each is marked
   ``author_deleted_at`` (shared/document_comments.py ``thread_view`` shows it), as the documents written from the
   persona gain a ``deleted_sources`` entry (shared/deleted_sources.py). The threads stay: they are the team's review
   history. A project persona's threads are in its own project's series; a company persona reviews any project of its
   scope that has no persona of its own (shared/document_review.py ``reviewers``), so its delete walks every series of
   the scope: the deployment's through its series registry (``COMMENT_SERIES_IDS``), a workspace's through its project
   registry (``WS#{ws}#PROJECT_IDS``) and each project's listed series; a project holding a persona of that id is
   skipped (the threads there are its own persona's). Best effort, as the documents' marks: a failure is logged and
   never undoes the delete. Load, a company persona's delete (admin only, rare): one Query of the scope's series
   registry (a workspace: one per 100 projects and one per project), one GetItem per project, one Query per thread
   page of each series, one conditional UpdateItem per thread marked.

Every key is built by shared/project_keys.py, every read and write in a workspace goes through the workspace layer
(shared/scoped_query.py ``iter_partition``, shared/ingest_tables.py ``scoped_calls``, shared/workspace_config.py
``get_scoped_item``).
"""
from __future__ import annotations

import os
from collections.abc import Callable, Iterator, Mapping
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.avatar import avatar_key_from_uri, persona_avatar_keys, read_avatar_owner
from shared.aws import is_conditional_check_failure
from shared.comment_series_delete import deployment_series_ids, workspace_series_ids
from shared.company_personas import is_company_container
from shared.document_comments import AUTHOR_PERSONA, COMMENT_SK_PREFIX
from shared.exceptions import ServiceError
from shared.ingest_tables import scoped_calls
from shared.logging import logger
from shared.persona_history import delete_revisions
from shared.project_keys import (
    DEPLOYMENT_SERIES_REGISTRY_PK,
    comments_pk,
    project_pk,
    project_registry_pk,
    series_registry_ids,
)
from shared.s3_versions import delete_every_version_of_keys
from shared.scoped_query import iter_partition
from shared.workspace_config import get_scoped_item
from shared.ws_repo import WorkspaceScope

__all__ = ['AUTHOR_DELETED_AT', 'OBJECTS_KEPT', 'delete_persona_objects', 'mark_persona_threads']

#: The mark a deleted persona's review thread carries: when its persona was deleted.
AUTHOR_DELETED_AT: Final = 'author_deleted_at'
#: The delete's answer when the bucket kept an object of the persona (the route's 500; its retry deletes again).
OBJECTS_KEPT: Final = 'Could not delete the persona\'s images. Please retry.'


# ── 1. The objects, before the row ──────────────────────────────────────────

def _named_avatar(table: Any, project_id: str, persona_id: str, bucket: str, *,
                  workspace: WorkspaceScope | None) -> str | None:
    """The avatar key the persona's row names (its ``avatar_url``, strongly consistent), the scope's own only."""
    item = get_scoped_item(table, {'pk': project_pk(project_id, workspace=workspace), 'sk': f'PERSONA#{persona_id}'},
                           workspace, ProjectionExpression='avatar_url', ConsistentRead=True)
    return avatar_key_from_uri(item.get('avatar_url'), bucket, workspace=workspace)


def _owned_keys(client: Any, bucket: str, project_id: str, persona_id: str, named: str | None, *,
                workspace: WorkspaceScope | None) -> list[str]:
    """Each of the persona's avatar keys (its folder and the legacy flat keys, shared/avatar.py
    ``persona_avatar_keys``) the container owns: stamped as ``project_id``, or the one the row names when it carries
    no stamp. A HEAD the bucket refused is a ``ServiceError``: an object nobody could read the owner of is never left
    silently."""
    owned: list[str] = []
    for key in persona_avatar_keys(client, bucket, persona_id, workspace=workspace):
        owner, refused = read_avatar_owner(client, bucket, key)
        if refused:
            logger.warning('A persona avatar could not be read (access denied); the persona is kept',
                           extra={'project_id': project_id})
            raise ServiceError(OBJECTS_KEPT)
        if owner == project_id or (owner is None and key == named):
            owned.append(key)
    return owned


def delete_persona_objects(table: Any, project_id: str, persona_id: str, *, s3: Callable[[], Any],
                           workspace: WorkspaceScope | None) -> int:
    """Every version of the persona's own avatar objects, then its saved revisions, before its row goes (step 1 of
    the module's docstring); the number of avatar keys deleted. A ``ServiceError`` when the bucket refused any of
    them: nothing of the row is touched, and a retry deletes again. ``s3`` gives the bucket's client (the caller's
    own, api/projects.py ``get_s3_client``), asked for only when there is a bucket: without ``RAW_DATA_BUCKET`` no
    object is read (a deployment always sets it), and the revisions still go."""
    bucket = os.environ.get('RAW_DATA_BUCKET', '')
    deleted = 0
    if bucket:
        client = s3()
        named = _named_avatar(table, project_id, persona_id, bucket, workspace=workspace)
        owned = _owned_keys(client, bucket, project_id, persona_id, named, workspace=workspace)
        if owned and delete_every_version_of_keys(client, bucket, owned):
            logger.warning('Some versions of a persona avatar could not be deleted; the persona is kept',
                           extra={'project_id': project_id, 'key_count': len(owned)})
            raise ServiceError(OBJECTS_KEPT)
        deleted = len(owned)
    delete_revisions(table, project_id, persona_id, workspace=workspace)
    return deleted


# ── 2. The threads, marked after the row ────────────────────────────────────

def _scope_series(table: Any, *, workspace: WorkspaceScope | None) -> Iterator[tuple[str, str]]:
    """``(project, series)`` of every commented series of the scope: the deployment's series registry, or the
    workspace's projects (its registry) and each one's listed series."""
    if workspace is None:
        for row in iter_partition(workspace, table, 'pk', DEPLOYMENT_SERIES_REGISTRY_PK, ConsistentRead=True,
                                  ProjectionExpression='sk'):
            ids = series_registry_ids(row.get('sk'))
            if ids is not None:
                yield ids
        return
    for row in iter_partition(workspace, table, 'pk', project_registry_pk(workspace=workspace), ConsistentRead=True,
                              ProjectionExpression='sk'):
        project = str(row.get('sk') or '')
        if project:
            for series_id in sorted(workspace_series_ids(table, project, workspace=workspace)):
                yield project, series_id


def _project_series(table: Any, project_id: str, *, workspace: WorkspaceScope | None) -> list[tuple[str, str]]:
    """``(project, series)`` of the project's own commented series."""
    found = (deployment_series_ids(table, project_id) if workspace is None
             else workspace_series_ids(table, project_id, workspace=workspace))
    return [(project_id, series_id) for series_id in sorted(found)]


def _holds_persona(table: Any, project_id: str, persona_id: str, *, workspace: WorkspaceScope | None) -> bool:
    """Whether the project holds a persona of this id (its own persona's threads are not the company persona's)."""
    key = {'pk': project_pk(project_id, workspace=workspace), 'sk': f'PERSONA#{persona_id}'}
    return bool(get_scoped_item(table, key, workspace, ProjectionExpression='pk'))


def _is_authors_thread(row: Mapping[str, Any], persona_id: str) -> bool:
    author = row.get('author')
    return (isinstance(author, Mapping) and author.get('kind') == AUTHOR_PERSONA
            and author.get('persona_id') == persona_id and AUTHOR_DELETED_AT not in row)


def _mark_series(table: Any, project_id: str, series_id: str, persona_id: str, deleted_at: str, *,
                 workspace: WorkspaceScope | None) -> int:
    """Mark the series' threads the persona authored (a thread deleted meanwhile, or marked already, is skipped)."""
    calls = scoped_calls(table, workspace)
    marked = 0
    rows = iter_partition(workspace, table, 'pk', comments_pk(project_id, series_id, workspace=workspace),
                          sort_prefix=COMMENT_SK_PREFIX, ConsistentRead=True)
    for row in rows:
        if not _is_authors_thread(row, persona_id):
            continue
        try:
            calls.update_item(Key={'pk': row['pk'], 'sk': row['sk']}, UpdateExpression='SET #mark = :at',
                              ConditionExpression='attribute_exists(sk) AND attribute_not_exists(#mark)',
                              ExpressionAttributeNames={'#mark': AUTHOR_DELETED_AT},
                              ExpressionAttributeValues={':at': deleted_at})
        except ClientError as error:
            if not is_conditional_check_failure(error):
                raise
        else:
            marked += 1
    return marked


def mark_persona_threads(table: Any, project_id: str, persona_id: str, *, deleted_at: str,
                         workspace: WorkspaceScope | None) -> int:
    """Mark the deleted persona's review threads (step 2 of the module's docstring); how many were marked. Best
    effort: a failure is logged (the count so far kept), never raised, since the delete it follows is done."""
    company = is_company_container(project_id)
    marked = 0
    try:
        series = (_scope_series(table, workspace=workspace) if company
                  else _project_series(table, project_id, workspace=workspace))
        holds: dict[str, bool] = {}  # one read per project, however many of its series are walked
        for project, series_id in series:
            if company and project not in holds:
                holds[project] = _holds_persona(table, project, persona_id, workspace=workspace)
            if company and holds[project]:
                continue
            marked += _mark_series(table, project, series_id, persona_id, deleted_at, workspace=workspace)
    except Exception as exc:  # noqa: BLE001 - best effort: the persona's delete has already happened
        logger.warning("Could not mark a deleted persona's review threads",
                       extra={'project_id': project_id, 'marked': marked, 'error_type': type(exc).__name__})
    return marked
