/**
 * The runtime's grants on voc-engineering for its learning and its flows' memory steps
 * (lib/stacks/engineering-learning-grants.ts), on a stack of their own (the whole supervisor role's policy is
 * engineering-runtime.test.ts's): each statement held to its partitions, no delete, and (8.00.00, the owner's decision
 * of 2026-12-26) a flow's memory write of scope `repo` PutItem and UpdateItem on the repositories' memories alone,
 * never on a person's.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as iam from 'aws-cdk-lib/aws-iam';
import { describe, expect, it } from 'vitest';

import { pkSkTable } from '../test-support/api-stack-fixture';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { RECALL_MEMORY_PARTITIONS, REPOSITORY_MEMORY_PARTITIONS, grantLearningTables } from './engineering-learning-grants';

/** The role's statements, granted on a stack of their own. */
function statements(): IamStatement[] {
  const stack = new cdk.Stack(new cdk.App(), 'LearningGrants', { env: { account: '111111111111', region: 'us-east-1' } });
  const role = new iam.Role(stack, 'Role', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
  grantLearningTables(role, pkSkTable(stack, 'Engineering'));
  return Object.values(Template.fromStack(stack).findResources('AWS::IAM::Policy'))
    .flatMap((policy) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement);
}

const keys = (partitions: string[]) => ({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } });

describe('the learning loop\'s and the flows\' memory steps\' grants', () => {
  const all = statements();

  it.each([
    ['LearningCoachSkills', ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'], ['WS#*#SKILL#*']],
    ['LearningRoleLessons', ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
      ['WS#*#AMEM#ROLE#*']],
    ['FlowMemoryReads', ['dynamodb:Query'], ['WS#*#AMEM#REPO#*', 'WS#*#AMEM#PERSON#*']],
    ['FlowRepositoryMemoryWrites', ['dynamodb:PutItem', 'dynamodb:UpdateItem'], ['WS#*#AMEM#REPO#*']],
    ['LearningScorecards', ['dynamodb:PutItem'], ['WS#*#SCORE#*']],
    ['LearningLateReactions', ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:PutItem'], ['WS#*#REACTFAIL#*']],
  ])('grants %s on those partitions only', (sid, actions, partitions) => {
    const found = all.find((statement) => statement.Sid === sid);
    expect(found && { Effect: found.Effect, actions: statementActions(found), Condition: found.Condition })
      .toStrictEqual({ Effect: 'Allow', actions, Condition: keys(partitions) });
  });

  it('writes a repository\'s memories only, never a person\'s, and deletes nothing (8.00.00)', () => {
    const writes = all.filter((statement) => statementActions(statement)
      .some((action) => ['dynamodb:PutItem', 'dynamodb:UpdateItem'].includes(action)));
    expect(writes.filter((statement) => JSON.stringify(statement.Condition).includes('AMEM#PERSON'))).toStrictEqual([]);
    expect(writes.filter((statement) => JSON.stringify(statement.Condition).includes('AMEM#REPO'))
      .map((statement) => statement.Sid)).toStrictEqual(['FlowRepositoryMemoryWrites']);
    expect(all.flatMap(statementActions).filter((action) => action.includes('Delete'))).toStrictEqual([]);
    expect(RECALL_MEMORY_PARTITIONS).toStrictEqual([REPOSITORY_MEMORY_PARTITIONS, 'WS#*#AMEM#PERSON#*']);
  });
});
