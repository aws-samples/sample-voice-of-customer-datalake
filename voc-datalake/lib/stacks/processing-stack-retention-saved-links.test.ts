/**
 * voc-retention's reach into default's saved review link rows (7.539.00, lambda/jobs/retention/saved_links.py): in its
 * migration policy, GetItem and UpdateItem (no Query) of a workspace partition of voc-workspaces, the keys and `link`
 * only (IAM holds the partition and the attributes; the code holds the rows to `MIGRATION#docshare#`).
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, isAttachedToRole } from '../test-support/iam-statements';
import { findWorkerFunction } from '../test-support/worker-function';
import { itemAt } from '../test-support/guards';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

describe("the retention worker and default's saved review links", () => {
  it('reads and de-identifies a workspace partition\'s keys and link only, in its migration policy', () => {
    const role = findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0];
    const statements = Object.entries(template.findResources('AWS::IAM::ManagedPolicy'))
      .filter(([id]) => id.startsWith('RetentionWorkerRetentionMigrationPolicy'))
      .map(([, resource]) => IamPolicySchema.parse(resource).Properties)
      .filter((policy) => isAttachedToRole(policy, role))
      .flatMap((policy) => policy.PolicyDocument.Statement)
      .filter((statement) => statement.Sid === 'SavedReviewLinks');
    expect(statements).toHaveLength(1);
    const statement = itemAt(statements, 0);
    expect([statement.Action, statement.Condition]).toStrictEqual([
      ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
      {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#ws_${'?'.repeat(26)}`] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'link'] },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES', 'dynamodb:ReturnValues': ['NONE'] },
        Null: { 'dynamodb:Attributes': 'false' },
      },
    ]);
  });
});
