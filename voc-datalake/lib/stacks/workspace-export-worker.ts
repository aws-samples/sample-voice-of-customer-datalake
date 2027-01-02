/**
 * A workspace's export job, `voc-workspace-export` (VocProcessingStack, docs/multi-workspace.md "Export and delete",
 * step 2; handler lambda/jobs/workspace_export/handler.py). Built like voc-retention (retention-worker.ts): on its
 * own construct, invoked by name from the workspaces API in VocApiStack (Processing deploys first, so a construct
 * reference would be a cycle; lib/stacks/api-workspace-export.ts grants that invoke), and by itself at a hand-over.
 *
 * Its own role, exactly what its code calls (lib/stacks/workspace-export-worker.test.ts pins it):
 *   - voc-feedback: Query of `gsi1-by-date` only, where the index partition is one workspace's day
 *     (`dynamodb:LeadingKeys` `WS#{one id}#DATE#*`); no table read, no Scan;
 *   - voc-aggregates: GetItem and Query where the partition is one workspace's (`WS#{one id}#*`), and UpdateItem
 *     only on its export jobs and lock (`WS#{one id}#JOB#export`); no PutItem, DeleteItem or BatchWriteItem;
 *   - voc-workspaces: Query only, of a workspace's `WS#{one id}` and `AUDIT#WS#{one id}`; no write;
 *   - voc-radar (7.614.00): GetItem and Query where the partition is one workspace's (`WS#{one id}#*`: its Radar
 *     settings, scan state, owner list and the partitions that list names); no Scan, no write;
 *   - voc-memory (slice 4c): Query only, of a workspace's `MEM#company`, `MEMEVT#*` and `MEMIMPORT` partitions on
 *     the table; of its `MEMCURSOR` partition on the table and its `MEMSTATUS#personal#*` partitions on
 *     `gsi1-by-memory-status`, both only with `dynamodb:Select` `COUNT` (no row can be read there); no write;
 *   - voc-conversations (7.24.00): Query only, of a workspace's `CONVERSANTS` partition projected to its key alone
 *     (`dynamodb:Attributes` `pk` and `sk`, `dynamodb:Select` `SPECIFIC_ATTRIBUTES`; the code asks for `sk`), and
 *     of its `USER#*` partitions only with `dynamodb:Select` `COUNT` (the code asks each owner's partition once,
 *     `Limit` 1: whether they have any conversation); no write. IAM cannot hold a count to the code's request: a
 *     `COUNT` Query with no limit would count a person's conversations, and one with a `FilterExpression`, a
 *     narrower `begins_with` or `BETWEEN` on `sk`, or an `ExclusiveStartKey` of its choosing would say whether rows
 *     the role cannot read match a guess (an oracle that could probe a person's `CONV#` ids one prefix at a time), as
 *     the memory counts could. Only the code holds it: one fixed request, `begins_with(sk, 'CONV#')`, `Limit` 1, no
 *     filter, no start key (lambda/jobs/workspace_export/conversations.py, pinned by its tests);
 *   - voc-projects (7.39.00): Query only, of the `PROJECT_IDS`, `PROJECT#*`, `DOCUMENT_VERSIONS#PROJECT#*`,
 *     `DCOMMENTS#*`, `DOCSHARE_IDS` and `DOCSHARE#*` partitions of any one workspace id, and (7.62.00) its Documents
 *     Library's `LIBRARY` (the code reads its `ITEM#` rows, never its passages' `LIBRARY_CHUNKS#`), on the table; voc-jobs and
 *     voc-participants: Query only, of any one workspace id's `PROJECT#*` partitions; no write, no index. The
 *     patterns hold the role to that key shape, not to the export's own workspace (only the workspace layer's checks
 *     do); nor can IAM pin the sort key or the attributes, or tell a deleted project's partitions from a live one's:
 *     only the code reads the listed row kinds, exports the allowlisted or classified fields and exports none of the
 *     rows of a project its registry marks deleted (lambda/jobs/workspace_export/projects.py, test_projects.py);
 *   - voc-participants (8.00.00): Query only, also of any one workspace id's `SETTINGS` (its engagement settings and
 *     boards' audience), `PARTICIPANTS` (its index) and `PERSON#*`, `LIST#*` and `ASK#*` partitions; never `EMAIL#*`
 *     (an address guard, a hash of a person's address) or a token's deployment-wide `TOKEN#*` row, no index, no write.
 *     IAM cannot pin the sort key or the attributes there: only the code exports the listed row kinds' allowlisted
 *     fields (lambda/jobs/workspace_export/participants.py). The prioritization board (`WS#{one id}#PRIORITIZATION`,
 *     and since 8.00.00 its ballots' own `WS#{one id}#PRIORITIZATION_BALLOTS` and that partition's done marker) is
 *     read under voc-aggregates' grant above;
 *   - voc-agents (7.80.00): Query only, of any one workspace id's `AGENT_REGISTRY`, `AGENT#*`, (W6c) `RUN#*` (a
 *     run's journal) and `WORKFLOW#*` partitions and (3g3-c) its `SETTINGS#engineering` and
 *     `SETTINGS#engineering_setup` and (8.00.00, stream A3) their history's `AUDIT#engineering#settings#*` and
 *     (stream A4) an agent's pause history's `AUDIT#agent#*`, on the table; no write, no index (lambda/jobs/workspace_export/agents.py); and
 *     (W6b, 7.617.00) GetItem and Query of `PLAN#*`, every plan's rows, outside every workspace's partitions: the code reads a plan's rows only once its
 *     META names the export's workspace (lambda/shared/plans_store.py `workspace_plan`, the hard delete's check too);
 *     since 8.00.00 (review cdk-08 #2) also of any one workspace id's `WS#{id}#PLAN#*`, where its plans are keyed
 *     now (`PLAN#*` stays for those it approved before);
 *   - the raw data bucket, under `ws/{one id}/exports/*` only: PutObject, PutObjectTagging, GetObject,
 *     AbortMultipartUpload and ListMultipartUploadParts, and DeleteObject on `…/exports/*\/work/*` only (the work
 *     objects of an export that may not go on);
 *   - the workspace's own objects (slice 4b), read-only: `s3:ListBucket` only with the `s3:prefix` `ws/{one id}/*`,
 *     and `s3:GetObject` on `ws/{one id}/*` (its raw/, silver/ and any other folder; the code skips its exports and
 *     refuses another workspace's key); no write, tag or delete there;
 *   - with the engineering agents (3g3-c part 3, `grantEngineeringReads`; every workspace's since 8.00.00): a Scan of
 *     voc-engineering (the one Scan of the job; the `default` scope's and other workspaces' rows are in its reach, and
 *     the code's prefix filter and row check keep the export to the workspace's rows), the listing of
 *     voc-eng-workspace under `ws/<one id>/` and (3g3-c part 4) `s3:GetObject` of its objects under `ws/<one id>/*`,
 *     with the bucket key's decrypt;
 *   - KMS; its own invoke; the `jobs` channel's publish (processing-stack-consolidated.ts); no SSM and no Secrets
 *     Manager: a workspace's credentials are never exported.
 *
 * Reserved concurrency 10 (free: it only caps the function's share and guarantees it, tenet 7). Why 10: the
 * workspace's export lock already allows one export per workspace, and each export runs one invocation at a time
 * (two for the seconds of a hand-over, while the next starts and the last returns), so 10 lets about five
 * workspaces export at once before an invoke is throttled, which makes throttling rare, and it keeps the account's
 * quota need small (the MCP endpoint's 20 + these 10 + the 100 Lambda keeps unreserved: 130, docs/deployment.md).
 * No async retry (`retryAttempts: 0`: a retried generation would race its own claim). A throttled invoke is retried
 * by Lambda for up to 40 minutes (`maxEventAge`), then dropped: 40 minutes of waiting plus a 15-minute invocation
 * stay inside the lock's hour (`STALE_AFTER`, lambda/shared/source_erasure.py; the claim's freshness,
 * lambda/shared/export_jobs.py `claim_generation`), so a late invoke never runs beside an export that took the
 * workspace's freed lock. A dropped invoke is never silent: past that hour the lock is stale (a new start works) and
 * the API shows the export failed (`job_view`), "The export did not start" for a start, "The export stopped before
 * it finished" for a hand-over.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import { Construct } from 'constructs';

import { WORKSPACE_EXPORT_FUNCTION_BASE_NAME } from '../utils/function-names';
import { PY_LAMBDA_ASSET_EXCLUDES, WORKER_TREE_ASSET_EXCLUDES } from '../utils/lambda-asset-excludes';
import { LOG_RETENTION } from '../utils/log-retention';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import { grantKeyScopedWrites } from '../utils/table-write-grants';
import { grantInvokeByName, type JobWorkerProps, workerRole } from '../utils/worker-lambda';
import { WORKSPACE_PLAN_PARTITION } from '../utils/workspace-delete-grants';
import { WORKSPACE_EXPORTS_PREFIX, WORKSPACE_ID_PATTERN, WORKSPACE_OBJECTS_PREFIX } from './core-buckets';
import {
  engineeringExportedAgentPartitionsOf, engineeringObjectsOf, engineeringPartitionsOf, type WorkspaceDeleteEngineering,
} from './workspace-delete-engineering';

/** Path-style handler: the bundle keeps `jobs/workspace_export/` with `shared/` beside `jobs/`. */
const EXPORT_HANDLER = 'jobs/workspace_export/handler.lambda_handler';
/** At most this many exports run at once in the deployment (reserved concurrency costs nothing). */
export const WORKSPACE_EXPORT_RESERVED_CONCURRENCY = 10;
/** An invoke (a start or a hand-over) older than this is dropped, never run late: with the 15-minute timeout it
 *  stays 5 minutes inside the lock's hour (the header). */
export const WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES = 40;
/** One vCPU (the Python cap, lib/sizing/policy.ts): DEFLATE is CPU-bound, and a 64 MB part is buffered. */
const EXPORT_MEMORY_MB = 1769;
/** The index the job reads a workspace's feedback through, by day (lambda/shared/indexes.py). */
const FEEDBACK_BY_DATE_INDEX = 'gsi1-by-date';
/** A workspace's export jobs and their lock in voc-aggregates (lambda/shared/export_jobs.py). */
export const EXPORT_JOB_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#JOB#export`;
/** One workspace's day partitions of that index. */
export const WORKSPACE_DATE_PARTITIONS = `WS#${WORKSPACE_ID_PATTERN}#DATE#*`;

/** Query of voc-feedback's gsi1-by-date only, where the partition is one workspace's day
 *  ({@link WORKSPACE_DATE_PARTITIONS}; the code pins which): the export's feedback read, and a workspace's category
 *  reprocess (lambda/shared/reprocess_slices.py `read_day_page`). Never the table, never a Scan. */
export function grantWorkspaceDaysQuery(role: iam.IRole, feedbackTable: dynamodb.ITable): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'QueryFeedbackByDate',
    actions: ['dynamodb:Query'],
    resources: [`${feedbackTable.tableArn}/index/${FEEDBACK_BY_DATE_INDEX}`],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_DATE_PARTITIONS] } },
  }));
}
/** Every partition of one workspace in voc-aggregates. */
const WORKSPACE_PARTITIONS = `WS#${WORKSPACE_ID_PATTERN}#*`;
/** voc-memory's status index (lambda/shared/indexes.py MEMORY_BY_STATUS_INDEX). */
const MEMORY_BY_STATUS_INDEX = 'gsi1-by-memory-status';
/**
 * One workspace's memory partitions on the table the job reads (lambda/shared/ws_repo.py `memory_*_pk`): its company
 * memories, their events and its import rows.
 */
export const MEMORY_TABLE_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#MEM#company`, `WS#${WORKSPACE_ID_PATTERN}#MEMEVT#*`,
  `WS#${WORKSPACE_ID_PATTERN}#MEMIMPORT`];
/** What the job may only count, never read (`dynamodb:Select` `COUNT`): their owners' (docs/memory.md). */
const MEMORY_CURSOR_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#MEMCURSOR`;
const MEMORY_PERSONAL_STATUS_PARTITIONS = `WS#${WORKSPACE_ID_PATTERN}#MEMSTATUS#personal#*`;
/** A Query's condition there: those partitions, and a count only (no row, no attribute, comes back). */
const countOnly = (partition: string) => ({
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [partition] },
  StringEquals: { 'dynamodb:Select': 'COUNT' },
});
/**
 * The workspace's list of conversation owners in voc-conversations (lambda/shared/ws_repo.py `conversants_pk`), read
 * for its `sk` (each owner's subject) alone, and each owner's partition there, counted only (7.24.00): a person's
 * conversations are theirs, never in the export.
 */
export const CONVERSANTS_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#CONVERSANTS`;
export const CONVERSATION_OWNER_PARTITIONS = `WS#${WORKSPACE_ID_PATTERN}#USER#*`;
/**
 * What the job may read of the owner list (`dynamodb:Attributes`, which must be sent): the row's key only, never its
 * `first_at`. The code projects `sk` alone; `pk` is listed too, as this repo's other attribute-limited grants list
 * the table's keys, so a request that also names the key it queries is not refused; it adds nothing to what the role
 * can learn, since it is the partition `dynamodb:LeadingKeys` already names.
 */
export const CONVERSANTS_ATTRIBUTES = ['pk', 'sk'];
/**
 * One workspace's project partitions in voc-projects the job reads (7.39.00, lambda/jobs/workspace_export/projects.py):
 * its registry of project ids, each project's own partition (its company persona library's too), its document
 * versions, its series' comment partitions, its registry of review links and each link's own row. Never the
 * deployment's `PROJECT#`, `DOCSHARE#` or `PROJECT_ID#` rows, a reviewer's `DCRATE#` counters or an index.
 */
export const PROJECT_TABLE_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#PROJECT_IDS`,
  `WS#${WORKSPACE_ID_PATTERN}#PROJECT#*`, `WS#${WORKSPACE_ID_PATTERN}#DOCUMENT_VERSIONS#PROJECT#*`,
  `WS#${WORKSPACE_ID_PATTERN}#DCOMMENTS#*`, `WS#${WORKSPACE_ID_PATTERN}#DOCSHARE_IDS`,
  `WS#${WORKSPACE_ID_PATTERN}#DOCSHARE#*`, `WS#${WORKSPACE_ID_PATTERN}#LIBRARY`];
/** A workspace's project partitions in voc-jobs (its jobs) and voc-participants (its links to lists and people). */
export const PROJECT_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#PROJECT#*`];
/**
 * One workspace's own partitions in voc-participants the job reads (8.00.00, lambda/jobs/workspace_export/
 * participants.py): its engagement settings and boards' audience, its index of its people's, lists' and asks'
 * partitions, and those partitions. Never an address guard (`EMAIL#*`), a token's row or an index.
 */
export const PARTICIPANT_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#SETTINGS`, `WS#${WORKSPACE_ID_PATTERN}#PARTICIPANTS`,
  `WS#${WORKSPACE_ID_PATTERN}#PERSON#*`, `WS#${WORKSPACE_ID_PATTERN}#LIST#*`, `WS#${WORKSPACE_ID_PATTERN}#ASK#*`];
/**
 * One workspace's partitions in voc-agents the job reads (7.80.00, lambda/jobs/workspace_export/agents.py): its
 * registry of its agents' and workflows' partitions, each agent's (with its runs) and each workflow's, (W6c,
 * 7.617.00) each run's journal (`#RUN#*`), (3g3-c) the engineering agents' two settings partitions and (8.00.00,
 * stream A3) their history's audit partitions (ws_repo.py `engineering_settings_history_pk`; one pattern, the role's
 * inline policy being near the size CDK splits it at), and (stream A4) each agent's pause and resume history's audit
 * partition (`agent_history_pk`: `#AUDIT#agent#*`). Never the
 * deployment's rows (`AGENT#`, `WORKFLOW#`, `RUN#`, the engineering agents') or the listing index; the plans
 * (`PLAN#*`) have a statement of their own.
 */
export const AGENT_TABLE_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}#AGENT_REGISTRY`,
  `WS#${WORKSPACE_ID_PATTERN}#AGENT#*`, `WS#${WORKSPACE_ID_PATTERN}#RUN#*`, `WS#${WORKSPACE_ID_PATTERN}#WORKFLOW#*`,
  `WS#${WORKSPACE_ID_PATTERN}#SETTINGS#engineering`, `WS#${WORKSPACE_ID_PATTERN}#SETTINGS#engineering_setup`,
  `WS#${WORKSPACE_ID_PATTERN}#AUDIT#engineering#settings#*`, `WS#${WORKSPACE_ID_PATTERN}#AUDIT#agent#*`];
/** A workspace's two control-plane partitions in voc-workspaces (lambda/shared/ws_repo.py `control_query`). */
export const CONTROL_PARTITIONS = [`WS#${WORKSPACE_ID_PATTERN}`, `AUDIT#WS#${WORKSPACE_ID_PATTERN}`];
/** What the job does to the objects under a workspace's exports. */
const EXPORT_OBJECT_ACTIONS = ['s3:PutObject', 's3:PutObjectTagging', 's3:GetObject', 's3:AbortMultipartUpload',
  's3:ListMultipartUploadParts'];

export interface WorkspaceExportWorkerProps extends JobWorkerProps {
  feedbackTable: dynamodb.ITable;
  aggregatesTable: dynamodb.ITable;
  workspacesTable: dynamodb.ITable;
  memoryTable: dynamodb.ITable;
  conversationsTable: dynamodb.ITable;
  projectsTable: dynamodb.ITable;
  jobsTable: dynamodb.ITable;
  participantsTable: dynamodb.ITable;
  /** voc-agents (7.80.00): the workspace's agents and workflows. */
  agentsTable: dynamodb.ITable;
  /** voc-radar (7.614.00): the workspace's own Radar rows (lambda/jobs/workspace_export/entities.py `radar`). */
  radarTable: dynamodb.ITable;
  rawDataBucket: s3.IBucket;
  /** With the engineering agents (3g3-c part 3; every workspace since 8.00.00): voc-engineering and
   * voc-eng-workspace, whose rows and objects each workspace's export carries (lambda/jobs/workspace_export/
   * engineering.py). */
  engineering?: WorkspaceDeleteEngineering;
}

/**
 * The engineering entities' reads (3g3-c part 3; every workspace's since 8.00.00), with the engineering agents: a
 * keys-only Scan of voc-engineering (`dynamodb:Attributes` `pk`, `sk`, `SPECIFIC_ATTRIBUTES`, a projection required),
 * which no condition can hold to a partition (`dynamodb:LeadingKeys` does not bind a Scan), then the rows read whole by
 * BatchGetItem of those keys, held to one workspace id's partitions (`WS#<one id>#*`: never the deployment's
 * `default` scope or the runs' routing rows). Since the 8.00.00 review (cdk-iam-07; before it a whole-row Scan): the
 * Scan reaches the `default` scope's and the other workspaces' keys only, and the code holds both reads to the
 * exported workspace's rows, its filter on `WS#{ws}#` and its row check (lambda/shared/ws_repo.py
 * `WorkspaceTable.scan`, which refuses any other row, and `batch_get_item`, which checks every key; no credential is
 * kept there: the connections' secrets are in SSM, which the job never reads), as the hard delete's keys-only Scan. And the listing of voc-eng-workspace under `ws/<one id>/`
 * (`s3:prefix`, `WORKSPACE_ID_PATTERN`: one workspace id's shape, never `default`'s) and (3g3-c part 4)
 * `s3:GetObject` of its objects there, under `ws/<one id>/*` only (the export copies them whole into the zip as
 * `engineering_objects/…`), with `kms:Decrypt` of
 * the bucket's key (the stack's) conditioned on `kms:ViaService` S3 in the stack's region: read-only, no write, tag or
 * delete. (The role's grant on the stack's key for the tables, `kmsKey.grantEncryptDecrypt`, predates this and is not
 * conditioned; this statement is the one the copy is written against.)
 */
function grantEngineeringReads(role: iam.Role, { table, bucket, workspace }: WorkspaceDeleteEngineering,
  kmsKey: kms.IKey, agentsTable: dynamodb.ITable): void {
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ScanEngineeringScopeKeys',
    actions: ['dynamodb:Scan'],
    resources: [table.tableArn],
    conditions: {
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      Null: { 'dynamodb:Attributes': 'false' },
    },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ReadEngineeringScopeRows',
    actions: ['dynamodb:BatchGetItem'],
    resources: [table.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringPartitionsOf(workspace) } },
  }));
  // (8.00.00, W7d) The engineering agents' own rows in voc-agents (lambda/jobs/workspace_export/engineering_agents.py):
  // Query only, of one workspace id's connections, their attestations, issue claims and triage rows.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryEngineeringAgentsRows',
    actions: ['dynamodb:Query'],
    resources: [agentsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringExportedAgentPartitionsOf(workspace) } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ListEngineeringScopeObjects',
    actions: ['s3:ListBucket'],
    resources: [bucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': [engineeringObjectsOf(workspace)] } },
  }));
  const objects = bucket.arnForObjects(engineeringObjectsOf(workspace));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ReadEngineeringScopeObjects',
    actions: ['s3:GetObject'],
    resources: [objects],
  }));
  // The objects' key (the stack's, core-buckets.ts createEngineeringWorkspaceBucket): the statement the copy is
  // written against, decrypt through S3 in this region. It restricts nothing on its own: the role's older
  // `kmsKey.grantEncryptDecrypt` on the same key is not conditioned (see the docblock above).
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'DecryptEngineeringScopeObjects',
    actions: ['kms:Decrypt'],
    resources: [(bucket.encryptionKey ?? kmsKey).keyArn],
    conditions: { StringEquals: { 'kms:ViaService': `s3.${cdk.Stack.of(role).region}.amazonaws.com` } },
  }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'A workspace\'s export copies its engineering objects (every current object under ws/{id}/ of the '
      + 'engineering workspace bucket, one workspace id\'s shape, never default\'s); GetObject only, no write, tag '
      + 'or delete',
    findings: [resourceFinding(objects)],
  }]);
}

/** (8.00.00, W7d) The engineering tree's files the export ships, and nothing else of it: the secret patterns its scan
 * reuses (lambda/jobs/workspace_export/secret_scan.py, engineering/quality_gate/text.py `redact`). */
export const EXPORT_ENGINEERING_FILES = ['engineering/__init__.py', 'engineering/quality_gate/__init__.py',
  'engineering/quality_gate/text.py'];
/** The excludes that keep those files in the staged tree (the worker trees' list leaves `/engineering/` out). */
export const EXPORT_ENGINEERING_EXCLUDES = ['!/engineering/', '/engineering/*', '!/engineering/__init__.py',
  '!/engineering/quality_gate/', '/engineering/quality_gate/*', '!/engineering/quality_gate/__init__.py',
  '!/engineering/quality_gate/text.py'];

/**
 * Staged from `lambda/`, pruned to `jobs/workspace_export`, `jobs/__init__.py` and `shared/` (as voc-retention's
 * bundle is), so no other job, API handler or worker tree moves this hash.
 */
function exportCode(): lambda.Code {
  return pythonLambdaAsset('lambda', {
    exclude: [
      ...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES,
      '/aggregator/', '/api/', '/processor/', '/research/',
      '/jobs/*', '!/jobs/__init__.py', '!/jobs/workspace_export/',
      ...EXPORT_ENGINEERING_EXCLUDES,
    ],
    copy: [
      'mkdir -p /asset-output/jobs /asset-output/engineering/quality_gate',
      'cp /asset-input/jobs/__init__.py /asset-output/jobs/',
      'cp -r /asset-input/jobs/workspace_export /asset-output/jobs/',
      ...EXPORT_ENGINEERING_FILES.map((file) => `cp /asset-input/${file} /asset-output/${file}`),
      'cp -r /asset-input/shared /asset-output/',
    ],
  });
}

/** The export job (see the module comment); the caller wires its job notice (`grantRealtimePublish`). */
export function createWorkspaceExportWorker(scope: Construct, id: string,
  props: WorkspaceExportWorkerProps): lambda.Function {
  const worker = new Construct(scope, id);
  const {
    uniqueName, kmsKey, feedbackTable, aggregatesTable, workspacesTable, memoryTable, conversationsTable, projectsTable,
    jobsTable, participantsTable, agentsTable, radarTable, rawDataBucket,
  } = props;
  const functionName = uniqueName(WORKSPACE_EXPORT_FUNCTION_BASE_NAME);
  const role = workerRole(worker, 'ExportRole');
  grantWorkspaceDaysQuery(role, feedbackTable);
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ReadWorkspaceAggregates',
    actions: ['dynamodb:GetItem', 'dynamodb:Query'],
    resources: [aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_PARTITIONS] } },
  }));
  grantKeyScopedWrites(aggregatesTable, role, ['UpdateItem'], [EXPORT_JOB_PARTITION]);
  // 7.614.00: the workspace's own Radar rows, read only, of its own partitions as in
  // voc-aggregates (its settings, scan state, owner list and the partitions that list names): no Scan, no write.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ReadWorkspaceRadar',
    actions: ['dynamodb:GetItem', 'dynamodb:Query'],
    resources: [radarTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_PARTITIONS] } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryWorkspaceControlPlane',
    actions: ['dynamodb:Query'],
    resources: [workspacesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': CONTROL_PARTITIONS } },
  }));
  // Slice 4c: the workspace's company memory (lambda/jobs/workspace_export/memory.py), Query only, of exactly its
  // partitions: the table's company, event and import partitions read; its cursor partition and the status index's
  // personal partitions counted only (`dynamodb:Select` `COUNT`: personal memories and sessions are their owners').
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryWorkspaceMemory',
    actions: ['dynamodb:Query'],
    resources: [memoryTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': MEMORY_TABLE_PARTITIONS } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'CountWorkspaceMemoryCursors',
    actions: ['dynamodb:Query'],
    resources: [memoryTable.tableArn],
    conditions: countOnly(MEMORY_CURSOR_PARTITION),
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'CountWorkspacePersonalMemories',
    actions: ['dynamodb:Query'],
    resources: [`${memoryTable.tableArn}/index/${MEMORY_BY_STATUS_INDEX}`],
    conditions: countOnly(MEMORY_PERSONAL_STATUS_PARTITIONS),
  }));
  // 7.24.00: the members' conversations, counted, never exported (lambda/jobs/workspace_export/conversations.py).
  // The owner list is read for its key alone: `dynamodb:Attributes` must be sent (`Null` false), name only `pk` and
  // `sk`, and the request must ask for those attributes only (`SPECIFIC_ATTRIBUTES`); each owner's partition only
  // counted (the code asks once, `Limit` 1: has any). The COUNT statement cannot fix the limit, the key condition, a
  // filter or a start key (no limit would count a person's conversations; a narrower `begins_with`, a `BETWEEN` or a
  // filter could probe their `CONV#` ids): IAM cannot prevent that; only the code holds it.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ListWorkspaceConversationOwners',
    actions: ['dynamodb:Query'],
    resources: [conversationsTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [CONVERSANTS_PARTITION] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': CONVERSANTS_ATTRIBUTES },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      Null: { 'dynamodb:Attributes': 'false' },
    },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'CountWorkspaceConversations',
    actions: ['dynamodb:Query'],
    resources: [conversationsTable.tableArn],
    conditions: countOnly(CONVERSATION_OWNER_PARTITIONS),
  }));
  // 7.39.00: the workspace's projects (lambda/jobs/workspace_export/projects.py), Query only, of exactly their
  // partitions, on the tables (no index). IAM cannot pin the sort key or the attributes: the role may read every row
  // of those partitions (a series' SHARE pointer, a link's id in its key, a version counter's lease, an assist job)
  // and a deleted project's partitions; only the code reads the listed row kinds, writes the allowlisted
  // fields and skips a project its registry marks deleted.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryWorkspaceProjects',
    actions: ['dynamodb:Query'],
    resources: [projectsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PROJECT_TABLE_PARTITIONS } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryWorkspaceProjectJobsAndLists',
    actions: ['dynamodb:Query'],
    resources: [jobsTable.tableArn, participantsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PROJECT_PARTITIONS } },
  }));
  // 8.00.00: the workspace's participants (lambda/jobs/workspace_export/participants.py), Query only, of exactly its
  // partitions, on the table (no index): never an address guard. IAM cannot pin the sort key or the attributes; only
  // the code exports the listed row kinds' allowlisted fields (never a token hash or the lower-cased address).
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryWorkspaceParticipants',
    actions: ['dynamodb:Query'],
    resources: [participantsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PARTICIPANT_PARTITIONS } },
  }));
  // 7.80.00: the workspace's agents and workflows (lambda/jobs/workspace_export/agents.py), Query only, of exactly their
  // partitions, on the table (no index). IAM cannot pin the sort key or the attributes: the role may read every row of
  // those partitions (an agent's lock and counters, a workflow's saver, a run row); only the code reads the listed
  // row kinds and writes the allowlisted fields.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'QueryWorkspaceAgents',
    actions: ['dynamodb:Query'],
    resources: [agentsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': AGENT_TABLE_PARTITIONS } },
  }));
  // (W6b) The plans the workspace's registry lists: read only once their META names the workspace (the module doc);
  // (8.00.00, review cdk-08 #2) in its layer (one workspace id), or at PLAN#{id} for one approved there before.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ReadWorkspacePlans',
    actions: ['dynamodb:GetItem', 'dynamodb:Query'],
    resources: [agentsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PLAN#*', WORKSPACE_PLAN_PARTITION] } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'WriteWorkspaceExports',
    actions: EXPORT_OBJECT_ACTIONS,
    resources: [rawDataBucket.arnForObjects(`${WORKSPACE_EXPORTS_PREFIX}*`)],
  }));
  // An export that may not go on (its row erased, or held by another invocation) deletes the work objects it wrote:
  // `{export id}/work/*` only, never a zip (the key must hold `/work/` after the export's folder).
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'DeleteWorkspaceExportWorkObjects',
    actions: ['s3:DeleteObject'],
    resources: [rawDataBucket.arnForObjects(`${WORKSPACE_EXPORTS_PREFIX}*/work/*`)],
  }));
  // Slice 4b: the workspace's own objects into its zip (lambda/jobs/workspace_export/objects.py), read-only. The
  // listing names `ws/{one id}/` as its prefix (lambda/shared/ws_repo.py `WorkspaceObjects`, which refuses any other
  // key and skips the exports), and a read reaches one workspace's keys only; the event names the workspace.
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ListWorkspaceObjects',
    actions: ['s3:ListBucket'],
    resources: [rawDataBucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': [WORKSPACE_OBJECTS_PREFIX] } },
  }));
  role.addToPolicy(new iam.PolicyStatement({
    sid: 'ReadWorkspaceObjects',
    actions: ['s3:GetObject'],
    resources: [rawDataBucket.arnForObjects(WORKSPACE_OBJECTS_PREFIX)],
  }));
  if (props.engineering !== undefined) grantEngineeringReads(role, props.engineering, kmsKey, agentsTable);
  // Encrypt for the zip and its work objects; decrypt for those and for the workspace's objects (SSE-KMS, through S3).
  kmsKey.grantEncryptDecrypt(role);
  // The hand-over before the 15-minute ceiling, by name (a GetAtt from its own role would be a cycle).
  grantInvokeByName(cdk.Stack.of(worker), role, [functionName], 'SelfInvoke');

  return new lambda.Function(worker, 'Export', {
    functionName,
    role,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: EXPORT_HANDLER,
    code: exportCode(),
    layers: [props.layer],
    timeout: cdk.Duration.minutes(15),
    memorySize: EXPORT_MEMORY_MB,
    reservedConcurrentExecutions: WORKSPACE_EXPORT_RESERVED_CONCURRENCY,
    // A hidden re-drive would race the generation claim; a stale event is dropped, not run late.
    retryAttempts: 0,
    maxEventAge: cdk.Duration.minutes(WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES),
    environment: {
      FEEDBACK_TABLE: feedbackTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      WORKSPACES_TABLE: workspacesTable.tableName,
      MEMORY_TABLE: memoryTable.tableName,
      CONVERSATIONS_TABLE: conversationsTable.tableName,
      PROJECTS_TABLE: projectsTable.tableName,
      JOBS_TABLE: jobsTable.tableName,
      PARTICIPANTS_TABLE: participantsTable.tableName,
      AGENTS_TABLE: agentsTable.tableName,
      RADAR_TABLE: radarTable.tableName,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      // The engineering entities' table and bucket (lambda/jobs/workspace_export/handler.py), with the agents only.
      ...(props.engineering === undefined ? {} : {
        ENGINEERING_TABLE: props.engineering.table.tableName,
        ENGINEERING_WORKSPACE_BUCKET: props.engineering.bucket.bucketName,
      }),
      POWERTOOLS_SERVICE_NAME: WORKSPACE_EXPORT_FUNCTION_BASE_NAME,
      LOG_LEVEL: 'INFO',
    },
    logGroup: new logs.LogGroup(worker, 'ExportLogs', {
      logGroupName: `/aws/lambda/${functionName}`,
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });
}
