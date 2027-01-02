/**
 * voc-retention's decline of a waiting plan step whose write names the erased address (lib/stacks/retention-plan-steps.ts,
 * 8.00.00 review retention-04 #2), pinned on a stack of its own: on a plan's partitions only, the update held to the
 * decline's and the journal counter's attributes (nothing back but the counter's new value), the put to a journal
 * event's attributes (nothing back). The worker's whole policies (where it sits, their sizes) are
 * processing-stack-retention.test.ts's.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as iam from 'aws-cdk-lib/aws-iam';
import { describe, expect, it } from 'vitest';

import { pkSkTable } from '../test-support/api-stack-fixture';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { grantPlanStepDeclines } from './retention-plan-steps';

const PLANS = ['PLAN#*', `WS#ws_${'?'.repeat(26)}#PLAN#*`];

function statements(): IamStatement[] {
  const stack = new cdk.Stack(new cdk.App(), 'PlanSteps', { env: { account: '111111111111', region: 'us-east-1' } });
  const role = new iam.Role(stack, 'Role', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
  grantPlanStepDeclines(role, pkSkTable(stack, 'Agents'));
  const [policy] = Object.values(Template.fromStack(stack).findResources('AWS::IAM::Policy'));
  return IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement;
}

describe('the retention worker\'s plan step decline (8.00.00, review retention-04 #2)', () => {
  it('updates a plan\'s step and journal counter only, and puts a journal event only', () => {
    const found = statements();
    expect(found.map((statement) => [statement.Effect ?? 'Allow', statementActions(statement)])).toStrictEqual([
      ['Allow', ['dynamodb:UpdateItem']], ['Allow', ['dynamodb:PutItem']]]);
    expect(found.map((statement) => statement.Condition)).toStrictEqual([{
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PLANS },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'status', 'finished_at', 'error',
        'updated_at', 'pending_json', 'pending_fingerprint', 'pending_since', 'event_seq'] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE', 'UPDATED_NEW'] },
    }, {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': PLANS },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'plan_id', 'seq', 'at', 'kind', 'summary',
        'step_id'] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    }]);
  });
});
