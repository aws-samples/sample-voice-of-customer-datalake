/**
 * The optional daily token cap per workspace (8.00.00, G34; lib/utils/workspace-token-cap.ts): off, nothing in the
 * template; on, the env and one exact policy on every Lambda whose role holds the Claude grant, and on nothing else;
 * the value checked at synth.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { grantClaudeModels, grantClaudeModelsToFunction } from './claude-model-grant';
import {
  applyWorkspaceTokenCap, TOKEN_DAY_ATTRIBUTES, WORKSPACE_DAILY_TOKENS_ENV, WORKSPACE_TOKENS_TABLE_ENV,
  workspaceDailyTokens,
} from './workspace-token-cap';

const ONE_WORKSPACE = `ws_${'?'.repeat(26)}`;

function fn(stack: cdk.Stack, id: string): lambda.Function {
  return new lambda.Function(stack, id, {
    runtime: lambda.Runtime.PYTHON_3_12, handler: 'index.handler', code: lambda.Code.fromInline('def handler(e, c): pass'),
  });
}

/** A stack with a model caller, a Lambda that calls no model and a non-Lambda role granted the models. */
function synth(context: Record<string, unknown>): Template {
  const app = new cdk.App({ context });
  const stack = new cdk.Stack(app, 'Cap', { env: { account: '111111111111', region: 'us-east-1' } });
  const table = new dynamodb.Table(stack, 'Aggregates', {
    partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
    sortKey: { name: 'sk', type: dynamodb.AttributeType.STRING },
    encryption: dynamodb.TableEncryption.CUSTOMER_MANAGED, encryptionKey: new kms.Key(stack, 'Key'),
  });
  grantClaudeModelsToFunction(fn(stack, 'Caller'), 'invoke');
  fn(stack, 'NoModel');
  grantClaudeModelsToFunction(fn(stack, 'Other'), 'invoke');
  // An AgentCore runtime's role (the voice relay's kind): granted the models, but no Lambda's.
  grantClaudeModels(new iam.Role(stack, 'RuntimeRole', { assumedBy: new iam.ServicePrincipal('bedrock-agentcore.amazonaws.com') }), 'invoke');
  applyWorkspaceTokenCap(app, table);
  return Template.fromStack(stack);
}

const FunctionSchema = z.object({ Properties: z.object({
  Role: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) }),
  Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }).optional(),
}) });
const RoleSchema = z.object({ Properties: z.object({ ManagedPolicyArns: z.array(z.unknown()).optional() }) });
const PolicySchema = z.object({ Properties: z.object({
  Roles: z.array(z.unknown()).optional(),
  PolicyDocument: z.object({ Statement: z.array(z.object({
    Sid: z.string().optional(), Action: z.unknown(), Condition: z.unknown().optional(),
  })) }),
}) });

function envOf(template: Template, id: string): Record<string, unknown> {
  const [resource] = Object.entries(template.findResources('AWS::Lambda::Function')).filter(([key]) => key.startsWith(id));
  return FunctionSchema.parse(resource?.[1]).Properties.Environment?.Variables ?? {};
}

function capPolicies(template: Template): [string, z.infer<typeof PolicySchema>][] {
  return Object.entries(template.findResources('AWS::IAM::ManagedPolicy'))
    .filter(([id]) => id.startsWith('WorkspaceTokenCapPolicy')).map(([id, resource]) => [id, PolicySchema.parse(resource)]);
}

/** The roles whose `ManagedPolicyArns` name the policy `policyId`. */
function rolesAttaching(template: Template, policyId: string): string[] {
  return Object.entries(template.findResources('AWS::IAM::Role'))
    .filter(([, role]) => JSON.stringify(RoleSchema.parse(role).Properties.ManagedPolicyArns ?? []).includes(`"${policyId}"`))
    .map(([id]) => id);
}

describe('the daily token cap per workspace (G34)', () => {
  it('without the flag adds no env, no policy and no grant', () => {
    const template = synth({});
    expect([capPolicies(template), envOf(template, 'Caller')[WORKSPACE_DAILY_TOKENS_ENV]]).toStrictEqual([[], undefined]);
  });

  const capped: { template?: Template } = {};
  /** The synth with the flag, made once for the tests below. */
  const withCap = (): Template => {
    capped.template ??= synth({ workspaceDailyTokens: '2000000' });
    return capped.template;
  };
  /** The one cap policy of the synth with the flag, as `[logical id, resource]`. */
  const capPolicy = () => {
    const [entry] = capPolicies(withCap());
    return entry ?? ['', undefined];
  };

  it('with it, the env on every model caller only, never a Lambda without a model', () => {
    const template = withCap();
    expect([envOf(template, 'Caller')[WORKSPACE_DAILY_TOKENS_ENV], envOf(template, 'Other')[WORKSPACE_DAILY_TOKENS_ENV],
      envOf(template, 'NoModel')[WORKSPACE_DAILY_TOKENS_ENV]]).toStrictEqual(['2000000', '2000000', undefined]);
    expect(envOf(template, 'Caller')[WORKSPACE_TOKENS_TABLE_ENV]).toStrictEqual({ Ref: expect.stringMatching(/^Aggregates/) });
  });

  it('with it, one policy, attached by its ARN to the model callers\' roles only, never a runtime\'s', () => {
    const [, ...others] = capPolicies(withCap());
    expect(others).toStrictEqual([]);
    const [policyId, policy] = capPolicy();
    // Attached by its ARN on each role (a role of another stack imports it), never through the policy's own Roles.
    expect(policy?.Properties.Roles).toBeUndefined();
    const roles = rolesAttaching(withCap(), policyId);
    expect([roles.length, roles.every((id) => /^(Caller|Other)ServiceRole/.test(id))]).toStrictEqual([2, true]);
  });

  it('with it, the policy reads and counts one workspace id\'s TOKENS rows exactly, never another row', () => {
    const [, policy] = capPolicy();
    expect(policy?.Properties.PolicyDocument.Statement).toStrictEqual([
      expect.objectContaining({
        Sid: 'WorkspaceDailyTokens', Action: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
        Condition: {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#${ONE_WORKSPACE}#TOKENS`] },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': [...TOKEN_DAY_ATTRIBUTES] },
          StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
          Null: { 'dynamodb:LeadingKeys': 'false' },
        },
      }),
      expect.objectContaining({
        Sid: 'WorkspaceDailyTokensKey', Action: ['kms:Decrypt', 'kms:GenerateDataKey'],
        Condition: { StringEquals: { 'kms:ViaService': 'dynamodb.us-east-1.amazonaws.com' } },
      }),
    ]);
    // Never the deployment's rows nor an audit row: only one workspace id's TOKENS partitions.
    expect(JSON.stringify(policy)).not.toMatch(/AUDIT#|"WS#\*|dynamodb:(PutItem|DeleteItem|Query|Scan|BatchWriteItem)/);
  });

  it.each([['an empty value', ''], ['false', 'false'], ['false (a boolean)', false]])('reads %s as off', (_case, value) => {
    const app = new cdk.App({ context: { workspaceDailyTokens: value } });
    expect(workspaceDailyTokens(app)).toBeUndefined();
  });

  it.each([['below the floor', '999'], ['a word', 'lots'], ['a fraction', 1500.5], ['above the ceiling', '1000000000001']])(
    'refuses %s at synth', (_case, value) => {
      const app = new cdk.App({ context: { workspaceDailyTokens: value } });
      expect(() => workspaceDailyTokens(app)).toThrow(/takes a whole number of tokens a workspace may use a UTC day/);
    });

  it('takes a number from cdk.json as a number', () => {
    expect(workspaceDailyTokens(new cdk.App({ context: { workspaceDailyTokens: 5_000_000 } }))).toBe(5_000_000);
  });

  it('refuses the flag when the app\'s aspects are not given voc-aggregates', () => {
    const app = new cdk.App({ context: { workspaceDailyTokens: '5000' } });
    expect(() => applyWorkspaceTokenCap(app, undefined)).toThrow(/need voc-aggregates/);
  });
});
