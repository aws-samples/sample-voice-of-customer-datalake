/**
 * Radar per workspace (docs/multi-workspace.md, decision 13; lambda/api/radar_handler.py,
 * lambda/jobs/radar_scan/handler.py): what each Radar role may do in a workspace.
 *
 * The Radar API resolves the request's workspace (the stack's resolution policy, the live platform-admin check) and
 * writes only settings rows, the deployment's or one workspace id's. The scan reads the platform's listing of
 * workspaces (that partition alone) and invokes only itself, once per workspace on the schedule's tick.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { apiTemplate, expectRequestWorkspace, policyStatementsOf } from '../test-support/api-stack-template';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { RADAR_API_FUNCTION_BASE_NAME } from '../utils/function-names';
import { findWorkerFunction } from '../test-support/worker-function';
import { ATTRIBUTE_READ_CONDITION_SHAPE, ONE_WORKSPACE } from '../test-support/iam-conditions';
import { LEGACY_GUARD_MOVE_ATTRIBUTES } from '../utils/radar-brand-guard-grants';

const LikeSchema = z.object({ 'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }) });
/** A legacy guard's move (`grantBrandGuardWrite`): its partition, its attributes, nothing returned. */
const MoveSchema = z.object({
  'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }),
  'ForAllValues:StringEquals': z.object({ 'dynamodb:Attributes': z.array(z.string()) }),
  StringEqualsIfExists: z.object({ 'dynamodb:ReturnValues': z.literal('NONE') }),
}).strict();
const EqualsSchema = z.object({
  'ForAllValues:StringEquals': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }),
});
/** An attribute-limited GetItem's condition (`workspaceAttributeReadStatement`), its keys and attributes, strict. */
const ReadSchema = z.object({
  'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.union([z.string(), z.array(z.string())]) }).strict(),
  ...ATTRIBUTE_READ_CONDITION_SHAPE,
}).strict().transform((condition) => ({
  keys: [condition['ForAllValues:StringLike']['dynamodb:LeadingKeys']].flat(),
  attributes: condition['ForAllValues:StringEquals']['dynamodb:Attributes'],
}));

let processing: Template;
beforeAll(() => {
  apiTemplate();
  processing = synthProcessingTemplate({ withIndexes: true });
}, SYNTH_TIMEOUT_MS);

describe('the Radar API in a workspace', () => {
  const statements = () => policyStatementsOf(apiTemplate(), 'RadarLambdaRole');

  it("puts only settings rows: the deployment's and one workspace id's", () => {
    const puts = statements().filter((s) => s.actions.includes('dynamodb:PutItem') && s.resource.includes('Radar'));
    expect(puts.map((s) => LikeSchema.safeParse(s.condition).data?.['ForAllValues:StringLike']['dynamodb:LeadingKeys']
      ?? null)).toStrictEqual([['SETTINGS#radar', `WS#${ONE_WORKSPACE}#SETTINGS#radar`]]);
  });

  it("resolves the request's workspace and live-checks a platform admin's entry", () => {
    expectRequestWorkspace(apiTemplate(), 'RadarLambdaRole', RADAR_API_FUNCTION_BASE_NAME);
  });

  it("writes the brand guard only in one workspace id's guard partition of voc-aggregates (G225, cdk-08)", () => {
    const onAggregates = statements().filter((s) => s.resource.includes('Aggregates')
      && s.actions.some((action) => ['dynamodb:PutItem', 'dynamodb:ConditionCheckItem'].includes(action)));
    expect(onAggregates.map((s) => [s.actions,
      LikeSchema.parse(s.condition)['ForAllValues:StringLike']['dynamodb:LeadingKeys']]))
      .toStrictEqual([[['dynamodb:PutItem'], [`WS#${ONE_WORKSPACE}#RADAR_BRAND_GUARD`]],
        // The config rows it read, checked in the save's transaction: no write that could replace a list.
        [['dynamodb:ConditionCheckItem'], [`WS#${ONE_WORKSPACE}#PLUGIN_CONFIG`]],
        // (8.00.00, G139) and a write's audit row, the put alone (lib/utils/write-audit-grants.ts).
        [['dynamodb:PutItem'], ['AUDIT#write#*']]]);
  });

  it("moves a legacy guard by its moved_at alone, in one workspace id's config partition (cdk-08 #3)", () => {
    const moves = statements()
      .filter((s) => s.resource.includes('Aggregates') && s.actions.includes('dynamodb:UpdateItem'));
    expect(moves.map((s) => [s.actions, MoveSchema.parse(s.condition)])).toStrictEqual([[['dynamodb:UpdateItem'], {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#${ONE_WORKSPACE}#PLUGIN_CONFIG`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': LEGACY_GUARD_MOVE_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' },
    }]]);
  });
});

describe("a workspace's source saves check the brand guard (G225)", () => {
  it.each(['IntegrationsLambdaRole', 'ScrapersLambdaRole'])(
    '%s holds ConditionCheckItem on one workspace id\'s guard and config partitions (a legacy guard there)', (role) => {
      const checks = policyStatementsOf(apiTemplate(), role)
        .filter((s) => s.resource.includes('Aggregates') && s.actions.length === 1
          && s.actions[0] === 'dynamodb:ConditionCheckItem');
      expect(checks.map((s) => LikeSchema.parse(s.condition)['ForAllValues:StringLike']['dynamodb:LeadingKeys']))
        .toStrictEqual([[`WS#${ONE_WORKSPACE}#RADAR_BRAND_GUARD`, `WS#${ONE_WORKSPACE}#PLUGIN_CONFIG`]]);
    });
});

describe('the Radar scan in a workspace', () => {
  const scan = () => findWorkerFunction(processing, 'voc-radar-scan-');
  const statements = () => policyStatementsOf(processing, `${scan().Role['Fn::GetAtt'][0].slice(0, -8)}DefaultPolicy`);

  it("queries only the platform's listing partition of voc-workspaces, and reads a workspace's status", () => {
    const onWorkspaces = statements().filter((s) => s.resource.includes('Workspaces'));
    const queries = onWorkspaces.filter((s) => s.actions.includes('dynamodb:Query'));
    expect(queries.map((s) => [s.actions, EqualsSchema.parse(s.condition)['ForAllValues:StringEquals']['dynamodb:LeadingKeys']]))
      .toStrictEqual([[['dynamodb:Query'], ['WORKSPACES']]]);
    // The status read before a workspace's scan writes, and the migration's freeze read on the tick (3h-M3s-2) and
    // the cut-over's mark beside it (7.581.00; lib/utils/workspace-resolution-grants.ts): GetItem only, each held to
    // its partition and attributes.
    const reads = onWorkspaces.filter((s) => !s.actions.includes('dynamodb:Query'));
    expect(reads.map((s) => [s.actions, ReadSchema.parse(s.condition)])).toStrictEqual([
      [['dynamodb:GetItem'], { keys: ['WS#*'], attributes: ['pk', 'sk', 'status'] }],
      [['dynamodb:GetItem'], { keys: ['MIGRATION#freeze'], attributes: ['pk', 'sk'] }],
      [['dynamodb:GetItem'], { keys: ['MIGRATION#mark'], attributes: ['pk', 'sk', 'migrated_to'] }],
    ]);
    expect(Object.keys(scan().Environment.Variables)).toContain('WORKSPACES_TABLE');
  });

  it('drops a run that waited over an hour (the next tick catches up)', () => {
    const configs = Object.values(processing.findResources('AWS::Lambda::EventInvokeConfig'))
      .filter((resource) => JSON.stringify(resource).includes('RadarScan'));
    expect(configs.map((resource) => z.object({ Properties: z.object({
      MaximumEventAgeInSeconds: z.number(), MaximumRetryAttempts: z.number() }) }).parse(resource).Properties))
      .toStrictEqual([{ MaximumEventAgeInSeconds: 3600, MaximumRetryAttempts: 0 }]);
  });

  it('invokes only itself (the per-workspace runs of the tick)', () => {
    const invokes = statements().filter((s) => s.actions.includes('lambda:InvokeFunction'));
    expect(invokes).toHaveLength(1);
    expect(invokes[0]?.resource).toContain('voc-radar-scan');
    expect(invokes[0]?.resource).not.toContain('*');
  });
});
