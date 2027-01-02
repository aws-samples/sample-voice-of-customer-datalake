/**
 * lib/utils/role-denies.ts: one role's Denies gathered in one policy, a Deny that differs from one already there by its
 * resources alone joined to it, anything else kept beside it with a free Sid.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as iam from 'aws-cdk-lib/aws-iam';
import { describe, expect, it } from 'vitest';

import { IamPolicySchema } from '../test-support/iam-statements';
import { addRoleDeny } from './role-denies';

const keyCondition = (keys: string[]) => ({ 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': keys } });
const deny = (sid: string, resources: string[], keys: string[], actions = ['dynamodb:PutItem']) =>
  new iam.PolicyStatement({ sid, effect: iam.Effect.DENY, actions, resources, conditions: keyCondition(keys) });

/** A policy of a role, `add`ed to through addRoleDeny, as synthesized. */
function synthesized(add: (policy: iam.ManagedPolicy) => void) {
  const stack = new cdk.Stack(new cdk.App(), 'S');
  const role = new iam.Role(stack, 'R', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
  const policy = new iam.ManagedPolicy(role, 'DeniesPolicy', { roles: [role] });
  add(policy);
  const [resource] = Object.values(Template.fromStack(stack).findResources('AWS::IAM::ManagedPolicy'));
  return IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement;
}

describe('a role\'s gathered Denies', () => {
  it('joins a Deny that differs from one already there by its resources alone, its Sid the first one\'s', () => {
    const statements = synthesized((policy) => {
      addRoleDeny(policy, deny('DenyA', ['arn:a'], ['AUDIT#*', 'X#*']));
      addRoleDeny(policy, deny('DenyA2', ['arn:b', 'arn:a'], ['X#*', 'AUDIT#*']));
    });
    expect(statements.map((s) => [s.Sid, s.Resource])).toStrictEqual([['DenyA', ['arn:a', 'arn:b']]]);
  });

  it('keeps a Deny that differs in its actions or conditions beside the other, its taken Sid numbered', () => {
    const statements = synthesized((policy) => {
      addRoleDeny(policy, deny('DenyA', ['arn:a'], ['AUDIT#*']));
      addRoleDeny(policy, deny('DenyA', ['arn:a'], ['AUDIT#WS#*']));
      addRoleDeny(policy, deny('DenyA', ['arn:a'], ['AUDIT#*'], ['dynamodb:DeleteItem']));
    });
    expect(statements.map((s) => s.Sid)).toStrictEqual(['DenyA', 'DenyA2', 'DenyA3']);
  });

  it('leaves out a Deny that one already there covers: its actions, resources and leading keys among the other\'s '
    + '(8.00.00)', () => {
    const statements = synthesized((policy) => {
      addRoleDeny(policy, deny('DenyA', ['arn:a', 'arn:b'], ['AUDIT#*', 'X#*'], ['dynamodb:DeleteItem', 'dynamodb:PutItem']));
      addRoleDeny(policy, deny('DenyA2', ['arn:b'], ['AUDIT#*'], ['dynamodb:DeleteItem']));
      // (not covered: a key, an action or a resource past the first's)
      addRoleDeny(policy, deny('DenyA3', ['arn:b'], ['AUDIT#*', 'Y#*'], ['dynamodb:DeleteItem']));
      addRoleDeny(policy, deny('DenyA4', ['arn:b'], ['AUDIT#*'], ['dynamodb:UpdateItem']));
      addRoleDeny(policy, deny('DenyA5', ['arn:c'], ['AUDIT#*'], ['dynamodb:DeleteItem']));
    });
    expect(statements.map((s) => s.Sid)).toStrictEqual(['DenyA', 'DenyA3', 'DenyA4', 'DenyA5']);
  });

  it('never joins a statement that names no Resource', () => {
    const statements = synthesized((policy) => {
      const notResource = () => new iam.PolicyStatement({ sid: 'DenyN', effect: iam.Effect.DENY,
        actions: ['s3:DeleteObject'], notResources: ['arn:keep'] });
      addRoleDeny(policy, notResource());
      addRoleDeny(policy, notResource());
    });
    expect(statements.map((s) => s.Sid)).toStrictEqual(['DenyN', 'DenyN2']);
  });
});
