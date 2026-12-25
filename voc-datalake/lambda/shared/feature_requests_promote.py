"""Promote a feature request into a project (``POST /feature-requests/{id}/promote``, admin).

Every distinct supporter email and every +1's contact email (``contact_email``; a request's own
contact is not read) becomes a person (origin ``feature_request``; an existing person is reused). External contacts are skipped
when the engagement settings turn external people off, and reported. They all join
the list ``Requests: {title}`` (kind ``requesters``, created once, then reused through
the request's ``list_id``), which is linked to the project. The request records
``project_id`` / ``list_id`` and, on a board with a ``planned`` status, moves to it when it was
in the board's first status or ``under_review``.

Every row is the board's scope's (8.00.00, ``workspace``): a workspace's board request promotes into that workspace's
people and list, linked to that workspace's project (shared/participants_lists.py ``link_while_project_stands``, read
again by shared/engagement_identity.py ``project_stands``); the deployment's, as before, when None. Nothing here reads
or writes another scope.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Final

from shared.engagement_identity import project_stands
from shared.exceptions import NotFoundError
from shared.feature_board_fields import status_keys
from shared.feature_requests_store import supports_of, update_request
from shared.logging import logger
from shared.participants_lists import (
    MAX_LIST_NAME,
    add_member,
    create_list,
    get_list,
    link_while_project_stands,
    list_view,
)
from shared.participants_store import REASON_INVALID_EMAIL, upsert_person
from shared.project_gate import PROJECT_NOT_FOUND
from shared.ws_repo import WorkspaceScope

LIST_NAME_PREFIX: Final = 'Requests: '
PLANNED: Final = 'planned'
UNDER_REVIEW: Final = 'under_review'


def promoted_emails(supports: Sequence[Mapping[str, Any]]) -> list[tuple[str, str]]:
    """``(email, name)`` for every distinct supporter and contact address, in support order."""
    found: dict[str, str] = {}
    for row in supports:
        for field, name in (('email', row.get('name')), ('contact_email', '')):
            value = row.get(field)
            if isinstance(value, str) and value and value.lower() not in found:
                found[value.lower()] = name if isinstance(name, str) else ''
    return list(found.items())


def _requests_list(participants: Any, request: Mapping[str, Any], created_by: str, *,
                   workspace: WorkspaceScope | None) -> dict[str, Any]:
    existing = get_list(participants, str(request['list_id']), workspace=workspace) if request.get('list_id') else None
    if existing is not None:
        return existing
    name = f'{LIST_NAME_PREFIX}{request.get("title", "")}'[:MAX_LIST_NAME]
    return create_list(participants, {'name': name, 'gsi1sk': name.lower(), 'kind': 'requesters',
                                      'description': ''}, created_by,
                       workspace=workspace, feature_request_id=request['request_id'])


def _moves_to_planned(board: Mapping[str, Any], status: object) -> bool:
    keys = status_keys(board)
    return PLANNED in keys and status in {keys[0], UNDER_REVIEW} and status != PLANNED


def _add_supporters(requests_table: Any, participants: Any, request_id: str, list_id: str,
                    settings: Mapping[str, Any], created_by: str, *,
                    workspace: WorkspaceScope | None) -> tuple[int, list[dict[str, str]]]:
    """``(added, skipped)``: every supporter and contact made a person of the scope and a member of its list."""
    added = 0
    skipped: list[dict[str, str]] = []
    for email, name in promoted_emails(supports_of(requests_table, request_id, workspace=workspace)):
        try:
            person_id, _ = upsert_person(participants, settings, {'email': email, 'name': name},
                                         origin='feature_request', created_by=created_by, workspace=workspace)
        except ValueError as exc:
            skipped.append({'email': email, 'reason': str(exc) or REASON_INVALID_EMAIL})
            continue
        try:
            added += int(add_member(participants, list_id, person_id, created_by, workspace=workspace))
        except NotFoundError:
            # Erased between the upsert and the add (the add checks the person's row): not added, the rest go on.
            logger.info('A supporter erased meanwhile was not added', extra={'request_id': request_id})
    return added, skipped


def promote(requests_table: Any, participants: Any, request: Mapping[str, Any], board: Mapping[str, Any],
            project_id: str, settings: Mapping[str, Any], created_by: str, *,
            workspace: WorkspaceScope | None) -> dict[str, Any]:
    """Run the promotion in the board's scope ``workspace`` (see the module docstring); the route's answer body."""
    request_id = str(request['request_id'])
    the_list = _requests_list(participants, request, created_by, workspace=workspace)
    list_id = str(the_list['list_id'])
    added, skipped = _add_supporters(requests_table, participants, request_id, list_id, settings, created_by,
                                     workspace=workspace)
    # Read again after the put (7.558.00): a delete begun since the route's gate takes no link it did not read. Taken
    # back, the requesters' list and its members stay (people, as after any promote), linked to no project.
    if not link_while_project_stands(participants, project_id, [('LIST', list_id)], created_by,
                                     stands=lambda: project_stands(project_id, workspace=workspace),
                                     workspace=workspace):
        raise NotFoundError(PROJECT_NOT_FOUND)
    changes: dict[str, Any] = {'project_id': project_id, 'list_id': list_id}
    if _moves_to_planned(board, request.get('status')):
        changes['status'] = PLANNED
    updated = update_request(requests_table, request_id, changes, workspace=workspace)
    logger.info('Feature request promoted', extra={'request_id': request_id, 'project_id': project_id,
                                                   'added': added, 'skipped': len(skipped)})
    refreshed = get_list(participants, list_id, workspace=workspace) or the_list
    return {'request': updated, 'list': list_view(refreshed), 'added': added, 'skipped': skipped}

