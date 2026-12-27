/**
 * The plans backfill mark of a deployment born on workspaces (8.00.00; creation-seed-grants.ts createBornMarkSeed,
 * its handler lambda/custom_resources/born_mark.py; docs/multi-workspace.md, "Upgrading").
 *
 * A workspace's export and hard delete refuse (`PlansBackfillPending`, since 8.00.00) until the plans' registry
 * backfill (voc-retention's own step, lambda/jobs/retention/layout_backfills.py, or by hand
 * scripts/workspaces/plans_registry_backfill.py) has written its mark (lambda/shared/plans_store.py `BACKFILL_MARK`;
 * its `born` also stands for the counters' mark).
 * A born deployment holds no plan approved before the registry, so it has nothing to backfill: on the resource's
 * Create, while VocCoreStack is `CREATE_IN_PROGRESS` on a voc-agents no older than it, the handler puts the mark by
 * one conditional put (`attribute_not_exists(pk)`), never over one there. An existing deployment that turns the switch
 * on gets the resource on an update (`UPDATE_IN_PROGRESS`) and a create that adopts a retained voc-agents runs over an
 * older table: nothing is written either, and voc-retention's backfill writes it. Update and Delete do nothing; a
 * failed read fails the deploy.
 *
 * VocCoreStack builds it only when its `workspacesNative` prop is true, as the retention defaults' seed
 * (retention-defaults-seed.ts), so the default synth does not move. Its role: DescribeStacks on its own stack,
 * DescribeTable on voc-agents, PutItem in `PLAN#registry_backfill` only (`dynamodb:LeadingKeys`; IAM cannot pin the
 * sort key) and the table key's write actions. It writes no audit row.
 */
import type * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';

import { createBornMarkSeed } from './creation-seed-grants';

/** Its own custom-resource type. */
const PLANS_BACKFILL_SEED_TYPE = 'Custom::PlansBackfillBorn';
/** The mark's key (lambda/shared/plans_store.py `BACKFILL_MARK`). */
const PLANS_BACKFILL_MARK_PARTITION = 'PLAN#registry_backfill';
const PLANS_BACKFILL_MARK_SORT = 'MARK';

/** The seed (the header): its handler, exactly its grants, its provider and the resource. */
export function seedPlansBackfillMark(
  stack: cdk.Stack, agentsTable: dynamodb.ITable, uniqueName: (baseName: string) => string,
): cdk.CustomResource {
  return createBornMarkSeed(stack, agentsTable, uniqueName, 'PlansBackfillSeed', {
    baseName: 'voc-plans-backfill-seed',
    description: "Writes a born deployment's plans backfill mark; an existing deployment runs the backfill",
    resourceType: PLANS_BACKFILL_SEED_TYPE,
    markPartition: PLANS_BACKFILL_MARK_PARTITION,
    markSort: PLANS_BACKFILL_MARK_SORT,
  });
}
