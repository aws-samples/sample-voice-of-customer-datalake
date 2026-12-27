/**
 * Plan mode infrastructure in VocProcessingStack (docs/assistant-plan-mode.md → "Runtime"):
 * voc-plan-step and the conductor's plan grants. What is pinned, and why:
 *   - voc-plan-step reaches data and writes ONLY through the domain API Lambdas, by unqualified
 *     name — exactly PLAN_STEP_DELEGATES — and holds no table write at all (aggregates GetItem +
 *     Query, feedback read for think steps); it runs S's real handler, bundled like the assistant;
 *   - its one Cognito action is AdminGetUser on the user pool (8.00.00: a think step's board search reads the
 *     approver's verified email at the call, never from the step's event);
 *   - the state machine (not the conductor) invokes voc-plan-step: the conductor never runs a write;
 *   - the conductor re-checks the approver in Cognito with exactly the two read actions it calls.
 */
import { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { claudeRoleGrantOf, missingModelGrants } from '../test-support/bedrock-grants';
import { itemAt } from '../test-support/guards';
import { roleStatements, type NormalizedStatement } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { byCodeUnit } from '../utils/compare';
import {
  ENGAGEMENT_API_FUNCTION_BASE_NAME, RADAR_API_FUNCTION_BASE_NAME, USERS_API_FUNCTION_BASE_NAME,
} from '../utils/function-names';
import { ALLOWED_MODEL_IDS } from '../utils/model-allowlist';
import { PLAN_STEP_DELEGATES } from './plan-step-lambda';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

/** The fields of one synthesized function these assertions read. */
const PlanFunctionFields = z.object({
  FunctionName: z.unknown(),
  Runtime: z.string(),
  Architectures: z.array(z.string()),
  Timeout: z.number(),
  MemorySize: z.number(),
  Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }),
});
type LambdaProps = z.infer<typeof PlanFunctionFields>;

function lambdaNamed(template: Template, baseName: string): LambdaProps {
  const found = Object.values(template.findResources('AWS::Lambda::Function'))
    .map((resource) => PlanFunctionFields.safeParse(z.object({ Properties: z.unknown() }).parse(resource).Properties).data)
    .filter((props): props is LambdaProps => props !== undefined
      && JSON.stringify(props.FunctionName).includes(`${baseName}-`));
  expect(found, baseName).toHaveLength(1);
  return itemAt(found, 0);
}

function policyOf(template: Template, rolePrefix: string): NormalizedStatement[] {
  return roleStatements(template, rolePrefix, { byIdPrefix: true });
}

function actions(statements: NormalizedStatement[], prefix: string): string[] {
  return [...new Set(statements.flatMap((s) => s.actions).filter((a) => a.startsWith(prefix)))].sort(byCodeUnit);
}

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

describe('voc-plan-step (VocProcessingStack)', () => {
  it('is an ARM64 Node.js 26 function sized like the assistant, with a 300 s timeout', () => {
    const fn = lambdaNamed(template, 'voc-plan-step');
    expect([fn.Runtime, fn.Architectures]).toStrictEqual(['nodejs26.x', ['arm64']]);
    expect([fn.Timeout, fn.MemorySize]).toStrictEqual([300, 1024]);
  });

  it('names every delegate API and the aggregates table in its environment', () => {
    const variables = Object.keys(lambdaNamed(template, 'voc-plan-step').Environment.Variables);
    expect(variables).toStrictEqual(expect.arrayContaining([...Object.keys(PLAN_STEP_DELEGATES), 'AGGREGATES_TABLE', 'FEEDBACK_TABLE']));
  });

  it('has eleven delegates: the assistant\'s eight without the Users API, + integrations + feedback edit, + Radar and engagement for think steps\' reads', () => {
    expect(Object.keys(PLAN_STEP_DELEGATES)).toHaveLength(11);
    expect(Object.keys(PLAN_STEP_DELEGATES)).toStrictEqual(expect.arrayContaining([
      'INTEGRATIONS_FUNCTION', 'FEEDBACK_EDIT_FUNCTION', 'RADAR_FUNCTION', 'ENGAGEMENT_FUNCTION']));
    expect(Object.keys(PLAN_STEP_DELEGATES)).not.toContain('USERS_FUNCTION');
    expect(Object.keys(PLAN_STEP_DELEGATES)).not.toContain('MANUAL_IMPORT_FUNCTION');
  });

  const planStepInvokes = () => policyOf(template, 'AgentRuntimePlanStepRole')
    .filter((s) => s.actions.includes('lambda:InvokeFunction'));

  it('invokes the Radar and engagement APIs by their exact names, in the one invoke statement (8.00.00)', () => {
    const invoke = planStepInvokes();
    const resources = invoke.map((s) => s.resource).join(' ');
    expect(resources).toContain(`:function:${RADAR_API_FUNCTION_BASE_NAME}-`);
    expect(resources).toContain(`:function:${ENGAGEMENT_API_FUNCTION_BASE_NAME}-`);
    for (const statement of invoke) expect(statement.actions).toStrictEqual(['lambda:InvokeFunction']);
  });

  it('names the Radar and engagement APIs to the plan step by their exact names (8.00.00)', () => {
    const variables = lambdaNamed(template, 'voc-plan-step').Environment.Variables;
    expect(JSON.stringify(variables.RADAR_FUNCTION)).toContain(`${RADAR_API_FUNCTION_BASE_NAME}-`);
    expect(JSON.stringify(variables.ENGAGEMENT_FUNCTION)).toContain(`${ENGAGEMENT_API_FUNCTION_BASE_NAME}-`);
  });

  it('can neither name nor invoke the Users API', () => {
    const variables = Object.keys(lambdaNamed(template, 'voc-plan-step').Environment.Variables);
    const invoke = policyOf(template, 'AgentRuntimePlanStepRole').filter((s) => s.actions.includes('lambda:InvokeFunction'));
    expect(variables).not.toContain('USERS_FUNCTION');
    expect(invoke.map((s) => s.resource).join(' ')).not.toContain(`:function:${USERS_API_FUNCTION_BASE_NAME}-`);
  });

  it('invokes exactly the delegate APIs, by unqualified name', () => {
    const invoke = policyOf(template, 'AgentRuntimePlanStepRole').filter((s) => s.actions.includes('lambda:InvokeFunction'));
    const named = Object.values(PLAN_STEP_DELEGATES).filter((base) => invoke.some((s) => s.resource.includes(`:function:${base}-`)));
    expect(named).toStrictEqual(Object.values(PLAN_STEP_DELEGATES));
    expect(invoke.map((s) => s.resource).join(' ')).not.toContain(':*');
  });

  it('holds only table reads: aggregates GetItem + Query and the feedback table read', () => {
    const dynamo = policyOf(template, 'AgentRuntimePlanStepRole').filter((s) => s.actions.some((a) => a.startsWith('dynamodb:')));
    const writes = dynamo.flatMap((s) => s.actions).filter((a) => /Put|Update|Delete|Write/.test(a));
    expect(writes).toStrictEqual([]);
    expect(actions(dynamo, 'dynamodb:')).toStrictEqual(expect.arrayContaining(['dynamodb:GetItem', 'dynamodb:Query']));
  });

  /** The rows the move's reads name (lib/utils/workspace-resolution-grants.ts: the freeze row, the mark, the guard). */
  const MOVE_PARTITIONS = ['MIGRATION#freeze', 'MIGRATION#mark', 'SLUG#default'];
  /** Every statement of the plan-step role's inline policies: its action, resource and condition. */
  const planStepStatements = () => Object.entries(template.findResources('AWS::IAM::Policy'))
    .filter(([id]) => id.startsWith('AgentRuntimePlanStepRole'))
    .flatMap(([, resource]) => z.object({ Properties: z.object({ PolicyDocument: z.object({
      Statement: z.array(z.object({ Action: z.unknown(), Resource: z.unknown(), Condition: z.unknown().optional() })),
    }) }) }).parse(resource).Properties.PolicyDocument.Statement);
  /** The plan-step role's statements on the workspaces table, split by whether they read the slug. */
  const workspaceStatements = (slug: boolean) => planStepStatements()
    .filter((statement) => JSON.stringify(statement.Resource).includes('Workspaces'))
    // The move's reads (slice D: the freeze row, the mark, the guard) are pinned on their own, below.
    .filter((statement) => !MOVE_PARTITIONS.some((partition) => JSON.stringify(statement.Condition ?? {}).includes(partition)))
    // A statement with no Condition (a whole-table grant) reads as no slug read, so the role-and-status case fails at
    // its own assertion on it, not here.
    .filter((statement) => JSON.stringify(statement.Condition ?? {}).includes('"slug"') === slug);
  const heldTo = (attributes: string[]) => ({
    Action: 'dynamodb:GetItem',
    Resource: expect.anything(),
    Condition: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': attributes },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      Null: { 'dynamodb:Attributes': 'false' },
    },
  });

  it('checks a think step\'s workspace membership with one GetItem held to the role and status keys (B slice 1)', () => {
    // search_feedback and get_source_run read a workspace's rows only for a member, checked at the step's start
    // (lambda/stream/src/assistant/tools/read-scope.ts); the grant is grantWorkspaceRoleAndStatusReads, the chat's.
    const raw = workspaceStatements(false);
    expect(raw).toStrictEqual([heldTo(['pk', 'sk', 'role', 'status'])]);
    expect(JSON.stringify(raw[0]?.Resource)).not.toContain('/index/');
    expect(Object.keys(lambdaNamed(template, 'voc-plan-step').Environment.Variables)).toContain('WORKSPACES_TABLE');
  });

  it("never reads a workspace's slug (8.00.00: no workspace shares the deployment's data)", () => {
    expect(workspaceStatements(true)).toStrictEqual([]);
  });

  it('never reads the move into default: no freeze row, mark or guard (nothing in a step reads the move)', () => {
    const policies = planStepStatements();
    expect(MOVE_PARTITIONS.flatMap((partition) => policies.filter((statement) =>
      JSON.stringify(statement.Condition ?? {}).includes(partition)))).toStrictEqual([]);
  });

  it("reads the approver's account with exactly AdminGetUser on the user pool, for think steps' board search (8.00.00)", () => {
    const cognito = policyOf(template, 'AgentRuntimePlanStepRole').filter((s) => s.actions.some((a) => a.startsWith('cognito-idp:')));
    expect(actions(cognito, 'cognito-idp:')).toStrictEqual(['cognito-idp:AdminGetUser']);
    expect(cognito.map((s) => s.resource).join(' ')).toContain('UserPool');
    // Serialized: a wildcard resource reads `"*"`.
    expect(cognito.map((s) => s.resource).join(' ')).not.toContain('"*"');
    expect(Object.keys(lambdaNamed(template, 'voc-plan-step').Environment.Variables)).toContain('USER_POOL_ID');
  });

  it('invokes Bedrock on the allowlisted models only', () => {
    // Through the stack's shared Claude policies (lib/utils/claude-model-grant.ts), the streaming variant.
    expect(policyOf(template, 'AgentRuntimePlanStepRole').filter((s) => s.actions.some((a) => a.startsWith('bedrock:')))).toStrictEqual([]);
    const grant = claudeRoleGrantOf('Processing', template.toJSON(), 'AgentRuntimePlanStepRole');
    expect(missingModelGrants([grant], ALLOWED_MODEL_IDS, 'global')).toStrictEqual([]);
    expect(grant.statements.flatMap((s) => s.resources).filter((arn) => arn.includes('*'))).toStrictEqual([]);
    expect([...new Set(grant.statements.flatMap((s) => s.actions))].sort(byCodeUnit))
      .toStrictEqual(['bedrock:InvokeModel', 'bedrock:InvokeModelWithResponseStream']);
  });

  it('is invoked by the state machine, never by the conductor', () => {
    const machine = policyOf(template, 'AgentRuntimeAgentRunStateMachineRole')
      .filter((s) => s.actions.includes('lambda:InvokeFunction')).map((s) => s.resource).join(' ');
    const conductor = policyOf(template, 'AgentRuntimeAgentConductorRole')
      .filter((s) => s.actions.includes('lambda:InvokeFunction')).map((s) => s.resource).join(' ');
    expect(machine).toContain('AgentRuntimePlanStep');
    expect(conductor).not.toContain('PlanStep');
  });
});

describe('the conductor for plans (VocProcessingStack)', () => {
  it('re-checks the approver with exactly AdminGetUser + AdminListGroupsForUser on the user pool', () => {
    const cognito = policyOf(template, 'AgentRuntimeAgentConductorRole').filter((s) => s.actions.some((a) => a.startsWith('cognito-idp:')));
    expect(actions(cognito, 'cognito-idp:')).toStrictEqual(['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser']);
    expect(cognito.map((s) => s.resource).join(' ')).toContain('UserPool');
  });

  it('gets the user pool id and the jobs table in its environment', () => {
    const variables = lambdaNamed(template, 'voc-agent-conductor').Environment.Variables;
    expect(Object.keys(variables)).toStrictEqual(expect.arrayContaining(['USER_POOL_ID', 'JOBS_TABLE']));
  });
});
