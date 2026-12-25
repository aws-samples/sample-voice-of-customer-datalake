/**
 * A workspace's hard delete, `voc-workspace-delete` (VocProcessingStack, docs/multi-workspace.md "Export and delete",
 * steps 3 and 4; handler lambda/jobs/workspace_delete/handler.py). Built like voc-workspace-export
 * (workspace-export-worker.ts): its own construct, invoked by name from the workspaces API in VocApiStack (Processing
 * deploys first; lib/stacks/api-workspace-delete.ts grants that invoke), and by itself at a hand-over.
 *
 * Its own role, exactly what its code calls (lib/stacks/workspace-delete-worker.test.ts pins every statement): the
 * sweeps' grants (lib/utils/workspace-delete-grants.ts, by sweep, each statement once), and for the job itself:
 *   - voc-workspaces: UpdateItem on its job rows (`WSDELETE`: the generation claim, the progress, the outcome), Query
 *     of a workspace's `WS#{one id}` (its META's status), PutItem and GetItem on `AUDIT#workspace-deletes` only (the
 *     completed row, read back after a retried put);
 *   - voc-aggregates: GetItem and UpdateItem of the migration lock's one row (`MIGRATION#lock`, M4's discard: the job
 *     holds it page by page while it deletes the migration's default, lambda/jobs/workspace_delete/discard_lock.py);
 *   - KMS (the tables' and the raw bucket's key; its S3 calls on the raw and the import bucket decrypt nothing), with
 *     kms:Decrypt denied where kms:ViaService is SSM; its own invoke. No Scan but the one keys-only Scan of
 *     voc-engineering with the engineering agents (the `engineering` grant, `grantEngineering`: the code keeps it to
 *     the deleted workspace's keys by its prefix filter and per-key check), no table
 *     delete, no SSM decrypt.
 *
 * Reserved concurrency 2 (free): one invocation runs per deleting workspace (the job row's generation claim), and two
 * workspaces deleting at once is far more than a deployment needs; a third waits in Lambda's throttling retries.
 * No async retry (`retryAttempts: 0`: a retried generation would race its own claim), and an invoke older than 40
 * minutes is dropped, never run late: a dropped hand-over leaves the job row's `progress_at` behind, and an hour later
 * the job reads failed and a platform admin resumes it (POST /platform/workspaces/{ws}/delete/resume).
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import { Construct } from 'constructs';

import { byCodeUnit } from '../utils/compare';
import { deletesFirst } from '../utils/deletes-first';
import { DISCARD_ENGINEERING_ENV } from '../utils/discard-workspace';
import { WORKSPACE_DELETE_FUNCTION_BASE_NAME } from '../utils/function-names';
import { PY_LAMBDA_ASSET_EXCLUDES, WORKER_TREE_ASSET_EXCLUDES } from '../utils/lambda-asset-excludes';
import { LOG_RETENTION } from '../utils/log-retention';
import { grantMigrationLockHold } from '../utils/migration-lock-grant';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { AGENTS_ON_PARTITIONS, type DeleteGrant, deleteGrants, PLAN_GRANTS } from '../utils/workspace-delete-grants';
import { WORKSPACE_HARD_DELETE_ENV } from '../utils/workspace-hard-delete';
import { grantInvokeByName, workerRole } from '../utils/worker-lambda';
import { workspaceParameterEnv } from '../utils/workspace-secrets';
import { WORKSPACE_ID_PATTERN, WORKSPACE_OBJECTS_PREFIX } from './core-buckets';
import { S3_IMPORT_BUCKET_ENV } from './ingestion-stack';
import {
  DEFAULT_ENGINEERING_CONNECTIONS, ENGINEERING_ROUTING_PARTITIONS, engineeringAgentPartitionsOf, engineeringObjectsOf,
  engineeringPartitionsOf, type WorkspaceDeleteEngineering,
} from './workspace-delete-engineering';

/** Path-style handler: the bundle keeps `jobs/workspace_delete/` with `shared/` beside `jobs/`. */
const DELETE_HANDLER = 'jobs/workspace_delete/handler.lambda_handler';
/** At most this many deletes' invocations run at once in the deployment (reserved concurrency costs nothing). */
export const WORKSPACE_DELETE_RESERVED_CONCURRENCY = 2;
/** An invoke older than this is dropped, never run late (the header). */
export const WORKSPACE_DELETE_MAX_EVENT_AGE_MINUTES = 40;
/** Paged deletes and one tombstone put per item: I/O-bound. */
const DELETE_MEMORY_MB = 1024;
/** One workspace's partitions: every one (`#*`), and the workspace's own control partition (exactly `WS#{id}`). */
const ONE = WORKSPACE_ID_PATTERN;
const WORKSPACE_PARTITIONS = `WS#${ONE}#*`;
const WORKSPACE_CONTROL_PARTITION = `WS#${ONE}`;
/** The delete's job rows and the platform's delete audit partition in voc-workspaces (shared/workspace_deletes.py). */
export const DELETE_JOB_PARTITION = 'WSDELETE';
export const DELETE_AUDIT_PARTITION = 'AUDIT#workspace-deletes';
/** Where every tombstone lives in voc-aggregates (shared/ws_repo.py TOMBSTONE_PARTITION_PREFIX). */
export const TOMBSTONE_PARTITIONS = 'AUDIT#tombstone#*';
/** The control-plane rows of a workspace the job deletes (shared/ws_repo.py WorkspaceControlRows): its own
 * partition, its members' inverse rows, its forms' lookup rows, its plugin rows and its listing row. IAM pins only the
 * partition, so USER#*, FORM#*, PLUGIN#* and WORKSPACES reach other workspaces' rows too: the code builds the sort
 * key (`WS#{ws}`) or deletes only a row naming this workspace (`workspace_id`), tested. */
export const CONTROL_ROW_DELETES = [WORKSPACE_CONTROL_PARTITION, 'FORM#*', 'PLUGIN#*', 'USER#*', 'WORKSPACES'];
/** The `default` slug's guard (lambda/shared/platform_workspaces.py `DEFAULT_GUARD_KEY`), which M4's discard releases. */
const DEFAULT_SLUG_GUARD = 'SLUG#default';
/** The indexes the sweeps read (lambda/shared/indexes.py). */
const FEEDBACK_BY_DATE_INDEX = 'gsi1-by-date';
const AGGREGATES_BY_METRIC_TYPE_INDEX = 'gsi1-by-metric-type';
/** (7.616.00, P3-3) A workspace's every counter row, keys only (lambda/shared/indexes.py). */
const AGGREGATES_BY_WORKSPACE_COUNTER_INDEX = 'gsi2-by-workspace-counter';
const MEMORY_BY_STATUS_INDEX = 'gsi1-by-memory-status';
const FEATURE_REQUESTS_LISTING_INDEX = 'gsi1';
/** The memory partitions read by their own key (the personal memories through the status index). */
export const MEMORY_PARTITIONS = [`WS#${ONE}#MEM#company`, `WS#${ONE}#MEMCURSOR`, `WS#${ONE}#MEMIMPORT`,
  `WS#${ONE}#MEMEVT#*`];
/** A workspace project's partitions (lambda/shared/project_keys.py `project_partitions`): in voc-projects its own, its
 * document versions and its series' comment partitions (`comments_pk`, listed in its own partition), in voc-jobs and
 * voc-participants its own; and the workspace's registry of its project ids (`project_registry_pk`), in voc-projects.
 * With them, the workspace's Documents Library (7.62.00, lambda/shared/library_keys.py): its `LIBRARY` partition and
 * its items' passages, `LIBRARY_CHUNKS#{item}` (the `library` sweep). */
const PROJECT_PARTITION = `WS#${ONE}#PROJECT#*`;
export const PROJECTS_TABLE_PARTITIONS = [PROJECT_PARTITION, `WS#${ONE}#DOCUMENT_VERSIONS#PROJECT#*`,
  `WS#${ONE}#DCOMMENTS#*`, `WS#${ONE}#PROJECT_IDS`, `WS#${ONE}#LIBRARY`, `WS#${ONE}#LIBRARY_CHUNKS#*`];
const PROJECT_PARTITIONS_ELSEWHERE = [PROJECT_PARTITION];
/** A project id's claim (lambda/shared/ws_repo.py `PROJECT_ID#{id}` / `CLAIM`): deployment-wide by design, so IAM
 * reaches every claim; the code releases only one that names this workspace, of an id from its own registry. */
export const PROJECT_CLAIM_PARTITIONS = ['PROJECT_ID#*'];
/** A workspace's review links in voc-projects: its registry of link ids (lambda/shared/project_keys.py
 * `review_link_registry_pk`), read and batch-deleted, and each link's own row (`review_link_key`), batch-deleted by
 * its key alone, never read. */
export const REVIEW_LINK_REGISTRY = [`WS#${ONE}#DOCSHARE_IDS`];
export const REVIEW_LINK_ROWS = [`WS#${ONE}#DOCSHARE#*`];
/** A review link's routing row (lambda/shared/ws_repo.py `DOCSHARE#{id}` / `META`): deployment-wide by design (a
 * deployment's own link has the same key), so IAM reaches every one; the code deletes only a route naming this
 * workspace, of an id from its own registry, and never reads one. */
export const REVIEW_LINK_ROUTE_PARTITIONS = ['DOCSHARE#*'];
/** A voice session's own row (lambda/shared/voice_sessions.py `VOICE#{session}` / `SESSION`): deployment-wide by
 * design (the relay's IAM holds it by that key), so IAM reaches every session row, the deployment's own included; the
 * code deletes one only while it names this workspace and the project (`release_workspace_session`'s condition),
 * from a pointer in that workspace's own project partition, and never reads one. */
export const VOICE_SESSION_PARTITIONS = ['VOICE#*'];
/** voc-conversations: a workspace's list of conversation owners and each owner's partition there
 * (lambda/shared/conversations.py), never the deployment's `USER#{sub}`. */
export const CONVERSATION_PARTITIONS = [`WS#${ONE}#CONVERSANTS`, `WS#${ONE}#USER#*`];
/** voc-participants: a workspace's index of its people's, lists' and asks' partitions and the partitions it names
 * (lambda/shared/participants_keys.py; an ask's `WS#{ws}#ASK#{id}` since 7.454.00, working), and its engagement
 * settings' one partition (`WS#{ws}#SETTINGS`, its `engagement` and `board_audience` rows:
 * lambda/shared/participants_settings.py, 7.448.00 working), never the deployment's `LIST#`, `PERSON#`, `EMAIL#`,
 * `ASK#` or `SETTINGS` rows. */
export const PARTICIPANT_PARTITIONS = [`WS#${ONE}#PARTICIPANTS`, `WS#${ONE}#LIST#*`, `WS#${ONE}#PERSON#*`,
  `WS#${ONE}#EMAIL#*`, `WS#${ONE}#SETTINGS`, `WS#${ONE}#ASK#*`];
/** A participant token's row (lambda/shared/participants_asks.py `TOKEN#{sha}` / `RESPONSE`, `UNSUB`): deployment-wide by
 * design (the emailed link carries the token alone; a deployment's token has the same key), so IAM reaches every one;
 * the code deletes one only while it names this workspace (`release_token`'s condition), of a hash from that
 * workspace's own index, and never reads one (7.480.00). */
export const PARTICIPANT_TOKEN_PARTITIONS = ['TOKEN#*'];
/** voc-agents (7.80.00, lambda/shared/ws_repo.py): a workspace's registry of its agents' and workflows' partitions
 * and the partitions it names (an agent's, a workflow's, a run's journal and, since 3g3-c, the engineering agents'
 * two settings partitions, lambda/shared/engineering_settings_rows.py), never the deployment's rows. */
export const AGENT_PARTITIONS = [`WS#${ONE}#AGENT_REGISTRY`, `WS#${ONE}#AGENT#*`, `WS#${ONE}#WORKFLOW#*`,
  `WS#${ONE}#RUN#*`, `WS#${ONE}#SETTINGS#engineering`, `WS#${ONE}#SETTINGS#engineering_setup`];
/** What a keys-only Query may read of a row: its key alone (lambda/jobs/workspace_delete/sweeps.py `KEYS_ONLY`). */
const KEY_ATTRIBUTES = ['pk', 'sk'];

export interface WorkspaceDeleteWorkerProps {
  uniqueName: (baseName: string) => string;
  /** The deployment-prefixed base path of the workspaces' credentials parameters (`ctx.prefixed('voc/ws')`). */
  parameterBasePath: string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  feedbackTable: dynamodb.ITable;
  aggregatesTable: dynamodb.ITable;
  workspacesTable: dynamodb.ITable;
  memoryTable: dynamodb.ITable;
  watermarksTable: dynamodb.ITable;
  /** voc-radar: a workspace's Radar rows (settings, scan rows, the partitions its owner list `WS#{id}#RADAR_OWNED` names). */
  radarTable: dynamodb.ITable;
  /** voc-projects, voc-jobs, voc-participants: a workspace's projects, their registry and claims (the `projects` grant);
   * voc-participants also its people and lists (the `participants` grant). */
  projectsTable: dynamodb.ITable;
  jobsTable: dynamodb.ITable;
  participantsTable: dynamodb.ITable;
  /** voc-conversations: the members' conversations in the workspace and their owner list (the `conversations` grant). */
  conversationsTable: dynamodb.ITable;
  /** voc-agents: the workspace's agents, workflows and their registry (the `agents` grant, 7.80.00). */
  agentsTable: dynamodb.ITable;
  /** voc-feature-requests: the workspace's feedback boards and their requests (the `featureRequests` grant). */
  featureRequestsTable: dynamodb.ITable;
  rawDataBucket: s3.IBucket;
  /** The S3 import's staging bucket (VocIngestionStack `s3ImportBucket`): a workspace's staged files under `ws/{id}/`
   * (the `importObjects` grant). */
  s3ImportBucket: s3.IBucket;
  /** Every plugin id of the deployment (its PLUGIN#{p} rows and per-plugin partitions are found by them). */
  pluginIds: readonly string[];
  /** With the engineering agents (3g3-c parts 3 and 4; every workspace since 8.00.00): voc-engineering and
   * voc-eng-workspace, which the `engineering` sweep empties of the deleted workspace, and the engineering parameters'
   * paths, whose credentials the `engineering_agents` sweep deletes with its voc-agents families. Without them
   * neither grant adds anything and the job is told none of them. */
  engineering?: WorkspaceDeleteEngineering;
}

const keys = (partitions: readonly string[]) => ({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...partitions] } });

/** The role's managed policy of reads alone, per role (made on the first `query`). */
const readPolicies = new WeakMap<iam.Role, iam.ManagedPolicy>();

/**
 * One Query statement on a table or one of its indexes, held to `partitions`: a read alone, in the role's managed
 * policy of reads (`WorkspaceDeleteReads`), so the inline policy keeps its room for the deletes, which stay inline
 * (IAM's inline limit is 10,240 characters per role; customer-data-deletes.test.ts holds no delete in a managed one).
 * `attributes`: the only attributes it may read (a named projection, `dynamodb:Select` `SPECIFIC_ATTRIBUTES`).
 */
function query(role: iam.Role, resource: string, partitions: readonly string[], attributes?: readonly string[]): void {
  const reads = readPolicies.get(role) ?? new iam.ManagedPolicy(role, 'WorkspaceDeleteReads', { roles: [role] });
  readPolicies.set(role, reads);
  const only = attributes === undefined ? {} : {
    'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...attributes] },
    StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' }, Null: { 'dynamodb:Attributes': 'false' } };
  reads.addStatements(new iam.PolicyStatement({ actions: ['dynamodb:Query'], resources: [resource],
    conditions: { ...keys(partitions), ...only } }));
}

/** The sweep statements made so far, per role: actions and partitions → the statement (its tables added to it). */
const sweepStatements = new WeakMap<iam.Role, Map<string, iam.PolicyStatement>>();

/**
 * The batch deletes and the reads that find them, in ONE statement per set of actions and partitions, every table
 * that shares them added to it: the role writes many tables, and a statement each would take its inline policy past
 * IAM's size limit (CDK moves what does not fit to a managed policy). The tables share the deployment key, which the
 * role is granted once (createWorkspaceDeleteWorker).
 */
function sweep(role: iam.Role, tables: readonly dynamodb.ITable[], partitions: readonly string[],
  reads: readonly ('GetItem' | 'Query')[] = ['Query']): void {
  const actions = ['dynamodb:BatchWriteItem', ...reads.map((read) => `dynamodb:${read}`)];
  const made = sweepStatements.get(role) ?? new Map<string, iam.PolicyStatement>();
  sweepStatements.set(role, made);
  const shape = JSON.stringify([actions, partitions]);
  const existing = made.get(shape);
  if (existing !== undefined) {
    existing.addResources(...tables.map((table) => table.tableArn));
    return;
  }
  const statement = new iam.PolicyStatement({ actions, resources: tables.map((table) => table.tableArn),
    conditions: keys(partitions) });
  made.set(shape, statement);
  role.addToPolicy(statement);
}

/**
 * Staged from `lambda/`, pruned to `jobs/workspace_delete`, the export's page helpers (`jobs/workspace_export/
 * pages.py`, which the sweeps share), `aggregator/` (its counter key function, read as
 * scripts/retention/rebuild_aggregates.py reads it) and `shared/`.
 */
function deleteCode(): lambda.Code {
  return pythonLambdaAsset('lambda', {
    exclude: [
      ...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES,
      '/api/', '/processor/', '/research/',
      '/jobs/*', '!/jobs/__init__.py', '!/jobs/workspace_delete/', '!/jobs/workspace_export/',
      '/jobs/workspace_export/*', '!/jobs/workspace_export/__init__.py', '!/jobs/workspace_export/pages.py',
    ],
    copy: [
      'mkdir -p /asset-output/jobs/workspace_export',
      'cp /asset-input/jobs/__init__.py /asset-output/jobs/',
      'cp -r /asset-input/jobs/workspace_delete /asset-output/jobs/',
      'cp /asset-input/jobs/workspace_export/__init__.py /asset-input/jobs/workspace_export/pages.py '
        + '/asset-output/jobs/workspace_export/',
      'cp -r /asset-input/aggregator /asset-output/',
      'cp -r /asset-input/shared /asset-output/',
    ],
  });
}

/** The `credentials` grant: one workspace's credentials path listed and its parameters deleted, never read. */
function grantCredentials(stack: cdk.Stack, role: iam.Role, parameterBasePath: string): void {
  const path = `${parameterBasePath}/${ONE}/credentials`;
  const arn = (name: string) => stack.formatArn({ service: 'ssm', resource: 'parameter', resourceName: name,
    arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME });
  // Listed WithDecryption=False, and kms:Decrypt through SSM denied outright (the role's kmsKey grant would
  // otherwise allow it, should the parameters ever share that key): no value can be read.
  role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:GetParametersByPath'], resources: [arn(path)] }));
  role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:DeleteParameters'], resources: [arn(`${path}/*`)] }));
  role.addToPolicy(new iam.PolicyStatement({ effect: iam.Effect.DENY,
    actions: ['kms:Decrypt'], resources: ['*'],
    conditions: { StringEquals: { 'kms:ViaService': `ssm.${stack.region}.amazonaws.com` } } }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'A workspace\'s hard delete deletes that workspace\'s plugin credentials parameters (voc/ws/{ws}/'
      + 'credentials/{plugin}, decision 19), the path built from the job row\'s workspace only; one workspace id '
      + 'segment of this deployment\'s path, listed without decryption, kms:Decrypt through SSM denied',
    findings: [resourceFinding(arn(`${path}/*`))],
  }]);
}

/** The grants on voc-aggregates (lib/utils/workspace-delete-grants.ts); false for a grant on another resource. */
function grantOnAggregates(role: iam.Role, which: DeleteGrant, aggregatesTable: dynamodb.ITable): boolean {
  switch (which) {
    case 'aggregates':
      sweep(role, [aggregatesTable], [WORKSPACE_PARTITIONS], ['GetItem', 'Query']);
      return true;
    case 'metricTypeIndex':
      query(role, `${aggregatesTable.tableArn}/index/${AGGREGATES_BY_METRIC_TYPE_INDEX}`, [WORKSPACE_PARTITIONS]);
      return true;
    case 'workspaceCounterIndex':
      // (7.616.00, P3-3: the workspace's every counter, `ws_counter` = `WS#{ws}#COUNTERS`, keys only)
      query(role, `${aggregatesTable.tableArn}/index/${AGGREGATES_BY_WORKSPACE_COUNTER_INDEX}`, [WORKSPACE_PARTITIONS]);
      return true;
    case 'tombstones':
      grantKeyScopedWrites(aggregatesTable, role, ['PutItem'], [TOMBSTONE_PARTITIONS]);
      return true;
    case 'exportJobs':
      grantKeyScopedWrites(aggregatesTable, role, ['UpdateItem'], [`WS#${ONE}#JOB#export`]);
      return true;
    default:
      return false;
  }
}

/** The keys-only Query statements of each role, added after every other statement (`addDeferredReads`): reads only,
 * so when the role's statements are past what CDK keeps inline it is these reads, never a delete, that CDK moves to the
 * role's managed overflow policy (lib/customer-data-deletes.test.ts keeps every delete inline). */
const deferredReads = new WeakMap<iam.Role, iam.PolicyStatement[]>();

/** A keys-only `read` (`dynamodb:Query` or `dynamodb:Scan`) of `partitions` of `table` (`dynamodb:Attributes` pk and
 * sk, which must be named, and SPECIFIC_ATTRIBUTES: nothing else of a row is ever read; sweeps.py KEYS_ONLY), deferred
 * to the end of the role's policy (`deferredReads`, `addDeferredReads`). */
function deferKeysOnlyRead(role: iam.Role, read: 'dynamodb:Query' | 'dynamodb:Scan', table: dynamodb.ITable,
  partitions: readonly string[]): void {
  const reads = deferredReads.get(role) ?? [];
  deferredReads.set(role, reads);
  reads.push(new iam.PolicyStatement({ actions: [read], resources: [table.tableArn],
    conditions: {
      ...keys(partitions),
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': KEY_ATTRIBUTES },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      Null: { 'dynamodb:Attributes': 'false' },
    } }));
}

/** Batch deletes of `partitions` of `table`, and a keys-only Query of them deferred to the end of the role's policy
 * (`deferKeysOnlyRead`). */
function sweepKeysOnly(role: iam.Role, table: dynamodb.ITable, partitions: readonly string[]): void {
  sweep(role, [table], partitions, []);
  deferKeysOnlyRead(role, 'dynamodb:Query', table, partitions);
}

/** The role's deferred keys-only reads (`sweepKeysOnly`), after every other statement. */
function addDeferredReads(role: iam.Role): void {
  for (const statement of deferredReads.get(role) ?? []) role.addToPolicy(statement);
}

/** The `projects` grant (lib/utils/workspace-delete-grants.ts): the registry and each project's partitions read and
 * batch-deleted, one workspace's only; the ids' claims read and deleted (DeleteItem, conditioned in the code); its
 * projects' voice session rows deleted, never read (DeleteItem, conditioned in the code). */
function grantProjects(role: iam.Role, { projectsTable, jobsTable, participantsTable }: WorkspaceDeleteWorkerProps): void {
  sweep(role, [projectsTable], PROJECTS_TABLE_PARTITIONS);
  sweep(role, [jobsTable, participantsTable], PROJECT_PARTITIONS_ELSEWHERE);
  role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:DeleteItem', 'dynamodb:GetItem'],
    resources: [projectsTable.tableArn], conditions: keys(PROJECT_CLAIM_PARTITIONS) }));
  role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:DeleteItem'],
    resources: [projectsTable.tableArn], conditions: keys(VOICE_SESSION_PARTITIONS) }));
}

/** The `docshares` grant (lib/utils/workspace-delete-grants.ts): the review link registry read and batch-deleted,
 * the links' own rows batch-deleted, one workspace's only; the links' routing rows deleted (DeleteItem, conditioned
 * in the code). Neither a link nor a route is ever read. */
function grantReviewLinks(role: iam.Role, { projectsTable }: WorkspaceDeleteWorkerProps): void {
  sweep(role, [projectsTable], REVIEW_LINK_REGISTRY);
  sweep(role, [projectsTable], REVIEW_LINK_ROWS, []);
  role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:DeleteItem'],
    resources: [projectsTable.tableArn], conditions: keys(REVIEW_LINK_ROUTE_PARTITIONS) }));
}

/** The grants built around voc-projects' rows outside a workspace (a project id's claim, a review link's route). */
const PROJECTS_TABLE_GRANTS: Partial<Record<DeleteGrant,
  (role: iam.Role, props: WorkspaceDeleteWorkerProps) => void>> = {
  projects: grantProjects,
  docshares: grantReviewLinks,
};

/** The grants whose sweep reads for the keys alone (`sweepKeysOnly`): the table and its partitions. */
const KEYS_ONLY_SWEEPS: Partial<Record<DeleteGrant,
  (props: WorkspaceDeleteWorkerProps) => readonly [dynamodb.ITable, readonly string[]]>> = {
  // One workspace's index and the list, person and address-guard partitions it names, never the deployment's: no
  // address or name is ever read.
  participants: (props) => [props.participantsTable, PARTICIPANT_PARTITIONS],
  // One workspace's owner list and its owners' partitions, never the deployment's USER#{sub}: no message, title or
  // first_at is ever read.
  conversations: (props) => [props.conversationsTable, CONVERSATION_PARTITIONS],
  // One workspace's agents registry and the partitions it names, never the deployment's agents, workflows, runs,
  // plans or engineering rows: no instructions, flow or history is ever read.
  agents: (props) => [props.agentsTable, AGENT_PARTITIONS],
};

/**
 * The `objects` and `importObjects` grants, one bucket each: one workspace's versions listed (`s3:prefix`
 * `ws/{one id}/*`), deleted by version id and its uploads aborted under `ws/{one id}/*`. No object is read, so no KMS
 * call is made (deleting a version or aborting an upload decrypts nothing). `objects`: the folder's pattern (any one
 * workspace id's by default; the engineering grant names its one id's).
 */
function grantWorkspaceObjectVersions(role: iam.Role, bucket: s3.IBucket, objects = WORKSPACE_OBJECTS_PREFIX): void {
  const versionsOfOneWorkspace = { StringLike: { 's3:prefix': [objects] } };
  // ListBucketMultipartUploads takes no s3:prefix condition, so it is bucket-wide: the role could list every open
  // upload's key and upload id, other workspaces' and the deployment's too, but no object's data. Accepted
  // (docs/multi-workspace.md, step 4's IAM); the code lists one workspace's prefix (shared/ws_repo.py
  // WorkspaceObjectVersions.open_uploads, ExportObjects.open_uploads).
  const statements: [string[], string, Record<string, unknown> | undefined][] = [
    [['s3:ListBucketVersions'], bucket.bucketArn, versionsOfOneWorkspace],
    [['s3:ListBucketMultipartUploads'], bucket.bucketArn, undefined],
    [['s3:AbortMultipartUpload', 's3:DeleteObjectVersion'], bucket.arnForObjects(objects), undefined],
  ];
  for (const [actions, resource, conditions] of statements) {
    role.addToPolicy(new iam.PolicyStatement({ actions, resources: [resource], conditions }));
  }
}

/**
 * The `engineering` grant (3g3-c part 3; since 8.00.00 every workspace's), with the engineering agents: in
 * voc-engineering a keys-only Scan and BatchWriteItem, each conditioned on `dynamodb:LeadingKeys` `WS#<one id>#*`
 * (`WORKSPACE_ID_PATTERN`, one workspace id's shape: never the deployment's `default` scope),
 * which binds the BatchWriteItem's keys but not the Scan (a Scan names no partition, and `ForAllValues` over none
 * holds): the Scan may read every key of the table, the `default` scope's and other workspaces' included, its key attributes
 * only (`dynamodb:Attributes` `pk`, `sk`, `SPECIFIC_ATTRIBUTES`), deferred with the other keys-only reads. The code
 * holds it to the workspace's keys (shared/ws_repo.py `WorkspaceTable.scan` filters on `WS#{ws}#` and refuses any
 * other row; sweeps.py checks each key again) for the deleted workspace alone. In voc-eng-workspace the `objects`
 * statements under `ws/<one id>/`.
 */
function grantEngineering(role: iam.Role, { table, bucket, workspace }: WorkspaceDeleteEngineering): void {
  const partitions = engineeringPartitionsOf(workspace);
  const objects = engineeringObjectsOf(workspace);
  sweep(role, [table], partitions, []);
  deferKeysOnlyRead(role, 'dynamodb:Scan', table, partitions);
  // (8.00.00) The deleted workspace's runs' routing rows, keyed by no workspace (lambda/jobs/workspace_delete/
  // engineering_routing.py): DeleteItem alone, each conditional in the code on the row naming the workspace.
  role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:DeleteItem'], resources: [table.tableArn],
    conditions: keys([...ENGINEERING_ROUTING_PARTITIONS]) }));
  grantWorkspaceObjectVersions(role, bucket, objects);
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'A workspace\'s hard delete deletes its engineering objects (every version, delete marker and open '
      + 'upload under ws/{id}/ of the engineering workspace bucket, one workspace id\'s shape, never default\'s); '
      + 'DeleteObjectVersion and AbortMultipartUpload only, no object read',
    findings: [resourceFinding(bucket.arnForObjects(objects))],
  }]);
}

/**
 * The `engineeringAgents` grant (3g3-c part 4), with the same settings as `engineering`: in voc-agents a keys-only
 * Query (deferred with the other keys-only reads) and DeleteItem of `engineeringAgentPartitionsOf` one id's shape only
 * (LeadingKeys binds both; this role carries none of the Denies other voc-agents writers get on `CONNECTIONS#*` and
 * `ISSUE_TRIAGE#*`, engineering-runtime-grants.ts, so nothing blocks it, and it is the one role besides the Agents API
 * and the runtime that deletes there, for the deleted workspace's families only); `ssm:DeleteParameters` on the engineering
 * parameters' two paths. Those paths carry no workspace segment (`/[<prefix>-]voc/engineering/*`,
 * `/[<prefix>-]voc/engineering-token/*`), so IAM cannot bind them to the id: the code deletes only the names the
 * workspace's own connection and App rows give, never one a `default` row gives too, and none in M4's discard
 * (lambda/jobs/workspace_delete/sweeps.py `engineering_parameter_names`, `shared_credential_names`), and never
 * reads or lists a parameter (the role has no GetParameter, no GetParametersByPath on them, and kms:Decrypt through
 * SSM is denied: `grantCredentials`' Deny on `*`, which the `credentials` grant every build of this job has adds).
 */
function grantEngineeringAgents(stack: cdk.Stack, role: iam.Role, agentsTable: dynamodb.ITable,
  { workspace, parameterPrefix, tokenParameterPrefix }: WorkspaceDeleteEngineering): void {
  const partitions = engineeringAgentPartitionsOf(workspace);
  role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:DeleteItem'], resources: [agentsTable.tableArn],
    conditions: keys(partitions) }));
  // Read, never deleted: the `default` originals' connections and Apps, whose parameters it keeps (sweeps.py
  // `shared_credential_names`).
  deferKeysOnlyRead(role, 'dynamodb:Query', agentsTable, [...partitions, DEFAULT_ENGINEERING_CONNECTIONS]);
  // Every workspace's delete (8.00.00), M4's discard too: the paths carry no workspace segment, so IAM cannot hold
  // the grant to one workspace; the code deletes the deleted workspace's own credentials only, and in M4's discard none
  // (default's copies name only the deployment's own credentials, which a discard keeps: sweeps.py
  // `delete_engineering_agents`).
  const parameters = [parameterPrefix, tokenParameterPrefix].map((path) => stack.formatArn({ service: 'ssm',
    resource: 'parameter', resourceName: `${path.slice(1)}*`, arnFormat: cdk.ArnFormat.SLASH_RESOURCE_NAME }));
  role.addToPolicy(new iam.PolicyStatement({ actions: ['ssm:DeleteParameters'], resources: parameters }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'A workspace\'s hard delete deletes the engineering credentials its own connection '
      + 'and App rows name (the connections\' and the write tokens\' paths carry no workspace segment); '
      + 'DeleteParameters only, never a read or a listing, kms:Decrypt through SSM denied',
    findings: parameters.map((parameter) => resourceFinding(parameter)),
  }]);
}

/** `actions` (DeleteItem alone, no read, by default) on rows in the partitions `on`, whose keys name no workspace: the
 *  code's condition or check keeps it to the workspace's own. */
const onKeys = (role: iam.Role, t: dynamodb.ITable, on: readonly string[], actions = ['dynamodb:DeleteItem']) =>
  role.addToPolicy(new iam.PolicyStatement({ actions: [...actions], resources: [t.tableArn], conditions: keys(on) }));

/** The grants built by a function of their own: voc-projects' (`PROJECTS_TABLE_GRANTS`) and the engineering data's
 * (nothing without the engineering agents: no table or bucket to reach). */
const GRANTS_OF_THEIR_OWN: Partial<Record<DeleteGrant,
  (role: iam.Role, props: WorkspaceDeleteWorkerProps) => void>> = {
  ...PROJECTS_TABLE_GRANTS,
  participantTokens: (role, { participantsTable }) => onKeys(role, participantsTable, PARTICIPANT_TOKEN_PARTITIONS),
  agentsOn: (role, { agentsTable }) => onKeys(role, agentsTable, AGENTS_ON_PARTITIONS),
  // (W6b) The plans the workspace's registry lists and their approvers' slots: workspace-delete-grants.ts `plans`.
  plans: (role, { agentsTable }) => PLAN_GRANTS.forEach(([actions, on]) => onKeys(role, agentsTable, on, [...actions])),
  engineering: (role, { engineering }) => {
    if (engineering !== undefined) grantEngineering(role, engineering);
  },
  engineeringAgents: (role, { engineering, agentsTable }) => {
    if (engineering !== undefined) grantEngineeringAgents(cdk.Stack.of(role), role, agentsTable, engineering);
  },
  // The workspace's feedback boards (sweeps.py `feedback_boards`): its partitions read and batch-deleted, its own only,
  // in the workspace partitions' one statement beside the Radar's; its two listings read on the listing index
  // (`WS#{id}#BOARDS`, `WS#{id}#FRS`), held to a board's key and slug and a request's key: no title, address or name.
  featureRequests: (role, { featureRequestsTable: table }) => {
    sweep(role, [table], [WORKSPACE_PARTITIONS], ['GetItem', 'Query']);
    query(role, `${table.tableArn}/index/${FEATURE_REQUESTS_LISTING_INDEX}`, [`WS#${ONE}#BOARDS`, `WS#${ONE}#FRS`],
      ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'slug']);
  },
};

/** Each grant's statements (lib/utils/workspace-delete-grants.ts). */
function grant(scope: Construct, role: iam.Role, which: DeleteGrant, props: WorkspaceDeleteWorkerProps): void {
  const { feedbackTable, aggregatesTable, workspacesTable, memoryTable, watermarksTable, radarTable, rawDataBucket } = props;
  if (grantOnAggregates(role, which, aggregatesTable)) return;
  const onProjects = GRANTS_OF_THEIR_OWN[which];
  if (onProjects !== undefined) {
    onProjects(role, props);
    return;
  }
  const keysOnly = KEYS_ONLY_SWEEPS[which];
  if (keysOnly !== undefined) {
    const [table, partitions] = keysOnly(props);
    sweepKeysOnly(role, table, partitions);
    return;
  }
  switch (which) {
    case 'feedback':
      query(role, `${feedbackTable.tableArn}/index/${FEEDBACK_BY_DATE_INDEX}`, [`WS#${ONE}#DATE#*`]);
      sweep(role, [feedbackTable], [`WS#${ONE}#SOURCE#*`]);
      return;
    case 'watermarks':
      // BatchWriteItem alone (the watermarks are found through their directory rows in voc-aggregates).
      sweep(role, [watermarksTable], [WORKSPACE_PARTITIONS], []);
      return;
    case 'radar':
      // The workspace's Radar rows (sweeps.py `radar`): read and batch-deleted in its own partitions only.
      sweep(role, [radarTable], [WORKSPACE_PARTITIONS], ['GetItem', 'Query']);
      return;
    case 'memory':
      query(role, memoryTable.tableArn, MEMORY_PARTITIONS);
      query(role, `${memoryTable.tableArn}/index/${MEMORY_BY_STATUS_INDEX}`, [`WS#${ONE}#MEMSTATUS#personal#*`]);
      sweep(role, [memoryTable], [WORKSPACE_PARTITIONS], []);
      return;
    case 'objects':
      grantWorkspaceObjectVersions(role, rawDataBucket);
      return;
    case 'importObjects':
      // The workspace's staged files in the S3 import's bucket (ws/{id}/<source>/<file>), as the raw bucket's.
      grantWorkspaceObjectVersions(role, props.s3ImportBucket);
      // Acknowledged here, on the role (the raw bucket's ws/{one id}/* is among VocProcessingStack's own,
      // lib/utils/nag-stack-acknowledgements.ts): only this job reaches the import bucket from this stack.
      acknowledgeNag(role, [{
        id: 'AwsSolutions-IAM5',
        reason: 'A workspace\'s hard delete deletes that workspace\'s staged import files (every version, delete marker '
          + 'and open upload under ws/{ws}/ of the S3 import bucket), the prefix built from the job row\'s workspace '
          + 'only; one workspace id segment, DeleteObjectVersion and AbortMultipartUpload only, no object read',
        findings: [resourceFinding(props.s3ImportBucket.arnForObjects(WORKSPACE_OBJECTS_PREFIX))],
      }]);
      return;
    case 'credentials':
      grantCredentials(cdk.Stack.of(scope), role, props.parameterBasePath);
      return;
    case 'controlRows':
      query(role, workspacesTable.tableArn, [WORKSPACE_CONTROL_PARTITION]);
      // With the `default` slug's guard: a discard of the migration's default releases it (sweeps.py `_end_slug`,
      // the code's condition that the guard names the deleted workspace); every other guard is only marked.
      grantKeyScopedWrites(workspacesTable, role, ['DeleteItem'], [...CONTROL_ROW_DELETES, DEFAULT_SLUG_GUARD]);
      grantKeyScopedWrites(workspacesTable, role, ['UpdateItem'], ['SLUG#*'], ['deleted_at', 'pk', 'sk', 'workspace_id']);
      break;
    default:
      // The voc-aggregates grants (grantOnAggregates, above).
  }
}

/** The delete job (see the module comment). */
export function createWorkspaceDeleteWorker(scope: Construct, id: string,
  props: WorkspaceDeleteWorkerProps): lambda.Function {
  const worker = new Construct(scope, id);
  // The role's statements are past what CDK keeps in one inline policy (its estimate counts each ARN it cannot
  // resolve at synth as 150 characters): CDK moves the last of them to a managed policy of the role, which is as
  // binding (workspace-delete-worker.test.ts reads both). Its statements carry no sid: IAM counts their length.
  const { uniqueName, kmsKey, workspacesTable } = props;
  const functionName = uniqueName(WORKSPACE_DELETE_FUNCTION_BASE_NAME);
  const role = workerRole(worker, 'DeleteRole');
  // The engineering scope's grant first (3g3-c part 3): CDK keeps a role's statements inline in their order and moves
  // each one that no longer fits to the role's overflow policy, and its object delete (`ws/<id>/*`, the longest) came
  // past the inline policy's size as the last but the other workspaces' grants. Its Scan stays among the deferred
  // reads. 3g3-c part 4: with the engineering grants the deletes alone come near that size, so every statement the
  // grants add is held and added again deletes first (`deletesFirst`): what CDK moves is never a delete.
  const grants = deleteGrants();
  deletesFirst(role, () => {
    for (const which of [...grants.filter((g) => g === 'engineering'), ...grants.filter((g) => g !== 'engineering')]) {
      grant(worker, role, which, props);
    }
    // The job's own row, its META check and its completed audit row (shared/workspace_deletes.py).
    grantKeyScopedWrites(workspacesTable, role, ['UpdateItem'], [DELETE_JOB_PARTITION]);
    // Its completed audit row: put, and read back after a retried put (one statement: the inline policy's size).
    role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:GetItem', 'dynamodb:PutItem'],
      resources: [workspacesTable.tableArn], conditions: keys([DELETE_AUDIT_PARTITION]) }));
    grantMigrationLockHold(role, props.aggregatesTable);  // M4's discard, page by page (discard_lock.py)
    kmsKey.grantEncryptDecrypt(role);
    grantInvokeByName(cdk.Stack.of(worker), role, [functionName], 'SelfInvoke');
  });
  // (last: reads only, so an overflow into the role's managed policy never takes a delete; 7.80.00)
  addDeferredReads(role);

  return new lambda.Function(worker, 'Delete', {
    functionName,
    role,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: DELETE_HANDLER,
    code: deleteCode(),
    layers: [props.layer],
    timeout: cdk.Duration.minutes(15),
    memorySize: DELETE_MEMORY_MB,
    reservedConcurrentExecutions: WORKSPACE_DELETE_RESERVED_CONCURRENCY,
    // A hidden re-drive would race the generation claim; a stale event is dropped, not run late.
    retryAttempts: 0,
    maxEventAge: cdk.Duration.minutes(WORKSPACE_DELETE_MAX_EVENT_AGE_MINUTES),
    environment: {
      FEEDBACK_TABLE: props.feedbackTable.tableName,
      AGGREGATES_TABLE: props.aggregatesTable.tableName,
      WORKSPACES_TABLE: workspacesTable.tableName,
      MEMORY_TABLE: props.memoryTable.tableName,
      WATERMARKS_TABLE: props.watermarksTable.tableName,
      RADAR_TABLE: props.radarTable.tableName,
      PROJECTS_TABLE: props.projectsTable.tableName,
      JOBS_TABLE: props.jobsTable.tableName,
      PARTICIPANTS_TABLE: props.participantsTable.tableName,
      CONVERSATIONS_TABLE: props.conversationsTable.tableName,
      AGENTS_TABLE: props.agentsTable.tableName,
      FEATURE_REQUESTS_TABLE: props.featureRequestsTable.tableName,
      RAW_DATA_BUCKET: props.rawDataBucket.bucketName,
      [S3_IMPORT_BUCKET_ENV]: props.s3ImportBucket.bucketName,
      // The engineering sweep's table and bucket (lambda/jobs/workspace_delete/handler.py), with the agents only.
      ...(props.engineering === undefined ? {} : {
        ENGINEERING_TABLE: props.engineering.table.tableName,
        ENGINEERING_WORKSPACE_BUCKET: props.engineering.bucket.bucketName,
        // 3g3-c part 4: the engineering parameters' paths, whose names the scope's connection and App rows give.
        ENGINEERING_PARAMETER_PREFIX: props.engineering.parameterPrefix,
        ENGINEERING_TOKEN_PARAMETER_PREFIX: props.engineering.tokenParameterPrefix,
        // M4's discard (-c discardWorkspace): the one id whose discard the engineering sweeps take.
        ...(props.engineering.discard === undefined ? {} : { [DISCARD_ENGINEERING_ENV]: props.engineering.discard }),
      }),
      PLUGIN_IDS: JSON.stringify([...props.pluginIds].sort(byCodeUnit)),
      // Built only with the flag on (lib/utils/workspace-hard-delete.ts); the job refuses to run without it.
      [WORKSPACE_HARD_DELETE_ENV]: 'true',
      ...workspaceParameterEnv(props.parameterBasePath),
      POWERTOOLS_SERVICE_NAME: WORKSPACE_DELETE_FUNCTION_BASE_NAME,
      LOG_LEVEL: 'INFO',
    },
    logGroup: new logs.LogGroup(worker, 'DeleteLogs', {
      logGroupName: `/aws/lambda/${functionName}`,
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });
}
