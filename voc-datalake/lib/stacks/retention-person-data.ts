/**
 * (8.00.00, W7b) voc-retention's grants for its W7b reach, out of retention-worker.ts (its size): the walk of every
 * workspace by id, the briefs' citation backfill's keys-only Scan (lambda/jobs/retention/brief_backfill.py), the erased
 * person's own conversations and personal memories (lambda/jobs/retention/person_own_data.py: their delete in the
 * role's own inline policy, with every delete; the keys-only reads in the worker's listings policy) and the
 * conversations and memories citing an erased review (retention-review-copies.ts).
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';

import type { Construct } from 'constructs';

import { workspaceListingAndByIdQueryStatement } from '../utils/workspace-listing-grant';
import { WORKSPACE_ID_PATTERN } from './core-buckets';
import { grantReviewCopiesAccess, partitionQuery } from './retention-review-copies';

/** The erased person's own partitions (person_own_data.py): their conversations (`USER#{sub}`, one workspace id's
 *  `WS#{ws}#USER#{sub}`) and their personal memories (`MEM#user#{sub}`, a workspace's). IAM cannot pin the sub: the code
 *  reaches only the subs the user directory resolves for the address (verified, exact). */
const PERSON_CONVERSATION_PARTITIONS = ['USER#*', `WS#${WORKSPACE_ID_PATTERN}#USER#*`] as const;
const PERSON_MEMORY_PARTITIONS = ['MEM#user#*', `WS#${WORKSPACE_ID_PATTERN}#MEM#user#*`] as const;

/** What the person's own walk reads of a row (person_own_data.py `_projection`): the keys and the fields that name the
 *  reviews it cites (shared/review_copies.py CONVERSATION_FIELDS, MEMORY_CITED); a memory's text and embedding never. */
export const PERSON_CONVERSATION_READ = ['pk', 'sk', 'messages_json', 'messages', 'title', 'page_json'];
export const PERSON_MEMORY_READ = ['pk', 'sk', 'cited_feedback_ids'];

/**
 * The one Scan of voc-aggregates the worker may make, the briefs' citation index backfill's: the keys alone
 * (`dynamodb:Attributes` the table's and its indexes' keys (lib/stacks/core-stack.ts: `pk`, `sk`, `metric_type`,
 * `ws_counter`), `dynamodb:Select` `SPECIFIC_ATTRIBUTES` required), so it reads no row's content (a Scan with no
 * projection, as the pins would need, is refused: retention-policy-evaluation.test.ts).
 */
function briefKeysScanStatement(aggregatesTable: dynamodb.ITable): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid: 'ScanBriefKeys',
    actions: ['dynamodb:Scan'],
    resources: [aggregatesTable.tableArn],
    conditions: {
      // The table's keys and its indexes' (DynamoDB counts them all in `dynamodb:Attributes`), nothing else.
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'metric_type', 'ws_counter'] },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    },
  });
}

/**
 * The person's own rows: every row a tombstone first (the aggregates' PutItem, retention-worker.ts), then its
 * DeleteItem, pinned to their partitions (and a workspace's list of conversation owners), one statement on both tables
 * in the role's inline policy (its size: each table holds only its own of these partition forms; the tables' key is
 * the role's already); and a Query of each partition naming what it reads: the conversations' in the review copies'
 * policy (the conversations' own reads; the listings policy is at IAM's managed-policy size, the PR #606 review), the
 * personal memories' in `memoryReads` (the migration policy since Q7, 8.00.00: the review copies' needed the room).
 */
function grantPersonOwnData(role: iam.Role, reads: { reviewCopies: iam.ManagedPolicy; memoryReads: iam.ManagedPolicy },
  tables: { conversationsTable: dynamodb.ITable; memoryTable: dynamodb.ITable }): void {
  const { conversationsTable, memoryTable } = tables;
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['dynamodb:DeleteItem'],
    resources: [conversationsTable.tableArn, memoryTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...PERSON_CONVERSATION_PARTITIONS,
      `WS#${WORKSPACE_ID_PATTERN}#CONVERSANTS`, ...PERSON_MEMORY_PARTITIONS] } },
  }));
  reads.reviewCopies.addStatements(
    partitionQuery(conversationsTable, PERSON_CONVERSATION_PARTITIONS, PERSON_CONVERSATION_READ));
  reads.memoryReads.addStatements(partitionQuery(memoryTable, PERSON_MEMORY_PARTITIONS, PERSON_MEMORY_READ));
}

/**
 * W7b's reach of the worker, beside the listings policy's own: voc-radar's Scan (an erasure's or a window's walk of
 * the other brands' reviews; the inline policy keeps its delete), the walk of every workspace pages the platform's
 * listing by id (lambda/jobs/retention/workspaces.py, item 4), the briefs' citation backfill's keys-only Scan (item 3),
 * the erased person's own rows (item 5) and (item 6) the conversations and memories citing an erased review, in a
 * policy of their own (reads and updates; their citation index's marks, Queries and unlinking puts are the aggregates'
 * table grants of retention-worker.ts: no delete there).
 */
export function grantErasureCopies(worker: Construct, role: iam.Role, hosts: {
  listings: iam.ManagedPolicy; personMemoryReads: iam.ManagedPolicy;
}, tables: {
  radarTable: dynamodb.ITable; workspacesTable: dynamodb.ITable; aggregatesTable: dynamodb.ITable;
  conversationsTable: dynamodb.ITable; memoryTable: dynamodb.ITable; jobsTable: dynamodb.ITable;
  projectsTable: dynamodb.ITable;
}): iam.ManagedPolicy {
  hosts.listings.addStatements(new iam.PolicyStatement({ actions: ['dynamodb:Scan'],
    resources: [tables.radarTable.tableArn] }),
    workspaceListingAndByIdQueryStatement(tables.workspacesTable),
    briefKeysScanStatement(tables.aggregatesTable));
  const reviewCopies = grantReviewCopiesAccess(worker, role, tables);
  grantPersonOwnData(role, { reviewCopies, memoryReads: hosts.personMemoryReads }, tables);
  // (Q7) A statement moved between two of the role's policies is added to its new policy before it leaves the old one:
  // CloudFormation updates the policy this one depends on first, so no deploy step holds the role without it.
  reviewCopies.node.addDependency(hosts.personMemoryReads);
  // (the caller's function waits for it, as for its other managed policies: it is made under `worker`, not the role)
  return reviewCopies;
}
