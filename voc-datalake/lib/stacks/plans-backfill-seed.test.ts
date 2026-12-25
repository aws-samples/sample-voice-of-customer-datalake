/**
 * A born deployment's plans backfill mark (8.00.00; plans-backfill-seed.ts, in VocCoreStack): with VocCoreStack's
 * `workspacesNative` prop one custom resource naming voc-agents, its Python handler inline
 * (lambda/custom_resources/test/test_plans_backfill_born.py runs it), its role held to its own stack's DescribeStacks,
 * voc-agents' DescribeTable and PutItem in `PLAN#registry_backfill` only, with the table key's actions; without the
 * prop, nothing. The names are spelled here, not imported, so on a build without the seed each case fails at its own
 * assertion.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import { IamPolicySchema, type IamStatement } from '../test-support/iam-statements';
import { expectOneSeed, inlineFunctions, repoFile } from '../test-support/inline-seed';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';

const SEED_TYPE = 'Custom::PlansBackfillBorn';
const SEED_PREFIX = 'PlansBackfillSeedLambda';
const MARK_PARTITION = 'PLAN#registry_backfill';

let switched: Template;
let unswitched: Template;
beforeAll(() => {
  switched = synthCoreTemplate({ workspacesNative: 'true' }, undefined, { workspacesNative: true });
  unswitched = synthCoreTemplate({ workspacesNative: 'true' });
}, SYNTH_TIMEOUT_MS * 2);

/** voc-agents' logical id. */
function agentsTableId(): string {
  const [id, ...others] = Object.keys(switched.findResources('AWS::DynamoDB::Table'))
    .filter((logicalId) => logicalId.startsWith('AgentsTable'));
  expect(others).toStrictEqual([]);
  return id ?? '';
}

/** The Allow statements of the seed's role. */
function allowed(): IamStatement[] {
  return Object.entries(switched.findResources('AWS::IAM::Policy'))
    .filter(([logicalId]) => logicalId.startsWith(SEED_PREFIX))
    .flatMap(([, policy]) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement)
    .filter((statement) => statement.Effect === 'Allow');
}
const withAction = (action: string): IamStatement[] =>
  allowed().filter((statement) => [statement.Action].flat().includes(action));

describe("a born deployment's plans backfill mark (written at its creation, never inferred)", () => {
  it('is one resource of the core stack with the switch on, naming voc-agents and this release', () => {
    expectOneSeed(switched, SEED_TYPE, agentsTableId());
  });

  it("follows VocCoreStack's workspacesNative prop: no resource and no function without it", () => {
    expect(unswitched.findResources(SEED_TYPE)).toStrictEqual({});
    expect(inlineFunctions(unswitched, SEED_PREFIX)).toStrictEqual([]);
  });

  it('runs the Python handler inline, within the inline ceiling', () => {
    const source = repoFile('lambda', 'custom_resources', 'plans_backfill_born.py');
    const functions = inlineFunctions(switched, SEED_PREFIX);
    expect(functions.map((fn) => [fn.Code.ZipFile, fn.Handler])).toStrictEqual([[source, 'index.handler']]);
    expect(source.length).toBeLessThanOrEqual(4096);
  });

  it('names the mark the plans store reads', () => {
    expect(repoFile('lambda', 'shared', 'plans_store.py'))
      .toContain("BACKFILL_MARK: Final = {'pk': f'{PLAN_PK_PREFIX}registry_backfill', 'sk': 'MARK'}");
    expect(repoFile('lambda', 'shared', 'plans_store.py')).toContain("PLAN_PK_PREFIX: Final = 'PLAN#'");
  });

  it('may only describe its stack and voc-agents, put the mark, use the key, and log', () => {
    const actions = allowed().flatMap((statement) => [statement.Action].flat())
      .filter((action) => !action.startsWith('logs:')).sort(byCodeUnit);
    expect(actions).toStrictEqual([
      'cloudformation:DescribeStacks', 'dynamodb:DescribeTable', 'dynamodb:PutItem', 'kms:Decrypt', 'kms:Encrypt',
      'kms:GenerateDataKey', 'kms:GenerateDataKeyWithoutPlaintext', 'kms:ReEncryptFrom', 'kms:ReEncryptTo',
    ]);
    expect(withAction('cloudformation:DescribeStacks').map((statement) => statement.Resource))
      .toStrictEqual([{ Ref: 'AWS::StackId' }]);
    expect(withAction('dynamodb:DescribeTable').map((statement) => statement.Resource))
      .toStrictEqual([{ 'Fn::GetAtt': [agentsTableId(), 'Arn'] }]);
  });

  it('may PutItem in the mark partition of voc-agents only', () => {
    const puts = withAction('dynamodb:PutItem');
    expect(puts.map((statement) => statement.Resource)).toStrictEqual([{ 'Fn::GetAtt': [agentsTableId(), 'Arn'] }]);
    expect(JSON.stringify(puts[0]?.Condition)).toContain(JSON.stringify({ 'dynamodb:LeadingKeys': [MARK_PARTITION] }));
  });
});
