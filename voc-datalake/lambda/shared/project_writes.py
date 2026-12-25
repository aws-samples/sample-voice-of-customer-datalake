"""Atomic project-partition writes guarded by the retained META tombstone.

Every writer takes an optional workspace (plumbing since 7.21.00: no route passes one yet, docs/multi-workspace.md):
None writes the deployment's ``PROJECT#{id}`` rows exactly as before, through the table's own client; a workspace
writes its ``WS#{ws}#PROJECT#{id}`` rows through shared/ws_repo.py ``ws_table`` (``transact_project_writes``), which
refuses an entry outside the workspace before the transaction is sent.

A project made in a workspace (``create_workspace_project``, since 7.26.00; no route passes a workspace yet) writes
its id's deployment-wide claim (shared/ws_repo.py ``claim_project_id``), its ``META`` and its row in the workspace's
registry in one scoped transaction.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from datetime import datetime
from typing import Any, Final

from botocore.exceptions import ClientError

from shared.aws import is_conditional_check_failure
from shared.gate_reads import read_gate_item
from shared.ids import write_with_fresh_id
from shared.project_keys import deployment_project_item, project_pk, project_registry_key
from shared.timestamps import now_iso
from shared.ws_repo import OutOfScopeError, OutsideEntry, WorkspaceScope, claim_project_id, ws_table

#: A create's own condition: the new row's key is free.
NEW_ROW_CONDITION = 'attribute_not_exists(pk) AND attribute_not_exists(sk)'
PROJECT_DELETION_ATTRIBUTE = 'deletion_started_at'
PROJECT_DELETING_STATUS = 'deleting'
PROJECT_DELETED_STATUS = 'deleted'
PROJECT_TERMINAL_STATUSES = frozenset({
    PROJECT_DELETING_STATUS,
    PROJECT_DELETED_STATUS,
})
PROJECT_WRITABLE_CONDITION = (
    'attribute_exists(pk) AND attribute_exists(sk) '
    'AND attribute_not_exists(#deleting) '
    'AND (attribute_not_exists(#status) OR '
    '(#status <> :deleting_status AND #status <> :deleted_status))'
)
# Written by lambda/api/verification_fixture_provider.py on every fixture record.
# Keep the two in lockstep: renaming it there without renaming it here makes
# fixture projects visible in the ordinary project list.
VERIFICATION_FIXTURE_ATTRIBUTE = 'verification_fixture_id'
#: How the verification fixture provider's project ids start (``proj_vf_{24 hex}``, minted there from this): a project
#: create's ids are ``proj_{UTC stamp}_{hex}`` (shared/ids.py ``timestamped_id``), digits after ``proj_``, so none
#: takes it. The retention worker's registries check (jobs/retention/registries.py ``step``, 7.93.00) passes such a
#: project, live on the index and never in ``PROJECT_IDS``: it holds no person's data and its teardown proves it gone.
VERIFICATION_FIXTURE_PROJECT_PREFIX = 'proj_vf_'
#: The exact id the provider mints: the prefix and 24 lowercase hex characters of a sha-256 (its ``_ids``).
_VERIFICATION_FIXTURE_PROJECT_RE = re.compile(rf'{VERIFICATION_FIXTURE_PROJECT_PREFIX}[0-9a-f]{{24}}')


def is_verification_fixture_project(project_id: object) -> bool:
    """Whether ``project_id`` has the verification fixture provider's exact id shape (``proj_vf_`` and 24 lowercase
    hex characters): no project create mints it, and the project bundle's importer refuses it unless ``--new-ids``
    remaps it (scripts/project_bundle/importer.py)."""
    return isinstance(project_id, str) and _VERIFICATION_FIXTURE_PROJECT_RE.fullmatch(project_id) is not None


PROJECT_WRITABLE_ATTRIBUTE_NAMES = {
    '#deleting': PROJECT_DELETION_ATTRIBUTE,
    '#status': 'status',
}
PROJECT_WRITABLE_ATTRIBUTE_VALUES = {
    ':deleting_status': PROJECT_DELETING_STATUS,
    ':deleted_status': PROJECT_DELETED_STATUS,
}


#: Where `put_project_item_and_increment`'s Put sits in its transaction, for
#: `shared.ids.write_with_fresh_id(put_index=...)`: a collision is only the
#: cancellation reason AT the Put, never the project-writable update.
PUT_AND_INCREMENT_PUT_INDEX = 0


def project_meta_key(project_id: str, *, workspace: WorkspaceScope | None) -> dict[str, str]:
    return {'pk': project_pk(project_id, workspace=workspace), 'sk': 'META'}


def is_project_tombstone(item: dict[str, Any] | None) -> bool:
    return bool(item) and (
        PROJECT_DELETION_ATTRIBUTE in item
        or item.get('status') in PROJECT_TERMINAL_STATUSES
    )


#: What ``deployment_project_live`` reads of a project's META (its projection): the key, the status and the deletion
#: mark. lib/stacks/api-engineering-prd-check.ts holds the agents API's GetItem to exactly these attributes.
LIVE_PROJECTION: Final = 'pk, sk, #status, #deleting'


def deployment_project_live(table: Any, project_id: str, *, what: str = 'the PRD') -> bool:
    """Whether ``project_id`` is one of the deployment's projects, not being deleted (7.80.00): its ``PROJECT#{id}``
    ``META`` (never a workspace's ``WS#{ws}#PROJECT#{id}``), strongly consistent and projected to
    ``LIVE_PROJECTION``. False for no row and for a tombstone (a deletion mark or a terminal status); a failed read is
    a ServiceError, never an answer, naming ``what`` was being checked. The agents API's PRD check
    (agents_handler.py ``_require_deployment_prd``) and the participant link writers' reads
    (engagement_identity.py ``project_stands`` for the deployment's scope)."""
    return project_live(table, project_id, workspace=None, what=what)


def project_live(table: Any, project_id: str, *, workspace: WorkspaceScope | None, what: str = 'the PRD') -> bool:
    """Whether ``project_id`` stands in ``workspace`` (None: the deployment's, ``deployment_project_live``): its
    ``META`` there (``WS#{ws}#PROJECT#{id}`` in a workspace, 8.00.00), read as ``deployment_project_live`` reads it.
    An engineering run's PRD (engineering_prd.py) and a participant link's project (engagement_identity.py)."""
    meta = read_gate_item(
        table, log_message='Project read failed', error_message=f'Could not check {what}. Please retry.',
        Key=project_meta_key(project_id, workspace=workspace), ConsistentRead=True,
        ProjectionExpression=LIVE_PROJECTION,
        ExpressionAttributeNames={'#status': 'status', '#deleting': PROJECT_DELETION_ATTRIBUTE})
    return meta is not None and not is_project_tombstone(meta)


def is_verification_fixture(item: dict[str, Any] | None) -> bool:
    """Rows seeded by the verification fixture provider.

    Those rows are indexed like ordinary projects — they have to be, because the
    point of the fixture is to exercise the real read paths — so nothing but this
    marker distinguishes them. Anything enumerating projects or prioritization
    rows for a human must skip them, or a verification run shows up as somebody's
    project.

    Keyed on PRESENCE of the attribute, not on its value. That is safe only while
    no ordinary write path can set it: every project write here is
    attribute-restricted (see PROJECT_WRITABLE_ATTRIBUTE_NAMES), and the fixture
    provider is the sole writer. If a future route ever accepts arbitrary
    attributes, this predicate becomes a way to hide a project from its owner —
    switch it to matching a known fixture id at that point.
    """
    return bool(item) and VERIFICATION_FIXTURE_ATTRIBUTE in item


def projects_table_name(table) -> str:
    table_name = getattr(table, 'name', None)
    if not isinstance(table_name, str) or not table_name:
        table_name = os.environ.get('PROJECTS_TABLE', '')
    if not table_name:
        raise ValueError('Projects table name is required')
    return table_name


def project_writable_condition(
    table_name: str, project_id: str, *, workspace: WorkspaceScope | None,
) -> dict[str, Any]:
    """DynamoDB condition check shared by every project child mutation."""
    return {
        'ConditionCheck': {
            'TableName': table_name,
            'Key': project_meta_key(project_id, workspace=workspace),
            'ConditionExpression': PROJECT_WRITABLE_CONDITION,
            'ExpressionAttributeNames': dict(
                PROJECT_WRITABLE_ATTRIBUTE_NAMES,
            ),
            'ExpressionAttributeValues': dict(
                PROJECT_WRITABLE_ATTRIBUTE_VALUES,
            ),
        },
    }


def transact_project_writes(
    table,
    entries: list[dict[str, Any]],
    *,
    workspace: WorkspaceScope | None,
    outside: OutsideEntry | None = None,
) -> None:
    """One TransactWriteItems of ``entries`` (boto3's client shape, each naming ``table`` in ``TableName``).

    Without a workspace: exactly ``table.meta.client.transact_write_items(TransactItems=entries)``. In one: through
    ``ws_table``, every entry checked to name this table (``OutOfScopeError`` otherwise: the layer sends to its own)
    and to stay inside the workspace, before anything is sent. ``outside`` (a workspace's only): the one entry
    outside it the layer built (shared/ws_repo.py ``claim_project_id``, a project id's claim, or ``route_share_id``,
    since 7.37.00 a review link's routing row), put first in the same transaction.
    """
    if workspace is None:
        if outside is not None:
            raise OutOfScopeError('an entry outside a workspace names a workspace, never the deployment')
        table.meta.client.transact_write_items(TransactItems=entries)
        return
    table_name = projects_table_name(table)
    scoped_entries = []
    for entry in entries:
        [(action, body)] = entry.items()
        if body.get('TableName') != table_name:
            raise OutOfScopeError('a workspace transaction writes its own table only')
        scoped_entries.append({action: {field: value for field, value in body.items() if field != 'TableName'}})
    ws_table(workspace, table).transact_write_items(scoped_entries, outside=outside)


def register_deployment_project(table, project_id: str, created_at: str) -> None:
    """List a deployment project in the deployment's registry (``PROJECT_IDS`` / ``{id}``, since 7.48.00, 3g-d), put
    only if absent, before its ``META`` is put: a ``META`` never exists unlisted, and a create refused after this
    leaves a row naming an empty partition, which a walk reads as nothing. The project delete never removes it (it
    takes the tombstoned ``META`` off ``gsi1-by-type``), so an erasure by email still finds a deleted project's rows."""
    try:
        table.put_item(Item=deployment_project_item(project_id, created_at),
                       ConditionExpression='attribute_not_exists(pk)')
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise


def create_workspace_project(table, item: dict[str, Any], *, workspace: WorkspaceScope) -> None:
    """Write a new project's ``META`` (``item``, keyed ``WS#{ws}#PROJECT#{id}`` / ``META``) in ``workspace``.

    One scoped transaction, all or nothing: the id's deployment-wide claim (``claim_project_id``, first, at
    ``OUTSIDE_ENTRY_INDEX``, put only if no claim of the id exists), the ``META`` and the project's registry row
    (``project_registry_key``), each put only if absent. A claim already held cancels it with
    ConditionalCheckFailed at the claim's index, which shared/ids.py ``write_with_fresh_id(put_index=
    OUTSIDE_ENTRY_INDEX)`` takes for a collision (a fresh id, once); any other cancellation is raised as it came.
    Nothing is written in either case, so no claim is ever left without its project.
    """
    project_id = item.get('project_id')
    if not isinstance(project_id, str) or {'pk': item.get('pk'), 'sk': item.get('sk')} != project_meta_key(
            project_id, workspace=workspace):
        raise OutOfScopeError("a workspace project's META is keyed in that workspace")
    claim = claim_project_id(project_id, workspace=workspace, claimed_at=str(item['created_at']))
    table_name = projects_table_name(table)
    registry_row = {**project_registry_key(project_id, workspace=workspace), 'created_at': item['created_at']}
    transact_project_writes(table, [
        {'Put': {'TableName': table_name, 'Item': item, 'ConditionExpression': NEW_ROW_CONDITION}},
        {'Put': {'TableName': table_name, 'Item': registry_row, 'ConditionExpression': NEW_ROW_CONDITION}},
    ], workspace=workspace, outside=claim)


def transact_project_actions(
    table,
    project_id: str,
    actions: list[dict[str, Any]],
    *,
    workspace: WorkspaceScope | None,
) -> None:
    """Commit child-only actions iff the project META row is writable."""
    transact_project_writes(table, [
        project_writable_condition(projects_table_name(table), project_id, workspace=workspace),
        *actions,
    ], workspace=workspace)


def put_project_item(
    table,
    project_id: str,
    item: dict[str, Any],
    *,
    workspace: WorkspaceScope | None,
) -> None:
    """Create one project child without allowing overwrite or resurrection."""
    transact_project_actions(table, project_id, [{
        'Put': {
            'TableName': projects_table_name(table),
            'Item': item,
            'ConditionExpression': NEW_ROW_CONDITION,
        },
    }], workspace=workspace)


def put_project_item_and_increment(
    table,
    project_id: str,
    item: dict[str, Any],
    count_attribute: str,
    *,
    workspace: WorkspaceScope | None,
) -> None:
    """Atomically create one child and increment its project META count."""
    table_name = projects_table_name(table)
    now = str(item.get('created_at') or now_iso())
    transact_project_writes(table, [
        {
            'Put': {
                'TableName': table_name,
                'Item': item,
                'ConditionExpression': NEW_ROW_CONDITION,
            },
        },
        {
            'Update': {
                'TableName': table_name,
                'Key': project_meta_key(project_id, workspace=workspace),
                'UpdateExpression': (
                    'SET #count = if_not_exists(#count, :zero) + :one, '
                    'updated_at = :now'
                ),
                'ConditionExpression': PROJECT_WRITABLE_CONDITION,
                'ExpressionAttributeNames': {
                    **PROJECT_WRITABLE_ATTRIBUTE_NAMES,
                    '#count': count_attribute,
                },
                'ExpressionAttributeValues': {
                    **PROJECT_WRITABLE_ATTRIBUTE_VALUES,
                    ':zero': 0,
                    ':one': 1,
                    ':now': now,
                },
            },
        },
    ], workspace=workspace)


def create_counted_project_child(
    table,
    project_id: str,
    prefix: str,
    build_item: Callable[[str], dict[str, Any]],
    *,
    now: datetime | None = None,
    workspace: WorkspaceScope | None,
) -> dict[str, Any]:
    """Mint a ``prefix`` id, build the document from it, put it and bump the project's ``document_count``.

    A same-id row already in the partition (a same-second create) is retried
    once with a fresh id; a refused project-writable check is not. ``now`` is the
    reading the caller stamped ``created_at`` with, so the id names the same second.
    """
    def write(child_id: str) -> dict[str, Any]:
        item = build_item(child_id)
        put_project_item_and_increment(table, project_id, item, 'document_count', workspace=workspace)
        return item

    return write_with_fresh_id(prefix, write, put_index=PUT_AND_INCREMENT_PUT_INDEX, now=now)
