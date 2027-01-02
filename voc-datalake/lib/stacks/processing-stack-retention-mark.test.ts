/**
 * voc-retention's read of M3's mark (7.460.00, M3-4 part 1): past the mark an erasure that stays the deployment's still
 * reaches default's copies (lambda/shared/platform_workspaces.py `migrating_default`, lambda/shared/migration_mark.py
 * `marked_workspace`), so the worker reads the mark's one key, these attributes only, in its migration policy (its own
 * file, so processing-stack-retention.test.ts's registered tests keep their digests).
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, isAttachedToRole } from '../test-support/iam-statements';
import { findWorkerFunction } from '../test-support/worker-function';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

/** The statements of the policy with this logical id prefix, attached to `role`. */
function statementsOfPolicy(synthesized: Template, idPrefix: string, role: string) {
  return Object.entries(synthesized.findResources('AWS::IAM::ManagedPolicy'))
    .filter(([id]) => id.startsWith(idPrefix))
    .map(([, resource]) => IamPolicySchema.parse(resource).Properties)
    .filter((policy) => isAttachedToRole(policy, role))
    .flatMap((policy) => policy.PolicyDocument.Statement);
}

describe('the retention worker past the mark', () => {
  // 7.533.00: the freeze row's read also names M3's hold (its holder, held_at, hold_until); the title kept, 7.460.00's
  it('reads the mark\'s one key for where the deployment moved only, and the freeze row\'s keys, in its migration policy', () => {
    const role = findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0];
    const reads = statementsOfPolicy(template, 'RetentionWorkerRetentionMigrationPolicy', role)
      .filter((statement) => JSON.stringify(statement.Condition ?? {}).includes('MIGRATION#'));
    const read = (partition: string, attributes: string[]) => ['dynamodb:GetItem', {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [partition] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': attributes },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      Null: { 'dynamodb:Attributes': 'false' },
    }];
    // the reach past the mark lasts only while the freeze row stands (lambda/shared/platform_workspaces.py)
    expect(reads.map((statement) => [statement.Action, statement.Condition])).toStrictEqual([
      read('MIGRATION#mark', ['pk', 'sk', 'migrated_to']),
      // 7.533.00: and M3's hold, so an erasure waits while it stands (migration_hold.py)
      read('MIGRATION#freeze', ['pk', 'sk', 'holder', 'held_at', 'hold_until'])]);
  });
});
