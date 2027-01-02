"""
Feedback Edit API Lambda - Handles PUT /feedback/{id}/category and PUT /feedback/{id}/dimensions.

Lets a user correct the category a review was filed under, from the UI or via
the AI assistant's approval-gated ``set_feedback_category`` tool. A separate
Lambda from the read-only metrics API so the write grant on the feedback table
stays off every read path (least privilege, 20 KB policy limit).

The edit is an in-place, conditional ``update_item`` — never a delete or a new
item. It keeps the item's keys and ``gsi2sk`` and moves only ``gsi2pk``; the
aggregator's MODIFY path rebuckets the per-category counters. The previous
value and who changed it are recorded in ``category_override``.

Both routes keep the review as it was before the edit (``silver/`` in the raw
bucket, ``shared.silver_provenance``) and stamp ``updated_by {sub, kind}``,
``updated_at`` and ``change_reason``; the enrichment provenance is left as it was (TENETS.md D1, D4).

Rules:
- the caller must be able to see the item's CURRENT category and the NEW one
  (``shared.category_access``), else 404 — the same answer as a missing item;
- the new category must exist in the categories config (400), and a given
  subcategory must belong to it when the category lists subcategories (400);
- a concurrent change of the category between the read and the write is 409.

Two paths (docs/multi-workspace.md; shared/workspace_request.py): a request that sends ``X-Workspace-Id`` edits an
item of that workspace (resolved before the route runs: 400 for an empty header, the one 404 for a non-member, an
unknown or deleting workspace; a platform admin enters as admin, live-checked and audited): the item is found by
its workspace's id partition (``WS#{ws}#FEEDBACK#…``, so another workspace's id or the deployment's is not found),
read, updated (its ``gsi2pk`` to ``WS#{ws}#CATEGORY#…``) through shared/ws_repo.py ``ws_table``, its previous
version kept under ``ws/{ws}/silver/`` and the workspace's own data_version bumped. In a workspace an edit is a
write, so it is for its editors and admins (docs/multi-workspace.md, "Roles"): a viewer gets 403, after the
membership check. A request with no such header edits the deployment's item, exactly as before (any signed-in
caller who sees the item's categories). The categories and dimensions config and the restricted sources are the
edit's workspace's (since 7.08.00; the deployment's without the header); the caller's own category-access row stays
the deployment's (phase 3).
"""

from collections.abc import Mapping
from typing import Any

from boto3.dynamodb.conditions import Attr, ConditionBase
from botocore.exceptions import BotoCoreError, ClientError

from shared import category_access, write_audit
from shared.api import api_handler, create_api_resolver
from shared.app_feedback_tag import RESERVED_MESSAGE, refuses_tag_edit
from shared.category_access import CategoryScope
from shared.category_gate import scope_in
from shared.category_override import public_override
from shared.data_version import bump_data_version
from shared.delete_audit import actor_from_event
from shared.dimension_config import load_dimensions_config, validate_tags
from shared.exceptions import AuthorizationError, ConfigurationError, NotFoundError, ServiceError, ValidationError
from shared.feedback_category import (
    CATEGORY_SOURCE_MANUAL,
    ManualEdit,
    apply_conditional_update,
    assignment_clauses,
    categories_config,
    category_change,
    category_label,
    item_exists,
    keep_before_edit,
    manual_edit_fields,
    override_record,
    update_expression,
    validate_target,
)
from shared.feedback_dimensions import apply_dimension_edit
from shared.feedback_partitions import FEEDBACK_ID_INDEX_PARTITION, feedback_id_partition
from shared.feedback_rekey import mirror_quietly
from shared.indexes import FEEDBACK_BY_ID_INDEX
from shared.ingest_tables import ScopedUpdates, table_view
from shared.logging import logger, tracer
from shared.project_gate import caller_from_event
from shared.request_body import json_body_value
from shared.scoped_query import query_partition
from shared.silver_provenance import REASON_CATEGORY_EDIT, REASON_DIMENSIONS_EDIT
from shared.tables import get_aggregates_table, get_feedback_table
from shared.timestamps import now_iso

# The workspace roles that may edit a review (docs/multi-workspace.md, "Roles": an edit is a write).
from shared.workspace import WorkspaceContext, can_edit
from shared.workspace_request import RequestWorkspace
from shared.ws_repo import WorkspaceScope, optional_scope

FEEDBACK_NOT_FOUND = 'Feedback not found'

app = create_api_resolver()
# Every accepted feedback edit gets its write audit row, in the request's workspace or the deployment's voc-aggregates
# (D4, G139, shared/write_audit.py), beside the edit's own updated_by stamp and Silver version.
audit_writes = write_audit.middleware(tables={'/': 'AGGREGATES_TABLE'})
app.use(middlewares=[audit_writes])
# The workspace an edit acts in (shared/workspace_request.py): its warm container's memberships (30 s).
_workspace = RequestWorkspace()


def _edit_scope(event: dict) -> WorkspaceContext | None:
    """The membership this edit acts in (None: deployment-wide), resolved first in each route, before the body is
    validated or anything is read, so a non-member always gets the one 404; 403 for a workspace viewer. The role is
    read from the table (``fresh``), never the 30 s cache: an editor demoted or removed a moment ago cannot edit.
    The routes key their reads with its scope and judge the review's visibility with its role (shared/category_gate.py
    ``scope_in``: the workspace's admin, never the deployment's ``admins`` group, sees every category there)."""
    context = _workspace.context(event, fresh=True)
    if context is None:
        return None
    # The workspace roles that write (docs/multi-workspace.md, "Roles": an edit is a write).
    if not can_edit(context):
        raise AuthorizationError('Editing feedback needs the editor or admin role in this workspace')
    return context


def _land_edit(item: dict, edit: ManualEdit, kwargs: dict, workspace: WorkspaceScope | None, feedback_table: Any,
               aggregates_table: Any) -> dict:
    """Land one edit of ``item`` and answer the item as updated: the review as it was kept first (TENETS.md D1: no
    edit lands without it), the conditional update, a re-key copy's edit mirrored onto its original until the scope's
    re-key is done (shared/feedback_rekey.py), then the data version bumped (read-your-write: cached reads move on now,
    not when the stream reaches the aggregator)."""
    keep_before_edit(item, edit, kwargs, workspace=workspace)
    updated = apply_conditional_update(ScopedUpdates(workspace, feedback_table), kwargs)
    mirror_quietly(feedback_table, workspace, {'pk': item['pk'], 'sk': item['sk']}, aggregates=aggregates_table,
                   read=item)
    bump_data_version(aggregates_table, workspace)
    return updated


def _tables() -> tuple[Any, Any]:
    feedback_table, aggregates_table = get_feedback_table(), get_aggregates_table()
    if not feedback_table or not aggregates_table:
        raise ConfigurationError('Feedback tables not configured')
    return feedback_table, aggregates_table


def _current_item(feedback_table: Any, feedback_id: str, scope: WorkspaceScope | None = None) -> dict:
    """The item with ``feedback_id`` (gsi4's partition in ``scope``: deployment-wide, or the workspace's only),
    strongly read from the base table (through ``ws_table`` in a workspace), or 404."""
    try:
        hits = query_partition(
            scope, feedback_table, FEEDBACK_ID_INDEX_PARTITION, feedback_id_partition(scope, feedback_id),
            IndexName=FEEDBACK_BY_ID_INDEX,
            Limit=1,
        ).get('Items', [])
        if not hits:
            raise NotFoundError(FEEDBACK_NOT_FOUND)
        key = {'pk': hits[0]['pk'], 'sk': hits[0]['sk']}
        item = table_view(scope, feedback_table).get_item(key, ConsistentRead=True).get('Item')
    except (ClientError, BotoCoreError) as exc:
        logger.exception('Feedback read failed')
        raise ServiceError('Could not read feedback. Please retry.') from exc
    if not item:
        raise NotFoundError(FEEDBACK_NOT_FOUND)
    return item


def _require_visible(scope: CategoryScope, item: Mapping[str, Any], new_category: str) -> None:
    if not category_access.admits_item(scope, item) or not category_access.admits(scope, new_category):
        raise NotFoundError(FEEDBACK_NOT_FOUND)


def _edit(event: Mapping[str, Any], reason: str) -> ManualEdit:
    """The caller as the actor of an edit (``agent`` / ``mcp`` / ``plan`` / ``admin`` / ``user``)."""
    return ManualEdit(actor=actor_from_event(event), reason=reason)


def _update_kwargs(
    item: Mapping[str, Any], category: str, subcategory: str | None, override: dict, edit: ManualEdit, *,
    workspace: WorkspaceScope | None,
) -> dict:
    """The conditional ``update_item`` that moves ``item`` to ``category`` (``shared.feedback_category``; its
    ``gsi2pk`` in ``workspace``'s partitions)."""
    change = category_change(item, category, subcategory, override, workspace=workspace)
    sets, names, values = assignment_clauses(manual_edit_fields(edit, override['at']), 'edit')
    return {
        'Key': {'pk': item['pk'], 'sk': item['sk']},
        'UpdateExpression': update_expression([*change.sets, *sets], change.removes),
        'ConditionExpression': change.condition,
        'ExpressionAttributeNames': {**change.names, **names},
        'ExpressionAttributeValues': {**change.values, **values},
        'ReturnValues': 'ALL_NEW',
    }


@app.put('/feedback/<feedback_id>/category')
@tracer.capture_method
def set_feedback_category(feedback_id: str):
    """Correct one review's category: ``{category, subcategory?}``."""
    event = app.current_event.raw_event
    context = _edit_scope(event)
    workspace = optional_scope(context)
    caller = caller_from_event(event)
    body = json_body_value(app)
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    category = category_label(body.get('category'), 'category', required=True)
    subcategory = category_label(body.get('subcategory'), 'subcategory', required=False)
    feedback_table, aggregates_table = _tables()

    scope = scope_in(caller, aggregates_table, context)
    item = _current_item(feedback_table, feedback_id, workspace)
    _require_visible(scope, item, category)
    validate_target(categories_config(aggregates_table, workspace=workspace), category, subcategory)

    override = override_record(item, caller)
    edit = _edit(event, REASON_CATEGORY_EDIT)
    kwargs = _update_kwargs(item, category, subcategory, override, edit, workspace=workspace)
    updated = _land_edit(item, edit, kwargs, workspace, feedback_table, aggregates_table)

    return {
        'success': True,
        'feedback': {
            'feedback_id': feedback_id,
            'category': updated.get('category', category),
            'subcategory': updated.get('subcategory'),
            'category_source': updated.get('category_source', CATEGORY_SOURCE_MANUAL),
            # Projected here AND by the resolver-wide sanitiser: never `by_sub`.
            'category_override': public_override(updated.get('category_override', override)),
        },
    }


@app.put('/feedback/<feedback_id>/dimensions')
@tracer.capture_method
def set_feedback_dimensions(feedback_id: str):
    """Correct one review's dimensions and/or tags: ``{dimensions?: {key: value|null}, tags?: [str]}``.

    Each edited key becomes ``dimension_sources[key] = 'manual'`` (a re-inference
    never overwrites it); null removes it. ``tags`` replaces the list. 400 on an
    unknown key/value, 404 when the review is not visible to the caller, 409 when
    its dimensions or tags changed since they were read.
    """
    event = app.current_event.raw_event
    context = _edit_scope(event)
    workspace = optional_scope(context)
    caller = caller_from_event(event)
    edits, tags = _dimensions_body(json_body_value(app))
    feedback_table, aggregates_table = _tables()

    scope = scope_in(caller, aggregates_table, context)
    item = _current_item(feedback_table, feedback_id, workspace)
    if not category_access.admits_item(scope, item):
        raise NotFoundError(FEEDBACK_NOT_FOUND)
    try:
        dimensions, sources = apply_dimension_edit(_dimensions_config(aggregates_table, workspace), item, edits)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    new_tags = item.get('tags') if tags is None else tags
    # (7.66.00: no edit gives the in-app micro-feedback's tag, nor takes it from a form's response; a review of any
    # other source tagged before the tag was reserved may lose it: shared/app_feedback_tag.py)
    if refuses_tag_edit(item, new_tags):
        raise ValidationError(RESERVED_MESSAGE)
    edit = _edit(event, REASON_DIMENSIONS_EDIT)
    kwargs = _dimensions_update_kwargs(item, dimensions, sources, new_tags, edit)
    updated = _land_edit(item, edit, kwargs, workspace, feedback_table, aggregates_table)
    return {
        'success': True,
        'feedback_id': feedback_id,
        'dimensions': updated.get('dimensions', {}),
        'tags': updated.get('tags', []),
    }


def _dimensions_body(body: object) -> tuple[dict[str, Any], list[str] | None]:
    """``(dimension edits, new tags or None)`` from the request body, or 400."""
    if not isinstance(body, dict):
        raise ValidationError('Request body must be a JSON object')
    edits = body.get('dimensions', {})
    if not isinstance(edits, dict):
        raise ValidationError('dimensions must be an object of dimension keys to a value or null')
    raw_tags = body.get('tags')
    if not edits and raw_tags is None:
        raise ValidationError('Nothing to change: send dimensions and/or tags')
    try:
        tags = None if raw_tags is None else validate_tags(raw_tags)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    return edits, tags


def _dimensions_config(aggregates_table: Any, workspace: WorkspaceScope | None = None) -> list[dict]:
    """The dimensions config of the edit's workspace (the deployment's without one) on this write path; a corrupt
    stored row is a 500."""
    try:
        return load_dimensions_config(aggregates_table, workspace)
    except ValueError as exc:
        logger.warning('Stored dimensions config is invalid')
        raise ServiceError('The dimensions configuration is invalid. Ask an admin to save it again.') from exc
    except (ClientError, BotoCoreError) as exc:
        logger.exception('Dimensions config read failed')
        raise ServiceError('Could not read the dimensions configuration. Please retry.') from exc


def _unchanged_since_read(item: Mapping[str, Any], field: str) -> ConditionBase:
    return Attr(field).eq(item[field]) if field in item else Attr(field).not_exists()


def _dimensions_update_kwargs(
    item: Mapping[str, Any], dimensions: dict, sources: dict, tags: object, edit: ManualEdit,
) -> dict:
    """The conditional in-place update; empty values are REMOVEd (the processor never stores them).

    Stamped with who changed it and when (TENETS.md D4; the previous values are the kept version).
    """
    sets, stamp_names, values = assignment_clauses(manual_edit_fields(edit, now_iso()), 'edit')
    names = {'#d': 'dimensions', '#ds': 'dimension_sources', '#t': 'tags', **stamp_names}
    removes: list[str] = []
    for alias, value in (('#d', dimensions), ('#ds', sources), ('#t', tags)):
        if value:
            values[f':{alias[1:]}'] = value
            sets.append(f'{alias} = :{alias[1:]}')
        else:
            removes.append(alias)
    condition = item_exists()
    for field in ('dimensions', 'dimension_sources', 'tags'):
        condition = condition & _unchanged_since_read(item, field)
    return {
        'Key': {'pk': item['pk'], 'sk': item['sk']},
        'UpdateExpression': update_expression(sets, removes),
        'ConditionExpression': condition,
        'ExpressionAttributeNames': names,
        'ExpressionAttributeValues': values,
        'ReturnValues': 'ALL_NEW',
    }


@api_handler
def lambda_handler(event: dict, context: Any) -> dict:
    """Main Lambda handler."""
    return app.resolve(event, context)
