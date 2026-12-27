/**
 * voc-retention's put of a workspace erasure job's review lists (8.00.00, lambda/jobs/retention/review_lists.py): one
 * Allow in the role's own inline policy, with every other audit put, of PutItem alone on voc-workspaces, held by
 * `dynamodb:LeadingKeys` to one workspace id's own audit partition (`AUDIT#WS#{ws}`). No managed policy of the role puts
 * there, and no read of that partition is granted (the code's conditional put on a new key reads nothing back).
 * retention-policy-evaluation.test.ts evaluates it with every Deny of the role.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import {
  IamPolicySchema, isAttachedToRole, managedPolicies, statementActions, type IamStatement,
} from '../test-support/iam-statements';
import { ONE_WORKSPACE } from '../test-support/iam-conditions';
import { findWorkerFunction } from '../test-support/worker-function';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

/** The role's Allows that put in voc-workspaces, in `policies`. */
function workspacePuts(policies: ReturnType<typeof managedPolicies>): IamStatement[] {
  const role = findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0];
  return policies.filter((policy) => isAttachedToRole(policy, role))
    .flatMap((policy) => policy.PolicyDocument.Statement)
    .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow'
      && JSON.stringify(statement.Resource).includes('Workspaces')
      && statementActions(statement).includes('dynamodb:PutItem'));
}

describe('the retention worker and a workspace\'s own audit', () => {
  it('puts there one workspace id\'s AUDIT#WS# rows only, from its inline policy, on the table alone', () => {
    const inline = Object.values(template.findResources('AWS::IAM::Policy'))
      .map((resource) => IamPolicySchema.parse(resource).Properties);
    const puts = workspacePuts(inline);
    expect(puts.map((statement) => [statementActions(statement), statement.Condition])).toStrictEqual([[
      ['dynamodb:PutItem'], { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`AUDIT#WS#${ONE_WORKSPACE}`] } }]]);
    expect(JSON.stringify(puts[0]?.Resource)).not.toContain('/index/');
  });

  it('puts nothing in voc-workspaces from a managed policy', () => {
    expect(workspacePuts(managedPolicies(template))).toStrictEqual([]);
  });
});
