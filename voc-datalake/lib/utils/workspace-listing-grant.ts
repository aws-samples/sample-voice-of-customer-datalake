/**
 * The read of the platform's listing of workspaces in voc-workspaces (lambda/shared/platform_workspaces.py
 * `LISTING_PK`, read through lambda/shared/workspace_listing.py): a Query of that one partition, nothing else of the
 * table. A worker that walks every workspace (the brief's dispatch, the retention's erasure by email, the Radar scan's
 * and the memory retention's fan-out) holds it.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

/** The listing's partition. */
const WORKSPACE_LISTING_PARTITION = 'WORKSPACES';
/** (8.00.00, W7b) The listing by workspace id (lib/stacks/core-stack.ts; lambda/shared/indexes.py, LOCKSTEP). */
export const WORKSPACES_LISTING_BY_ID_INDEX = 'gsi1-listing-by-id';

/** A Query of the listing's partition only, under `sid` when one is given. */
export function workspaceListingQueryStatement(workspacesTable: dynamodb.ITable, sid?: string): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid,
    actions: ['dynamodb:Query'],
    resources: [workspacesTable.tableArn],
    conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [WORKSPACE_LISTING_PARTITION] } },
  });
}

/** (8.00.00, W7b) A Query of the listing's partition on its by-id index only (the retention worker's walk of every
 *  workspace, lambda/jobs/retention/workspaces.py: a rename keeps the id, so it never moves a workspace across the
 *  walk's cursor). */
export function workspaceListingByIdQueryStatement(workspacesTable: dynamodb.ITable): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid: 'QueryWorkspaceListingById',
    actions: ['dynamodb:Query'],
    resources: [`${workspacesTable.tableArn}/index/${WORKSPACES_LISTING_BY_ID_INDEX}`],
    conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [WORKSPACE_LISTING_PARTITION] } },
  });
}
