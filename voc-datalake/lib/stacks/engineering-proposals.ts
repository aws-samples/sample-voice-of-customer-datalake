/**
 * voc-engineering-proposals, the learning loop's writer (8.00.00, G155; engineering-runtime.ts, with the engineering
 * agents; docs/autonomous-engineering.md, "The learning loop"):
 *
 *   voc-engineering-runtime (a retrospective, a failure's lesson and proposal, the reactions read, the cross-run pass)
 *     ──(a synchronous invoke, by name, waited for)──▶ voc-engineering-proposals {op, ws, ...}
 *
 * The runtime's role reads the skills', the roles' lessons' and the repositories' memories' partitions only
 * (`LearningCoachSkills`, `LearningRoleLessons`, `FlowMemoryReads`), and nothing of the scorecards'; every write there
 * is this function's, made with the stores' own code (lambda/engineering/proposals/writer.py): a coach's proposed
 * version and its `RUN#` guard (create-only), the version counter's `ADD`, a lesson's draft or confirmation, a
 * scorecard's or a human edits' row (create-only), and (8.00.00, op `repo_memory`) a flow's memory write of scope
 * `repo`. IAM cannot pin a sort key, so the runtime's own PutItem could write over an accepted `VER#` row or `HEAD` and
 * its UpdateItem set `HEAD.current_version`: the runtime, which runs every model-written step, now holds neither, and
 * this function's code is the one place that writes those rows for it.
 *
 * Its role holds exactly (beyond its own log group, lib/utils/lambda-log-grants.ts), on voc-engineering, each
 * partition under each scope an engineering grant names (`<scope>`: `default` and one workspace id, never `*`):
 * - `WS#<scope>#SKILL#*`: GetItem (the base version and the coach's guard), PutItem (the version row and its guard, in
 *   one transaction, each create-only in code), and UpdateItem of `versions` alone (`dynamodb:Attributes`: the counter's
 *   `ADD`, never `current_version` or any other attribute, `ReturnValues` at most `UPDATED_NEW`); and (stream A4, op
 *   `benchmark`) the platform's benchmark record on a coach's version row, an UpdateItem of `benchmark_run` and
 *   `benchmark_gate` with its condition's `status` and `expected_case` alone (`SKILL_BENCHMARK_ATTRIBUTES`: never
 *   `current_version`, `ReturnValues` `NONE`), set once in code;
 * - (stream A4) `WS#<scope>#AUDIT#engineering#skill#*`: PutItem alone, the benchmark's create-only `benchmarked`
 *   history row (engineering/skills/store.py `_log_pk`); the audit-row guard names this role a writer of those
 *   partitions only (lib/utils/audit-row-guard.ts), so it changes or removes none;
 * - `WS#<scope>#AMEM#ROLE#*`: GetItem and Query (the scope's heads, a confirmation's read-back), PutItem (a draft's
 *   head, version and confirmation rows, create-only in code) and UpdateItem (a confirmation's `ADD confirmations`);
 * - `WS#<scope>#SCORE#*`: PutItem (create-only in code);
 * - `WS#<scope>#AMEM#REPO#*`: Query (the scope's heads) and PutItem and UpdateItem (a repository memory's create-only
 *   rows and its head moved up on the revision it was read at, in one transaction; never a person's memory);
 * - (the PR #606 review, cdk-04) `WS#<scope>#REPO#*` (each scope a grant names): a run's knowledge drafts
 *   (lambda/engineering/proposals/knowledge_writes.py: a tenets draft and a pack refresh's rows): GetItem (the counters
 *   read), PutItem of a draft's attributes alone (create-only in code: never a counter row) and UpdateItem of the
 *   counters' `versions` and the run's row's `drafted` and `failed` alone (`dynamodb:Attributes`), so it never writes an
 *   acceptance or an approval; the runtime's role writes nothing there;
 * - `WS#<scope>#RUN#*`: GetItem of `run_id` and `connection` alone (`ProposalRunConnection`: `dynamodb:Attributes`, a
 *   named projection), the run's own `META` a `repo_memory` write is refused without: the run must be the request's and
 *   of the request's connection (writer.py `_run_connection`);
 * - the stack's key, through DynamoDB only, for voc-engineering only;
 * - a workspace's META status in voc-workspaces (`grantWorkspaceStatusRead`), the writers' fence every engineering
 *   writer reads before it writes (W7d).
 * No delete, no other partition, no other table; nothing invokes it but the runtime's role. Pay per use: one invocation
 * per learning write, no fixed cost (tenet 7).
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import type { Construct } from 'constructs';

import { tableKeyStatement } from '../utils/dynamodb-key-grant';
import { engineeringPartitionsOf } from '../utils/engineering-partitions';
import { engineeringKeysOf } from './core-buckets';
import { PACK_DRAFT_ATTRIBUTES, PACK_DRAFT_UPDATES, TENETS_DRAFT_ATTRIBUTES } from './engineering-runtime-grants';
import { createWorkerFunction, workerRole } from '../utils/worker-lambda';
import { grantWorkspaceStatusRead } from '../utils/workspace-resolution-grants';

/**
 * The learning loop's keys (lambda/engineering/learning/): the skills' partitions, which the coach reads and proposes
 * a version in (skills/store.py: `WS#<ws>#SKILL#<connection>#<role>`), the roles' lessons in agent memory, where it
 * drafts one (agent_memory/model.py: `WS#<ws>#AMEM#ROLE#<connection>#<role>`), and the scorecards, one create-only
 * row per version per run (learning/scorecard.py: `WS#<ws>#SCORE#<connection>#<role>#<version>`). Each is a key's
 * tail after `WS#<scope>#`, granted under each scope an engineering grant names (8.00.00,
 * lib/utils/engineering-partitions.ts `engineeringPartitionsOf`: never `WS#*#<tail>`).
 */
export const SKILL_TAIL = 'SKILL#*';
export const ROLE_MEMORY_TAIL = 'AMEM#ROLE#*';
export const SCORECARD_TAIL = 'SCORE#*';
/**
 * (8.00.00) The repositories' memories in agent memory (agent_memory/model.py: `WS#<ws>#AMEM#REPO#<connection>`): a
 * flow's memory read recalls them, and (the owner's decision of 2026-12-26) a flow's memory write of scope `repo` saves
 * what the run learned there (lambda/engineering/runtime/repo_memory.py), through this writer.
 */
export const REPOSITORY_MEMORY_TAIL = 'AMEM#REPO#*';
/** (8.00.00) The runs' partitions (runtime/runs.py: `WS#<ws>#RUN#<run>`), whose `META` a `repo_memory` write reads first,
 *  and the only attributes it reads there, with the table's keys (proposals/knowledge_writes.py RUN_META_ATTRIBUTES). */
export const RUN_TAIL = 'RUN#*';
const RUN_CONNECTION_ATTRIBUTES = ['pk', 'sk', 'run_id', 'connection'];
/** (Review cdk-04) What the writer puts and updates in a repository's partition for a run's knowledge drafts: the
 *  tenets draft's and the pack drafts' attributes (engineering-runtime-grants.ts, each held equal to its Python store's
 *  by a test), and the counters' `versions` and the run's row's outcomes. */
export const KNOWLEDGE_DRAFT_PUTS = [...new Set([...TENETS_DRAFT_ATTRIBUTES, ...PACK_DRAFT_ATTRIBUTES])];
export const KNOWLEDGE_DRAFT_UPDATES = [...new Set([...PACK_DRAFT_UPDATES, 'versions'])];
/** The one attribute the writer updates on a skill's partition (its `HEAD`'s counter), with the table's keys. */
const SKILL_COUNTER_ATTRIBUTES = ['pk', 'sk', 'versions'];
/** (Stream A4) What the platform's benchmark record names on a version row (skills/store.py `record_benchmark`: the
 *  two it sets and the two its condition reads), with the table's keys; LOCKSTEP with
 *  lambda/engineering/proposals/writer.py `BENCHMARK_RECORD_ATTRIBUTES`. */
export const SKILL_BENCHMARK_ATTRIBUTES = ['pk', 'sk', 'benchmark_run', 'benchmark_gate', 'status', 'expected_case'];
/** (Stream A4) A skill's history rows' partitions' tail (engineering/skills/store.py `_log_pk`), under each scope. */
export const SKILL_HISTORY_TAIL = 'AUDIT#engineering#skill#*';
/** voc-engineering-proposals' name before the stack's naming, and the variable that names it on the runtime
 *  (lambda/engineering/proposals/stores.py FUNCTION_ENV). */
export const PROPOSALS_FUNCTION = 'voc-engineering-proposals';
export const PROPOSALS_FUNCTION_ENV = 'ENGINEERING_PROPOSALS_FUNCTION';
/** The writer's own limit: a few reads and one transaction a call (the runtime waits 40 s, stores.py
 *  READ_TIMEOUT_SECONDS). */
export const PROPOSALS_TIMEOUT_SECONDS = 30;

export interface ProposalWriterProps {
  /** The owning stack's prefix-aware `uniqueName()`. */
  uniqueName: (baseName: string) => string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  /** voc-engineering: the skills', lessons', scorecards' and repositories' memories' partitions. */
  engineeringTable: dynamodb.ITable;
  /** voc-workspaces: a workspace's status, the writers' fence's (W7d, lambda/engineering/workspace_fence.py). */
  workspacesTable: dynamodb.ITable;
}

/** An Allow of `actions` on the table, for items whose partition key matches `partitions` only. */
function keyed(
  table: dynamodb.ITable, sid: string, actions: string[], partitions: string[],
  extra: Record<string, Record<string, string | string[]>> = {},
): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid, actions, resources: [table.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions }, ...extra },
  });
}

/** (Review cdk-04) A run's knowledge drafts in its repository's partition (see the module's doc). */
function knowledgeDraftStatements(role: iam.Role, table: dynamodb.ITable): iam.PolicyStatement[] {
  const repos = engineeringKeysOf(role, (keys) => keys.repoPartitions);
  return [
    keyed(table, 'ProposalKnowledgeReads', ['dynamodb:GetItem'], repos),
    keyed(table, 'ProposalKnowledgeDrafts', ['dynamodb:PutItem'], repos, {
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': KNOWLEDGE_DRAFT_PUTS },
    }),
    keyed(table, 'ProposalKnowledgeCounters', ['dynamodb:UpdateItem'], repos, {
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': KNOWLEDGE_DRAFT_UPDATES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE', 'UPDATED_NEW'] },
    }),
  ];
}

/** The writer's role (see the module's doc). */
function writerGrants(role: iam.Role, props: ProposalWriterProps): void {
  const table = props.engineeringTable;
  const under = (tail: string): string[] => engineeringPartitionsOf(role, tail);
  for (const statement of [
    keyed(table, 'ProposalSkillRows', ['dynamodb:GetItem', 'dynamodb:PutItem'], under(SKILL_TAIL)),
    keyed(table, 'ProposalSkillCounter', ['dynamodb:UpdateItem'], under(SKILL_TAIL), {
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': SKILL_COUNTER_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE', 'UPDATED_NEW'] },
    }),
    keyed(table, 'ProposalSkillBenchmark', ['dynamodb:UpdateItem'], under(SKILL_TAIL), {
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': SKILL_BENCHMARK_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' },
    }),
    keyed(table, 'ProposalSkillHistory', ['dynamodb:PutItem'], under(SKILL_HISTORY_TAIL)),
    keyed(table, 'ProposalRoleLessons',
      ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:PutItem', 'dynamodb:UpdateItem'], under(ROLE_MEMORY_TAIL)),
    keyed(table, 'ProposalScorecards', ['dynamodb:PutItem'], under(SCORECARD_TAIL)),
    keyed(table, 'ProposalRepositoryMemory', ['dynamodb:Query', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
      under(REPOSITORY_MEMORY_TAIL)),
    ...knowledgeDraftStatements(role, table),
    keyed(table, 'ProposalRunConnection', ['dynamodb:GetItem'], under(RUN_TAIL), {
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': RUN_CONNECTION_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      // A GetItem sent with no projection carries no attribute names, which ForAllValues passes vacuously: without
      // this it would read the whole META (8.00.00 review, as table-write-grants.ts projectedGetItem).
      Null: { 'dynamodb:Attributes': 'false' },
    }),
  ]) role.addToPrincipalPolicy(statement);
  role.addToPrincipalPolicy(tableKeyStatement('ProposalRowsKey', ['kms:Decrypt', 'kms:GenerateDataKey'], props.kmsKey,
    table, cdk.Stack.of(role).region));
}

/**
 * voc-engineering-proposals and the runtime role's invoke of that one function (`LearningWritesThroughTheWriter`): a
 * retrospective's scorecards, a failure's lesson and the coach's proposal, a flow's learning loop step's, the reactions
 * read's human edits, the cross-run pass's lessons and proposals, a flow's `repo` memory write and (stream A4) the
 * platform's benchmark record of a coach's version are written there,
 * waited for. The caller passes the function's name to the runtime (`PROPOSALS_FUNCTION_ENV`).
 */
export function grantProposalWriter(scope: Construct, runtimeRole: iam.IRole,
  props: ProposalWriterProps): lambda.Function {
  const writer = createProposalWriter(scope, props);
  runtimeRole.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: 'LearningWritesThroughTheWriter', actions: ['lambda:InvokeFunction'], resources: [writer.functionArn],
  }));
  return writer;
}

/** voc-engineering-proposals and its role (`grantProposalWriter` grants the runtime's invoke of it). */
function createProposalWriter(scope: Construct, props: ProposalWriterProps): lambda.Function {
  const role = workerRole(scope, 'EngineeringProposalsRole');
  writerGrants(role, props);
  grantWorkspaceStatusRead(role, props.workspacesTable);
  return createWorkerFunction(scope, 'EngineeringProposals', {
    tree: 'engineering',
    functionName: props.uniqueName(PROPOSALS_FUNCTION),
    handler: 'engineering/proposals/handler.lambda_handler',
    role,
    layer: props.layer,
    timeout: cdk.Duration.seconds(PROPOSALS_TIMEOUT_SECONDS),
    memorySize: 256,
    serviceName: PROPOSALS_FUNCTION,
    environment: {
      ENGINEERING_TABLE: props.engineeringTable.tableName,
      WORKSPACES_TABLE: props.workspacesTable.tableName,   // (W7d: lambda/engineering/workspace_fence.py)
    },
    // Invoked and waited for: a failure is answered to the runtime, never retried here.
    retryAttempts: 0,
  });
}
