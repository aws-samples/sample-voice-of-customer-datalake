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

/** A Query of the listing's partition only, under `sid` when one is given. */
export function workspaceListingQueryStatement(workspacesTable: dynamodb.ITable, sid?: string): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid,
    actions: ['dynamodb:Query'],
    resources: [workspacesTable.tableArn],
    conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [WORKSPACE_LISTING_PARTITION] } },
  });
}
