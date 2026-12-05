/**
 * The born deployment's platform retention defaults (3h-S12a; retention-defaults-seed.ts, in VocCoreStack): with
 * VocCoreStack's `workspacesNative` prop (bin/'s decision of the switch) one custom resource of the core stack, its
 * Python handler inline
 * (lambda/custom_resources/test/test_retention_defaults_born.py runs it) and given the switch's variable, its role
 * held to its own stack's DescribeStacks, the aggregates table's DescribeTable, GetItem in `SETTINGS#sources` only,
 * PutItem in `PLATFORM#retention` only and the table key's actions, with the audit-row guard's non-writer Deny;
 * without the prop, nothing, whatever the context says (the default synth is pinned by app-baseline.test.ts). The
 * names are spelled here, not imported, so on a build without the seed each case fails at its own assertion.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import { IamPolicySchema, type IamStatement } from '../test-support/iam-statements';
import { inlineFunctions, repoFile } from '../test-support/inline-seed';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { AUDIT_DENY_WRITE_SID } from '../utils/audit-row-guard';
import { byCodeUnit } from '../utils/compare';
import { appVersion } from '../utils/connector-version';
import { PROJECTS_RESOLVE_ENV, PROJECTS_RESOLVE_ON } from '../utils/workspaces-native';

const SEED_TYPE = 'Custom::RetentionDefaultsBorn';
const SEED_ID = 'RetentionDefaultsSeed';
const ROW_PARTITION = 'PLATFORM#retention';
const PROFILES_PARTITION = 'SETTINGS#sources';

const SeedSchema = z.object({
  Properties: z.object({ ServiceToken: z.unknown(), TableName: z.unknown(), Release: z.string() }).strict(),
});
const EnvironmentSchema = z.object({ Properties: z.object({
  Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional(),
}) });

let born: Template;
let unswitched: Template;
beforeAll(() => {
  born = synthCoreTemplate({ workspacesNative: 'true' }, undefined, { workspacesNative: true });
  // The context alone, without bin/'s prop: the seed follows the prop.
  unswitched = synthCoreTemplate({ workspacesNative: 'true' });
}, SYNTH_TIMEOUT_MS * 2);

/** The aggregates table's logical id (the one voc-aggregates resource of the core stack). */
function aggregatesId(): string {
  // jscpd:ignore-start — restates source_policy_default's shape on purpose: an inline seed stands alone (7.310.00)
  const ids = Object.keys(born.findResources('AWS::DynamoDB::Table')).filter((id) => id.startsWith('AggregatesTable'));
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
}

/** The logical id of the key that encrypts voc-aggregates. */
function aggregatesKeyId(): string {
  const table = z.object({ Properties: z.object({ SSESpecification: z.object({
    KMSMasterKeyId: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) }),
  }) }) }).parse(born.findResources('AWS::DynamoDB::Table')[aggregatesId()]);
  return table.Properties.SSESpecification.KMSMasterKeyId['Fn::GetAtt'][0];
}

/** Every statement of the seed's role. */
function seedStatements(): IamStatement[] {
  return Object.entries(born.findResources('AWS::IAM::Policy'))
  // jscpd:ignore-end
    .filter(([id]) => id.startsWith(`${SEED_ID}Lambda`))
    .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement);
}
const actionsOf = (statement: IamStatement): string[] => [statement.Action].flat();
const allows = () => seedStatements().filter((statement) => statement.Effect === 'Allow');
const allowing = (action: string) => allows().filter((statement) => actionsOf(statement).includes(action));

describe("a born deployment's platform retention defaults (3h-S12a: written, never inferred)", () => {
  it('is one resource of the core stack with the switch on, naming the aggregates table and this release', () => {
    const seeds = Object.values(born.findResources(SEED_TYPE)).map((resource) => SeedSchema.parse(resource));
    expect(seeds).toHaveLength(1);
    expect(seeds[0]?.Properties.TableName).toStrictEqual({ Ref: aggregatesId() });
    expect(seeds[0]?.Properties.Release).toBe(appVersion());
  });

  it("follows VocCoreStack's workspacesNative prop, not the context: no resource, function or role without it", () => {
    expect(Object.keys(born.findResources(SEED_TYPE))).toHaveLength(1);
    expect(unswitched.findResources(SEED_TYPE)).toStrictEqual({});
    expect(inlineFunctions(unswitched, `${SEED_ID}Lambda`)).toStrictEqual([]);
    expect(Object.keys(unswitched.findResources('AWS::IAM::Policy')).filter((id) => id.startsWith(SEED_ID)))
      .toStrictEqual([]);
  });

  it('runs the Python handler inline, within the inline ceiling, given the switch it reads', () => {
    const functions = inlineFunctions(born, `${SEED_ID}Lambda`);
    const source = repoFile('lambda', 'custom_resources', 'retention_defaults_born.py');
    const [fn] = Object.entries(born.findResources('AWS::Lambda::Function'))
      .filter(([id]) => id.startsWith(`${SEED_ID}Lambda`)).map(([, resource]) => EnvironmentSchema.parse(resource));
    expect([functions.length, functions[0]?.Code.ZipFile, functions[0]?.Handler]).toStrictEqual([1, source, 'index.handler']);
    expect(source.length).toBeLessThanOrEqual(4096);
    expect(fn?.Properties.Environment?.Variables[PROJECTS_RESOLVE_ENV]).toBe(PROJECTS_RESOLVE_ON);
    expect(source).toContain(`SWITCH = ('${PROJECTS_RESOLVE_ENV}', '${PROJECTS_RESOLVE_ON}')`);
  });

  it('names the rows the Python stores name', () => {
    expect(repoFile('lambda', 'shared', 'retention_defaults.py'))
      .toContain(`RETENTION_DEFAULTS_KEY: Final = {'pk': '${ROW_PARTITION}', 'sk': 'config'}`);
    expect(repoFile('lambda', 'shared', 'source_profiles.py'))
      .toContain(`SOURCES_SETTINGS_KEY: Final = {'pk': '${PROFILES_PARTITION}', 'sk': 'config'}`);
  });

  it('may only read its own stack, the table and the profiles row, put the platform row, use the key, and log', () => {
    const actions = allows().flatMap(actionsOf).filter((action) => !action.startsWith('logs:'));
    actions.sort(byCodeUnit);
    expect(actions).toStrictEqual([
      'cloudformation:DescribeStacks', 'dynamodb:DescribeTable', 'dynamodb:GetItem', 'dynamodb:PutItem', 'kms:Decrypt',
      'kms:Encrypt', 'kms:GenerateDataKey', 'kms:GenerateDataKeyWithoutPlaintext', 'kms:ReEncryptFrom',
      'kms:ReEncryptTo',
    ]);
  });

  it('describes its own stack and the aggregates table only', () => {
    expect(allowing('cloudformation:DescribeStacks').map((statement) => statement.Resource))
      .toStrictEqual([{ Ref: 'AWS::StackId' }]);
    expect(allowing('cloudformation:DescribeStacks').map((statement) => statement.Condition))
      .toStrictEqual([undefined]);
    expect(allowing('dynamodb:DescribeTable').map((statement) => statement.Resource))
      .toStrictEqual([{ 'Fn::GetAtt': [aggregatesId(), 'Arn'] }]);
  });

  it('may GetItem in SETTINGS#sources only and PutItem in PLATFORM#retention only', () => {
    const gets = allowing('dynamodb:GetItem');
    const puts = allowing('dynamodb:PutItem');
    expect([gets.length, gets[0]?.Resource, gets[0]?.Condition]).toStrictEqual([1, { 'Fn::GetAtt': [aggregatesId(), 'Arn'] },
      { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [PROFILES_PARTITION] } }]);
    expect([puts.length, puts[0]?.Resource]).toStrictEqual([1, { 'Fn::GetAtt': [aggregatesId(), 'Arn'] }]);
    expect(JSON.stringify(puts[0]?.Condition)).toContain(JSON.stringify({ 'dynamodb:LeadingKeys': [ROW_PARTITION] }));
  });

  // jscpd:ignore-start — restates source_policy_default's shape on purpose: an inline seed stands alone (7.310.00)
  it("uses the aggregates table's key only", () => {
    const keyId = aggregatesKeyId();
    const onKeys = allows().filter((statement) => actionsOf(statement).some((action) => action.startsWith('kms:')));
    expect(onKeys.length).toBeGreaterThan(0);
    for (const statement of onKeys) {
      expect(statement.Resource).toStrictEqual({ 'Fn::GetAtt': [keyId, 'Arn'] });
    }
  });

  it("carries the audit-row guard's non-writer Deny on voc-aggregates (it writes no audit row)", () => {
    const denies = seedStatements().filter((statement) => statement.Effect === 'Deny');
    expect(denies.map((statement) => statement.Sid)).toStrictEqual([AUDIT_DENY_WRITE_SID]);
    expect(actionsOf(denies[0] ?? { Action: [], Resource: undefined }).sort(byCodeUnit)).toStrictEqual(
      ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem']);
    expect(denies[0]?.Resource).toStrictEqual({ 'Fn::GetAtt': [aggregatesId(), 'Arn'] });
  // jscpd:ignore-end
    const condition = JSON.stringify(denies[0]?.Condition);
    expect([condition.includes('AUDIT#*'), condition.includes(ROW_PARTITION)]).toStrictEqual([true, false]);
  });
});
