"""The scope's dated launches, for the morning brief's release watch (8.00.00, G231; docs/decisions-and-release-watch.md
-> Morning brief card).

A decision record (shared/decision_records.py: a ``DOC#{id}`` row of a project, ``document_type`` ``decision``) that
carries ``decision.launched_at`` is a launch the release watch compares around. The brief's org layer is shared by
every reader of its scope group, so only the decisions of a project every member of the scope may view are read:
a public project (shared/project_access.py ``project_visibility``; an unowned legacy project reads public), never a
private one, whose decision titles and dates are its members' only.

Reads, in the brief's scope (the deployment's, or one workspace's own partitions), all Query: its project registry
(``PROJECT_IDS``, ``WS#{ws}#PROJECT_IDS``: the live projects, shared/project_walk.py ``registry_page``), then per
project one projected, filtered Query of its ``DOC#`` rows (the decisions launched in the window), then, for a
project with one, one projected Query of its ``META`` (its visibility). At most ``MAX_PROJECTS`` projects, in registry
order: a scope with more is read up to the bound and says so in the log. Every name an expression declares is used in
it (DynamoDB refuses an unused one).
"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import date, timedelta
from typing import Any, Final

from shared.decision_records import DECISION_DOCUMENT_TYPE
from shared.ingest_tables import table_view
from shared.logging import logger
from shared.project_access import VISIBILITY_PUBLIC, project_visibility
from shared.project_keys import project_pk
from shared.project_walk import query_page, registry_page
from shared.ws_repo import WorkspaceScope

__all__ = ['MAX_PROJECTS', 'scope_launches']

#: The most projects one brief reads for launches (one or two Queries each).
MAX_PROJECTS: Final = 200
_DOC_PREFIX: Final = 'DOC#'
_DECISION_NAMES: Final = {'#sk': 'sk', '#type': 'document_type', '#title': 'title', '#decision': 'decision',
                          '#launched': 'launched_at', '#doc': 'document_id'}


def _live_projects(view: Any, workspace: WorkspaceScope | None) -> list[str]:
    projects: list[str] = []
    start: dict[str, Any] | None = None
    while len(projects) < MAX_PROJECTS:
        page = registry_page(view, workspace, start)
        projects.extend(page.live)
        if page.following is None:
            return projects[:MAX_PROJECTS]
        start = page.following
    logger.warning('More projects than the brief reads for launches', extra={'max_projects': MAX_PROJECTS})
    return projects[:MAX_PROJECTS]


def _launched(view: Any, partition: str, since: str, until: str) -> list[dict[str, Any]]:
    """The project's decisions launched from ``since`` to ``until``, each ``{id, label, day}``."""
    found: list[dict[str, Any]] = []
    start: dict[str, Any] | None = None
    while True:
        rows, start = query_page(
            view, partition, start, sort_condition='begins_with(#sk, :doc)',
            FilterExpression='#type = :decision AND #decision.#launched BETWEEN :since AND :until',
            ProjectionExpression='#sk, #doc, #title, #decision.#launched', ExpressionAttributeNames=_DECISION_NAMES,
            ExpressionAttributeValues={':doc': _DOC_PREFIX, ':decision': DECISION_DOCUMENT_TYPE, ':since': since,
                                       ':until': until})
        for row in rows:
            decision = row.get('decision')
            day = decision.get('launched_at') if isinstance(decision, Mapping) else None
            document_id = row.get('document_id') or str(row.get('sk', '')).removeprefix(_DOC_PREFIX)
            if isinstance(day, str) and document_id:
                found.append({'id': str(document_id), 'label': str(row.get('title') or document_id), 'day': day})
        if start is None:
            return found


def _public(view: Any, partition: str) -> bool:
    rows, _ = query_page(view, partition, None, sort_condition='#sk = :meta',
                         ProjectionExpression='#sk, #visibility',
                         ExpressionAttributeNames={'#sk': 'sk', '#visibility': 'visibility'},
                         ExpressionAttributeValues={':meta': 'META'})
    return bool(rows) and project_visibility(rows[0]) == VISIBILITY_PUBLIC


def scope_launches(projects_table: Any, *, workspace: WorkspaceScope | None, today: date,
                   days: int) -> list[dict[str, Any]]:
    """The launches of the scope's public projects' decisions in the last ``days`` days (``ctx.extra['launches']``,
    shared/release_watch.py ``_launches``), oldest project first; none without a projects table."""
    if projects_table is None:
        return []
    view = table_view(workspace, projects_table)
    since, until = (today - timedelta(days=days - 1)).isoformat(), today.isoformat()
    launches: list[dict[str, Any]] = []
    for project_id in _live_projects(view, workspace):
        partition = project_pk(project_id, workspace=workspace)
        found = _launched(view, partition, since, until)
        if found and _public(view, partition):
            launches.extend(found)
    return launches
