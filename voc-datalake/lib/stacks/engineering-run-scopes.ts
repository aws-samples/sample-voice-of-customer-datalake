/**
 * The run-time scope rows of the engineering agents (8.00.00, every workspace's own: lambda/shared/
 * engineering_run_scopes.py), in voc-engineering, keyed by no workspace:
 *
 * - `RUN_SCOPE#<run_id>` / `META`: a run's routing row (its scope, `default` or a workspace id), create-only, written
 *   in the run start's transaction, never updated or deleted at run time; read where a run id alone arrives (the
 *   board, the broker, the report builder, the bus's router, the runtime);
 * - `RUN_SCOPES` / `<scope>#RUN#<run_id>`: the supervisor's registry of the scopes with active runs, one row per run it
 *   watches, written in the start's transaction and deleted at the run's release; the tick Queries the one partition.
 *
 * The grants, each held by `dynamodb:LeadingKeys` to those partitions alone: the start's puts (`grantRunScopeStart`),
 * the runtime's puts, tick Query and routing reads (`grantRunScopeRuntime`; its release's delete in `RUN_SCOPES` is in
 * the supervisor's one delete statement, beside the run registry's, engineering-runtime.ts), and a reader's GetItem of
 * a routing row (`grantRunScopeRead`; the board, the report builder and the router already read the table whole). And
 * the GitHub Apps' token function's read of an App's `removed` mark in voc-agents, for the deployment's and every
 * workspace's connections (`grantAppRemovedReads`).
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';

import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** A run's routing rows' partitions. LOCKSTEP with lambda/shared/engineering_run_scopes.py. */
export const RUN_SCOPE_PARTITIONS = 'RUN_SCOPE#*';
/** The registry of the scopes with active runs: one partition. LOCKSTEP with lambda/shared/engineering_run_scopes.py. */
export const RUN_SCOPES_PARTITION = 'RUN_SCOPES';

/** `actions` on `table`, only in `partitions`. */
function keyed(sid: string, actions: string[], table: dynamodb.ITable, partitions: string[]): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid, actions, resources: [table.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } },
  });
}

/** voc-engineering-start: a run's (and a restart's child run's) routing row and registry row, put in its start's
 *  transaction. */
export function grantRunScopeStart(role: iam.IRole, table: dynamodb.ITable): void {
  role.addToPrincipalPolicy(keyed('RunScopeRows', ['dynamodb:PutItem'], table,
    [RUN_SCOPE_PARTITIONS, RUN_SCOPES_PARTITION]));
}

/** The runtime (its `start_run` and tick): the start's puts, the routing row read, and in the registry alone the tick's
 *  Query. */
export function grantRunScopeRuntime(role: iam.IRole, table: dynamodb.ITable): void {
  role.addToPrincipalPolicy(keyed('RunScopeRows', ['dynamodb:GetItem', 'dynamodb:PutItem'], table,
    [RUN_SCOPE_PARTITIONS, RUN_SCOPES_PARTITION]));
  role.addToPrincipalPolicy(keyed('RunScopeRegistry', ['dynamodb:Query'], table, [RUN_SCOPES_PARTITION]));
}

/** A reader that finds a run's scope by its id alone (the broker): GetItem of the routing rows, nothing else. */
export function grantRunScopeRead(role: iam.IRole, table: dynamodb.ITable): void {
  role.addToPrincipalPolicy(keyed('RunScopeReads', ['dynamodb:GetItem'], table, [RUN_SCOPE_PARTITIONS]));
}

/** The connections' partitions the token function reads an App's row in (lambda/engineering/connectors/
 *  github_apps.py, `GITHUB_APP#<id>`): the deployment's (`default`, and with -c engineeringWorkspace its id, which the
 *  pattern spells) and every workspace's, one id's exact shape. */
export const APP_CONNECTION_PARTITIONS = ['CONNECTIONS#default', `CONNECTIONS#${WORKSPACE_ID_PATTERN}`];
/** What it reads of an App's row: its keys and its `removed` mark. */
const APP_REMOVED_ATTRIBUTES = ['pk', 'sk', 'removed'];

/** voc-engineering-app-tokens: GetItem of an App's row in voc-agents, held to its `removed` mark (a projection required),
 *  so a removed App signs no token for a workspace or the deployment. */
export function grantAppRemovedReads(role: iam.IRole, agentsTable: dynamodb.ITable): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'GitHubAppRemovedMarks', actions: ['dynamodb:GetItem'], resources: [agentsTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': APP_CONNECTION_PARTITIONS },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': APP_REMOVED_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      // A GetItem naming no attributes carries no `dynamodb:Attributes`: refused (the code sends a projection).
      Null: { 'dynamodb:Attributes': 'false' },
    },
  }));
}
