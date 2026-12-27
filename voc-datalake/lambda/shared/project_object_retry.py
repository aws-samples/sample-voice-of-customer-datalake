"""A deleted project's objects that S3 refused to delete: retried on the projects API's twin, and recorded (8.00.00,
G100; TENETS.md D5; docs/project-workspace.md).

A project's delete (api/projects.py ``delete_project``) sweeps its objects before its rows: its prototypes, its product
documents (``product_docs/``: uploads and their extracted text) and the avatars it owns, every version. S3 may refuse
some (throttling, a KMS error), and the delete still finishes, so the objects could outlive the project's record.
Since 8.00.00 the delete, when anything was refused:

1. records on the project's ``META`` tombstone how many of each kind were left (``OBJECTS_LEFT``: ``{prototypes,
   product_docs, avatars}``, counts only, never a key), with when (``OBJECTS_LEFT_AT``);
2. invokes the projects API's assist twin (``ASSIST_WORKER_FUNCTION``) asynchronously with ``{action:
   'project_objects_retry', project_id, persona_ids}`` and the request's workspace (shared/workspace_routing.py
   ``workspace_payload``). A workspace project's delete with no resolved membership to name its workspace starts
   none (the record stays, logged).

The twin (``run``, routed by api/projects_handler.py ``lambda_handler``) reads the project's ``META`` in the event's
scope and acts only on a tombstone (a project being or already deleted: never a live one), then sweeps again, up to
``len(BACKOFF_SECONDS)`` times, waiting longer before each try, until nothing is refused. It records the outcome on
the ``META``: ``OBJECTS_LEFT`` removed and ``OBJECTS_CLEARED_AT`` set once every object is gone, or ``OBJECTS_LEFT``
set to what is still there, with ``OBJECTS_RETRIED_AT``, logged as an error and counted (``ProjectObjectsLeft``,
namespace ``VoC``) for an operator. Each write is conditioned on the row still being a tombstone.
"""
from __future__ import annotations

import os
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Final

from aws_lambda_powertools.metrics import MetricUnit
from botocore.exceptions import ClientError

from shared.aws import invoke_lambda_async, is_action_event, is_conditional_check_failure
from shared.ingest_tables import table_view
from shared.logging import logger, metrics
from shared.project_walk import is_project_id
from shared.project_writes import PROJECT_DELETION_ATTRIBUTE, is_project_tombstone, project_meta_key
from shared.timestamps import now_iso
from shared.workspace_routing import workspace_payload
from shared.ws_repo import WorkspaceScope, message_scope

__all__ = ['OBJECTS_LEFT', 'RETRY_ACTION', 'after_sweep', 'is_retry_event', 'run']

RETRY_ACTION: Final = 'project_objects_retry'
#: The ``META`` tombstone's count of each kind of object the delete could not remove.
OBJECTS_LEFT: Final = 'objects_left'
OBJECTS_LEFT_AT: Final = 'objects_left_at'
OBJECTS_RETRIED_AT: Final = 'objects_retried_at'
OBJECTS_CLEARED_AT: Final = 'objects_cleared_at'
#: How long the twin waits before each try (seconds): about a minute and a half in all, inside its 15 minutes.
BACKOFF_SECONDS: Final = (5, 20, 60)
#: The most persona ids an event carries (each names its avatars; a project's personas are a few dozen at most).
MAX_PERSONA_IDS: Final = 500
#: How the twin waits (tests replace it).
_sleep: Callable[[float], None] = time.sleep

#: The sweep: ``(project_id, persona_ids, workspace)`` to ``{kind: refused}`` (api/projects.py
#: ``_sweep_project_objects``, which api/projects_handler.py hands over).
Sweep = Callable[[str, list[str], WorkspaceScope | None], Mapping[str, int]]


def is_retry_event(event: object) -> bool:
    """The twin's invocation for a deleted project's objects (never an API Gateway request)."""
    return isinstance(event, dict) and is_action_event(event, RETRY_ACTION)


def _left(refused: Mapping[str, int] | None) -> dict[str, int]:
    """The kinds with objects left, by count (a sweep that ran nothing answers none)."""
    return {kind: int(count) for kind, count in (refused or {}).items() if int(count) > 0}


def _record(table: Any, project_id: str, left: Mapping[str, int], at_field: str,
            workspace: WorkspaceScope | None) -> None:
    """``OBJECTS_LEFT`` set to ``left`` (or removed, with ``OBJECTS_CLEARED_AT``, when it is empty) and ``at_field``
    set, on the project's ``META`` while it is a tombstone; a row that is not is left (logged)."""
    values: dict[str, Any] = {':now': now_iso(), **({':left': dict(left)} if left else {})}
    expression = 'SET #left = :left, #at = :now' if left else 'SET #at = :now REMOVE #left'
    names = {'#left': OBJECTS_LEFT, '#at': at_field if left else OBJECTS_CLEARED_AT,
             '#deleting': PROJECT_DELETION_ATTRIBUTE}
    try:
        table_view(workspace, table).update_item(
            project_meta_key(project_id, workspace=workspace), UpdateExpression=expression,
            ConditionExpression='attribute_exists(#deleting)', ExpressionAttributeNames=names,
            ExpressionAttributeValues=values)
    except ClientError as error:
        if not is_conditional_check_failure(error):
            raise
        logger.warning('A deleted project\'s objects could not be recorded: its META is no tombstone',
                       extra={'project_id': project_id})


def after_sweep(table: Any, project_id: str, persona_ids: Sequence[str], refused: Mapping[str, int], *,
                workspace: WorkspaceScope | None, source: object) -> None:
    """After the delete's sweep (the module docstring, steps 1 and 2): nothing when every object went. ``source``: the
    request's resolved membership (shared/workspace_routing.py ``workspace_payload``), None for the deployment's."""
    left = _left(refused)
    if not left:
        return
    _record(table, project_id, left, OBJECTS_LEFT_AT, workspace)
    function = os.environ.get('ASSIST_WORKER_FUNCTION', '')
    if not function or (workspace is not None and source is None):
        logger.error('A deleted project\'s objects were left and no retry could start', extra={
            'project_id': project_id, 'objects_left': left})
        return
    payload = {'action': RETRY_ACTION, 'project_id': project_id,
               'persona_ids': [str(each) for each in persona_ids][:MAX_PERSONA_IDS]}
    try:
        invoke_lambda_async(function, workspace_payload(payload, source))
    except Exception:
        # The delete itself is done: the record on its META says what is left.
        logger.exception('A deleted project\'s objects retry could not start', extra={'project_id': project_id})


def run(event: Mapping[str, Any], sweep: Sweep, table: Any) -> dict[str, Any]:
    """The twin's side (the module docstring): ``{status}`` ``cleared``, ``left``, ``skipped`` (no tombstone) or
    ``ignored`` (an event it refuses)."""
    refused, scope = message_scope(event)
    project_id, persona_ids = event.get('project_id'), event.get('persona_ids')
    if (refused or not isinstance(project_id, str) or not is_project_id(project_id)
            or not isinstance(persona_ids, list) or not all(isinstance(each, str) for each in persona_ids)):
        logger.error('A deleted project\'s objects retry event was refused')
        return {'status': 'ignored'}
    meta = table_view(scope, table).get_item(project_meta_key(project_id, workspace=scope),
                                             ConsistentRead=True).get('Item')
    if not is_project_tombstone(meta or {}):
        logger.warning('A project objects retry found no deleted project', extra={'project_id': project_id})
        return {'status': 'skipped'}
    left: dict[str, int] = {}
    for delay in BACKOFF_SECONDS:
        _sleep(delay)
        left = _left(sweep(project_id, list(persona_ids), scope))
        if not left:
            break
    _record(table, project_id, left, OBJECTS_RETRIED_AT, scope)
    if left:
        logger.error('A deleted project\'s objects are still left after its retries',
                     extra={'project_id': project_id, 'objects_left': left})
        metrics.add_metric(name='ProjectObjectsLeft', unit=MetricUnit.Count, value=sum(left.values()))
        return {'status': 'left', OBJECTS_LEFT: left}
    return {'status': 'cleared'}
