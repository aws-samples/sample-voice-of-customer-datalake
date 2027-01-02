"""A workspace's agent or workflow deleted for good (8.00.00, G118; TENETS.md D5; docs/autonomous-agents.md,
"Deleting").

``DELETE /agents/{id}`` and ``DELETE /workflows/{id}`` archive (never delete): the row is hidden, disabled and
read-only, its runs and revisions kept. With ``?permanent=true`` a workspace's admin (the archive's own gate,
shared/agents_gate.py ``require_agents_admin``) deletes an ARCHIVED one of that workspace for good:

1. refused, writing nothing, unless it is archived (409 ``not_archived``: the archive is the step before, so no
   active agent or flow goes in one call), is no engineering agent or flow (409 ``engineering_kept``: their runs live
   in voc-engineering, with their own export and erasure), has no run live (an agent's run queued, running or
   waiting for a decision: 409 ``run_live``) and (a workflow) is named by no agent of the workspace, archived ones
   included (409 ``workflow_in_use``); the deployment's own agents and workflows keep their archive (400
   ``workspace_only``);
2. recorded FIRST in the workspace's own audit, ``AUDIT#WS#{ws}`` in voc-workspaces (kind ``agent_deleted`` or
   ``workflow_deleted``: the actor ``{sub, kind}``, the id, how many runs or revisions go, the time; ids and counts
   only), a new row per attempt; a record that cannot be written deletes nothing (shared/delete_audit.py
   ``refuse_unrecorded_delete``: the 503 ``delete_not_recorded``). voc-agents holds only the engineering audit's
   rows among audit rows (since 8.00.00's decision #14, the Agents API's own partitions, under the audit-row guard), so
   this record lives where every workspace's own audit does;
3. then its rows, every one through the workspace layer (shared/ws_repo.py ``ws_table``, which refuses a key
   outside the workspace): an agent's runs' journals (``WS#{ws}#RUN#{run}``: events and the crew's messages), its own
   partition but its ``META`` (its runs' rows, its pause history), and its ``META`` last, conditional on its still
   being archived with no run lock (its pause history written since 8.00.00, stream A4, is in an audit partition of
   its own, ``WS#{ws}#AUDIT#agent#{id}``, the person by their sub alone: kept, as every audit row, which no role may
   delete); a workflow's revisions, then its ``CURRENT`` row last, conditional on its still
   being archived. A delete stopped part way (a timeout, a throttle) leaves the agent or workflow there, archived, to
   delete again, recorded again;
4. its rows in the workspace's registry (``WS#{ws}#AGENT_REGISTRY``: ``AGENT#{id}``, each ``RUN#{run}``,
   ``WORKFLOW#{id}``) are KEPT: the export and the hard delete walk the registry and find the partitions empty, and a
   row a racing writer put there meanwhile is still found by the hard delete. A seeded agent stays deleted: its seed
   marker (``SEED#…``) is create-only, so it is never seeded again.

Load: one Query (a key and two attributes a row, a page per 1 MB) of the agent's partition, read once for the checks
and the delete, and one of each run's journal or the workflow's partition; BatchWriteItem of their keys (25 a
request), one conditional DeleteItem of the last row, one PutItem of the record.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final

from botocore.exceptions import BotoCoreError, ClientError

from shared import agents_store as store
from shared import workflow_schema
from shared.agent_run_decisions import RUN_NEEDS_HUMAN
from shared.aws import is_conditional_check_failure
from shared.delete_audit import refuse_unrecorded_delete
from shared.exceptions import ConflictError, ValidationError
from shared.request_body import query_flag
from shared.tables import configured_table, get_workspaces_table
from shared.workspace import put_workspace_audit_row
from shared.ws_repo import WorkspaceScope, WorkspaceTable, agent_pk, agent_run_pk, workflow_pk, ws_table

__all__ = ['delete_agent', 'delete_workflow', 'wants_permanent']

#: The query parameter that asks for the delete for good, and the words it takes (any case; absent = the archive).
PERMANENT_PARAM: Final = 'permanent'
#: The kinds of the records in the workspace's audit.
AGENT_DELETED: Final = 'agent_deleted'
WORKFLOW_DELETED: Final = 'workflow_deleted'
#: An agent's runs that are still live: none of them may lose its rows while it runs or waits for a person.
LIVE_RUN_STATUSES: Final = frozenset({*store.ACTIVE_RUN_STATUSES, RUN_NEEDS_HUMAN})

WORKSPACE_ONLY: Final = ("Only a workspace's agents and workflows are deleted for good; the deployment's are "
                         'archived')
NOT_ARCHIVED: Final = 'Archive it first: only an archived agent or workflow is deleted for good'
ENGINEERING_KEPT: Final = ("An engineering agent or flow is archived, never deleted: its runs are the engineering "
                           "agents'")
RUN_LIVE: Final = 'A run of this agent is still live (queued, running or waiting for a decision); end it first'
CHANGED: Final = 'It changed while it was being deleted (turned back on, or a run started); try again'


def wants_permanent(params: Mapping[str, Any] | None) -> bool:
    """``?permanent=``: absent = the archive (False); true/false or 1/0 (any case); anything else is a 400."""
    return query_flag(params, PERMANENT_PARAM)


def _require_workspace(workspace: WorkspaceScope | None) -> WorkspaceScope:
    if workspace is None:
        raise ValidationError(WORKSPACE_ONLY, code='workspace_only')
    return workspace


def _record(workspace: WorkspaceScope, kind: str, fields: Mapping[str, Any]) -> None:
    """The delete's row in the workspace's own audit, BEFORE anything is deleted; the 503 when it cannot be written."""
    try:
        put_workspace_audit_row(configured_table(get_workspaces_table(), 'Workspaces'), workspace.ws, kind, fields)
    except (ClientError, BotoCoreError) as error:
        refuse_unrecorded_delete(kind, error)


def _rows(view: WorkspaceTable, partition: str) -> list[dict[str, Any]]:
    """Every row of ``partition``, strongly consistent, with its key and the two attributes the checks read alone
    (``status``, ``run_id``)."""
    return list(view.iter_query('pk', partition, ProjectionExpression='pk, sk, run_id, #status', ConsistentRead=True,
                                ExpressionAttributeNames={'#status': 'status'}))


def _keys(rows: list[dict[str, Any]], *, but: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """The keys of ``rows``, ``but`` left out (the row deleted last)."""
    keys = [{'pk': row['pk'], 'sk': row['sk']} for row in rows]
    return [key for key in keys if key != but]


def _delete_last(view: WorkspaceTable, key: Mapping[str, Any], condition: str, values: Mapping[str, Any]) -> None:
    """Delete the row that holds the rest (an agent's ``META``, a workflow's ``CURRENT``) only while ``condition``
    still holds; a 409 when it no longer does (nothing of it is lost: its other rows are already gone, it is there)."""
    try:
        view.delete_item(key, ConditionExpression=condition, ExpressionAttributeNames={'#status': 'status'},
                         ExpressionAttributeValues=dict(values))
    except ClientError as error:
        if is_conditional_check_failure(error):
            raise ConflictError(CHANGED, code='changed') from error
        raise


def _refuse_agent(agent: Mapping[str, Any], runs: list[dict[str, Any]]) -> None:
    if agent.get('status') != store.AGENT_STATUS_ARCHIVED:
        raise ConflictError(NOT_ARCHIVED, code='not_archived')
    if store.is_engineering_agent(agent):
        raise ConflictError(ENGINEERING_KEPT, code='engineering_kept')
    if agent.get('active_run_id') or any(run.get('status') in LIVE_RUN_STATUSES for run in runs):
        raise ConflictError(RUN_LIVE, code='run_live')


def delete_agent(table: Any, agent: Mapping[str, Any], *, workspace: WorkspaceScope | None,
                 actor: Mapping[str, str]) -> dict[str, Any]:
    """Delete the workspace's archived ``agent`` (its ``META`` as read) for good (the module docstring); the answer."""
    scope = _require_workspace(workspace)
    view = ws_table(scope, table)
    agent_id = str(agent['agent_id'])
    rows = _rows(view, agent_pk(scope, agent_id))
    runs = [row for row in rows if str(row['sk']).startswith('RUN#')]
    _refuse_agent(agent, runs)
    run_ids = sorted({str(run['run_id']) for run in runs if store.is_run_id(run.get('run_id'))})
    _record(scope, AGENT_DELETED, {'actor': dict(actor), 'agent_id': agent_id, 'runs': len(run_ids)})
    for run_id in run_ids:
        view.batch_delete(_keys(_rows(view, agent_run_pk(scope, run_id))))
    meta = store.agent_key(agent_id, workspace=scope)
    view.batch_delete(_keys(rows, but=meta))
    _delete_last(view, meta, '#status = :archived AND attribute_not_exists(active_run_id)',
                 {':archived': store.AGENT_STATUS_ARCHIVED})
    return {'success': True, 'deleted': agent_id, 'runs_deleted': len(run_ids)}


def is_engineering_flow(workflow: Mapping[str, Any]) -> bool:
    """A stored workflow that is an engineering flow (voc-workflow/2), which no agent runs (by its decoded top level:
    a step's params may hold any key, so the stored text alone cannot tell)."""
    definition = workflow_schema.decode_definition(workflow.get('definition')) or {}
    return definition.get('schema') == workflow_schema.SCHEMA_V2


def _refuse_workflow(table: Any, workflow: Mapping[str, Any], workflow_id: str, scope: WorkspaceScope) -> None:
    if workflow.get('builtin') or workflow_id == workflow_schema.DEFAULT_WORKFLOW_ID:
        raise ConflictError('The built-in workflow cannot be deleted', code='builtin')
    if not store.is_archived_workflow(workflow):
        raise ConflictError(NOT_ARCHIVED, code='not_archived')
    if is_engineering_flow(workflow):
        raise ConflictError(ENGINEERING_KEPT, code='engineering_kept')
    users = sorted(str(agent.get('name') or agent.get('agent_id'))
                   for agent in store.list_agents(table, workspace=scope) if agent.get('workflow_id') == workflow_id)
    if users:
        raise ConflictError(f"The workflow is used by {', '.join(users)}; delete those agents or change their "
                            'workflow first', code='workflow_in_use')


def delete_workflow(table: Any, workflow_id: str, workflow: Mapping[str, Any], *, workspace: WorkspaceScope | None,
                    actor: Mapping[str, str]) -> dict[str, Any]:
    """Delete the workspace's archived workflow ``workflow_id`` (``workflow``: its ``CURRENT`` row as read) for good
    (the module docstring); the answer. A flow that calls another is an engineering flow, refused here, so no flow of
    the workspace calls it."""
    scope = _require_workspace(workspace)
    _refuse_workflow(table, workflow, workflow_id, scope)
    view = ws_table(scope, table)
    current = store.workflow_current_key(workflow_id, workspace=scope)
    revisions = _keys(_rows(view, workflow_pk(scope, workflow_id)), but=current)
    _record(scope, WORKFLOW_DELETED, {'actor': dict(actor), 'workflow_id': workflow_id,
                                      'revisions': len(revisions)})
    view.batch_delete(revisions)
    _delete_last(view, current, '#status = :archived', {':archived': store.WORKFLOW_STATUS_ARCHIVED})
    return {'success': True, 'deleted': workflow_id, 'revisions_deleted': len(revisions)}
