/**
 * What the workspace export and delete reach of the engineering scope's own workspace (3g3-c parts 3 and 4): its
 * partitions in voc-engineering and voc-agents, its folder in voc-eng-workspace, and the engineering parameters'
 * paths, only with the engineering agents and -c engineeringWorkspace naming an id (workspace-delete-worker.ts
 * `workspaceEngineeringOf`). The grants built on them are in workspace-delete-worker.ts (`grantEngineering`,
 * `grantEngineeringAgents`) and workspace-export-worker.ts (`grantEngineeringReads`).
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as s3 from 'aws-cdk-lib/aws-s3';

import { WORKSPACE_DATA_PREFIX } from './core-buckets';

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
}
