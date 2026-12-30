/**
 * A workspace's Radar brand guard (8.00.00, G225; lambda/shared/radar_brand_guard.py, docs/radar.md -> Review sources):
 * since the PR #606 review (cdk-08) the row `WS#{ws}#RADAR_BRAND_GUARD` / `GUARD` in voc-aggregates, a partition of its
 * own; a guard written before stays `WS#{ws}#PLUGIN_CONFIG` / `#RADAR_BRANDS`, in the partition of the workspace's
 * config lists, until the next brand-list save moves it.
 *
 *   - The Radar API writes it on a workspace's brand-list save ({@link grantBrandGuardWrite}): PutItem of the guard in
 *     its own partition alone, and in the config lists' partition a ConditionCheckItem of each config row it read and
 *     an UpdateItem of a legacy guard's `moved_at` alone (`dynamodb:Attributes`, nothing returned), in one transaction.
 *     So it holds no write there that could replace a list: an UpdateItem of `moved_at` can add that one attribute.
 *   - The scrapers and integrations APIs check both rows in a source save's transaction ({@link grantBrandGuardCheck}).
 *
 * Each pinned by `dynamodb:LeadingKeys` to those partitions of one workspace id (`WORKSPACE_ID_PATTERN`), apart from the
 * roles' exact table reads (lib/utils/table-write-grants.ts `grantExactReads`, 8.00.00 G148), which hold no
 * ConditionCheckItem: the guard's check is these statements alone.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { WORKSPACE_ID_PATTERN } from '../stacks/core-buckets';

/** The partition of one workspace's config lists, and a legacy guard (lambda/shared/ws_repo.py `plugin_config_pk`). */
export const WORKSPACE_PLUGIN_CONFIG_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#PLUGIN_CONFIG`;
/** The guard's own partition (lambda/shared/ws_repo.py `radar_brand_guard_pk`). */
export const WORKSPACE_RADAR_BRAND_GUARD_PARTITION = `WS#${WORKSPACE_ID_PATTERN}#RADAR_BRAND_GUARD`;
/** What a brand-list save updates on a legacy guard: its `moved_at` (lambda/shared/plugin_configs.py `BRAND_GUARD_MOVED`),
 *  with the table's keys. */
export const LEGACY_GUARD_MOVE_ATTRIBUTES = ['pk', 'sk', 'moved_at'];

function guardStatement(table: dynamodb.ITable, actions: readonly string[], sid: string, partitions: readonly string[],
  extra: Record<string, Record<string, string | string[]>> = {}): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid,
    actions: actions.map((action) => `dynamodb:${action}`),
    resources: [table.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...partitions] }, ...extra },
  });
}

/** A source save's check of the guard and a legacy guard (the scrapers and integrations APIs). */
export function grantBrandGuardCheck(table: dynamodb.ITable, grantee: iam.IGrantable): void {
  grantee.grantPrincipal.addToPrincipalPolicy(guardStatement(table, ['ConditionCheckItem'], 'RadarBrandGuardCheck',
    [WORKSPACE_RADAR_BRAND_GUARD_PARTITION, WORKSPACE_PLUGIN_CONFIG_PARTITION]));
}

/** A brand-list save's write of the guard, its checks of the config rows and a legacy guard's move (the Radar API,
 *  which holds the table key's encrypt and decrypt itself: no key action is added here). */
export function grantBrandGuardWrite(table: dynamodb.ITable, grantee: iam.IGrantable): void {
  const principal = grantee.grantPrincipal;
  principal.addToPrincipalPolicy(guardStatement(table, ['PutItem'], 'RadarBrandGuardWrite',
    [WORKSPACE_RADAR_BRAND_GUARD_PARTITION]));
  principal.addToPrincipalPolicy(guardStatement(table, ['ConditionCheckItem'], 'RadarBrandGuardConfigChecks',
    [WORKSPACE_PLUGIN_CONFIG_PARTITION]));
  principal.addToPrincipalPolicy(guardStatement(table, ['UpdateItem'], 'RadarBrandGuardMove',
    [WORKSPACE_PLUGIN_CONFIG_PARTITION], {
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': LEGACY_GUARD_MOVE_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' },
    }));
}
