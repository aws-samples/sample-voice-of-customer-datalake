"""Participant lists, memberships and project links in voc-participants.

A membership is two rows: ``LIST#{list}`` / ``MEMBER#{person}`` (the list's side)
and its mirror ``PERSON#{person}`` / ``LIST#{list}`` (the person's side), and the
list META's ``member_count`` moves with the first one (conditional, so a repeat add
or remove never counts twice). The person META's ``list_ids`` set moves with it too,
so a page of up to 500 people shows their lists from the one read that fetched them
(no Query per person). A project link is ``PROJECT#{project}`` /
``LIST#{list}`` or ``PERSON#{person}``; the linked list / person keeps the project in
its ``project_ids`` set, so deleting a list or erasing a person can find its links, and a project's delete
removes them all (``delete_project_links``, since 7.558.00). A link route puts each link in one transaction with a
check that its project stands (``link_while_project_stands``, since 8.01.00), so none outlives its project.

Its scope works as shared/participants_store.py's docstring says: a required keyword-only ``workspace``, and with
``workspace=None`` each request is the one sent before. In a workspace every key is the workspace's (shared/participants_keys.py: a project link in ``WS#{ws}#PROJECT#{project}``,
so a project's links are its workspace's), every call goes through the workspace layer
(shared/participants_tables.py), a new list is listed first in the workspace's index (``WS#{ws}#PARTICIPANTS``), where
it stays after the list is deleted (the hard delete sweeps it).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import CONDITION_FAILED, TRANSACTION_CONFLICT, cancellation_codes
from shared.engagement_common import (
    conditional_write,
    new_id,
    now_iso,
    optional_text,
    public_fields,
    required_text,
    update_existing,
)
from shared.exceptions import NotFoundError, ValidationError
from shared.indexes import PARTICIPANTS_LISTING_INDEX
from shared.ingest_tables import scoped_calls
from shared.logging import logger
from shared.participants_keys import (
    LIST_PARTITION_PREFIX,
    list_key,
    list_members,
    list_partition,
    lists_index_pk,
    member_key,
    membership_key,
    participants_index_key,
    person_key,
    person_partition,
    project_link_key,
)
from shared.participants_store import PERSON_NOT_FOUND
from shared.participants_tables import (
    delete_many,
    rows_by_id_in,
    scoped_rows,
    transact,
)
from shared.project_keys import project_pk
from shared.scoped_query import iter_partition
from shared.ws_repo import WorkspaceScope

LIST_PREFIX: Final = 'lst'
LIST_KINDS: Final = frozenset({'employees', 'paid', 'beta', 'sales', 'customers', 'requesters', 'custom'})
MAX_LIST_NAME: Final = 120
MAX_LIST_DESCRIPTION: Final = 1000
MAX_LISTS: Final = 1000
MAX_MEMBERS_LISTED: Final = 2000
MAX_PROJECT_LINKS: Final = 1000
#: The kinds of a project's link (its sort key's start, ``project_link_key``): a list, a person.
PROJECT_LINK_KINDS: Final = ('LIST', 'PERSON')
#: How a project's delete reads its links: strongly consistent, the keys alone (the projects API's grant on
#: voc-participants, lib/stacks/api-projects-participant-links.ts).
PROJECT_LINKS_READ: Final = {'ConsistentRead': True, 'ProjectionExpression': 'pk, sk', 'Select': 'SPECIFIC_ATTRIBUTES'}
#: How many times ``add_member`` sends its transaction when a concurrent write cancels it.
ADD_ATTEMPTS: Final = 3
#: How many times a project link's transaction is sent when a concurrent write cancels it (``_link_while_standing``).
LINK_ATTEMPTS: Final = 3
#: Where a project link's transaction (``_link_entries``, then shared/participants_tables.py ``transact``'s project
#: check, last) holds its link row (first), its list's or person's ``project_ids`` and the project's check.
LINK_TARGET_INDEX: Final = 1
LINK_PROJECT_INDEX: Final = 2
LIST_NOT_FOUND: Final = 'List not found'
_HIDDEN: Final = frozenset({'project_ids'})


def list_view(item: Mapping[str, Any]) -> dict[str, Any]:
    view = public_fields(item, _HIDDEN)
    view['member_count'] = max(int(view.get('member_count') or 0), 0)
    return view


def list_fields(body: Mapping[str, Any], *, partial: bool) -> dict[str, Any]:
    """name / description / kind from ``body`` (all three on create, any of them on update)."""
    fields: dict[str, Any] = {}
    if not partial or 'name' in body:
        fields['name'] = required_text(body, 'name', MAX_LIST_NAME)
        fields['gsi1sk'] = fields['name'].lower()
    if not partial or 'description' in body:
        fields['description'] = optional_text(body, 'description', MAX_LIST_DESCRIPTION) or ''
    if not partial or 'kind' in body:
        kind = body.get('kind', 'custom')
        if kind not in LIST_KINDS:
            raise ValidationError(f'kind must be one of: {", ".join(sorted(LIST_KINDS))}')
        fields['kind'] = kind
    return fields


def create_list(table: Any, fields: Mapping[str, Any], created_by: str, *, workspace: WorkspaceScope | None,
                **extra: Any) -> dict[str, Any]:
    list_id = new_id(LIST_PREFIX)
    now = now_iso()
    item = {**list_key(list_id, workspace=workspace), 'list_id': list_id, 'member_count': 0,
            'created_by': created_by, 'created_at': now, 'updated_at': now,
            'gsi1pk': lists_index_pk(workspace=workspace), **fields, **extra}
    view = scoped_calls(table, workspace)
    if workspace is not None:
        # Listed first: a list the index does not name is never written.
        view.put_item(Item=participants_index_key(list_partition(list_id, workspace=workspace), workspace=workspace))
    view.put_item(Item=item, ConditionExpression='attribute_not_exists(pk)')
    return item


def get_list(table: Any, list_id: str, *, workspace: WorkspaceScope | None) -> dict[str, Any] | None:
    item = scoped_calls(table, workspace).get_item(Key=list_key(list_id, workspace=workspace)).get('Item')
    return item if isinstance(item, dict) else None


def require_list(table: Any, list_id: str, *, workspace: WorkspaceScope | None) -> dict[str, Any]:
    item = get_list(table, list_id, workspace=workspace)
    if item is None:
        raise NotFoundError(LIST_NOT_FOUND)
    return item


def get_lists(table: Any, list_ids: Iterable[str], *,
              workspace: WorkspaceScope | None) -> dict[str, dict[str, Any]]:
    return rows_by_id_in(table, [list_key(list_id, workspace=workspace) for list_id in dict.fromkeys(list_ids)],
                         'list_id', 'lists', workspace=workspace)


def all_lists(table: Any, *, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """Every list, by name."""
    return list(scoped_rows(table, lists_index_pk(workspace=workspace), attribute='gsi1pk',
                            limit=MAX_LISTS, index=PARTICIPANTS_LISTING_INDEX, placeholders=(':p', ':s'),
                            workspace=workspace))


def update_list(table: Any, list_id: str, fields: Mapping[str, Any], *,
                workspace: WorkspaceScope | None) -> dict[str, Any]:
    return update_existing(scoped_calls(table, workspace), list_key(list_id, workspace=workspace), fields, LIST_NOT_FOUND)


def _rows(table: Any, pk: str, prefix: str, limit: int | None, workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    return list(scoped_rows(table, pk, sort_prefix=prefix, limit=limit, workspace=workspace))


def member_ids(table: Any, list_id: str, limit: int | None = MAX_MEMBERS_LISTED, *,
               workspace: WorkspaceScope | None) -> list[str]:
    """The list's member ids (at most ``limit``; None = every one, for deletion)."""
    partition, prefix = list_members(list_id, workspace=workspace)
    found = _rows(table, partition, prefix, limit, workspace)
    return [str(row['person_id']) for row in found if row.get('person_id')]


def list_ids_of_person(table: Any, person_id: str, *, workspace: WorkspaceScope | None) -> list[str]:
    found = _rows(table, person_partition(person_id, workspace=workspace), LIST_PARTITION_PREFIX, MAX_LISTS, workspace)
    return [str(row['list_id']) for row in found if row.get('list_id')]


def _count(table: Any, list_id: str, delta: int, workspace: WorkspaceScope | None) -> None:
    """Move ``member_count`` (a list deleted meanwhile has nothing to count)."""
    conditional_write(scoped_calls(table, workspace).update_item, Key=list_key(list_id, workspace=workspace),
                      UpdateExpression='ADD member_count :d', ConditionExpression='attribute_exists(pk)',
                      ExpressionAttributeValues={':d': delta})


def _track_membership(table: Any, person_id: str, list_id: str, *, member: bool,
                      workspace: WorkspaceScope | None) -> None:
    """Keep the person META's ``list_ids`` set in step (a person erased meanwhile is fine)."""
    conditional_write(scoped_calls(table, workspace).update_item, Key=person_key(person_id, workspace=workspace),
                      UpdateExpression=f'{"ADD" if member else "DELETE"} list_ids :l',
                      ConditionExpression='attribute_exists(pk)', ExpressionAttributeValues={':l': {list_id}})


def add_member(table: Any, list_id: str, person_id: str, added_by: str, *,
               workspace: WorkspaceScope | None) -> bool:
    """True when the person joined now, False when they already were a member; NotFoundError when the person is gone.

    The member row and its mirror are written in ONE transaction that also checks the person's ``META`` is there,
    so an add racing the person's erasure fails instead of leaving the erased id in the list (since 7.31.00)."""
    now = now_iso()
    entries = [
        {'Put': {'Item': {**member_key(list_id, person_id, workspace=workspace), 'person_id': person_id,
                          'added_at': now, 'added_by': added_by},
                 'ConditionExpression': 'attribute_not_exists(pk)'}},
        {'Put': {'Item': {**membership_key(person_id, list_id, workspace=workspace), 'list_id': list_id,
                          'added_at': now}}},
        {'ConditionCheck': {'Key': person_key(person_id, workspace=workspace),
                            'ConditionExpression': 'attribute_exists(pk)'}},
    ]
    for attempt in range(ADD_ATTEMPTS):
        try:
            transact(table, entries, workspace=workspace)
            break
        except ClientError as error:
            codes = cancellation_codes(error)
            if len(codes) > 2 and codes[2] == CONDITION_FAILED:
                raise NotFoundError(PERSON_NOT_FOUND) from error
            if codes[:1] == [CONDITION_FAILED]:
                return False
            # A cancel for a concurrent write (TransactionConflict) is tried again, a bounded number of times.
            if TRANSACTION_CONFLICT not in codes or attempt == ADD_ATTEMPTS - 1:
                raise
    _count(table, list_id, 1, workspace)
    _track_membership(table, person_id, list_id, member=True, workspace=workspace)
    return True


def remove_member(table: Any, list_id: str, person_id: str, *, workspace: WorkspaceScope | None) -> bool:
    """True when the person was a member (both rows gone, the count down by one)."""
    view = scoped_calls(table, workspace)
    old = view.delete_item(Key=member_key(list_id, person_id, workspace=workspace),
                           ReturnValues='ALL_OLD').get('Attributes')
    view.delete_item(Key=membership_key(person_id, list_id, workspace=workspace))
    _track_membership(table, person_id, list_id, member=False, workspace=workspace)
    if not old:
        return False
    _count(table, list_id, -1, workspace)
    return True


def delete_list(table: Any, list_id: str, *, workspace: WorkspaceScope | None) -> None:
    """The list, every membership (both sides) and every project link. People stay. In a workspace its row in the
    workspace's index (an opaque id) stays: a membership a concurrent add writes into the deleted list's partition is
    still found by the hard delete."""
    item = require_list(table, list_id, workspace=workspace)
    members = member_ids(table, list_id, limit=None, workspace=workspace)
    projects = [str(project_id) for project_id in item.get('project_ids') or ()]
    if workspace is None:
        with table.batch_writer() as batch:
            for person_id in members:
                batch.delete_item(Key=membership_key(person_id, list_id, workspace=workspace))
                batch.delete_item(Key=member_key(list_id, person_id, workspace=workspace))
            for project_id in projects:
                batch.delete_item(Key=project_link_key(project_id, 'LIST', list_id, workspace=workspace))
    else:
        delete_many(table, [
            *(key for person_id in members for key in (membership_key(person_id, list_id, workspace=workspace),
                                                       member_key(list_id, person_id, workspace=workspace))),
            *(project_link_key(project_id, 'LIST', list_id, workspace=workspace) for project_id in projects)],
            workspace=workspace)
    for person_id in members:
        _track_membership(table, person_id, list_id, member=False, workspace=workspace)
    scoped_calls(table, workspace).delete_item(Key=list_key(list_id, workspace=workspace))


# ── Project links ─────────────────────────────────────────────────────────────

def _track(table: Any, kind: str, target_id: str, project_id: str, *, linked: bool,
           workspace: WorkspaceScope | None) -> None:
    """Keep the linked list's / person's ``project_ids`` in step (a row already gone is fine)."""
    key = list_key(target_id, workspace=workspace) if kind == 'LIST' else person_key(target_id, workspace=workspace)
    conditional_write(scoped_calls(table, workspace).update_item, Key=key,
                      UpdateExpression=f'{"ADD" if linked else "DELETE"} project_ids :p',
                      ConditionExpression='attribute_exists(pk)', ExpressionAttributeValues={':p': {project_id}})


def link(table: Any, project_id: str, kind: str, target_id: str, added_by: str, *,
         workspace: WorkspaceScope | None) -> None:
    """Link a list (``kind`` 'LIST') or a person ('PERSON') to a project (idempotent)."""
    scoped_calls(table, workspace).put_item(Item=_link_item(project_id, kind, target_id, added_by,
                                                       workspace=workspace))
    _track(table, kind, target_id, project_id, linked=True, workspace=workspace)


def link_while_project_stands(table: Any, project_id: str, targets: Sequence[tuple[str, str]], added_by: str, *,
                              projects: Any, workspace: WorkspaceScope | None) -> bool:
    """Link each ``(kind, target)`` of ``targets`` to the scope's project, each in ONE transaction (8.01.00) of its
    link row, the list's or person's ``project_ids`` and a check that the project stands in voc-projects
    (``projects``: its ``META`` under shared/project_writes.py ``PROJECT_WRITABLE_CONDITION``, the view's own in a
    workspace). The project's delete fences its ``META`` before it reads the links (api/projects.py
    ``delete_project``, strongly consistent): a link committed before the fence is read and removed by it, and one
    sent after it is refused whole, so no link outlives its project, a writer killed mid-call included (before
    8.01.00 the links were put, then taken back after a second read, and a writer killed in between left them).

    True when every target was linked (a list or person gone meanwhile is not linked, and the rest go on); False at
    the first refusal for the project (the caller answers the project's 404): nothing more is linked, and the links
    this call committed before it are the delete's. Any other failure is raised, the links already committed
    standing (the caller's retry links again, idempotently)."""
    for kind, target in targets:
        if not _link_while_standing(table, projects, project_id, kind, target, added_by, workspace=workspace):
            return False
    return True


def _link_item(project_id: str, kind: str, target_id: str, added_by: str, *,
               workspace: WorkspaceScope | None) -> dict[str, Any]:
    """A project's link row (``link``'s and ``_link_entries``' one shape)."""
    return {**project_link_key(project_id, kind, target_id, workspace=workspace), 'target_id': target_id,
            'added_at': now_iso(), 'added_by': added_by}


def _link_entries(project_id: str, kind: str, target_id: str, added_by: str, *,
                  workspace: WorkspaceScope | None) -> list[dict[str, Any]]:
    """A link's transaction before its project's check: the link row, then the list's or person's ``project_ids``
    (``LINK_TARGET_INDEX``), which must still be there."""
    key = list_key(target_id, workspace=workspace) if kind == 'LIST' else person_key(target_id, workspace=workspace)
    return [
        {'Put': {'Item': _link_item(project_id, kind, target_id, added_by, workspace=workspace)}},
        {'Update': {'Key': key, 'UpdateExpression': 'ADD project_ids :p', 'ConditionExpression': 'attribute_exists(pk)',
                    'ExpressionAttributeValues': {':p': {project_id}}}},
    ]


def _link_while_standing(table: Any, projects: Any, project_id: str, kind: str, target_id: str, added_by: str, *,
                         workspace: WorkspaceScope | None) -> bool:
    """One link's transaction (``link_while_project_stands``), sent again at most ``LINK_ATTEMPTS`` times in all while
    a concurrent write cancels it. False when the project's check failed (fenced, deleted or gone); True otherwise,
    also when its list or person is gone meanwhile (nothing written)."""
    entries = _link_entries(project_id, kind, target_id, added_by, workspace=workspace)
    for attempt in range(LINK_ATTEMPTS):
        try:
            transact(table, entries, workspace=workspace, project_in=(projects, project_id))
            break
        except ClientError as error:
            codes = cancellation_codes(error)
            if len(codes) > LINK_PROJECT_INDEX and codes[LINK_PROJECT_INDEX] == CONDITION_FAILED:
                return False
            if len(codes) > LINK_TARGET_INDEX and codes[LINK_TARGET_INDEX] == CONDITION_FAILED:
                logger.info('A list or person gone meanwhile was not linked', extra={'kind': kind})
                return True
            if TRANSACTION_CONFLICT not in codes or attempt == LINK_ATTEMPTS - 1:
                raise
    return True


def _take_back(table: Any, project_id: str, kind: str, target: str, *, workspace: WorkspaceScope | None) -> None:
    """One link removed in the delete's order: the list's or person's ``project_ids`` first, then the link, so a stop
    between the two leaves the link, which a rerun reads again (``unlink``, the route's, goes the other way)."""
    _track(table, kind, target, project_id, linked=False, workspace=workspace)
    scoped_calls(table, workspace).delete_item(Key=project_link_key(project_id, kind, target, workspace=workspace))


def unlink(table: Any, project_id: str, kind: str, target_id: str, *, workspace: WorkspaceScope | None) -> None:
    scoped_calls(table, workspace).delete_item(Key=project_link_key(project_id, kind, target_id, workspace=workspace))
    _track(table, kind, target_id, project_id, linked=False, workspace=workspace)


def project_links(table: Any, project_id: str, *,
                  workspace: WorkspaceScope | None) -> tuple[list[str], list[str]]:
    """``(list_ids, person_ids)`` linked to the project."""
    lists: list[str] = []
    people: list[str] = []
    for row in scoped_rows(table, project_pk(project_id, workspace=workspace), limit=MAX_PROJECT_LINKS,
                           workspace=workspace):
        kind, _, target = str(row.get('sk', '')).partition('#')
        (lists if kind == 'LIST' else people).append(target)
    return lists, people


def is_project_link(sort_key: object) -> bool:
    """Whether a sort key of a project's partition here is a link (``LIST#{id}`` or ``PERSON#{id}``, an id after the
    ``#``): the one rule the delete and the backfill's count share."""
    if not isinstance(sort_key, str):
        return False
    kind, _, target = sort_key.partition('#')
    return kind in PROJECT_LINK_KINDS and bool(target)


def delete_project_links(table: Any, project_id: str, *, workspace: WorkspaceScope | None) -> int:
    """Every link of a deleted project (its partition here, ``PROJECT#{project}`` or ``WS#{ws}#PROJECT#{project}``),
    for its delete (api/projects.py ``delete_project``, since 7.558.00) and for a project deleted before that
    (scripts/projects/backfill_deleted_project_links.py): each linked list's or person's ``project_ids`` loses the
    project first, then the link goes, so a delete stopped in between leaves the link, which its retry reads again.
    Every page, read as ``PROJECT_LINKS_READ`` says, before any write. A row of the partition that is no link (none
    is written) is left. The number of links deleted."""
    keys = [str(row['sk']) for row in iter_partition(workspace, table, 'pk', project_pk(project_id, workspace=workspace),
                                                    **PROJECT_LINKS_READ) if is_project_link(row.get('sk'))]
    deleted = 0
    for sort_key in keys:
        kind, _, target = sort_key.partition('#')
        _take_back(table, project_id, kind, target, workspace=workspace)
        deleted += 1
    return deleted
