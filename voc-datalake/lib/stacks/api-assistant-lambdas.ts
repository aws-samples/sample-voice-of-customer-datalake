/**
 * VocApiStack's memory and agents APIs, the streaming AI assistant, S3 import (api-s3-import-lambda.ts)
 * and the data explorer (api-data-explorer-lambda.ts). Resources are created on the stack itself — see api-context.ts.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { NodejsFunction, OutputFormat } from 'aws-cdk-lib/aws-lambda-nodejs';
import * as path from 'path';
import type { IConstruct } from 'constructs';
import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { grantClaudeModels, grantClaudeModelsToFunction } from '../utils/claude-model-grant';
import { grantEmbeddingModel } from '../utils/memory-recall-grant';
import {
  AGENTS_API_FUNCTION_BASE_NAME, ENGINEERING_BOARD_FUNCTION_BASE_NAME, ENGINEERING_START_FUNCTION_BASE_NAME,
  MEMORY_API_FUNCTION_BASE_NAME,
} from '../utils/function-names';
import { snapStartFunctionProps } from '../utils/snapstart';
import { CDN_SIGNING_PARAMETER_ENV, grantDeploymentParameter } from '../utils/deployment-parameters';
import {
  grantFreezeRefusalReads, grantWorkspaceMembershipWithFreezeRead, grantWorkspaceResolution,
  grantWorkspaceRoleAndStatusReads,
} from '../utils/workspace-resolution-grants';
import type { ApiStackContext } from './api-context';
import { WORKSPACE_ID_PATTERN, WORKSPACE_MEMORY_IMPORTS_PREFIX } from './core-buckets';
import { createS3ImportLambda } from './api-s3-import-lambda';
import { createDataExplorerLambda } from './api-data-explorer-lambda';
import { coreStackOf, corePolicyFor } from './api-core-policies';
import { engineeringKeysOf, engineeringObjectArns } from './core-buckets';
import { invokeByNameStatement } from '../utils/worker-lambda';
import { engineeringAgentsEnabled } from './engineering-broker';
import { appTokensFunctionName } from './engineering-app-tokens';
import { grantEngineeringReadiness } from './api-engineering-readiness';
import { grantPrdProjectCheck } from './api-engineering-prd-check';
import { grantApproverNames } from './api-approver-names';
import { grantIssuesSourceFollow } from './api-engineering-issues-sync';
import { grantEngineeringRunReads } from './api-engineering-run-reads';
import { agentsApiRole, grantEngineeringVoice } from './api-engineering-voice';
import { grantEngineeringCredentialWrites } from './api-engineering-credential-writes';
import { grantEngineeringCuration } from './api-engineering-curation';
import { engineeringRunCaps } from './engineering-start';
import type { PluginManifest } from '../plugin-loader';
import { denyIssueTriageWrites, denyKiroListingWrites } from './engineering-runtime-grants';
import { grantMemoryCitationWrites } from './retention-review-copies';
import { grantExactReads } from '../utils/table-write-grants';
import { grantWriteAudit, writeAuditStatement } from '../utils/write-audit-grants';
import { grantAgentsDelete } from './api-agents-delete';
import { engineeringFamilyPartitions } from '../utils/engineering-partitions';

/*
 * The voc-engineering row families the Agents API writes, each under the scopes an engineering grant names
 * (lib/utils/engineering-partitions.ts `engineeringFamilyPartitions`: `default` and one workspace id, never `WS#*#…`):
 * - `RUNREQ`: the run requests (7.53.00, lambda/engineering/run_requests.py `WS#<scope>#RUNREQ#queue`);
 * - `SKILL`: the skills (skills/store.py `WS#<ws>#SKILL#<connection>#<role>`);
 * - `AGENTCARD`: the Registry's cards made from a skill (7.52.00, registry/cards.py `_pk`, each card's and the
 *   listing's `WS#<ws>#AGENTCARD#_list`);
 * - `BENCH`: a connection's own benchmark cases (8.00.00, G251; benchmark/connection_cases.py `bench_pk`).
 */

/**
 * The assistant's run ceiling: the Lambda timeout AND the /chat/stream
 * integration timeout (api-routes.ts; a response-streaming integration may run
 * up to 15 minutes). One value so the two cannot drift; the stream contract's
 * STALE_RUN_SECONDS and the Bedrock requestTimeout are sized against it. The
 * workspace hard delete's fence depends on it too: a run's last conversation
 * write lands within one of these after the workspace is marked `deleting`
 * (lambda/stream/src/assistant/session/workspace-status.ts); docs/multi-workspace.md
 * names this value, and raising it raises the fence (api-stack-assist-workers.test.ts).
 */
export const CHAT_STREAM_TIMEOUT = cdk.Duration.minutes(15);

/**
 * The voc-conversations partitions the stream Lambda reads and writes a conversation in: the caller's own
 * (`USER#{sub}`) and theirs inside a workspace (`WS#{one id}#USER#{sub}`), lambda/stream/src/assistant/session/record.ts
 * `callerPartition`.
 */
const CONVERSATION_PARTITIONS = ['USER#*', `WS#${WORKSPACE_ID_PATTERN}#USER#*`];
/** A workspace's list of conversation owners (record.ts `conversantKey`, shared/conversations.py `conversant_key`). */
const CONVERSANTS_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#CONVERSANTS`;
/** The Agents API role's customer-managed policy in VocCoreStack (8.00.00, api-core-policies.ts): the run workspace's
 *  reads and the readiness checks' grants. */
export const AGENTS_ENGINEERING_POLICY_ID = 'AgentsApiEngineeringPolicy';
/** (8.00.00, stream A3) The Agents API role's VocCoreStack policy holding its writes of voc-engineering (a person's
 *  decisions on skills, cards, knowledge, the agents' memory, benchmark cases and run requests) and the skills' and
 *  cards' history rows' put in their audit partitions: the audit-row guard names it a writer of those partitions and
 *  puts its Denies in it, so the role's inline policy, at its 70% size check, holds no voc-engineering write. */
export const AGENTS_ENGINEERING_WRITES_POLICY_ID = 'AgentsApiEngineeringWritesPolicy';
/** (8.00.00, stream A3) The skills' and the Registry cards' history partitions under each engineering scope
 *  (engineering/skills/store.py `_log_pk`, engineering/registry/cards.py `_log_pk`), and (stream A4) the connections'
 *  knowledge audit partitions (engineering/knowledge/store.py `knowledge_log_pk`) and the agents' memory's repository
 *  and role scopes' people's decisions (engineering/agent_memory/store.py `_log_pk`). */
export const ENGINEERING_HISTORY_FAMILIES = ['AUDIT#engineering#skill', 'AUDIT#engineering#card',
  'AUDIT#engineering#knowledge', 'AUDIT#engineering#memory'] as const;
/** (8.00.00, G139) The Agents API role's VocCoreStack policy holding its write audit put (lib/utils/write-audit-grants.ts),
 *  on every build. */
export const AGENTS_WRITE_AUDIT_POLICY_ID = 'AgentsApiWriteAuditPolicy';

/**
 * What the Agents API's role may do with the stack's key through DynamoDB alone: what a customer-managed table key
 * needs from its caller (the same set lib/utils/exact-grants.ts leaves of CDK's encrypt-and-decrypt grant on a role
 * that uses DynamoDB), never a call of its own.
 */
const AGENTS_TABLES_KEY_ACTIONS = [
  'kms:Decrypt', 'kms:Encrypt', 'kms:GenerateDataKey', 'kms:GenerateDataKeyWithoutPlaintext', 'kms:ReEncryptFrom',
  'kms:ReEncryptTo',
] as const;

/** The domain Lambdas the assistant delegates its read tools to. */
export interface AssistantDelegates {
  projectsLambda: lambda.Function;
  metricsLambda: lambda.Function;
  feedbackFormLambda: lambda.Function;
  settingsLambda: lambda.Function;
  scrapersLambda: lambda.Function;
  /** The user directory (`list_users`, `get_user_access`): admin-only routes, read as the caller. */
  usersLambda: lambda.Function;
  /** Other brands (`get_radar`, docs/radar.md): read as the caller. */
  radarLambda: lambda.Function;
  /** Participant lists (`list_participant_lists`, docs/participants.md): voc-engagement-api, read as the caller. */
  engagementLambda: lambda.Function;
  /** Import runs (`list_import_runs`, docs/import-history.md): voc-manual-import-api's GET history, read as the caller. */
  manualImportLambda: lambda.Function;
}

export interface AssistantLambdas {
  memoryLambda: lambda.Function;
  agentsLambda: lambda.Function;
  chatStreamLambda: NodejsFunction;
  s3ImportLambda: lambda.Function;
  dataExplorerLambda: lambda.Function;
  /** The AgentCore web-search gateway, when deployed. */
  webSearch: { gatewayUrl: string; gatewayArn: string; toolName: string } | undefined;
}

/** (8.00.00, stream A3) The skills' and cards' history partitions under each scope an engineering grant names, and
 *  (stream A4) each connection's knowledge audit partition (a pack's, the tenets' decisions' and the docs' log rows:
 *  lambda/engineering/knowledge/store.py `knowledge_log_pk`). */
export function engineeringHistoryPartitions(scope: IConstruct): string[] {
  return ENGINEERING_HISTORY_FAMILIES.flatMap((family) => engineeringFamilyPartitions(scope, family));
}

/**
 * With the engineering agents, the agents API's reads of an engineering run (`/agents/engineering/<run_id>/…`,
 * lambda/engineering/views.py): GetItem and Query on voc-engineering (a run's rows, and the spend ledger's month
 * partitions for `GET /agents/engineering/spend`), and its one write, the skills' partitions (`SkillDecisions`: an
 * administrator's actions on a skill version); `lambda:InvokeFunction` on the board's function
 * for a person's go on a run (its own role writes it), on the start function for a run's start (never the
 * runtime's own function) and, since 7.45.00, on the GitHub Apps' token function for an installation's read
 * (engineering-app-tokens.ts: it reads an App's key with its own role; this one never does), and GetObject on the workspace
 * bucket's reports only, with `kms:Decrypt` on the stack's key through S3 alone (the table's key comes with the role's
 * DynamoDB-only grant, `AgentsTablesKey`). No unconditioned ListBucket (it would list every
 * run object's key): S3 answers a report version that was counted but never written with 403, which views.py reads as
 * missing (404), since the role may read every report key. Since 7.51.00 the run workspace's reads of the agents'
 * transcripts, patches and gate records and the runs' manifests, with a listing held to the transcripts' and patches'
 * prefixes (api-engineering-run-reads.ts). Since 7.51.02 `events:PutEvents` on the engineering bus, held to the API's
 * source and a person's steering and answer (api-engineering-voice.ts); a person's signals go through the start
 * function's `signal_run`, on the invoke below. Since 7.53.00 the run requests' writes (`RunRequests`: PutItem and
 * UpdateItem on `WS#<scope>#RUNREQ#*` alone, `default` and one workspace id, a local assistant's request for a Run now over MCP and an administrator's
 * decision on it). Returns the env that turns the routes on (shared/engineering_agents.py), or undefined: off, the
 * role gets nothing and the routes answer 404.
 */
function engineeringReads(ctx: ApiStackContext, role: iam.Role): Record<string, string> | undefined {
  if (!engineeringAgentsEnabled(ctx.stack)) return undefined;
  const { engineeringTable, engineeringWorkspaceBucket } = ctx.props;
  if (!engineeringTable || !engineeringWorkspaceBucket) {
    throw new Error('engineeringAgents needs VocCoreStack\'s voc-engineering table and voc-eng-workspace bucket');
  }
  // (8.00.00, stream A3) Every write of voc-engineering below is in a VocCoreStack policy of its own (api-core-policies.ts):
  // the audit-row guard names it the writer of the skills' and cards' history partitions, so its Denies are its own and
  // the role's inline policy, at its 70% size check, writes no voc-engineering row.
  const writes = corePolicyFor(ctx, role, AGENTS_ENGINEERING_WRITES_POLICY_ID,
    'The Agents API\'s writes of the engineering table: a person\'s decisions on skills, cards, knowledge packs, '
      + 'tenets, the agents\' memory, benchmark cases and run requests, and the skills\' and cards\' history rows');
  // An administrator's actions on a skill version (7.08.00, lambda/engineering/skills/actions.py through the skills
  // store): accept, reject, roll back, record a benchmark. Exactly what the store's writes use, on the skills'
  // partitions only: UpdateItem (a version's status, the HEAD's current version and its counter's ADD), PutItem (a
  // create-only version or log row) and ConditionCheckItem (the shared HEAD an acceptance checks); a transaction is
  // authorised by its items' own actions. No delete. The key through DynamoDB is AgentsTablesKey's. Since 7.52.00
  // also the Registry's cards made from a skill (lambda/engineering/registry/cards.py: a card's HEAD, its create-only
  // version and log rows and its listing row, `WS#<ws>#AGENTCARD#<id>` and `…#AGENTCARD#_list`), the same actions.
  writes.addStatements(new iam.PolicyStatement({
    sid: 'SkillDecisions',
    actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:ConditionCheckItem'],
    resources: [engineeringTable.tableArn],
    // (Null false: a request that names no partition key never matches ForAllValues vacuously)
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
        ...engineeringFamilyPartitions(role, 'SKILL'), ...engineeringFamilyPartitions(role, 'AGENTCARD')] },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  }));
  // (8.00.00, stream A3) Their history rows (accepted, rejected, rolled back, benchmarked, promoted from; a card's
  // created; since stream A4 a knowledge pack's approval or rejection, a tenets decision and a docs rendering, the
  // person by their sub alone), create-only in their own audit partitions, in the decision's transaction: PutItem alone.
  writes.addStatements(new iam.PolicyStatement({
    sid: 'SkillAndCardHistory', actions: ['dynamodb:PutItem'], resources: [engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringHistoryPartitions(role) },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  }));
  // (8.00.00, G251) A connection's own benchmark cases (lambda/engineering/benchmark/connection_cases.py): each new
  // version and its HEAD, create-only or held to the version the screen showed, in one transaction; PutItem alone, no
  // update or delete (a retirement is a version of its own).
  writes.addStatements(new iam.PolicyStatement({
    sid: 'BenchmarkCaseWrites', actions: ['dynamodb:PutItem'], resources: [engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringFamilyPartitions(role, 'BENCH') },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  }));
  grantKnowledgeDecisions(ctx, writes);
  // A person's go on a run goes through the board's function (engineering/board/api.py person_request), invoked
  // directly: its own role writes it (7.58.00: the one board action a person takes; it publishes nothing). This role
  // writes no row of the table. The agent roles may invoke the board only through its function URL
  // (`lambda:InvokedViaFunctionUrl`), so a direct invoke is this role's (VocProcessingStack deploys the function first;
  // reached by its deterministic name, as the plan-step runner reaches this stack's functions).
  // The run requests (7.53.00, lambda/engineering/run_requests.py): a local assistant's request for a Run now over MCP
  // (a create-only PutItem) and an administrator's confirm or decline of it and what came of it (a conditional
  // UpdateItem), on their one partition only. No delete; the Query that lists them is the table read above.
  writes.addStatements(new iam.PolicyStatement({
    sid: 'RunRequests',
    actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem'],
    resources: [engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringFamilyPartitions(role, 'RUNREQ') },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  }));
  // A run's start (`POST /agents/engineering/runs`) through the start function, by name: the runtime's code with a role of
  // its own (engineering-start.ts), entered where it takes `start_run` (and its few other actions: a Stop, a restart, a
  // person's checked signal since 7.51.02) and refuses every other one. Never voc-engineering-runtime itself, so this
  // role can never tick, launch or end a run, nor send the runtime anything unchecked.
  // A GitHub App's installation, read for the in-app connect flow (7.45.00, lambda/engineering/connectors/github_apps.py)
  // through the token function, by name: its own role reads the App's key, and this role asks it for
  // `inspect_installation` alone. No new SSM grant: the Apps' parameters are under the connections' path, written below.
  // (8.00.00) These three invokes by name are in the role's VocCoreStack policy below (deterministic names), the role's
  // inline policy being past its 70% size check again with the K wave's engineering writes.
  // The run workspace's reads and the readiness checks' grants: in the role's customer-managed policy in VocCoreStack
  // (8.00.00, api-core-policies.ts), beside the knowledge packs' objects, the role's inline policy being past its 70%
  // size check. Each statement names VocCoreStack's workspace bucket and key, or an ARN of a deterministic name.
  const corePolicy = corePolicyFor(ctx, role, AGENTS_ENGINEERING_POLICY_ID,
    'The Agents API\'s engineering reads: a run\'s reports, transcripts, patches, gate records and manifests, the '
      + 'knowledge packs and the cross-run Learn records, and the readiness checks');
  const coreStack = cdk.Stack.of(corePolicy);
  // The run views' reads of voc-engineering (GetItem and Query, the table's own ARN: no write, so no audit-row Deny
  // follows them there; 8.00.00, decision #14: moved here from the inline policy, past its 70% size check once
  // voc-agents joined the audit-row guard).
  corePolicy.addStatements(new iam.PolicyStatement({ actions: ['dynamodb:GetItem', 'dynamodb:Query'],
    resources: [engineeringTable.tableArn] }));
  corePolicy.addStatements(
    invokeByNameStatement(coreStack, [ctx.uniqueName(ENGINEERING_BOARD_FUNCTION_BASE_NAME)], 'BoardPersonActions'),
    invokeByNameStatement(coreStack, [ctx.uniqueName(ENGINEERING_START_FUNCTION_BASE_NAME)], 'StartEngineeringRuns'),
    invokeByNameStatement(coreStack, [appTokensFunctionName(ctx.uniqueName)], 'GitHubAppTokens'));
  grantKnowledgePackReads(ctx, corePolicy);
  const reports = engineeringObjectArns(role, engineeringWorkspaceBucket, (keys) => keys.reports);
  corePolicy.addStatements(new iam.PolicyStatement({ actions: ['s3:GetObject'], resources: reports }));
  // The reports' key: decrypt through S3 alone (the role writes nothing to the bucket).
  corePolicy.addStatements(new iam.PolicyStatement({
    sid: 'EngineeringReportsKey', actions: ['kms:Decrypt'], resources: [ctx.props.kmsKey.keyArn],
    conditions: { StringEquals: { 'kms:ViaService': `s3.${ctx.stack.region}.amazonaws.com` } },
  }));
  acknowledgeNag(corePolicy, [{
    id: 'AwsSolutions-IAM5',
    reason: 'Read-only on the engineering workspace\'s report objects (one per run, level, subject and version, known only at run time); never the runs\' own objects',
    findings: reports.map(resourceFinding),
  }]);
  // The run workspace's reads of the agents' transcripts, patches and gate records and the runs' manifests, and its
  // listings of the transcripts' and patches' prefixes alone (7.51.00, api-engineering-run-reads.ts).
  grantEngineeringRunReads(corePolicy, engineeringWorkspaceBucket);
  const parameterPrefixes = grantEngineeringCredentialWrites(ctx, role);
  // The readiness checks' own reads and the workspace bucket's probe (7.50.00, api-engineering-readiness.ts).
  const readiness = grantEngineeringReadiness(ctx, role, corePolicy);
  // The GitHub Issues source configured from the connections (7.50.02, api-engineering-issues-sync.ts): its settings in
  // the shared secret and its schedule rule turned on, where the github_issues plugin is deployed.
  const issues = grantIssuesSourceFollow(ctx, corePolicy);
  // A person's steering and answers on the engineering bus, and nothing else there (7.51.02, api-engineering-voice.ts).
  const voice = grantEngineeringVoice(ctx, corePolicy);
  // A PRD's project, one of the deployment's own (7.80.00, api-engineering-prd-check.ts).
  const prdCheck = grantPrdProjectCheck(corePolicy, ctx.props.projectsTable);
  // Who approved a pack or decided a tenets version, by name (the KB-1 P3, api-approver-names.ts).
  const approverNames = grantApproverNames(corePolicy, ctx.props.userPool);
  // A person's curation: the agents' memory, a knowledge pack's edit, the Learn pass's setting (8.00.00, G204,
  // api-engineering-curation.ts).
  const curation = grantEngineeringCuration(role, writes, corePolicy, engineeringTable, engineeringWorkspaceBucket);
  return {
    ...readiness,
    ...prdCheck,
    ...approverNames,
    ...curation,
    ...issues,
    ...voice,
    ENGINEERING_AGENTS: 'on',
    ...parameterPrefixes,
    ENGINEERING_PARAMETER_KEY: ctx.props.kmsKey.keyArn,
    ENGINEERING_TABLE: engineeringTable.tableName,
    ENGINEERING_WORKSPACE_BUCKET: engineeringWorkspaceBucket.bucketName,
    ENGINEERING_BOARD_FUNCTION: ctx.uniqueName(ENGINEERING_BOARD_FUNCTION_BASE_NAME),
    ENGINEERING_START_FUNCTION: ctx.uniqueName(ENGINEERING_START_FUNCTION_BASE_NAME),
    ENGINEERING_APP_TOKENS_FUNCTION: appTokensFunctionName(ctx.uniqueName),
    // Where GitHub sends the browser back after an App is made or installed (github_apps.py CREATED_PATH, INSTALLED_PATH):
    // this deployment's own CloudFront domain (a prefixed one's too), as the MCP OAuth endpoints name it.
    FRONTEND_URL: `https://${ctx.props.frontendDomainName}`,
    ...engineeringRunCaps(ctx.stack),
  };
}

/**
 * The knowledge flows' decisions (7.52.00, shared/agents_engineering_knowledge_routes.py over
 * lambda/engineering/knowledge/): an administrator's approval of a knowledge pack version, with the docs it renders
 * recorded (its `KDOCS` row and `KDOCSLOG#` row), and an acceptance or rejection of a tenets version: exactly what the
 * stores' transactions use (PutItem of a create-only log row or the rendering's row held to the number read, UpdateItem
 * of a version's status and its counter), on the repositories' partitions only (`WS#<scope>#REPO#*` under each scope a
 * grant names, core-buckets.ts `engineeringGrantScopesOf`; never the agent memory's `WS#<scope>#AMEM#REPO#*`, by
 * `dynamodb:LeadingKeys`, as the skills' decisions are). No delete, no ConditionCheckItem (none is used). The key
 * through DynamoDB is AgentsTablesKey's. In the role's engineering writes' VocCoreStack policy (8.00.00, stream A3).
 */
function grantKnowledgeDecisions(ctx: ApiStackContext, writes: iam.ManagedPolicy): void {
  const { engineeringTable } = ctx.props;
  if (!engineeringTable) return;
  writes.addStatements(new iam.PolicyStatement({
    sid: 'KnowledgeDecisions',
    actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem'],
    resources: [engineeringTable.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': engineeringKeysOf(writes, (keys) => keys.repoPartitions) },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  }));
}

/**
 * GetObject on the knowledge packs' objects (`ws/<scope>/knowledge/*`, each scope a grant names), read for an approval's rendering and a preview
 * (7.52.00), decrypted through S3 by the reports' key statement; in the role's customer-managed policy in VocCoreStack
 * (8.00.00, api-core-policies.ts).
 */
function grantKnowledgePackReads(ctx: ApiStackContext, policy: iam.ManagedPolicy): void {
  const { engineeringWorkspaceBucket } = ctx.props;
  if (!engineeringWorkspaceBucket) return;
  const knowledge = engineeringObjectArns(policy, engineeringWorkspaceBucket, (keys) => keys.knowledge);
  policy.addStatements(new iam.PolicyStatement({ sid: 'KnowledgePackObjects', actions: ['s3:GetObject'], resources: knowledge }));
  acknowledgeNag(policy, [{
    id: 'AwsSolutions-IAM5',
    reason: 'Read-only on the knowledge packs\' objects (one prefix: their keys name the connection, package and version, '
      + 'known only at run time), for an approval\'s rendering and the docs\' preview',
    findings: knowledge.map(resourceFinding),
  }]);
}

export function createAssistantLambdas(
  ctx: ApiStackContext, delegates: AssistantDelegates, options: Readonly<{ enabledPlugins: readonly PluginManifest[] }>,
): AssistantLambdas {
  const { stack, allowedOrigin, apiLayer, apiCode: createApiLambdaCode } = ctx;
  const {
    projectsLambda, metricsLambda, feedbackFormLambda, settingsLambda, scrapersLambda, usersLambda, radarLambda, engagementLambda,
    manualImportLambda,
  } = delegates;
  const {
    feedbackTable, aggregatesTable, memoryTable, agentsTable, conversationsTable, kmsKey, rawDataBucket,
    memoryExtractQueueUrl, memoryExtractQueueArn, agentRunStateMachine,
    avatarsCdnUrl, cdnSigningParameterName, cdnSigningKeyPairId, webSearchGatewayUrl, webSearchGatewayArn, webSearchToolName,
  } = ctx.props;

  // Memory API — /memory/* (docs/memory.md). Its own Lambda and role: the
  // only holder of voc-memory WRITES outside the Processing workers, and the
  // only API Lambda that embeds (Titan V2, dedup on explicit adds and merges).
  // No DeleteItem: forget = tombstone + archive, restore undoes it. Page imports
  // keep their original under memory-imports/ (read + put, never delete) and
  // are extracted asynchronously by the memory-extract queue.
  const memoryRole = ctx.role('MemoryLambdaRole');
  memoryTable.grant(memoryRole, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:Query');
  // Flags (memory_reviewer), company objectives (alignment), category access, model picker — all GetItem.
  aggregatesTable.grant(memoryRole, 'dynamodb:GetItem');
  // (8.00.00, W7b item 6) a merged memory indexed by its memories' reviews (lambda/shared/review_citations.py): its
  // index rows put and the erasure marks read, MEMCITE partitions only, no delete.
  grantMemoryCitationWrites(memoryRole, aggregatesTable);
  // (8.00.00, G139) A write's audit row, the deployment's (a workspace's goes through the resolution policy).
  grantWriteAudit(aggregatesTable, memoryRole);
  kmsKey.grantEncryptDecrypt(memoryRole);
  memoryRole.addToPolicy(new iam.PolicyStatement({ actions: ['sqs:SendMessage'], resources: [memoryExtractQueueArn] }));
  rawDataBucket.grantRead(memoryRole, 'memory-imports/*');
  rawDataBucket.grantPut(memoryRole, 'memory-imports/*');
  // A workspace's page imports: put under its own ws/{one id}/memory-imports/ (lambda/shared/memory_store.py); only
  // the extractor reads them.
  rawDataBucket.grantPut(memoryRole, `${WORKSPACE_MEMORY_IMPORTS_PREFIX}*`);
  // 'memory' surface (review suggestions, screening) + the fixed embedder (in-Region, exact ARN).
  grantClaudeModels(memoryRole, 'invoke');
  grantEmbeddingModel(memoryRole, stack.region);
  // Inside a workspace every route acts on its memories (lambda/api/memory_handler.py): the caller's membership, and a
  // platform admin's entry (decision 2) live-checked in Cognito and audited (lambda/shared/request_workspace.py).
  const memoryWorkspaceEnv = grantWorkspaceResolution(ctx.props.workspacesTable, memoryRole);
  ctx.props.userPool.grant(memoryRole, 'cognito-idp:AdminListGroupsForUser', 'cognito-idp:AdminGetUser');

  const memoryLambda = new lambda.Function(stack, 'MemoryApi', {
    ...snapStartFunctionProps(stack), // GET /memory cold start (lib/utils/snapstart.ts)
    // Shared constant: the agent conductor invokes this by name (retrieve).
    functionName: ctx.uniqueName(MEMORY_API_FUNCTION_BASE_NAME),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'memory_handler.lambda_handler',
    code: createApiLambdaCode('memory_handler.py'),
    role: memoryRole,
    timeout: cdk.Duration.seconds(30),
    // Power Tuning 2026-10-06 pinned 1024; superseded 2026-10-18 (73.7 % p95 at 1024 MB, lib/sizing/policy.ts)
    memorySize: 1536, // CPU-bound: memory buys vCPU; keep CPU <= 60% of the share
    environment: {
      MEMORY_TABLE: memoryTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      MEMORY_EXTRACT_QUEUE_URL: memoryExtractQueueUrl,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      ALLOWED_ORIGIN: allowedOrigin,
      POWERTOOLS_SERVICE_NAME: 'voc-memory-api',
      LOG_LEVEL: 'INFO',
      USER_POOL_ID: ctx.props.userPool.userPoolId,
      ...memoryWorkspaceEnv,
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('MemoryApiLogs', ctx.uniqueName(MEMORY_API_FUNCTION_BASE_NAME)),
  });

  // Agents API — /agents/*, /workflows/* (docs/autonomous-agents.md). Writes
  // are admin-only in the handler. "Run now" writes the queued RUN row and
  // starts voc-agent-run; cancel marks the run and stops the execution.
  // DELETE /agents/{id} archives; with ?permanent=true (8.00.00) a workspace's archived agent or workflow is deleted
  // for good, recorded first: its deletes pinned to one workspace id's partitions (api-agents-delete.ts).
  // (a fixed name with the engineering agents on, for the engineering bus's policy: api-engineering-voice.ts)
  const agentsRole = agentsApiRole(ctx);
  agentsTable.grant(agentsRole, 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:Query');
  grantAgentsDelete(agentsRole, agentsTable, ctx.props.workspacesTable);
  // (an issue's trusted triage rows: the engineering runtime's alone, 7.50.00)
  denyIssueTriageWrites(ctx.stack, agentsRole, agentsTable);
  // (a Kiro key's models listings: the engineering runtime's alone, 7.617.00; the Deny's policy is VocCoreStack's
  // since 8.00.00, api-core-policies.ts)
  denyKiroListingWrites(ctx.stack, agentsRole, agentsTable, coreStackOf(ctx));
  // Category access (which agents a user may see), category config, model picker — all GetItem.
  aggregatesTable.grant(agentsRole, 'dynamodb:GetItem');
  // (8.00.00, G139) A write's audit row, the deployment's (a workspace's goes to its AUDIT#WS#, under the put above): in
  // a VocCoreStack policy of its own (api-core-policies.ts), the role's inline policy being at its 70% size check; the
  // audit-row guard names that policy the writer of AUDIT#write#* and puts its other-partition Deny in it.
  corePolicyFor(ctx, agentsRole, AGENTS_WRITE_AUDIT_POLICY_ID,
    'The Agents API\'s write audit rows (AUDIT#write#<day>) in the aggregates table, put only')
    .addStatements(writeAuditStatement(aggregatesTable));
  // The stack's key only through the services that encrypt what this role reads and writes with it (7.03.01 audit):
  // DynamoDB here, for voc-agents, the aggregates table and, with the engineering module, voc-engineering; S3 for the
  // workspace's reports and SSM for the connections' parameters, in engineeringReads. The role calls KMS itself for
  // nothing, and voc-agent-run has no customer-managed key (its executions are encrypted by Step Functions' own).
  agentsRole.addToPolicy(new iam.PolicyStatement({
    sid: 'AgentsTablesKey', actions: [...AGENTS_TABLES_KEY_ACTIONS], resources: [kmsKey.keyArn],
    conditions: { StringEquals: { 'kms:ViaService': `dynamodb.${stack.region}.amazonaws.com` } },
  }));
  agentRunStateMachine.grantStartExecution(agentsRole);
  // A plan approved in a workspace: the approver's membership there, resolved as every route resolves it but
  // without a platform admin's entry (lambda/api/agents_handler.py `_approval_workspace`, `elevate=False`; 7.29.00).
  // And M3's freeze row, the cut-over's mark and the default slug's guard, in the same membership statement (M3-2,
  // lambda/shared/deployment_freeze.py): a deployment write here, or one in default's workspace (the one the mark or
  // the guard names), is refused while the freeze stands.
  const agentsWorkspaceEnv = grantWorkspaceMembershipWithFreezeRead(ctx.props.workspacesTable, agentsRole);
  const agentExecutionsArn = stack.formatArn({
    service: 'states',
    resource: 'execution',
    resourceName: `${agentRunStateMachine.stateMachineName}:*`,
    arnFormat: cdk.ArnFormat.COLON_RESOURCE_NAME,
  });
  agentsRole.addToPolicy(new iam.PolicyStatement({
    actions: ['states:StopExecution', 'states:DescribeExecution'],
    // Executions of THIS machine only. Built from the machine's name token so
    // the stop grant can never reach the research or document workflows.
    resources: [agentExecutionsArn],
  }));
  // `:*` is the EXECUTION name (one execution per run, named by run id) — the
  // machine itself is pinned, so this can reach no other workflow.
  acknowledgeNag(agentsRole, [{
    id: 'AwsSolutions-IAM5',
    reason: 'StopExecution/DescribeExecution address executions by name, one per agent run (named by run_id); the state machine part of the ARN is pinned to voc-agent-run',
    findings: [resourceFinding(agentExecutionsArn)],
  }]);

  const engineering = engineeringReads(ctx, agentsRole);
  const agentsLambda = new lambda.Function(stack, 'AgentsApi', {
    functionName: ctx.uniqueName(AGENTS_API_FUNCTION_BASE_NAME),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'agents_handler.lambda_handler',
    code: createApiLambdaCode('agents_handler.py', { engineering: engineering !== undefined }),
    role: agentsRole,
    timeout: cdk.Duration.seconds(30),
    // Power Tuning 2026-10-06 pinned 1024; superseded 2026-10-18 (94.6 % p95 at 1024 MB, lib/sizing/policy.ts)
    memorySize: 1769, // CPU-bound: 94.6 % p95 at 1024 MB, projected 63.1 % at 1536 → one vCPU (lib/sizing/policy.ts)
    environment: {
      AGENTS_TABLE: agentsTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      AGENT_RUN_STATE_MACHINE_ARN: agentRunStateMachine.stateMachineArn,
      ALLOWED_ORIGIN: allowedOrigin,
      POWERTOOLS_SERVICE_NAME: 'voc-agents-api',
      LOG_LEVEL: 'INFO',
      ...agentsWorkspaceEnv,
      ...engineering,
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('AgentsApiLogs', ctx.uniqueName('voc-agents-api')),
  });

  // Chat Stream (Node.js — API Gateway response streaming, replaces Python Function URL)
  const chatStreamLambda = new NodejsFunction(stack, 'ChatStreamApi', {
    functionName: ctx.uniqueName('voc-chat-stream'),
    entry: path.join(__dirname, '../../lambda/stream/src/handler.ts'),
    // The nodeModules install step below pairs CDK's generated minimal
    // package.json with a copied lockfile. Without this, CDK discovers the
    // CDK app's root package-lock.json (which doesn't contain the stream
    // Lambda's deps) and `npm ci` fails with EUSAGE at bundling time.
    depsLockFilePath: path.join(__dirname, '../../lambda/stream/package-lock.json'),
    handler: 'handler',
    runtime: lambda.Runtime.NODEJS_26_X,
    architecture: lambda.Architecture.ARM_64,
    memorySize: 1024,
    timeout: CHAT_STREAM_TIMEOUT,
    environment: {
      // The unified AI assistant reads through the owning domain APIs by
      // invoking them directly with the caller's forwarded claims, so every
      // ownership/permission check stays in one place (the Python handler).
      // It never touches the projects table and never writes business data:
      // writes are client tools the SPA executes after the user approves them.
      // Its one write is the caller's OWN conversation (CONVERSATIONS_TABLE).
      PROJECTS_FUNCTION: projectsLambda.functionName,
      METRICS_FUNCTION: metricsLambda.functionName,
      FEEDBACK_FORMS_FUNCTION: feedbackFormLambda.functionName,
      SETTINGS_FUNCTION: settingsLambda.functionName,
      SCRAPERS_FUNCTION: scrapersLambda.functionName,
      // Memory recall (every run gets a <memory> DATA block) and the memory /
      // agents read tools. Approved writes still go through the SPA.
      MEMORY_FUNCTION: memoryLambda.functionName,
      AGENTS_FUNCTION: agentsLambda.functionName,
      // The user directory, for the admin-only user-administration tools
      // (list_users / get_user_access; every /users route is require_admin).
      // Creating or changing users stays a client tool the SPA executes.
      USERS_FUNCTION: usersLambda.functionName,
      // Radar (other brands, docs/radar.md): the read-only `get_radar` tool. Radar
      // reviews live in voc-radar, so the feedback search tools never see them.
      RADAR_FUNCTION: radarLambda.functionName,
      // Participant lists (docs/participants.md): the read-only `list_participant_lists`
      // (GET /participants/lists). Creating lists and adding people stay client tools
      // the SPA executes after approval; voc-plan-step reads it for think steps only (8.00.00).
      ENGAGEMENT_FUNCTION: engagementLambda.functionName,
      // Import runs (docs/import-history.md): the read-only `list_import_runs` (GET /scrapers/manual/history, admin-only
      // there). Every import stays a client tool the SPA executes after approval; voc-plan-step gets no such grant.
      MANUAL_IMPORT_FUNCTION: manualImportLambda.functionName,
      FEEDBACK_TABLE: feedbackTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      // Server-side session persistence (lambda/stream/src/assistant/session/):
      // the run's conversation is saved while it streams, so a reload mid-answer
      // recovers it from GET /chat/conversations/{id}.
      CONVERSATIONS_TABLE: conversationsTable.tableName,
      // AI assistant ('chat' surface) default when no override is set —
      // mirrors model_config.py SURFACE_DEFAULTS['chat']. The per-surface
      // picker can override this at runtime via model-override.ts.
      BEDROCK_MODEL_ID: 'global.anthropic.claude-sonnet-5-5',
      AVATARS_CDN_URL: avatarsCdnUrl,
      // This Lambda emits persona avatar URLs in the persona_turn SSE event,
      // which the SPA renders directly, so it has to sign them too (issue #229).
      [CDN_SIGNING_PARAMETER_ENV]: cdnSigningParameterName,
      CDN_SIGNING_KEY_PAIR_ID: cdnSigningKeyPairId,
      ALLOWED_ORIGIN: allowedOrigin,
    },
    bundling: {
      format: OutputFormat.ESM,
      mainFields: ['module', 'main'],
      externalModules: [
        '@aws-sdk/*',
        '@smithy/*',
      ],
      // These modules are imported directly at runtime. Bundle their pinned
      // versions instead of relying on whatever SDK the managed runtime
      // happens to hoist: web-search signing uses the Smithy modules and
      // credential provider; canonical project reads use client-lambda.
      // The packages are small.
      nodeModules: [
        '@aws-sdk/credential-provider-node',
        '@aws-sdk/client-lambda',
        '@smithy/protocol-http',
        '@smithy/signature-v4',
      ],
    },
    logGroup: ctx.logGroup('ChatStreamLogs', ctx.uniqueName('voc-chat-stream')),
  });

  // Bedrock permissions — InvokeModelWithResponseStream. Grant every
  // allowlisted model so the 'chat' surface can be repointed via the picker.
  grantClaudeModelsToFunction(chatStreamLambda, 'stream');
  // No Marketplace grant: the assistant converses with allowlisted TEXT models
  // only and merely signs existing avatar URLs; it never invokes the image model.
  // Signs the persona avatar URLs emitted in the persona_turn SSE event: the key pair's SSM SecureString (8.00.00),
  // read with a SigV4-signed GetParameter (lambda/stream/src/lib/cloudfront-signing.ts). Exact statements, not a
  // construct grant — same cycle reason as the projects role.
  const chatStreamRole = chatStreamLambda.role;
  if (chatStreamRole === undefined) throw new Error('the assistant stream has a role of its own');
  grantDeploymentParameter(ctx.stack, chatStreamRole, kmsKey, cdnSigningParameterName, 'read');

  // DynamoDB permissions
  // (8.00.00, G148) exactly the reads the stream's code makes (lambda/stream/src: Get and Query commands only, no Scan
  // or BatchGet): voc-feedback by Query alone (tools/feedback-scan.ts, by its indexes and partitions), voc-aggregates
  // by GetItem (settings rows, a source run) and Query (a source's runs, tools/source-runs.ts).
  grantExactReads(feedbackTable, chatStreamLambda, ['Query']);
  grantExactReads(aggregatesTable, chatStreamLambda, ['GetItem', 'Query']);
  // Two statements on the conversations table itself (explicit, rather than table.grant(), which adds
  // `<table>/index/*`), and nothing else on it (no Query, no Delete, no Update):
  // 1. GetItem + conditional PutItem of the caller's own conversation, saved while the run streams (GetItem also
  //    reads the run's Stop marker RUNCANCEL#<id>, session/cancel.ts), held by `dynamodb:LeadingKeys` to the
  //    partition shapes `USER#*` and `WS#{one id}#USER#*`: no `AUDIT#delete` row and no owner list;
  // 2. since 7.19.00, PutItem alone on a workspace's list of conversation owners, `WS#{one id}#CONVERSANTS` (the
  //    owner's row, put if absent before the run's first write, session/store.ts).
  // IAM pins the shape, not whose partition it is: it cannot name a per-caller Cognito sub (no LeadingKeys variable
  // for a REST/Lambda caller), so the stream code enforces USER#{verified sub} (WS#{verified member's
  // workspace}#USER#{sub}) on every key (session/store.ts, pinned by session.test.ts). Pinned here by 'ChatStream
  // (AI assistant) delegation', which also matches every key of schemas/conversation-keys-cases.json against them.
  chatStreamLambda.addToRolePolicy(new iam.PolicyStatement({
    actions: ['dynamodb:GetItem', 'dynamodb:PutItem'],
    resources: [conversationsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': CONVERSATION_PARTITIONS } },
  }));
  chatStreamLambda.addToRolePolicy(new iam.PolicyStatement({
    actions: ['dynamodb:PutItem'],
    resources: [conversationsTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [CONVERSANTS_PARTITION] } },
  }));
  // Inside a workspace the conversation is the caller's there, only when they are a member (session/workspace-member.ts:
  // their MEMBER# row and the workspace's META, no platform-admin entry, so only these reads; the code builds every
  // key from the verified sub and that workspace). Since 7.25.00 each session write inside a workspace first reads
  // its META's status again (session/workspace-status.ts: a deleting workspace gets no row). Held to the role and
  // the status. Never a name, a slug or a member's email (8.00.00: no workspace shares the deployment's data, so its
  // slug is never read).
  const streamWorkspaceEnv = grantWorkspaceRoleAndStatusReads(ctx.props.workspacesTable, chatStreamRole);
  for (const [name, value] of Object.entries(streamWorkspaceEnv)) chatStreamLambda.addEnvironment(name, value);
  // And M3's freeze row, the cut-over's mark and the default slug's guard (M3-2,
  // lambda/stream/src/assistant/runtime/deployment-freeze.ts): a run outside a workspace is refused while the freeze
  // stands, and so is a run in default's workspace (the one the mark or the guard names).
  grantFreezeRefusalReads(chatStreamRole, ctx.props.workspacesTable);
  // No projects-table grant: the assistant is read-only server-side and
  // reaches project data only through the Projects API below.
  // Read-only server tools delegate to the canonical domain APIs (internal
  // invoke with the caller's claims) rather than reimplementing their reads.
  // Exactly these eleven — pinned by 'ChatStream (AI assistant) delegation'.
  // One explicit statement on the unqualified ARNs, not grantInvoke (which
  // adds `<fn>.Arn:*`, every version and alias): the invoker calls by
  // unqualified name, as the MCP role does below.
  chatStreamLambda.addToRolePolicy(new iam.PolicyStatement({
    actions: ['lambda:InvokeFunction'],
    resources: [
      projectsLambda, metricsLambda, feedbackFormLambda, settingsLambda, scrapersLambda, memoryLambda, agentsLambda,
      usersLambda, radarLambda, engagementLambda, manualImportLambda,
    ].map((fn) => fn.functionArn),
  }));
  // Encrypt too: the conversations table's CMK encrypts the item it writes.
  kmsKey.grantEncryptDecrypt(chatStreamLambda);

  // Web search tool (AgentCore Gateway) — optional, opt-in per request.
  // Without the gateway the env vars stay unset and the tool is never
  // registered with the model. Collapse the three optional props into one
  // narrowed value so enablement is decided exactly once.
  const webSearch = webSearchGatewayUrl && webSearchGatewayArn && webSearchToolName
    ? { gatewayUrl: webSearchGatewayUrl, gatewayArn: webSearchGatewayArn, toolName: webSearchToolName }
    : undefined;
  if (webSearch) {
    chatStreamLambda.addEnvironment('WEB_SEARCH_GATEWAY_URL', webSearch.gatewayUrl);
    chatStreamLambda.addEnvironment('WEB_SEARCH_TOOL_NAME', webSearch.toolName);
    chatStreamLambda.addToRolePolicy(new iam.PolicyStatement({
      actions: ['bedrock-agentcore:InvokeGateway'],
      resources: [webSearch.gatewayArn],
    }));
  }

  // S3 Import API (api-s3-import-lambda.ts)
  const s3ImportLambda = createS3ImportLambda(ctx, options.enabledPlugins);

  // Data Explorer API (api-data-explorer-lambda.ts)
  const dataExplorerLambda = createDataExplorerLambda(ctx);

  return { memoryLambda, agentsLambda, chatStreamLambda, s3ImportLambda, dataExplorerLambda, webSearch };
}
