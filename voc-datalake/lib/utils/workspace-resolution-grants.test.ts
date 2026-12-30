/**
 * The two reads of a writer's workspace status check (lib/utils/workspace-resolution-grants.ts), pinned side by side:
 * `grantWorkspaceStatusRead` (the ingestors, the feedback processor, the aggregator, the webhooks, voc-retention) and
 * `grantWorkspaceRoleAndStatusReads` (the assistant's stream Lambda, since 7.25.00). One statement builder makes both:
 * they differ in their attribute list alone, and each list is the code's own projection.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { itemAt } from '../test-support/guards';
import { IamPolicySchema, policyStatementsUnder, statementActions, WORKSPACE_STATUS_READ_CONDITION } from '../test-support/iam-statements';
import { byCodeUnit } from './compare';
import { grantWorkspaceResolution, grantWorkspaceRoleAndStatusReads, grantWorkspaceStatusRead } from './workspace-resolution-grants';

const ConditionSchema = z.object({
  'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }),
  'ForAllValues:StringEquals': z.object({ 'dynamodb:Attributes': z.array(z.string()) }),
  StringEqualsIfExists: z.object({ 'dynamodb:Select': z.string() }),
  Null: z.object({ 'dynamodb:Attributes': z.string() }),
});

/** A voc-workspaces-shaped table (`pk`, `sk`) in `stack`. */
function workspacesTable(stack: cdk.Stack): dynamodb.Table {
  return new dynamodb.Table(stack, 'Workspaces', {
    partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
    sortKey: { name: 'sk', type: dynamodb.AttributeType.STRING },
  });
}

/** A Lambda role in `stack`, granted nothing yet. */
function lambdaRole(stack: cdk.Stack): iam.Role {
  return new iam.Role(stack, 'Role', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
}

/** Every statement the role's policy holds after `grant`, with its actions and its condition. */
function statementsAfter(grant: (role: iam.Role, table: dynamodb.Table) => void) {
  const stack = new cdk.Stack(new cdk.App(), 'Grants');
  const table = workspacesTable(stack);
  const role = lambdaRole(stack);
  grant(role, table);
  return Object.values(Template.fromStack(stack).findResources('AWS::IAM::Policy'))
    .flatMap((resource) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement)
    .map((statement) => ({ actions: statementActions(statement), condition: ConditionSchema.parse(statement.Condition) }));
}

/** The string list `name = [ ... ] as const` in a stream Lambda source (its projection of a voc-workspaces read). */
function streamList(file: string, name: string): string[] {
  const source = readFileSync(join(__dirname, '..', '..', 'lambda', 'stream', 'src', 'assistant', 'session', file), 'utf8');
  const listed = new RegExp(`${name} = \\[([^\\]]*)\\]`).exec(source)?.[1];
  if (listed === undefined) throw new Error(`${name} not found in ${file}`);
  return [...listed.matchAll(/'([^']+)'/g)].map((match) => match[1] ?? '');
}

describe('a writer\'s workspace status reads', () => {
  const status = statementsAfter((role, table) => grantWorkspaceStatusRead(role, table));
  let env: Record<string, string> = {};
  const roleAndStatus = statementsAfter((role, table) => { env = grantWorkspaceRoleAndStatusReads(table, role); });

  it('grantWorkspaceStatusRead: one GetItem of WS#* rows, pk, sk and status only, a projection required', () => {
    expect(status).toStrictEqual([{ actions: ['dynamodb:GetItem'], condition: WORKSPACE_STATUS_READ_CONDITION }]);
  });

  it('grantWorkspaceRoleAndStatusReads: the same statement with a member row\'s role besides, and the table\'s name', () => {
    expect(roleAndStatus).toStrictEqual([{ actions: ['dynamodb:GetItem'], condition: {
      ...WORKSPACE_STATUS_READ_CONDITION,
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'role', 'status'] },
    } }]);
    expect(Object.keys(env)).toStrictEqual(['WORKSPACES_TABLE']);
  });

  it('the two differ in their attribute lists alone, the status read\'s a part of the other\'s', () => {
    const one = itemAt(status, 0);
    const other = itemAt(roleAndStatus, 0);
    const withoutAttributes = ({ condition }: typeof one) => ({ ...condition, 'ForAllValues:StringEquals': {} });
    expect(withoutAttributes(one)).toStrictEqual(withoutAttributes(other));
    const wider = new Set(other.condition['ForAllValues:StringEquals']['dynamodb:Attributes']);
    expect(one.condition['ForAllValues:StringEquals']['dynamodb:Attributes'].every((name) => wider.has(name))).toBe(true);
  });

  it('each list is exactly what the stream Lambda projects (its status read, and its member row with it)', () => {
    const statusRead = streamList('workspace-status.ts', 'STATUS_READ_ATTRIBUTES');
    const memberRead = streamList('workspace-member.ts', 'MEMBER_ROW_ATTRIBUTES');
    expect(status[0]?.condition['ForAllValues:StringEquals']['dynamodb:Attributes']).toStrictEqual(statusRead);
    expect([...(roleAndStatus[0]?.condition['ForAllValues:StringEquals']['dynamodb:Attributes'] ?? [])].sort(byCodeUnit))
      .toStrictEqual([...new Set([...statusRead, ...memberRead])].sort(byCodeUnit));
  });
});

/** The Python tuple `name: Final = ( ... )` in lambda/shared/workspace.py (the resolver's projections). */
function resolverTuple(name: string): string[] {
  const source = readFileSync(join(__dirname, '..', '..', 'lambda', 'shared', 'workspace.py'), 'utf8');
  const listed = new RegExp(`${name}: Final = \\(([^)]*)\\)`).exec(source)?.[1];
  if (listed === undefined) throw new Error(`${name} not found in workspace.py`);
  return [...listed.matchAll(/'([^']+)'/g)].map((match) => match[1] ?? '');
}

describe('the stack\'s workspace-resolution policy (8.00.00 review)', () => {
  const stack = new cdk.Stack(new cdk.App(), 'Resolution');
  const table = workspacesTable(stack);
  grantWorkspaceResolution(table, lambdaRole(stack));
  const gets = policyStatementsUnder(Template.fromStack(stack), 'AWS::IAM::ManagedPolicy', 'WorkspaceResolutionPolicy')
    .filter((statement) => statementActions(statement).includes('dynamodb:GetItem'));
  const KeyedSchema = z.object({ 'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }) }).loose();
  const onPartition = (partition: string) => gets.filter((statement) =>
    KeyedSchema.parse(statement.Condition)['ForAllValues:StringLike']['dynamodb:LeadingKeys'].includes(partition));

  it('reads WS#* rows held to the resolver\'s projections, never a member\'s email or name', () => {
    const expected = [...new Set([...resolverTuple('MEMBER_READ_ATTRIBUTES'), ...resolverTuple('META_READ_ATTRIBUTES')])];
    expect(onPartition('WS#*').map((statement) => statement.Condition)).toStrictEqual([{
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': expected },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      Null: { 'dynamodb:Attributes': 'false' },
    }]);
  });

  it('reads an AUDIT#WS#* row whole (the audit read-back compares the row), on its own statement', () => {
    expect(onPartition('AUDIT#WS#*').map((statement) => statement.Condition)).toStrictEqual([
      { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['AUDIT#WS#*'] } },
    ]);
  });
});
