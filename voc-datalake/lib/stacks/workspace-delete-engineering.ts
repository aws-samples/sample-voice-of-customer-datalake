/**
 * What the workspace export and delete reach of a workspace's engineering data (3g3-c parts 3 and 4; since 8.00.00
 * every workspace's, each having its own engineering agents keyed by its id, shared/engineering_scope.py `scope_of`):
 * its partitions in voc-engineering and voc-agents, its folder in voc-eng-workspace, and the engineering parameters'
 * paths, with the engineering agents (`engineeringReachOf`). Every pattern names one workspace id's shape
 * (`WORKSPACE_ID_PATTERN`, exactly the 26 characters of one id, never a bare `*`), so no grant reaches the deployment's
 * own `default` scope; the jobs' code holds each to the workspace it handles (its prefix filter and key check). M4's
 * discard of the migration's default (-c discardWorkspace) is the delete's alone, told its id (`discard`).
 * The grants built on them are in workspace-delete-worker.ts (`grantEngineering`, `grantEngineeringAgents`) and
 * workspace-export-worker.ts (`grantEngineeringReads`).
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type { IConstruct } from 'constructs';

import { DISCARD_ENGINEERING_ENV, discardWorkspaceOf } from '../utils/discard-workspace';
import { engineeringWorkspaceOf } from '../utils/engineering-workspace';
import { WORKSPACE_DATA_PREFIX, WORKSPACE_ID_PATTERN } from './core-buckets';
import {
  engineeringAgentsEnabled, engineeringParameterPrefix, engineeringTokenParameterPrefix, WORKSPACE_PARAMETERS_SEGMENT,
} from './engineering-broker';
import { kiroKeyParameterName, workspaceKiroKeyParameterName } from './engineering-kiro';
import { RUN_SCOPES_PARTITION, RUN_SCOPE_PARTITIONS } from './engineering-run-scopes';

/** voc-engineering (3g3-c part 3, the `engineering` sweep): every partition of `workspace` (a workspace id, or the
 * any-one-id pattern the grants name). The table also holds the deployment's `default` scope and every other
 * workspace's rows: the code sweeps only the deleted workspace's partitions (lambda/jobs/workspace_delete/sweeps.py,
 * the prefix filter and the per-key check), and LeadingKeys binds the writes to one workspace id's shape. */
export function engineeringPartitionsOf(workspace: string): string[] {
  return [`WS#${workspace}#*`];
}

/** voc-eng-workspace: `workspace`'s folder, `ws/<id>/*`. */
export function engineeringObjectsOf(workspace: string): string {
  return `${WORKSPACE_DATA_PREFIX}${workspace}/*`;
}

/** voc-agents (3g3-c part 4, the `engineering_agents` sweep): `workspace`'s own families, which the engineering module
 * keys outside `WS#{id}#` (lambda/engineering/connectors/connections.py `PARTITION`, attestations.py, github_apps.py
 * `SETUP_PARTITION`, lambda/shared/agents_store.py `ISSUE_RUN_PK` and `ISSUE_TRIAGE_PK`) and (8.00.00, W7d) its Kiro
 * key's models listings (lambda/shared/engineering_kiro_listing.py `listing_partition`: `KIRO_LISTING#<id>`, never
 * the deployment's `KIRO_LISTING#engineering`). */
export function engineeringAgentPartitionsOf(workspace: string): string[] {
  return [`CONNECTIONS#${workspace}`, `CONNECTIONS#${workspace}#CI#*`, `CONNECTIONS#${workspace}#SETUP`,
    `ISSUE_RUN#${workspace}`, `ISSUE_TRIAGE#${workspace}`, `KIRO_LISTING#${workspace}`];
}

/** (8.00.00, stream A2) voc-agents: `workspace`'s connections' audit partition (lambda/shared/
 * engineering_agents_partitions.py `connections_audit_pk`), an audit partition the hard delete keeps and the export
 * reads. */
export function engineeringConnectionsAuditPartitionOf(workspace: string): string {
  return `WS#${workspace}#AUDIT#engineering#connections`;
}

/** (8.00.00, W7d) voc-agents: the engineering families of `workspace` its export reads (lambda/jobs/workspace_export/
 * engineering_agents.py `own_partitions` and the attestations): the delete's but the App setup's one-time states and the
 * Kiro listings, which no export holds, and (stream A2) the connections' audit partition, which no delete touches. */
export function engineeringExportedAgentPartitionsOf(workspace: string): string[] {
  return [...engineeringAgentPartitionsOf(workspace)
    .filter((partition) => !partition.endsWith('#SETUP') && !partition.startsWith('KIRO_LISTING#')),
  engineeringConnectionsAuditPartitionOf(workspace)];
}

/** voc-agents: the deployment's own connections (`CONNECTIONS#default`), which the `engineering_agents` sweep reads,
 * keys only and never deletes, to keep the parameters they name too. */
export const DEFAULT_ENGINEERING_CONNECTIONS = 'CONNECTIONS#default';

/** voc-engineering (8.00.00): the runs' routing rows, keyed by no workspace (engineering-run-scopes.ts), whose deleted
 * workspace's rows the `engineering` sweep deletes, each only while it names that workspace
 * (lambda/jobs/workspace_delete/engineering_routing.py). */
export const ENGINEERING_ROUTING_PARTITIONS = [RUN_SCOPE_PARTITIONS, RUN_SCOPES_PARTITION] as const;

/** The engineering agents' table and bucket, the workspace segment the grants name and the engineering parameters'
 * paths, given with the engineering agents (the `engineering` and `engineeringAgents` grants, and the export's
 * engineering reads). */
export interface WorkspaceDeleteEngineering {
  /** voc-engineering: a workspace's rows, `WS#<id>#…`. */
  table: dynamodb.ITable;
  /** voc-eng-workspace: a workspace's objects, `ws/<id>/…`. */
  bucket: s3.IBucket;
  /** The workspace segment every grant names: any one workspace id (`WORKSPACE_ID_PATTERN`). */
  workspace: string;
  /** The engineering parameters' two paths (3g3-c part 4, the `engineeringAgents` grant): the connections'
   * (`/[<prefix>-]voc/engineering/`) and the write tokens' (`/[<prefix>-]voc/engineering-token/`),
   * engineering-broker.ts. */
  parameterPrefix: string;
  tokenParameterPrefix: string;
  /** (8.00.00, W5b) The Kiro API key's parameter (the deployment's name, `/[<prefix>-]voc/engineering-kiro/api-key`),
   * the delete's only (since W7d whatever the harness: a key stored while a role ran on Kiro outlives a switch to the
   * native harness): it removes a workspace's own segment there (`…/engineering-kiro/ws/<id>/…`). */
  kiroKeyParameter?: string;
  /** (W7d) With -c engineeringWorkspace (lib/utils/engineering-workspace.ts): the deployment's own engineering scope is
   * default's workspace, whose delete removes the deployment-named credentials its own rows name (made after the
   * cut-over), so its `ssm:DeleteParameters` reaches the two paths whole; without it, only the workspaces' segments. */
  deploymentCredentials?: boolean;
  /** M4's discard of the migration's default (-c discardWorkspace, lib/utils/discard-workspace.ts): its id, told to
   * the delete job alone, whose sweeps keep every engineering credential of a discard (sweeps.py). */
  discard?: string;
}

/**
 * What the workspace export (`exported`) and delete (`deleted`) reach of the engineering data: with the agents and the
 * table and bucket given, every workspace's (`WORKSPACE_ID_PATTERN`); else undefined, and neither job gets an
 * engineering statement or variable. The delete is also told M4's discard id when -c discardWorkspace names one
 * (lib/utils/discard-workspace.ts, read with or without the agents: a bad id fails the synth); the export never is.
 * `deploymentPrefix` names the engineering parameters' paths.
 */
export function engineeringReachOf(scope: IConstruct, table: dynamodb.ITable | undefined,
  bucket: s3.IBucket | undefined, deploymentPrefix?: string): {
    exported: WorkspaceDeleteEngineering | undefined; deleted: WorkspaceDeleteEngineering | undefined;
  } {
  const discard = discardWorkspaceOf(scope);
  if (!engineeringAgentsEnabled(scope) || table === undefined || bucket === undefined) {
    return { exported: undefined, deleted: undefined };
  }
  const exported: WorkspaceDeleteEngineering = { table, bucket, workspace: WORKSPACE_ID_PATTERN,
    parameterPrefix: engineeringParameterPrefix(deploymentPrefix),
    tokenParameterPrefix: engineeringTokenParameterPrefix(deploymentPrefix) };
  // (the export reads no credential: only the delete is told the Kiro key's name, W7d whatever the harness)
  const deleted: WorkspaceDeleteEngineering = { ...exported,
    kiroKeyParameter: kiroKeyParameterName(exported.parameterPrefix),
    ...(engineeringWorkspaceOf(scope) === undefined ? {} : { deploymentCredentials: true }) };
  return { exported, deleted: discard === undefined ? deleted : { ...deleted, discard } };
}

/**
 * (8.00.00, W7d) The workspace's own segment of each engineering path, as parameter names without their leading `/`
 * and with no trailing one: `…/engineering/ws/<id>`, `…/engineering-token/ws/<id>` and, told the Kiro key's name,
 * `…/engineering-kiro/ws/<id>` (`<id>` the grants' one-id pattern). LOCKSTEP with
 * lambda/jobs/workspace_delete/engineering_credentials.py `segment_paths`.
 */
function engineeringSegmentsOf(engineering: WorkspaceDeleteEngineering): string[] {
  const segment = (prefix: string) => `${prefix.slice(1)}${WORKSPACE_PARAMETERS_SEGMENT}${engineering.workspace}`;
  const kiro = engineering.kiroKeyParameter === undefined ? []
    : [workspaceKiroKeyParameterName(engineering.parameterPrefix, engineering.workspace).slice(1).replace(/\/[^/]+$/, '')];
  return [segment(engineering.parameterPrefix), segment(engineering.tokenParameterPrefix), ...kiro];
}

/** A parameter's (or a path's) ARN in `stack`'s account and region, `resourceName` without its leading `/`. */
export function parameterArn(stack: cdk.Stack, resourceName: string): string {
  return stack.formatArn({ service: 'ssm', resource: 'parameter', resourceName, arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME });
}

/**
 * (W7d) The paths the delete's `ssm:GetParametersByPath` names: each of the workspace's own segments, exactly
 * (Parameter Store authorizes that call against the path the request names, so nothing above a segment is listed).
 */
export function engineeringListedSegments(stack: cdk.Stack, engineering: WorkspaceDeleteEngineering): string[] {
  return engineeringSegmentsOf(engineering).map((path) => parameterArn(stack, path));
}

/**
 * The parameters the delete's `ssm:DeleteParameters` reaches (workspace-delete-worker.ts `grantEngineeringAgents`):
 * since W7d everything under a workspace's own segments (`…/ws/<id>/*`, one id's shape), never the deployment's own
 * names; and only with -c engineeringWorkspace (`deploymentCredentials`) the connections' and write tokens' paths
 * whole, for default's delete, whose own credentials made after the cut-over carry the deployment's names (the code
 * deletes only the names its rows give, never one a `default` original gives too). Never the deployment's Kiro key.
 */
export function engineeringDeletedParameters(stack: cdk.Stack, engineering: WorkspaceDeleteEngineering): string[] {
  const segments = engineeringSegmentsOf(engineering).map((path) => parameterArn(stack, `${path}/*`));
  if (engineering.deploymentCredentials !== true) return segments;
  const paths = [engineering.parameterPrefix, engineering.tokenParameterPrefix]
    .map((path) => parameterArn(stack, `${path.slice(1)}*`));
  return [...segments, ...paths];
}

/** The delete job's engineering environment (lambda/jobs/workspace_delete/handler.py): the table and bucket, the
 *  parameters' paths (3g3-c part 4), the Kiro key's name with a role on Kiro (W5b) and M4's discard id. */
export function engineeringDeleteEnvironment(engineering: WorkspaceDeleteEngineering): Record<string, string> {
  return {
    ENGINEERING_TABLE: engineering.table.tableName,
    ENGINEERING_WORKSPACE_BUCKET: engineering.bucket.bucketName,
    ENGINEERING_PARAMETER_PREFIX: engineering.parameterPrefix,
    ENGINEERING_TOKEN_PARAMETER_PREFIX: engineering.tokenParameterPrefix,
    ...(engineering.kiroKeyParameter === undefined ? {} : { ENGINEERING_KIRO_KEY_PARAMETER: engineering.kiroKeyParameter }),
    ...(engineering.discard === undefined ? {} : { [DISCARD_ENGINEERING_ENV]: engineering.discard }),
  };
}
