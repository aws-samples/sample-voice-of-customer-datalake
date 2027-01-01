/**
 * The retention worker's people fields policy (lib/stacks/retention-people-fields.ts), 7.498.00's statements: a decided
 * run's journal lines, plan mode's approver (8.00.00: its hidden plans, a workspace's plans by its registry and the cap
 * row's key, read for the inline policy's delete; G90 a plan's text; review retention-04 #2 a step's status and waiting
 * write read with it), a persona's copier. Each is pinned exactly here, on a stack of its own (the whole worker's
 * policies are processing-stack-retention.test.ts's): attribute-limited, the update asking for nothing back, and
 * nothing in the policy deletes or puts.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as iam from 'aws-cdk-lib/aws-iam';
import { describe, expect, it } from 'vitest';

import { pkSkTable } from '../test-support/api-stack-fixture';
import { itemAt } from '../test-support/guards';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { peopleFieldsPolicy } from './retention-people-fields';

const WS = `WS#ws_${'?'.repeat(26)}`;
const NO_RETURN = { StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] } };

/** The policy's statements, built on a stack of its own with tables named as the stacks name theirs. */
function statements(): IamStatement[] {
  const stack = new cdk.Stack(new cdk.App(), 'PeopleFields', { env: { account: '111111111111', region: 'us-east-1' } });
  const role = new iam.Role(stack, 'Role', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
  peopleFieldsPolicy(stack, role, pkSkTable(stack, 'Radar'), pkSkTable(stack, 'Agents'), pkSkTable(stack, 'Projects'));
  const [policy] = Object.values(Template.fromStack(stack).findResources('AWS::IAM::ManagedPolicy'));
  return IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement;
}

/** The Allow statements of `action` whose LeadingKeys are `partitions`, by their conditions. */
function conditionsOf(action: string, partitions: string[]): unknown[] {
  return statements().filter((statement) => (statement.Effect ?? 'Allow') === 'Allow'
    && statementActions(statement).includes(action)
    && JSON.stringify(statement.Condition).includes(JSON.stringify({ 'dynamodb:LeadingKeys': partitions })))
    .map((statement) => statement.Condition);
}

const keys = (partitions: string[]) => ({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } });
const attributes = (names: string[]) => ({ 'ForAllValues:StringEquals': { 'dynamodb:Attributes': names } });

describe('the people fields policy (7.498.00)', () => {
  it('reads a run journal\'s events for their keys, kind and line, and rewrites the line alone', () => {
    const journals = ['RUN#*', `${WS}#RUN#*`];
    expect(conditionsOf('dynamodb:Query', journals)).toStrictEqual([{ ...keys(journals),
      ...attributes(['pk', 'sk', 'kind', 'summary']), StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } }]);
    expect(conditionsOf('dynamodb:UpdateItem', journals)).toStrictEqual([{ ...keys(journals),
      ...attributes(['pk', 'sk', 'summary']), ...NO_RETURN }]);
  });

  it('lists the person\'s plans, hidden ones too, and takes the approver and hider off a plan', () => {
    expect(JSON.stringify(statements())).toContain('"dynamodb:LeadingKeys":["AGENTS","WORKFLOWS",'
      + `"${WS}#AGENTS","${WS}#WORKFLOWS","PLANS#*","PLANSHIDDEN#*"]`);
    expect(conditionsOf('dynamodb:UpdateItem', ['PLAN#*', `${WS}#PLAN#*`])).toStrictEqual([{ ...keys(['PLAN#*', `${WS}#PLAN#*`]),
      ...attributes(['pk', 'sk', 'approver_sub', 'approver_username', 'gsi1pk', 'hidden_by', 'error', 'goal',
        'outputs', 'plan_json', 'summary', 'title']), ...NO_RETURN }]);
  });

  it('reads a plan\'s rows for their keys and text alone, to take the erased address out of it (8.00.00, G90)', () => {
    expect(conditionsOf('dynamodb:Query', ['PLAN#*', `${WS}#PLAN#*`])).toStrictEqual([{ ...keys(['PLAN#*', `${WS}#PLAN#*`]),
      ...attributes(['pk', 'sk', 'error', 'goal', 'outputs', 'plan_json', 'summary', 'title', 'status',
        'pending_json']),
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } }]);
  });

  it('reads a workspace\'s plan registry for keys, a plan\'s META, and the cap row\'s key only (8.00.00)', () => {
    const registry = [`${WS}#AGENT_REGISTRY`];
    expect(conditionsOf('dynamodb:Query', registry)).toStrictEqual([{ ...keys(registry),
      ...attributes(['pk', 'sk']), StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } }]);
    expect(conditionsOf('dynamodb:GetItem', ['PLAN#*', `${WS}#PLAN#*`])).toStrictEqual([keys(['PLAN#*', `${WS}#PLAN#*`])]);
    expect(conditionsOf('dynamodb:GetItem', ['PLANCAP#*'])).toStrictEqual([{ ...keys(['PLANCAP#*']),
      ...attributes(['pk', 'sk']), Null: { 'dynamodb:Attributes': 'false' } }]);
  });

  it('neither deletes nor puts (the cap row\'s delete and a declined step\'s writes are the inline policy\'s)', () => {
    const writes = statements().filter((statement) => (statement.Effect ?? 'Allow') === 'Allow')
      .flatMap(statementActions).filter((action) => /Delete|Put|BatchWrite/.test(action));
    expect(writes).toStrictEqual([]);
  });

  it('removes a persona\'s copier on the deployment\'s and one workspace id\'s project partitions only', () => {
    const projects = ['PROJECT#*', `${WS}#PROJECT#*`];
    const onProjects = statements().filter((statement) => JSON.stringify(statement.Resource).includes('Projects'));
    expect(onProjects).toHaveLength(1);
    expect(statementActions(itemAt(onProjects, 0))).toStrictEqual(['dynamodb:UpdateItem']);
    expect(itemAt(onProjects, 0).Condition).toStrictEqual({ ...keys(projects),
      ...attributes(['pk', 'sk', 'copied_from']), ...NO_RETURN });
  });
});
