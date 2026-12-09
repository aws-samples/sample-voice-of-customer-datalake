/**
 * The migration lock's one row in voc-aggregates (lambda/shared/migration_lock.py), as M4's discard holds it: the
 * delete job takes, renews, releases and reads it page by page (lambda/jobs/workspace_delete/discard_lock.py).
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

/** The lock's partition, `MIGRATION#lock` / `LOCK` (LOCKSTEP with lambda/shared/migration_lock.py `MIGRATION_LOCK_KEY`). */
export const MIGRATION_LOCK_PARTITION = 'MIGRATION#lock';

/** GetItem and UpdateItem of the lock's one row, held by `dynamodb:LeadingKeys` to its partition: nothing else of
 * voc-aggregates, no Put, no Delete. */
export function grantMigrationLockHold(role: iam.Role, aggregatesTable: dynamodb.ITable): void {
  role.addToPolicy(new iam.PolicyStatement({ actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
    resources: [aggregatesTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [MIGRATION_LOCK_PARTITION] } } }));
}
