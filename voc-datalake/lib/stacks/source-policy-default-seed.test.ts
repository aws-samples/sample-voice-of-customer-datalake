/**
 * The seed of a new deployment's default PII policy (7.122.00; source-policy-default-seed.ts, in VocCoreStack): one
 * custom resource of the core stack, its Python handler inline (lambda/custom_resources/test/test_source_policy_default.py
 * runs it), its role held to its own stack's DescribeStacks, the aggregates table's DescribeTable, PutItem in
 * `SETTINGS#sources` only and the key's Decrypt, and the audit-row guard's non-writer Deny on voc-aggregates.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { apiTemplate } from '../test-support/api-stack-template';
import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import { IamPolicySchema, type IamStatement } from '../test-support/iam-statements';
import { inlineFunctions, repoFile } from '../test-support/inline-seed';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { AUDIT_DENY_WRITE_SID } from '../utils/audit-row-guard';
import { byCodeUnit } from '../utils/compare';
import { appVersion } from '../utils/connector-version';
import { KEY_ACTIONS_FOR_WRITE_ONLY_GRANT } from '../utils/table-write-grants';
import { SOURCE_POLICY_DEFAULT_PARTITION, SOURCE_POLICY_DEFAULT_SEED_TYPE } from './source-policy-default-seed';

const SeedSchema = z.object({
  Properties: z.object({ ServiceToken: z.unknown(), TableName: z.unknown(), Release: z.string() }).strict(),
});

let core: Template;
beforeAll(() => {
  core = synthCoreTemplate();
}, SYNTH_TIMEOUT_MS * 2);

/** The aggregates table's logical id (the one voc-aggregates resource of the core stack). */
function aggregatesId(): string {
  const ids = Object.keys(core.findResources('AWS::DynamoDB::Table')).filter((id) => id.startsWith('AggregatesTable'));
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
}

/** The logical id of the key that encrypts voc-aggregates. */
function aggregatesKeyId(): string {
  const table = z.object({ Properties: z.object({ SSESpecification: z.object({
    KMSMasterKeyId: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) }),
  }) }) }).parse(core.findResources('AWS::DynamoDB::Table')[aggregatesId()]);
  return table.Properties.SSESpecification.KMSMasterKeyId['Fn::GetAtt'][0];
}

/** Every statement of the seed's role. */
function seedStatements(): IamStatement[] {
  return Object.entries(core.findResources('AWS::IAM::Policy'))
    .filter(([id]) => id.startsWith('SourcePolicyDefaultSeedLambda'))
    .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement);
}
const allows = () => seedStatements().filter((statement) => statement.Effect === 'Allow');
const actionsOf = (statement: IamStatement): string[] => [statement.Action].flat();

describe('the source policy default seed (7.122.00: a new deployment redacts by default)', () => {
  it('is one resource of the core stack, none of the API stack, naming the aggregates table and this release', () => {
    const seeds = Object.values(core.findResources(SOURCE_POLICY_DEFAULT_SEED_TYPE))
      .map((resource) => SeedSchema.parse(resource));
    expect(seeds).toHaveLength(1);
    expect(seeds[0]?.Properties.TableName).toStrictEqual({ Ref: aggregatesId() });
    expect(seeds[0]?.Properties.Release).toBe(appVersion());
    expect(apiTemplate().findResources(SOURCE_POLICY_DEFAULT_SEED_TYPE)).toStrictEqual({});
  }, SYNTH_TIMEOUT_MS * 2);

  it('runs the Python handler inline, within the inline ceiling', () => {
    const source = repoFile('lambda', 'custom_resources', 'source_policy_default.py');
    const functions = inlineFunctions(core, 'SourcePolicyDefaultSeedLambda');
    expect(functions).toHaveLength(1);
    expect(functions[0]?.Code.ZipFile).toBe(source);
    expect(functions[0]?.Handler).toBe('index.handler');
    expect(source.length).toBeLessThanOrEqual(4096);
  });

  it('names the row the Python stores name', () => {
    expect(repoFile('lambda', 'shared', 'source_profiles.py'))
      .toContain(`SOURCES_SETTINGS_KEY: Final = {'pk': '${SOURCE_POLICY_DEFAULT_PARTITION}', 'sk': 'config'}`);
  });

  it('may only read its own stack and the table, put in SETTINGS#sources, use the table\'s key, and log', () => {
    const actions = allows().flatMap(actionsOf).filter((action) => !action.startsWith('logs:'));
    actions.sort(byCodeUnit);
    // The key's: a write-only grant's (table-write-grants.ts), Decrypt among them, its wildcards spelled out by the
    // exact-grants rewrite.
    expect(KEY_ACTIONS_FOR_WRITE_ONLY_GRANT).toContain('kms:Decrypt');
    expect(actions).toStrictEqual([
      'cloudformation:DescribeStacks', 'dynamodb:DescribeTable', 'dynamodb:PutItem', 'kms:Decrypt', 'kms:Encrypt',
      'kms:GenerateDataKey', 'kms:GenerateDataKeyWithoutPlaintext', 'kms:ReEncryptFrom', 'kms:ReEncryptTo',
    ]);
  });

  it('describes its own stack only', () => {
    const describe = allows().find((statement) => statement.Action === 'cloudformation:DescribeStacks');
    expect(describe?.Resource).toStrictEqual({ Ref: 'AWS::StackId' });
    expect(describe?.Condition).toBeUndefined();
  });

  it('describes the aggregates table only (not its indexes)', () => {
    const table = allows().find((statement) => statement.Action === 'dynamodb:DescribeTable');
    expect(table?.Resource).toStrictEqual({ 'Fn::GetAtt': [aggregatesId(), 'Arn'] });
  });

  it('may PutItem on the aggregates table in SETTINGS#sources only', () => {
    const put = allows().find((statement) => statement.Action === 'dynamodb:PutItem');
    expect(put?.Resource).toStrictEqual({ 'Fn::GetAtt': [aggregatesId(), 'Arn'] });
    expect(JSON.stringify(put?.Condition)).toContain(JSON.stringify({
      'dynamodb:LeadingKeys': [SOURCE_POLICY_DEFAULT_PARTITION],
    }));
  });

  it('uses the aggregates table\'s key only', () => {
    const keyId = aggregatesKeyId();
    const onKeys = allows().filter((statement) => actionsOf(statement).some((action) => action.startsWith('kms:')));
    expect(onKeys.length).toBeGreaterThan(0);
    for (const statement of onKeys) {
      expect(statement.Resource).toStrictEqual({ 'Fn::GetAtt': [keyId, 'Arn'] });
    }
  });

  it('carries the audit-row guard\'s non-writer Deny on voc-aggregates (it writes no audit row)', () => {
    const denies = seedStatements().filter((statement) => statement.Effect === 'Deny');
    expect(denies.map((statement) => statement.Sid)).toStrictEqual([AUDIT_DENY_WRITE_SID]);
    expect(actionsOf(denies[0] ?? { Action: [], Resource: undefined }).sort(byCodeUnit)).toStrictEqual(
      ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem']);
    expect(denies[0]?.Resource).toStrictEqual({ 'Fn::GetAtt': [aggregatesId(), 'Arn'] });
  });
});
