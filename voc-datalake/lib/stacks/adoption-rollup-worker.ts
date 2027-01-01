/**
 * The leadership view's daily rollup, `voc-adoption-rollup` (VocProcessingStack, 7.70.00; docs/leadership-view.md;
 * handler lambda/jobs/adoption_rollup/handler.py). Built like voc-cost-rollup (cost-rollup-worker.ts).
 *
 * At 03:05 UTC (an EventBridge rule: pay per use, no fixed cost) it rebuilds, for the deployment and every active
 * workspace, the last 24 months from the projects, and overwrites each scope's one whole item (sort key `latest`, no
 * TTL).
 *
 * Least privilege (lib/stacks/adoption-rollup-worker.test.ts pins every statement, and what the role may not do):
 *   - (8.00.00) lambda:InvokeFunction on itself only: an invocation whose deadline is reached hands the day's remaining
 *     scopes over to a new one (handler.py `handle_event`), so the deployment never starves the workspaces;
 *   - (8.00.00, decision #4) one GetItem in voc-aggregates, of voc-retention's conversations walk's mark alone
 *     (`CITEINDEX`, the attribute `scope_kinds_done_at`: lambda/jobs/retention/scope_kinds.py), once a run;
 *   - two GetItems, of the migration's freeze row in voc-workspaces (`MIGRATION#freeze`, its keys only:
 *     `grantMigrationFreezeRead`; while it is set the deployment's scope is left, 3h-M3s-6) and of the cut-over's
 *     mark (`MIGRATION#mark`, its keys and `migrated_to`: `grantMigrationMarkRead`; once the deployment moved its
 *     scope is left too, 7.581.00);
 *   - every other read is a Query (never a Scan, another GetItem or a batch read), each one held to its partitions and, but for
 *     the conversations' count, to the attributes it projects (`dynamodb:Attributes` and `dynamodb:Select`
 *     `SPECIFIC_ATTRIBUTES`: a Query that named no projection would read whole rows, and is refused):
 *       - voc-workspaces: the listing partition `WORKSPACES`, an id and a status;
 *       - voc-projects: the registries (`PROJECT_IDS`, `WS#<one id>#PROJECT_IDS`) and the project partitions
 *         (`PROJECT#*`, `WS#<one id>#PROJECT#*`), of `PROJECT_QUERY_ATTRIBUTES` only: keys, types, dates, how an
 *         artifact was made, a decision's verdict, date and evidence ids, a report's outcomes; the code projects a
 *         decision and a validation down to those (lambda/shared/adoption_rollup.py);
 *       - voc-conversations: its `gsi1-by-kind-updated-at` index, `assistant` only, and (8.00.00, decision #4) its
 *         `gsi2-by-scope-kind-updated-at`, the deployment's `assistant` and one workspace id's `WS#<id>#assistant`,
 *         each `dynamodb:Select` `COUNT`: the role can count conversations and read none (no title, no message, no
 *         person);
 *       - voc-agents: the listing index's `AGENTS` and `WS#<one id>#AGENTS` partitions (keys) and each agent's
 *         partition (`AGENT#*`, `WS#<one id>#AGENT#*`: keys and a run's `started_at`): since 8.00.00 a workspace's
 *         view counts its own agents' runs, in its own keys (jobs/adoption_rollup/handler.py `_agent_run_starts`);
 *   - voc-aggregates: PutItem only, held by `dynamodb:LeadingKeys` to `ADOPTION#ROLLUP` and `WS#<one id>#ADOPTION#ROLLUP`
 *     (no read, no update, no delete: a rerun overwrites the whole item);
 *   - no access to voc-feedback, no Bedrock: the job reads no feedback and calls no model;
 *   - the Core key, for the tables.
 * No reserved concurrency (a Workshop Studio account cannot spare one): two runs at once write the same whole items.
 * No async retry: the next day's run rebuilds a scope that was not written.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { Construct } from 'constructs';

import { grantScheduledRunRecord } from '../utils/scheduled-run-grant';
import { projectedGetItem, projectedQuery } from '../utils/table-write-grants';
import { createDailyJob, grantInvokeByName } from '../utils/worker-lambda';
import { grantMigrationFreezeRead, grantMigrationMarkRead } from '../utils/workspace-resolution-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';
import { CONVERSATIONS_BY_KIND_INDEX } from './memory-workers';

const ADOPTION_ROLLUP_FUNCTION_BASE_NAME = 'voc-adoption-rollup';
const ADOPTION_ROLLUP_MEMORY_MB = 512;
/** The rollup items' partitions in voc-aggregates (lambda/shared/adoption.py `rollup_partition`), one id per pattern. */
export const ADOPTION_PARTITIONS = ['ADOPTION#ROLLUP', `WS#${WORKSPACE_ID_PATTERN}#ADOPTION#ROLLUP`];
/** The project registries and partitions it Queries (lambda/shared/project_keys.py), one workspace id per pattern. */
export const PROJECT_QUERY_PARTITIONS = ['PROJECT_IDS', `WS#${WORKSPACE_ID_PATTERN}#PROJECT_IDS`, 'PROJECT#*',
  `WS#${WORKSPACE_ID_PATTERN}#PROJECT#*`];
/** What a project Query may read: a registry row's id and delete mark (shared/project_tables.py `REGISTRY_PROJECTION`)
 *  and lambda/shared/adoption_rollup.py `PROJECT_ATTRIBUTES` (the test holds the two lists equal). */
export const PROJECT_QUERY_ATTRIBUTES = ['pk', 'sk', 'deleted_at', 'document_type', 'document_id', 'created_at',
  'origin', 'edit_kind', 'imported_from', 'copied_from', 'ai_mode', 'synthetic', 'decision', 'validation', 'results'];
/** The agents listing index (lambda/shared/indexes.py `AGENTS_LISTING_INDEX`, core-stack.ts). */
const AGENTS_LISTING_INDEX = 'gsi1-by-agents-listing';
/** The agents listing partitions it Queries (shared/agents_store.py `AGENTS_GSI_PK`, shared/ws_repo.py
 *  `agents_index_pk`), one workspace id per pattern. */
export const AGENT_LISTING_PARTITIONS = ['AGENTS', `WS#${WORKSPACE_ID_PATTERN}#AGENTS`];
/** The agent partitions whose runs it Queries (`AGENT#{id}`, `WS#{ws}#AGENT#{id}`), one workspace id per pattern. */
export const AGENT_RUN_PARTITIONS = ['AGENT#*', `WS#${WORKSPACE_ID_PATTERN}#AGENT#*`];
/** (8.00.00, decision #4) voc-conversations' per-scope index (lambda/shared/indexes.py
 *  `CONVERSATIONS_BY_SCOPE_KIND_INDEX`, core-stack.ts) and the partitions its count reads: the deployment's and one
 *  workspace id's (lambda/shared/conversations.py `scope_kind`). */
export const CONVERSATIONS_BY_SCOPE_KIND_INDEX = 'gsi2-by-scope-kind-updated-at';
export const SCOPE_KIND_PARTITIONS = ['assistant', `WS#${WORKSPACE_ID_PATTERN}#assistant`];
/** voc-retention's conversations walk's row in voc-aggregates (lambda/shared/review_citations.py `WALK_STATE_KEY`)
 *  and the one attribute the rollup reads of it, its mark (`WALK_SCOPE_KINDS_DONE`): never its cursors, which hold
 *  conversation keys. */
export const WALK_STATE_PARTITION = 'CITEINDEX';
export const WALK_MARK_ATTRIBUTES = ['pk', 'sk', 'scope_kinds_done_at'];
/** The partition of voc-workspaces that lists every workspace (lambda/shared/platform_workspaces.py `LISTING_PK`). */
const WORKSPACE_LISTING_PK = 'WORKSPACES';

export interface AdoptionRollupWorkerProps {
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  aggregatesTable: dynamodb.ITable;
  projectsTable: dynamodb.ITable;
  workspacesTable: dynamodb.ITable;
  conversationsTable: dynamodb.ITable;
  agentsTable: dynamodb.ITable;
}

/** The rollup's reads: every one a Query, each held to its partitions and attributes (or, the conversations, a count). */
function grantRollupReads(role: iam.Role, props: AdoptionRollupWorkerProps): void {
  const { projectsTable, workspacesTable, conversationsTable, agentsTable, aggregatesTable } = props;
  role.addToPolicy(projectedQuery('QueryWorkspaceListing', workspacesTable.tableArn, [WORKSPACE_LISTING_PK],
    ['pk', 'sk', 'workspace_id', 'status']));
  // The deployment's scope is left while the migration's freeze is set, or once the deployment moved (handler.py
  // `handle_event`, 7.581.00): the freeze row and the mark. The run is recorded first and ended after (handler.py
  // `lambda_handler`, shared/scheduled_runs.py).
  grantMigrationFreezeRead(role, workspacesTable);
  grantMigrationMarkRead(role, workspacesTable);
  grantScheduledRunRecord(role, props.aggregatesTable, 'adoption_rollup');
  role.addToPolicy(projectedQuery('QueryProjects', projectsTable.tableArn, PROJECT_QUERY_PARTITIONS,
    PROJECT_QUERY_ATTRIBUTES));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'CountAssistantConversations',
    actions: ['dynamodb:Query'],
    resources: [`${conversationsTable.tableArn}/index/${CONVERSATIONS_BY_KIND_INDEX}`],
    conditions: {
      'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['assistant'] },
      // A count only: DynamoDB answers how many, never a conversation.
      StringEquals: { 'dynamodb:Select': 'COUNT' },
    },
  }));
  // (8.00.00, decision #4) Once voc-retention's walk has given every assistant conversation its `scope_kind` (its
  // mark, one attribute of one row), each scope's count reads its own partition of the per-scope index, a count again.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'CountScopeConversations',
    actions: ['dynamodb:Query'],
    resources: [`${conversationsTable.tableArn}/index/${CONVERSATIONS_BY_SCOPE_KIND_INDEX}`],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': SCOPE_KIND_PARTITIONS },
      StringEquals: { 'dynamodb:Select': 'COUNT' },
    },
  }));
  role.addToPolicy(projectedGetItem('ReadConversationsWalkMark', aggregatesTable.tableArn, [WALK_STATE_PARTITION],
    WALK_MARK_ATTRIBUTES, ['dynamodb:Attributes']));
  // The deployment's agents and each workspace's own (8.00.00), one workspace id per pattern.
  role.addToPolicy(projectedQuery('QueryAgentListing', `${agentsTable.tableArn}/index/${AGENTS_LISTING_INDEX}`,
    AGENT_LISTING_PARTITIONS, ['pk', 'sk', 'gsi1pk', 'gsi1sk']));
  role.addToPolicy(projectedQuery('QueryAgentRuns', agentsTable.tableArn, AGENT_RUN_PARTITIONS,
    ['pk', 'sk', 'started_at']));
}

export function createAdoptionRollupWorker(scope: Construct, id: string, props: AdoptionRollupWorkerProps): lambda.Function {
  // 03:05 UTC daily, after the cost rollup (02:15): the day before is over in every timezone the view reports in UTC.
  return createDailyJob(scope, id, props, {
    job: 'adoption_rollup', baseName: ADOPTION_ROLLUP_FUNCTION_BASE_NAME, fnId: 'AdoptionRollup',
    memorySize: ADOPTION_ROLLUP_MEMORY_MB, daily: { hour: '3', minute: '5' }, partitions: ADOPTION_PARTITIONS,
    grant: (role, worker) => {
      grantRollupReads(role, props);
      // Its hand-over (8.00.00): an async invoke of itself, by its own name, nothing else.
      grantInvokeByName(cdk.Stack.of(worker), role, [props.uniqueName(ADOPTION_ROLLUP_FUNCTION_BASE_NAME)], 'InvokeItself');
    },
    environment: {
      AGGREGATES_TABLE: props.aggregatesTable.tableName,
      PROJECTS_TABLE: props.projectsTable.tableName,
      WORKSPACES_TABLE: props.workspacesTable.tableName,
      CONVERSATIONS_TABLE: props.conversationsTable.tableName,
      AGENTS_TABLE: props.agentsTable.tableName,
    },
  });
}
