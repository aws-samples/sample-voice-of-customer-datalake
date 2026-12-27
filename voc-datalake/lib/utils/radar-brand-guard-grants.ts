/**
 * A workspace's Radar brand guard (8.00.00, G225; lambda/shared/radar_brand_guard.py, docs/radar.md -> Review sources):
 * the row `WS#{ws}#PLUGIN_CONFIG` / `#RADAR_BRANDS` in voc-aggregates, in the partition of the workspace's config lists.
 *
 *   - The Radar API writes it on a workspace's brand-list save: PutItem of the guard and a ConditionCheckItem of each
 *     config row it read, in one transaction ({@link grantBrandGuardWrite}). IAM cannot pin the sort key, so the
 *     PutItem reaches the partition's config rows too; the code puts the guard row only (`_guard_item`).
 *   - The scrapers and integrations APIs check it in a source save's transaction ({@link grantBrandGuardCheck}).
 *
 * Both pinned by `dynamodb:LeadingKeys` to that partition of one workspace id (`WORKSPACE_ID_PATTERN`), apart from the
 * roles' exact table reads (lib/utils/table-write-grants.ts `grantExactReads`, 8.00.00 G148), which hold no
 * ConditionCheckItem: the guard's check is this statement alone.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { WORKSPACE_ID_PATTERN } from '../stacks/core-buckets';

/** The partition of one workspace's config lists and its brand guard (lambda/shared/ws_repo.py `plugin_config_pk`). */
export const WORKSPACE_PLUGIN_CONFIG_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#PLUGIN_CONFIG`;

function guardStatement(table: dynamodb.ITable, actions: readonly string[], sid: string): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid,
    actions: actions.map((action) => `dynamodb:${action}`),
    resources: [table.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_PLUGIN_CONFIG_PARTITION] } },
  });
}

/** A source save's check of the guard (the scrapers and integrations APIs). */
export function grantBrandGuardCheck(table: dynamodb.ITable, grantee: iam.IGrantable): void {
  grantee.grantPrincipal.addToPrincipalPolicy(guardStatement(table, ['ConditionCheckItem'], 'RadarBrandGuardCheck'));
}

/** A brand-list save's write of the guard and its checks of the config rows (the Radar API, which holds the table
 *  key's encrypt and decrypt itself: no key action is added here). */
export function grantBrandGuardWrite(table: dynamodb.ITable, grantee: iam.IGrantable): void {
  grantee.grantPrincipal.addToPrincipalPolicy(
    guardStatement(table, ['PutItem', 'ConditionCheckItem'], 'RadarBrandGuardWrite'));
}
