/**
 * (8.00.00, W7b item 6) The grants of the citation index of the assistant's conversations and the memories
 * (lambda/shared/review_citations.py) and of an erasure's reach into them (lambda/jobs/retention/review_reach.py,
 * review_backfill.py; TENETS.md D5: another person's artifact is never deleted).
 *
 * The index lives in voc-aggregates, one partition a scope a family (`CONVCITE` and `WS#{ws}#CONVCITE`,
 * `MEMCITE_PARTITIONS`: one
 * workspace id a pattern, `?` a character, since IAM's `*` would also match `#`). No role deletes there: a row is
 * unlinked by a put (lambda/shared/review_citations.py `unlink`), voc-retention's with its table-wide aggregates grant
 * (retention-worker.ts), the extractor's pinned to `MEMCITE_PARTITIONS`.
 *
 * - The memory extractor (`grantMemoryCitationWrites`): PutItem of its memories' index rows and BatchGetItem of the
 *   erasure marks there, both pinned to `MEMCITE_PARTITIONS`; no delete (it leaves a taken-out review's row).
 * - voc-retention (`grantReviewCopiesAccess`, a customer-managed policy of its own, reads and updates that delete
 *   nothing): voc-conversations' kind index Queried for keys (the `assistant` and `chat` partitions), each
 *   conversation read by key and rewritten of only the fields that may hold a review (`CONVERSATION_FIELDS`, with no
 *   returned values), a chat record's `kind` stamped, (8.00.00, decision #4) an assistant conversation's `scope_kind`
 *   stamped (scope_kinds.py), and the one keys-only Scan that finds the records with no kind;
 *   voc-memory's status index Queried for keys, each memory and session cursor read by key of the fields the walk
 *   needs, and a memory rewritten of its words, its embedding's removal and its marks only. Every partition held to
 *   the deployment's and one workspace id's forms. (8.00.00, G98) A workspace's own erasure indexes its own
 *   conversations: its list of conversation owners (`WS#{ws}#CONVERSANTS`) Queried for keys alone, then each owner's
 *   partition there Queried for its keys and `updated_at` (what changed since the last pass; before 8.00.00's post-deploy
 *   fix it went through the person-data listings' Query, retention-person-data.ts, which names no `updated_at`, and was
 *   refused).
 * - (8.00.00, G75) voc-jobs: the lineage passes read each project's job rows for their results' personas
 *   (lambda/jobs/retention/lineage_jobs.py `JOB_ATTRIBUTES`) and rewrite a persona job's `result` without an erased
 *   id, a Query and an UpdateItem of those attributes only, on the deployment's and one workspace id's project
 *   partitions, asking for no returned values. IAM cannot hold the update to `result.personas`: the code writes no
 *   other path.
 * - (8.00.00, Q6) voc-projects: the lineage passes read the saved revisions of a project's unmanaged documents
 *   (`REVISION#` rows of its version partition, lambda/jobs/retention/lineage.py `_versions_page`) and rewrite a
 *   revision's `content` without an erased review's citations and the quotations they attribute, with its mark: the
 *   UpdateItem of those attributes only (`REVISION_UPDATE_ATTRIBUTES`), here, on the deployment's and one workspace
 *   id's version partitions, asking for no returned values (the Queries are the walks' policy's, retention-worker.ts,
 *   where the version partitions joined the project partitions). IAM cannot hold the update to the `REVISION#` rows
 *   (the partition's counters and allocations hold no `content`): the code's key condition does.
 * - (8.00.00, Q7) and a persona's saved revisions there (`PERSONA_REVISION#` rows, lineage.py
 *   `_persona_revisions_page`): the same UpdateItem also names their `persona` map (the persona as it was, held to the
 *   kept reviews: its lists, evidence refreshes and quotes).
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type { Construct } from 'constructs';

import { keyScopedWriteStatement } from '../utils/table-write-grants';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

const ONE_WORKSPACE = `WS#${WORKSPACE_ID_PATTERN}#`;
/** (8.00.00, G98) One workspace id's list of conversation owners (lambda/shared/ws_repo.py `conversants_pk`). */
const CONVERSANTS_PARTITIONS = [`${ONE_WORKSPACE}CONVERSANTS`];
/** (8.00.00, G98) A workspace owner's conversations, as the owners' pass reads them (review_backfill.py
 *  `_updated_from`: keys and `updated_at`, the filter on what changed since the last pass). The deployment's own
 *  conversations are walked by the kind index instead, so only the workspace form. */
const OWNER_CONVERSATION_PARTITIONS = [`${ONE_WORKSPACE}USER#*`];
const OWNER_CONVERSATION_READ = ['pk', 'sk', 'updated_at'];
/** (8.00.00, G75) A project's jobs in voc-jobs, the deployment's and one workspace id's (lambda/shared/jobs.py). */
const JOB_PARTITIONS = ['PROJECT#*', `${ONE_WORKSPACE}PROJECT#*`];
/** What the lineage reads and rewrites of a job row (lambda/jobs/retention/lineage_jobs.py `JOB_ATTRIBUTES`). */
const JOB_RESULT_ATTRIBUTES = ['pk', 'sk', 'result'];
/** (8.00.00, Q6) A project's document-version partition in voc-projects, the deployment's and one workspace id's
 *  (lambda/shared/project_keys.py `version_partition_key`), whose saved revisions the lineage passes rewrite. */
const VERSION_PARTITIONS = ['DOCUMENT_VERSIONS#PROJECT#*', `${ONE_WORKSPACE}DOCUMENT_VERSIONS#PROJECT#*`];
/** What they read and rewrite of a revision (lambda/jobs/retention/lineage_text.py `REVISION_UPDATE_ATTRIBUTES` and,
 *  Q7, a persona's revision's `persona` map, lineage_personas.py `PERSONA_REVISION_UPDATE_ATTRIBUTES`: a test holds
 *  this to the two). */
const REVISION_UPDATE_ATTRIBUTES = ['pk', 'sk', 'content', 'erased_evidence', 'persona'];
export const MEMCITE_PARTITIONS = ['MEMCITE', `${ONE_WORKSPACE}MEMCITE`] as const;

/** lambda/shared/conversations.py `CONVERSATION_KINDS` (the kind index's partitions). */
export const CONVERSATION_KINDS = ['assistant', 'chat'] as const;
/** A person's conversations (`USER#{sub}`, a workspace's `WS#{ws}#USER#{sub}`). */
const CONVERSATION_PARTITIONS = ['USER#*', `${ONE_WORKSPACE}USER#*`];
/** lambda/shared/review_copies.py `CONVERSATION_FIELDS`, beside the key and the guard (`updated_at`). */
export const CONVERSATION_FIELDS = ['messages_json', 'messages', 'title', 'page_json'] as const;
const MARK = 'erased_evidence';
/** (8.00.00, decision #4) An assistant conversation's kind in its scope (lambda/shared/conversations.py `SCOPE_KIND`),
 *  the key of the table's `gsi2-by-scope-kind-updated-at`: the walk stamps it on the conversations saved before
 *  (lambda/jobs/retention/scope_kinds.py). */
export const SCOPE_KIND = 'scope_kind';
/** The memories and the session cursors (lambda/shared/memory_store.py: `MEM#…`, `MEMCURSOR`). */
const MEMORY_ROW_PARTITIONS = ['MEM#*', `${ONE_WORKSPACE}MEM#*`];
const MEMORY_PARTITIONS = [...MEMORY_ROW_PARTITIONS, 'MEMCURSOR', `${ONE_WORKSPACE}MEMCURSOR`];
const MEMORY_STATUS_PARTITIONS = ['MEMSTATUS#*', `${ONE_WORKSPACE}MEMSTATUS#*`];
/** What the walk reads of a memory and a cursor, and what a redaction writes (review_copies.py, review_backfill.py). */
const MEMORY_READ = ['pk', 'sk', 'sources', 'citations_indexed', 'statement', 'updated_at', MARK, 'owner_sub'];
const MEMORY_WRITE = ['pk', 'sk', 'statement', 'search_text', 'embedding', MARK, 'citations_indexed',
  'cited_feedback_ids'];

/** The memory extractor's index rows and its read of the marks (the module docstring). */
export function grantMemoryCitationWrites(role: iam.IGrantable, aggregatesTable: dynamodb.ITable): void {
  role.grantPrincipal.addToPrincipalPolicy(keyScopedWriteStatement(aggregatesTable, ['PutItem'], MEMCITE_PARTITIONS));
  role.grantPrincipal.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['dynamodb:BatchGetItem'],
    resources: [aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...MEMCITE_PARTITIONS] } },
  }));
}

/** What an index walk reads (review_backfill.py `_KEYS`, shared/indexes.py REGISTRY_KEYS_READ): the table's keys and
 *  the index's own (DynamoDB counts them all in `dynamodb:Attributes`). Never a whole row (the PR #606 review). */
const INDEX_WALK_ATTRIBUTES: Readonly<Record<string, readonly string[]>> = {
  'gsi1-by-kind-updated-at': ['pk', 'sk', 'kind', 'updated_at'],
  'gsi1-by-memory-status': ['pk', 'sk', 'gsi1pk', 'gsi1sk'],
};

function keysQuery(index: keyof typeof INDEX_WALK_ATTRIBUTES & string, table: dynamodb.ITable,
  partitions: readonly string[]): iam.PolicyStatement {
  return new iam.PolicyStatement({
    actions: ['dynamodb:Query'],
    resources: [`${table.tableArn}/index/${index}`],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...partitions] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...(INDEX_WALK_ATTRIBUTES[index] ?? [])] },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  });
}

/** A Query of a table's `partitions` for `attributes` alone (`dynamodb:Select` `SPECIFIC_ATTRIBUTES`, required): never
 *  a whole row (the PR #606 review: a Select alone admits any projection). Also the person-data listings' Queries
 *  (retention-person-data.ts), which name no `sid`. */
export function partitionQuery(table: dynamodb.ITable, partitions: readonly string[], attributes: readonly string[],
  sid?: string): iam.PolicyStatement {
  return new iam.PolicyStatement({
    ...(sid === undefined ? {} : { sid }),
    actions: ['dynamodb:Query'],
    resources: [table.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...partitions] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...attributes] },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  });
}

function keyedRead(table: dynamodb.ITable, partitions: readonly string[], attributes: readonly string[]): iam.PolicyStatement {
  return new iam.PolicyStatement({
    actions: ['dynamodb:GetItem'],
    resources: [table.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...partitions] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...attributes] },
      // (8.00.00 review, cdk-iam-07) a GetItem with no projection names no attribute, which ForAllValues passes
      // vacuously: without this it would read the whole row (table-write-grants.ts projectedGetItem).
      Null: { 'dynamodb:Attributes': 'false' },
    },
  });
}

/** voc-retention's reads and updates of the conversations and memories (the module docstring). */
export function grantReviewCopiesAccess(worker: Construct, role: iam.Role, tables: {
  conversationsTable: dynamodb.ITable; memoryTable: dynamodb.ITable; jobsTable: dynamodb.ITable;
  projectsTable: dynamodb.ITable;
}): iam.ManagedPolicy {
  const { conversationsTable, memoryTable, jobsTable, projectsTable } = tables;
  const conversationRead = ['pk', 'sk', 'updated_at', MARK, ...CONVERSATION_FIELDS];
  return new iam.ManagedPolicy(worker, 'RetentionReviewCopiesPolicy', {
    description: 'The retention worker\'s reach into the conversations and memories citing an erased review',
    roles: [role],
    statements: [
      keysQuery('gsi1-by-kind-updated-at', conversationsTable, CONVERSATION_KINDS),
      partitionQuery(conversationsTable, CONVERSANTS_PARTITIONS, ['pk', 'sk'], 'QueryConversationOwnerKeys'),
      partitionQuery(conversationsTable, OWNER_CONVERSATION_PARTITIONS, OWNER_CONVERSATION_READ,
        'QueryOwnerConversationsUpdated'),
      keyedRead(conversationsTable, CONVERSATION_PARTITIONS, conversationRead),
      keyScopedWriteStatement(conversationsTable, ['UpdateItem'], CONVERSATION_PARTITIONS,
        [...conversationRead, 'kind', SCOPE_KIND], { noReturnValues: true }),
      new iam.PolicyStatement({
        sid: 'ScanChatRecordKeys',
        actions: ['dynamodb:Scan'],
        resources: [conversationsTable.tableArn],
        conditions: {
          // The table's keys and its index's (DynamoDB counts them all in `dynamodb:Attributes`), nothing else.
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'kind', 'updated_at', SCOPE_KIND] },
          StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        },
      }),
      keysQuery('gsi1-by-memory-status', memoryTable, MEMORY_STATUS_PARTITIONS),
      keyedRead(memoryTable, MEMORY_PARTITIONS, MEMORY_READ),
      keyScopedWriteStatement(memoryTable, ['UpdateItem'], MEMORY_ROW_PARTITIONS, MEMORY_WRITE, { noReturnValues: true }),
      partitionQuery(jobsTable, JOB_PARTITIONS, JOB_RESULT_ATTRIBUTES, 'QueryPersonaJobResults'),
      keyScopedWriteStatement(jobsTable, ['UpdateItem'], JOB_PARTITIONS, JOB_RESULT_ATTRIBUTES, { noReturnValues: true }),
      keyScopedWriteStatement(projectsTable, ['UpdateItem'], VERSION_PARTITIONS, REVISION_UPDATE_ATTRIBUTES,
        { noReturnValues: true }),
    ],
  });
}
