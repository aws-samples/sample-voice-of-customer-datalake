/**
 * The cache-version bump grant (docs/caching.md, lambda/shared/data_version.py).
 *
 * A writer that publishes "the data / config / Radar changed" does ONE `UpdateItem`
 * (`ADD v 1`) on a version row. Roles that otherwise only read a table get exactly
 * that, pinned by `dynamodb:LeadingKeys` to the version rows' partition, so the grant
 * cannot write anything else in the table.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { WORKSPACE_ID_PATTERN } from '../stacks/core-buckets';

/** `voc-aggregates`: `METRIC#meta / data_version` and `METRIC#meta / config_version`. */
export const AGGREGATES_VERSION_PARTITION = 'METRIC#meta';
/** `voc-radar`: `SETTINGS#radar / version`. */
export const RADAR_VERSION_PARTITION = 'SETTINGS#radar';

/**
 * `voc-aggregates`: a workspace's own `WS#{ws}#METRIC#meta / data_version` (docs/multi-workspace.md; the workspace
 * segment is exactly one id, `WORKSPACE_ID_PATTERN`, so no other `WS#…` partition matches).
 */
const WORKSPACE_AGGREGATES_VERSION_PARTITION =`WS#${WORKSPACE_ID_PATTERN}#METRIC#meta`;

export function grantCacheVersionBump(table: dynamodb.ITable, grantee: iam.IGrantable, partition: string): void {
  grantee.grantPrincipal.addToPrincipalPolicy(cacheVersionBumpStatement(table, partition));
}

/** {@link grantCacheVersionBump}'s statement, for a customer-managed policy (the role holds the table key itself). */
export function cacheVersionBumpStatement(table: dynamodb.ITable, partition: string): iam.PolicyStatement {
  return new iam.PolicyStatement({
    actions: ['dynamodb:UpdateItem'],
    resources: [table.tableArn],
    conditions: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [partition] } },
  });
}

/** One action on `table`, pinned by `dynamodb:LeadingKeys` (`StringLike`) to the workspace partition pattern `partition`. */
function grantWorkspacePartitionAction(table: dynamodb.ITable, grantee: iam.IGrantable, action: string,
  partition: string): void {
  grantee.grantPrincipal.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: [action],
    resources: [table.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [partition] } },
  }));
}

/**
 * `voc-radar`: a workspace's own Radar settings partition, `WS#{ws}#SETTINGS#radar` (its `version` row; the API's
 * settings rows too), one workspace id (lambda/shared/radar_keys.py).
 */
export const WORKSPACE_RADAR_SETTINGS_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#SETTINGS#radar`;

/** The Radar version bump on a workspace's own row (`StringLike` over {@link WORKSPACE_RADAR_SETTINGS_PARTITION}). */
export function grantWorkspaceRadarVersionBump(table: dynamodb.ITable, grantee: iam.IGrantable): void {
  grantWorkspacePartitionAction(table, grantee, 'dynamodb:UpdateItem', WORKSPACE_RADAR_SETTINGS_PARTITION);
}

/**
 * Radar's brand claims, R3a: a source's save in a workspace reads that workspace's Radar brand list
 * (`WS#{ws}#SETTINGS#radar / brands`, lambda/shared/radar_brands.py `workspace_lists_brand`): one GetItem on its
 * settings partition only, never the deployment's or another key shape. IAM matches any one workspace id there; the
 * code names the request's own (the workspace layer), and the partition holds settings only (the list, the scan
 * settings, the version), never a review.
 */
export function grantWorkspaceRadarBrandListRead(table: dynamodb.ITable, grantee: iam.IGrantable): void {
  grantWorkspacePartitionAction(table, grantee, 'dynamodb:GetItem', WORKSPACE_RADAR_SETTINGS_PARTITION);
}

/** The same bump on a workspace's version row (`StringLike` over {@link WORKSPACE_AGGREGATES_VERSION_PARTITION}). */
export function grantWorkspaceCacheVersionBump(table: dynamodb.ITable, grantee: iam.IGrantable): void {
  grantWorkspacePartitionAction(table, grantee, 'dynamodb:UpdateItem', WORKSPACE_AGGREGATES_VERSION_PARTITION);
}
