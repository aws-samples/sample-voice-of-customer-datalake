/**
 * What the workspace export and delete reach of the engineering scope's own workspace (3g3-c parts 3 and 4): its
 * partitions in voc-engineering and voc-agents, its folder in voc-eng-workspace, and the engineering parameters'
 * paths, only with the engineering agents and -c engineeringWorkspace naming an id (`workspaceEngineeringOf`), or,
 * for the delete alone, M4's discard of the migration's default with -c discardWorkspace (`discardEngineeringOf`).
 * The grants built on them are in workspace-delete-worker.ts (`grantEngineering`, `grantEngineeringAgents`) and
 * workspace-export-worker.ts (`grantEngineeringReads`).
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type { IConstruct } from 'constructs';

import { discardWorkspaceOf } from '../utils/discard-workspace';
import { engineeringWorkspaceOf } from '../utils/engineering-workspace';
import { WORKSPACE_DATA_PREFIX } from './core-buckets';
import { engineeringAgentsEnabled, engineeringParameterPrefix, engineeringTokenParameterPrefix } from './engineering-broker';

/** voc-engineering (3g3-c part 3, the `engineering` sweep): every partition of the engineering scope's ONE workspace id
 * (`-c engineeringWorkspace`, the literal id, never the any-id pattern). The table also holds the `default` originals
 * M2 leaves: the code sweeps only that id's partitions (lambda/jobs/workspace_delete/sweeps.py `ENGINEERING_SCOPE`, the
 * prefix filter and the per-key check), and LeadingKeys binds the writes to them. */
export function engineeringPartitionsOf(workspace: string): string[] {
  return [`WS#${workspace}#*`];
}

/** voc-eng-workspace: the engineering scope's one workspace id's folder, `ws/<id>/*`. */
export function engineeringObjectsOf(workspace: string): string {
  return `${WORKSPACE_DATA_PREFIX}${workspace}/*`;
}

/** voc-agents (3g3-c part 4, the `engineering_agents` sweep): the engineering scope's ONE id's own families, which the
 * engineering module keys outside `WS#{id}#` (lambda/engineering/connectors/connections.py `PARTITION`,
 * attestations.py, github_apps.py `SETUP_PARTITION`, lambda/shared/agents_store.py `ISSUE_RUN_PK` and
 * `ISSUE_TRIAGE_PK`). */
export function engineeringAgentPartitionsOf(workspace: string): string[] {
  return [`CONNECTIONS#${workspace}`, `CONNECTIONS#${workspace}#CI#*`, `CONNECTIONS#${workspace}#SETUP`,
    `ISSUE_RUN#${workspace}`, `ISSUE_TRIAGE#${workspace}`];
}

/** voc-agents: the deployment's own connections (`CONNECTIONS#default`, the `default` originals M2 leaves), which the
 * `engineering_agents` sweep reads, keys only and never deletes, to keep the parameters they name too. */
export const DEFAULT_ENGINEERING_CONNECTIONS = 'CONNECTIONS#default';

/** The engineering agents' table and bucket, the scope's workspace id and the engineering parameters' paths, given only
 * with -c engineeringAgents=true and -c engineeringWorkspace naming an id (the `engineering` and `engineeringAgents`
 * grants, and the export's engineering reads). */
export interface WorkspaceDeleteEngineering {
  /** voc-engineering: the engineering scope's rows, `WS#<id>#…`. */
  table: dynamodb.ITable;
  /** voc-eng-workspace: the engineering scope's objects, `ws/<id>/…`. */
  bucket: s3.IBucket;
  /** The engineering scope's workspace id (lib/utils/engineering-workspace.ts `engineeringWorkspaceOf`). */
  workspace: string;
  /** The engineering parameters' two paths (3g3-c part 4, the `engineeringAgents` grant): the connections'
   * (`/[<prefix>-]voc/engineering/`) and the write tokens' (`/[<prefix>-]voc/engineering-token/`),
   * engineering-broker.ts. */
  parameterPrefix: string;
  tokenParameterPrefix: string;
  /** M4's discard of the migration's default (-c discardWorkspace, lib/utils/discard-workspace.ts), the delete job's
   * alone: its job is told the id, and it gets no SSM grant. */
  discard?: true;
}

/** The engineering handles for `workspace`, or undefined without it or without the table and bucket. */
function engineeringFor(workspace: string | undefined, table: dynamodb.ITable | undefined,
  bucket: s3.IBucket | undefined, deploymentPrefix: string | undefined,
  discard: boolean): WorkspaceDeleteEngineering | undefined {
  return workspace !== undefined && table !== undefined && bucket !== undefined
    ? { table, bucket, workspace, parameterPrefix: engineeringParameterPrefix(deploymentPrefix),
      tokenParameterPrefix: engineeringTokenParameterPrefix(deploymentPrefix), ...(discard ? { discard: true } : {}) }
    : undefined;
}

/** The engineering table, bucket and scope id the workspace export and delete reach: only with the agents (`enabled`),
 * `scope`'s -c engineeringWorkspace naming a workspace id (lib/utils/engineering-workspace.ts `engineeringWorkspaceOf`:
 * undefined is the scope `default`, which no workspace is) and both given; else undefined, and neither job gets an
 * engineering statement or variable (3g3-c part 3). `deploymentPrefix` names the engineering parameters' paths. */
function workspaceEngineeringOf(scope: IConstruct, enabled: boolean, table: dynamodb.ITable | undefined,
  bucket: s3.IBucket | undefined, deploymentPrefix?: string): WorkspaceDeleteEngineering | undefined {
  return engineeringFor(enabled ? engineeringWorkspaceOf(scope) : undefined, table, bucket, deploymentPrefix, false);
}

/** What the workspace export (`exported`: the cut-over's scope, `workspaceEngineeringOf`) and the delete (`deleted`)
 * reach of the engineering data, only with the agents. The delete reaches the cut-over's scope too, or before it M4's
 * discard of the migration's default (lib/utils/discard-workspace.ts, -c discardWorkspace; the two refuse each other):
 * that one id, marked `discard` (its job is told the id and gets no SSM grant). The export never reaches a discard's. */
export function engineeringReachOf(scope: IConstruct, table: dynamodb.ITable | undefined,
  bucket: s3.IBucket | undefined, deploymentPrefix?: string): {
    exported: WorkspaceDeleteEngineering | undefined; deleted: WorkspaceDeleteEngineering | undefined;
  } {
  const enabled = engineeringAgentsEnabled(scope);
  const exported = workspaceEngineeringOf(scope, enabled, table, bucket, deploymentPrefix);
  // Read with or without the agents (a bad id, or the flag without the hard delete, fails the synth); used only with
  // them.
  const named = discardWorkspaceOf(scope);
  const discarded = enabled ? named : undefined;
  return { exported, deleted: exported ?? engineeringFor(discarded, table, bucket, deploymentPrefix, true) };
}
