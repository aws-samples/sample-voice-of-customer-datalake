/**
 * The review-date index's backfill mark of a deployment born on 8.00.00 or later (creation-seed-grants.ts
 * createBornMarkSeed, its handler lambda/custom_resources/born_mark.py; lambda/shared/review_date_index.py;
 * docs/data-lake-structure.md, "Feedback table indexes").
 *
 * A review-date window reads `gsi6-by-review-date` only once its scope's mark exists; items stored before 8.00.00 carry
 * no index keys until scripts/retention/backfill_review_dates.py has keyed them and written the marks. A born
 * deployment stores every review through the 8.00.00 processor, so it has nothing to backfill: on the resource's
 * Create, while VocCoreStack is `CREATE_IN_PROGRESS` on a voc-feedback no older than it, the handler puts the
 * deployment's mark (`REVIEW_INDEX` / `MARK` in voc-aggregates) with `all_scopes` (every workspace, later ones too, is
 * ready) by one conditional put, never over one there. An existing deployment gets the resource on an update
 * (`UPDATE_IN_PROGRESS`), and a create that adopts a retained voc-feedback runs over an older table: nothing is
 * written, and the operator's backfill writes the marks. Update and Delete do nothing; a failed read fails the deploy.
 *
 * On every deployment (the index is). Its role: DescribeStacks on its own stack, DescribeTable on voc-feedback,
 * PutItem in voc-aggregates' `REVIEW_INDEX` only (`dynamodb:LeadingKeys`; IAM cannot pin the sort key) and the
 * aggregates key's write actions. It writes no audit row, so the audit-row guard gives it the non-writer's Deny.
 */
import type * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';

import { createBornMarkSeed } from './creation-seed-grants';

/** Its own custom-resource type. */
const REVIEW_INDEX_SEED_TYPE = 'Custom::ReviewIndexBorn';
/** The deployment's mark (lambda/shared/review_date_index.py `MARK_PARTITION`, `MARK_SORT`) and the flag it sets. */
const REVIEW_INDEX_MARK_PARTITION = 'REVIEW_INDEX';
const REVIEW_INDEX_MARK_SORT = 'MARK';
const REVIEW_INDEX_ALL_SCOPES = 'all_scopes';

/** The seed (the header): its handler, exactly its grants, its provider and the resource. */
export function seedReviewIndexMark(
  stack: cdk.Stack, aggregatesTable: dynamodb.ITable, feedbackTable: dynamodb.ITable,
  uniqueName: (baseName: string) => string,
): cdk.CustomResource {
  return createBornMarkSeed(stack, aggregatesTable, uniqueName, 'ReviewIndexSeed', {
    baseName: 'voc-review-index-seed',
    description: "Writes a born deployment's review-date index mark; an existing deployment runs the backfill",
    resourceType: REVIEW_INDEX_SEED_TYPE,
    markPartition: REVIEW_INDEX_MARK_PARTITION,
    markSort: REVIEW_INDEX_MARK_SORT,
    flags: [REVIEW_INDEX_ALL_SCOPES],
    dataTable: feedbackTable,
  });
}
