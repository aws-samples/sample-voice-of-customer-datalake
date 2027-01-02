/**
 * The runtime's grants on voc-engineering for its learning and its flows' memory steps
 * (lib/stacks/engineering-learning-grants.ts), on a stack of their own (the whole supervisor role's policy is
 * engineering-runtime.test.ts's): each statement held to its partitions, no delete, reads only on the skills', the
 * lessons' and the repositories' memories' partitions (8.00.00, G155: their writes, a flow's memory write of scope
 * `repo` among them, are the proposal writer's, engineering-proposals.test.ts), and never a person's memory written.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as iam from 'aws-cdk-lib/aws-iam';
import { describe, expect, it } from 'vitest';

import { pkSkTable } from '../test-support/api-stack-fixture';
import { engineeringScoped } from '../test-support/iam-conditions';
import { inlinePolicyStatements, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { RECALL_MEMORY_TAILS, grantLearningTables } from './engineering-learning-grants';
import { REPOSITORY_MEMORY_TAIL } from './engineering-proposals';

/** The role's statements, granted on a stack of their own. */
function statements(): IamStatement[] {
  const stack = new cdk.Stack(new cdk.App(), 'LearningGrants', { env: { account: '111111111111', region: 'us-east-1' } });
  const role = new iam.Role(stack, 'Role', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
  grantLearningTables(role, pkSkTable(stack, 'Engineering'));
  return inlinePolicyStatements(Template.fromStack(stack));
}

const keys = (partitions: string[]) => ({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } });

describe('the learning loop\'s and the flows\' memory steps\' grants', () => {
  const all = statements();

  it.each([
    ['LearningCoachSkills', ['dynamodb:GetItem'], engineeringScoped('SKILL#*')],
    ['LearningRoleLessons', ['dynamodb:GetItem', 'dynamodb:Query'], engineeringScoped('AMEM#ROLE#*')],
    ['FlowMemoryReads', ['dynamodb:Query'], [...engineeringScoped('AMEM#REPO#*'), ...engineeringScoped('AMEM#PERSON#*')]],
    ['LearningLateReactions', ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:PutItem'],
      engineeringScoped('REACTFAIL#*')],
  ])('grants %s on those partitions only (8.00.00: `default` and one workspace id, never WS#*#)', (sid, actions,
    partitions) => {
    const found = all.find((statement) => statement.Sid === sid);
    expect(found && { Effect: found.Effect, actions: statementActions(found), Condition: found.Condition })
      .toStrictEqual({ Effect: 'Allow', actions, Condition: keys(partitions) });
  });

  const learningWrites = () => all.filter((statement) => statementActions(statement)
    .some((action) => ['dynamodb:PutItem', 'dynamodb:UpdateItem'].includes(action)));

  it('holds exactly its four statements (8.00.00, G155)', () => {
    expect(all.map((statement) => statement.Sid)).toStrictEqual(
      ['LearningCoachSkills', 'LearningRoleLessons', 'FlowMemoryReads', 'LearningLateReactions']);
  });

  it('writes no skill, lesson, scorecard or memory row (8.00.00, G155)', () => {
    const writes = learningWrites();
    // (the late reaction failures' create-only rows alone: a repository's memory is the writer's op `repo_memory`)
    expect(writes.map((statement) => statement.Sid)).toStrictEqual(['LearningLateReactions']);
    expect(JSON.stringify(writes)).not.toMatch(/#SKILL#|#AMEM#|#SCORE#/);
  });

  it('deletes nothing (8.00.00, G155)', () => {
    expect(all.flatMap(statementActions).filter((action) => action.includes('Delete'))).toStrictEqual([]);
  });

  it('recalls the repository\'s memory and a person\'s (8.00.00, G155)', () => {
    expect(RECALL_MEMORY_TAILS).toStrictEqual([REPOSITORY_MEMORY_TAIL, 'AMEM#PERSON#*']);
  });
});
