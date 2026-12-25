/**
 * The seed of a new deployment's default PII policy (7.122.00; source-policy-default-seed.ts, in VocCoreStack): one
 * custom resource of the core stack, its Python handler inline (lambda/custom_resources/test/test_source_policy_default.py
 * runs it), its role held to its own stack's DescribeStacks, the aggregates table's DescribeTable, PutItem in
 * `SETTINGS#sources` only and the key's Decrypt, and the audit-row guard's non-writer Deny on voc-aggregates.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { apiTemplate } from '../test-support/api-stack-template';
import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import type { IamStatement } from '../test-support/iam-statements';
import {
  aggregatesTableId, expectAggregatesKeyOnly, expectNonWriterAuditDeny, expectOneSeed, inlineFunctions, policyStatements,
  repoFile,
} from '../test-support/inline-seed';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { KEY_ACTIONS_FOR_WRITE_ONLY_GRANT } from '../utils/table-write-grants';
import { SOURCE_POLICY_DEFAULT_PARTITION, SOURCE_POLICY_DEFAULT_SEED_TYPE } from './source-policy-default-seed';

let core: Template;
beforeAll(() => {
  core = synthCoreTemplate();
}, SYNTH_TIMEOUT_MS * 2);

/** The aggregates table's logical id (the one voc-aggregates resource of the core stack). */
const aggregatesId = (): string => aggregatesTableId(core);
/** Every statement of the seed's role. */
const seedStatements = (): IamStatement[] => policyStatements(core, 'SourcePolicyDefaultSeedLambda');
const allows = () => seedStatements().filter((statement) => statement.Effect === 'Allow');
const actionsOf = (statement: IamStatement): string[] => [statement.Action].flat();

describe('the source policy default seed (7.122.00: a new deployment redacts by default)', () => {
  it('is one resource of the core stack, none of the API stack, naming the aggregates table and this release', () => {
    expectOneSeed(core, SOURCE_POLICY_DEFAULT_SEED_TYPE, aggregatesId());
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
    expectAggregatesKeyOnly(core, seedStatements());
  });

  it('carries the audit-row guard\'s non-writer Deny on voc-aggregates (it writes no audit row)', () => {
    expectNonWriterAuditDeny(core, seedStatements());
  });
});
