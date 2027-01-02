/**
 * Infrastructure for Company context, Memory and Autonomous agents
 * (docs/memory.md, docs/autonomous-agents.md, docs/company-context.md).
 *
 * What is pinned, and why:
 *   - EXACT DynamoDB action sets per new role. "Never delete" is the product
 *     rule (forget = tombstone + archive; agents archive; runs are an audit
 *     trail), so an absent DeleteItem is asserted rather than assumed.
 *   - The conductor/persona panel reach project data ONLY through the Projects
 *     API (invoke by unqualified name), never the projects table.
 *   - The voc-agent-run contract the conductor handler implements: Decide's
 *     four result keys, the Choice values, the panel Map's concurrency, 24 h.
 *   - Every new route is Cognito-authenticated (the whole-template invariant in
 *     api-stack.test.ts covers the rest of the API; this names the new ones).
 *   - Each new policy stays under 70% of the inline IAM quota.
 */
import * as fs from 'fs';
import * as path from 'path';

import * as cdk from 'aws-cdk-lib';
import { Match, Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { VocApiStack } from './api-stack';
import { VocCoreStack } from './core-stack';
import { apiStackDependencyProps, indexedTableFactory } from '../test-support/api-stack-fixture';
import {
  allowedActions, MIGRATION_FREEZE_READ_CONDITION, MIGRATION_MARK_READ_CONDITION, roleStatements, statementActions,
  type NormalizedStatement,
} from '../test-support/iam-statements';
import { scheduledRunRecordCondition } from '../test-support/scheduled-run-statements';
import type { ScheduledJob } from '../utils/scheduled-run-grant';
import { stateMachineDefinition, synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { applyAppAspects } from '../utils/app-aspects';
import { EMBEDDING_MODEL_ID } from '../utils/model-allowlist';
import { byCodeUnit } from '../utils/compare';
import { itemAt } from '../test-support/guards';
import { EncryptedTableShape } from '../test-support/core-stack-fixture';
import { sourceStringConstant } from '../test-support/cross-language-invariants';
import { CONVERSATIONS_BY_KIND_INDEX } from './memory-workers';
import { CONVERSATIONS_BY_SCOPE_KIND_INDEX } from './adoption-rollup-worker';
import { WORKSPACE_DESIGN_PREFIX, WORKSPACE_MEMORY_IMPORTS_PREFIX } from './core-buckets';
import { SYNTH_TIMEOUT_MS, committedFeatureFlags } from '../test-support/synth-app';
import { corePolicyStatementsOf, rememberCoreStack } from '../test-support/core-held-policies';
import { rolePermissionsOf } from '../test-support/api-stack-template';

const ENV = { account: '111111111111', region: 'us-east-1' };

/** IAM inline-policy quota and the warn fraction api-stack.test.ts uses. */
const INLINE_POLICY_LIMIT = 10_240;
const WARN_FRACTION = 0.7;

/**
 * A physical name as text. Names are `uniqueName()` results — an Fn::Join of
 * the base name and the account/region tokens — so the base name is matched
 * inside the serialized value rather than as a string prefix.
 */
function physicalName(value: unknown): string {
  return JSON.stringify(value);
}

function logicalIdStartingWith(template: Template, type: string, prefix: string): string {
  const ids = Object.keys(template.findResources(type)).filter((id) => id.startsWith(prefix));
  expect(ids, `expected exactly one ${type} ${prefix}*`).toHaveLength(1);
  return itemAt(ids, 0);
}

/** The deletes a role of the manifest holds, each in a statement of its own, its key condition pinned elsewhere: the
 *  brief worker's citation index rows on voc-aggregates (W7b, `BRIEFCITE_PARTITIONS`, briefing-worker.test.ts; a
 *  brief row is never deleted) and (8.00.00) the agents API's on voc-agents (lib/customer-data-deletes.test.ts).
 *  Every other role holds no delete. */
const PINNED_DELETES: Readonly<Record<string, ReadonlyArray<[string[], boolean]>>> = {
  BriefingWorkerBriefingRole: [[['dynamodb:DeleteItem'], true]],
  // (8.00.00, G118) A workspace's archived agent or workflow deleted for good, one workspace id's partitions only
  // (lib/stacks/api-agents-delete.ts).
  AgentsLambdaRole: [[['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem'], false]],
};

function statementsOfRole(template: Template, rolePrefix: string): NormalizedStatement[] {
  return roleStatements(template, logicalIdStartingWith(template, 'AWS::IAM::Role', rolePrefix));
}

/** An API role's statements with those of its VocCoreStack policies (8.00.00, core-held-policies.ts). A table's ARN is
 *  local there (`{"Fn::GetAtt":["Projects…","Arn"]}`) and an import in the API template (`…FnGetAttProjects…Arn…`):
 *  the local form is read as `FnGetAtt<id><attribute>`, so one table filter matches both. */
function apiRoleGrants(template: Template, rolePrefix: string): NormalizedStatement[] {
  const asImported = (resource: unknown) => JSON.stringify(resource)
    .replace(/\{"Fn::GetAtt":\["(\w+)","(\w+)"\]\}/g, '"FnGetAtt$1$2"');
  const core = corePolicyStatementsOf(template, rolePrefix).map((statement) => ({
    effect: statement.Effect ?? 'Allow', actions: statementActions(statement), resource: asImported(statement.Resource),
  }));
  return [...statementsOfRole(template, rolePrefix), ...core];
}

const FunctionSchema = z.object({
  Properties: z.object({
    Handler: z.string(),
    Timeout: z.number(),
    Environment: z.object({ Variables: z.record(z.string(), z.unknown()) }),
  }),
});

function functionProps(template: Template, prefix: string) {
  const id = logicalIdStartingWith(template, 'AWS::Lambda::Function', prefix);
  return FunctionSchema.parse(template.findResources('AWS::Lambda::Function')[id]).Properties;
}

function allActions(statements: NormalizedStatement[]): string[] {
  return statements.filter((s) => s.effect === 'Allow').flatMap((s) => s.actions);
}

/** The S3 resources of the role `rolePrefix*`'s statements, serialized. */
function s3Resources(template: Template, rolePrefix: string): string {
  return statementsOfRole(template, rolePrefix).filter((st) => st.actions.some((a) => a.startsWith('s3:')))
    .map((st) => st.resource).join(' ');
}

/** `lambda:InvokeFunction` resources, serialized. */
function invokeResources(statements: NormalizedStatement[]): string {
  return statements.filter((s) => s.actions.includes('lambda:InvokeFunction')).map((s) => s.resource).join(' ');
}

const PolicySchema = z.object({ Properties: z.object({ PolicyDocument: z.unknown(), Roles: z.array(z.unknown()) }) });

/** Serialized size of the inline policy attached to the role `rolePrefix*`. */
function policyChars(template: Template, rolePrefix: string): number {
  const roleId = logicalIdStartingWith(template, 'AWS::IAM::Role', rolePrefix);
  const policies = Object.values(template.findResources('AWS::IAM::Policy'))
    .map((resource) => PolicySchema.parse(resource).Properties)
    .filter((policy) => JSON.stringify(policy.Roles).includes(`"${roleId}"`));
  expect(policies).toHaveLength(1);
  return JSON.stringify(itemAt(policies, 0).PolicyDocument).length;
}

// ─────────────────────────────────────────────────────────────────────────────
// Processing: memory workers + agent runtime
// ─────────────────────────────────────────────────────────────────────────────

/** One synth for both processing suites (each whole-stack synth is the slow part). */
let processingTemplate: Template | undefined;
function processing(): Template {
  processingTemplate ??= synthProcessingTemplate({ withIndexes: true });
  return processingTemplate;
}

describe('memory workers (VocProcessingStack)', () => {
  let template: Template;
  beforeAll(() => { template = processing(); }, SYNTH_TIMEOUT_MS);

  it('runs each worker from the memory tree with a path-style handler', () => {
    expect(functionProps(template, 'MemoryWorkersMemoryExtractor').Handler).toBe('memory/extractor/handler.lambda_handler');
    expect(functionProps(template, 'MemoryWorkersMemoryScanner').Handler).toBe('memory/scanner/handler.lambda_handler');
    expect(functionProps(template, 'MemoryWorkersMemoryRetention').Handler).toBe('memory/retention/handler.lambda_handler');
  });

  it('gives the memory-extract queue a DLQ, KMS and a visibility timeout ≥ 6× the extractor timeout', () => {
    const queueId = logicalIdStartingWith(template, 'AWS::SQS::Queue', 'MemoryWorkersMemoryExtractQueue');
    const queue = z.object({ Properties: z.object({
      QueueName: z.unknown(),
      VisibilityTimeout: z.number(),
      KmsMasterKeyId: z.unknown(),
      RedrivePolicy: z.object({ maxReceiveCount: z.number() }),
    }) }).parse(template.findResources('AWS::SQS::Queue')[queueId]).Properties;
    expect(physicalName(queue.QueueName)).toContain('voc-memory-extract-');
    expect(queue.KmsMasterKeyId).toBeDefined();
    expect(queue.RedrivePolicy.maxReceiveCount).toBe(3);
    expect(queue.VisibilityTimeout).toBeGreaterThanOrEqual(6 * functionProps(template, 'MemoryWorkersMemoryExtractor').Timeout);
  });

  it('schedules the scanner every 15 minutes and retention once a day', () => {
    const schedules = Object.values(template.findResources('AWS::Events::Rule'))
      .map((rule) => z.object({ Properties: z.object({ Name: z.unknown(), ScheduleExpression: z.string() }) }).safeParse(rule).data?.Properties)
      .filter((p) => p !== undefined);
    const byName = (stem: string) => schedules.find((p) => physicalName(p.Name).includes(stem))?.ScheduleExpression;
    expect(byName('voc-memory-scanner-schedule')).toBe('rate(15 minutes)');
    expect(byName('voc-memory-retention-schedule')).toBe('cron(15 3 * * ? *)');
  });


  it('extractor: imports read-only, Titan V2 granted', () => {
    const s = statementsOfRole(template, 'MemoryWorkersMemoryExtractorRole');
    const s3 = s.filter((st) => st.actions.some((a) => a.startsWith('s3:')));
    expect(s3.map((st) => st.resource).join(' ')).toContain('/memory-imports/*');
    expect(s3.flatMap((st) => st.actions).filter((a) => /^s3:(Put|Delete)/.test(a))).toStrictEqual([]);
    expect(s.map((st) => st.resource).join(' ')).toContain(`foundation-model/${EMBEDDING_MODEL_ID}`);
  });

  it("extractor: reads a workspace's imported pages under ws/{one id}/memory-imports/ only", () => {
    const resources = s3Resources(template, 'MemoryWorkersMemoryExtractorRole');
    expect(resources).toContain(`/${WORKSPACE_MEMORY_IMPORTS_PREFIX}*`);
    expect(resources).not.toContain('/ws/*');
  });

  it.each([
    ['extractor', 'MemoryWorkersMemoryExtractor', [['dynamodb:GetItem']]],
    // ... and the scanner the migration's freeze row and the cut-over's mark (pinned below).
    ['scanner', 'MemoryWorkersMemoryScanner', [['dynamodb:GetItem'], ['dynamodb:GetItem'], ['dynamodb:GetItem']]],
  ])("%s: reads voc-workspaces' WS# rows only (GetItem): a workspace still active, its member's role", (_name, fn, actions) => {
    const onWorkspaces = statementsOfRole(template, `${fn}Role`)
      .filter((statement) => statement.resource.includes('Workspaces'));
    expect(onWorkspaces.map((statement) => statement.actions)).toStrictEqual(actions);
    template.hasResourceProperties('AWS::IAM::Policy', Match.objectLike({
      PolicyDocument: { Statement: Match.arrayWith([Match.objectLike({
        Action: 'dynamodb:GetItem',
        Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] } },
      })]) },
    }));
    const env = functionProps(template, fn).Environment.Variables;
    expect(JSON.stringify(env.WORKSPACES_TABLE)).toContain('Workspaces');
  });

  it('extractor: re-queues the next chunk of a long import on the memory-extract queue only', () => {
    const queueId = logicalIdStartingWith(template, 'AWS::SQS::Queue', 'MemoryWorkersMemoryExtractQueue');
    const sends = statementsOfRole(template, 'MemoryWorkersMemoryExtractorRole').filter((st) => st.actions.includes('sqs:SendMessage'));
    expect(sends).toHaveLength(1);
    expect(itemAt(sends, 0).resource).toContain(queueId);
    expect(itemAt(sends, 0).resource).not.toContain('DLQ');
    const env = functionProps(template, 'MemoryWorkersMemoryExtractor').Environment.Variables;
    expect(JSON.stringify(env.MEMORY_EXTRACT_QUEUE_URL)).toContain(queueId);
  });

  it('scanner: cursor rows, send to the queue, no model', () => {
    const s = statementsOfRole(template, 'MemoryWorkersMemoryScannerRole');
    expect(allActions(s)).toContain('sqs:SendMessage');
    expect(allActions(s).some((a) => a.startsWith('bedrock:'))).toBe(false);
  });

  it('scanner: Query the conversations kind index, never Scan, never the base table (tenet 7)', () => {
    const s = statementsOfRole(template, 'MemoryWorkersMemoryScannerRole');
    expect(allActions(s)).not.toContain('dynamodb:Scan');
    const queries = s.filter((st) => st.actions.includes('dynamodb:Query')).map((st) => st.resource);
    expect(queries).toHaveLength(1);
    expect(itemAt(queries, 0)).toMatch(new RegExp(`FnGetAttConversations.*/index/${CONVERSATIONS_BY_KIND_INDEX}`));
  });

  it('names the index the Python mirror and the core stack name', () => {
    expect(CONVERSATIONS_BY_KIND_INDEX)
      .toBe(sourceStringConstant('CONVERSATIONS_BY_KIND_INDEX', 'lambda', 'shared', 'indexes.py'));
  });

  it('retention: archives in place on voc-memory only', () => {
    const s = statementsOfRole(template, 'MemoryWorkersMemoryRetentionRole');
    expect(allActions(s).filter((a) => a.startsWith('dynamodb:'))).toStrictEqual(
      expect.not.arrayContaining(['dynamodb:DeleteItem', 'dynamodb:BatchWriteItem']),
    );
  });

  it("retention: reads voc-workspaces' WORKSPACES listing only, to sweep each workspace", () => {
    const onWorkspaces = statementsOfRole(template, 'MemoryWorkersMemoryRetentionRole')
      .filter((statement) => statement.resource.includes('Workspaces'));
    // ... and the migration's freeze row and the cut-over's mark (GetItem, pinned below).
    expect(onWorkspaces.map((statement) => statement.actions)).toStrictEqual([['dynamodb:Query'], ['dynamodb:GetItem'],
      ['dynamodb:GetItem']]);
    template.hasResourceProperties('AWS::IAM::Policy', Match.objectLike({
      PolicyDocument: { Statement: Match.arrayWith([Match.objectLike({
        Action: 'dynamodb:Query',
        Condition: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['WORKSPACES'] } },
      })]) },
    }));
  });

  /** The role's statements naming a MIGRATION# key: exactly one GetItem of the freeze row, its keys only, one of the
   *  cut-over's mark, its keys and `migrated_to` (7.581.00: the job leaves the deployment's branch once moved), and
   *  the put of its scheduled run's row in voc-aggregates (3h-M1 item 6, shared/scheduled_runs.py). */
  function expectFreezeReadOnly(rolePrefix: string, job: ScheduledJob): void {
    const roleId = logicalIdStartingWith(template, 'AWS::IAM::Role', rolePrefix);
    const freezeReads = Object.values(template.findResources('AWS::IAM::Policy'))
      .map((resource) => z.object({ Properties: z.object({
        Roles: z.array(z.object({ Ref: z.string() })),
        PolicyDocument: z.object({ Statement: z.array(z.object({ Action: z.unknown(), Condition: z.unknown().optional() })) }),
      }) }).parse(resource).Properties)
      .filter((policy) => policy.Roles.some((role) => role.Ref === roleId))
      .flatMap((policy) => policy.PolicyDocument.Statement)
      .filter((statement) => JSON.stringify(statement.Condition ?? {}).includes('MIGRATION#'));
    expect(freezeReads).toStrictEqual([
      { Action: 'dynamodb:GetItem', Condition: MIGRATION_FREEZE_READ_CONDITION },
      { Action: 'dynamodb:GetItem', Condition: MIGRATION_MARK_READ_CONDITION },
      { Action: 'dynamodb:PutItem', Condition: scheduledRunRecordCondition(job) },
    ]);
    // ... and the function names the table it reads it from.
    const env = functionProps(template, rolePrefix.replace(/Role$/, '')).Environment.Variables;
    expect(JSON.stringify(env.WORKSPACES_TABLE)).toContain('Workspaces');
  }

  // One test per role, each with its own title.
  it("scanner: reads the migration's freeze row, its keys only (3h-M3s-3)", () => {
    expectFreezeReadOnly('MemoryWorkersMemoryScannerRole', 'memory_scanner');
  });

  it("retention: reads the migration's freeze row, its keys only (3h-M3s-3)", () => {
    expectFreezeReadOnly('MemoryWorkersMemoryRetentionRole', 'memory_retention');
  });

  it("the agents' heartbeat (3h-M3s-5): reads the migration's freeze row, its keys only (3h-M3s-3)", () => {
    expectFreezeReadOnly('AgentRuntimeAgentHeartbeatRole', 'agent_heartbeat');
  });

  it('names its schedules as the migration\'s dry run counts their deployment skips', () => {
    // scripts/workspaces/migration_quiet.py SCHEDULE_SKIPS (LOCKSTEP): each rule's exact id and its suffix.
    const ids = Object.keys(template.findResources('AWS::Events::Rule'))
      .filter((id) => id.startsWith('MemoryWorkers') || id.startsWith('AgentRuntime'));
    const named = /^(MemoryWorkersMemory(?:Scanner|Retention)Schedule|AgentRuntimeAgentHeartbeatSchedule)[0-9A-F]{8}$/;
    expect(ids.map((id) => named.exec(id)?.[1] ?? id).sort(byCodeUnit)).toStrictEqual([
      'AgentRuntimeAgentHeartbeatSchedule', 'MemoryWorkersMemoryRetentionSchedule', 'MemoryWorkersMemoryScannerSchedule',
    ]);
  });
});

describe('agent runtime (VocProcessingStack)', () => {
  let template: Template;
  let definition: string;
  beforeAll(() => {
    template = processing();
    definition = stateMachineDefinition(template, 'AgentRuntimeAgentRunStateMachine');
  });

  it('runs each worker from the agents tree with a path-style handler', () => {
    expect(functionProps(template, 'AgentRuntimeAgentConductor').Handler).toBe('agents/conductor/handler.lambda_handler');
    expect(functionProps(template, 'AgentRuntimeAgentNodes').Handler).toBe('agents/nodes/handler.lambda_handler');
    expect(functionProps(template, 'AgentRuntimeAgentPersonaPanel').Handler).toBe('agents/persona_panel/handler.lambda_handler');
    expect(functionProps(template, 'AgentRuntimeAgentHeartbeat').Handler).toBe('agents/heartbeat/handler.lambda_handler');
  });

  it('names voc-agent-run and caps a run at 24 hours', () => {
    const id = logicalIdStartingWith(template, 'AWS::StepFunctions::StateMachine', 'AgentRuntimeAgentRunStateMachine');
    const machine = z.object({ Properties: z.object({
      StateMachineName: z.unknown(),
      LoggingConfiguration: z.object({ IncludeExecutionData: z.boolean(), Level: z.string() }),
    }) }).parse(template.findResources('AWS::StepFunctions::StateMachine')[id]).Properties;
    expect(physicalName(machine.StateMachineName)).toContain('voc-agent-run-');
    expect(definition.replace(/\s/g, '')).toContain('"TimeoutSeconds":86400');
    // Every transition logged, never a payload (documents and reviews).
    expect(machine.LoggingConfiguration).toStrictEqual({ IncludeExecutionData: false, Level: 'ALL' });
  });

  it('is the runtime\'s own rendered definition, with every placeholder substituted', () => {
    const asl = fs.readFileSync(path.join(__dirname, '../../lambda/agents/state_machine.asl.json'), 'utf8');
    for (const action of ['init', 'advance', 'fail', 'start', 'poll']) {
      expect(asl).toContain(`"action": "${action}"`);
    }
    const machines = template.findResources('AWS::StepFunctions::StateMachine');
    const id = logicalIdStartingWith(template, 'AWS::StepFunctions::StateMachine', 'AgentRuntimeAgentRunStateMachine');
    const substitutions = z.object({ Properties: z.object({ DefinitionSubstitutions: z.record(z.string(), z.unknown()) }) })
      .parse(machines[id]).Properties.DefinitionSubstitutions;
    expect(Object.keys(substitutions).sort(byCodeUnit)).toStrictEqual(
      ['ConductorFunctionArn', 'NodesFunctionArn', 'PersonaPanelFunctionArn', 'PlanStepFunctionArn']);
    expect(JSON.stringify(substitutions.NodesFunctionArn)).toContain('AgentRuntimeAgentNodes');
  });


  it('conductor: invokes the Projects API by unqualified name, not the memory API', () => {
    const invokes = invokeResources(statementsOfRole(template, 'AgentRuntimeAgentConductorRole'));
    expect(invokes).toContain(':function:voc-projects-api-');
    expect(invokes).not.toContain('voc-memory-api');
    expect(invokes).not.toContain(':*');
  });

  it('conductor: feeds the memory-extract queue and never drives Step Functions', () => {
    const s = statementsOfRole(template, 'AgentRuntimeAgentConductorRole');
    expect(allActions(s)).toContain('sqs:SendMessage');
    expect(allActions(s).some((a) => a.startsWith('states:'))).toBe(false);
    expect(functionProps(template, 'AgentRuntimeAgentConductor').Environment.Variables).toHaveProperty('MEMORY_EXTRACT_QUEUE_URL');
  });


  it('nodes: invokes the reviews, projects and memory API Lambdas, named in its environment', () => {
    const invokes = invokeResources(statementsOfRole(template, 'AgentRuntimeAgentNodesRole'));
    for (const api of ['voc-projects-api', 'voc-metrics-api', 'voc-memory-api']) {
      expect(invokes).toContain(`:function:${api}-`);
    }
    expect(invokes).not.toContain(':*');
    const env = functionProps(template, 'AgentRuntimeAgentNodes').Environment.Variables;
    for (const key of ['PROJECTS_FUNCTION', 'METRICS_FUNCTION', 'MEMORY_FUNCTION', 'RAW_DATA_BUCKET']) {
      expect(env).toHaveProperty(key);
    }
  });


  it('persona panel: invokes the Projects API only', () => {
    const s = statementsOfRole(template, 'AgentRuntimeAgentPersonaPanelRole');
    expect(invokeResources(s)).toContain(':function:voc-projects-api-');
    expect(invokeResources(s)).not.toContain('voc-memory-api');
  });

  it('heartbeat: evaluates triggers and starts voc-agent-run, every 15 minutes', () => {
    const s = statementsOfRole(template, 'AgentRuntimeAgentHeartbeatRole');
    expect(allActions(s)).toContain('states:StartExecution');
    expect(Object.keys(functionProps(template, 'AgentRuntimeAgentHeartbeat').Environment.Variables)).toContain('AGENT_RUN_STATE_MACHINE_ARN');
  });

  it('grants no DeleteItem to any new worker role', () => {
    for (const prefix of ['MemoryWorkersMemory', 'AgentRuntimeAgent']) {
      const roleIds = Object.keys(template.findResources('AWS::IAM::Role')).filter((id) => id.startsWith(prefix));
      for (const roleId of roleIds) {
        expect(allActions(roleStatements(template, roleId)), roleId).not.toContain('dynamodb:DeleteItem');
      }
    }
  });

  it('lets the nodes, the persona panel and the conductor read a workspace\'s prototypes beside the deployment\'s (W1)', () => {
    // (7.617.00: a workspace's run judges its own prototype, under `ws/{one id}/prototypes/*`; never another prefix.
    // 8.00.00: the conductor's AI judge reads the prototype under review at a gate.)
    for (const role of ['AgentRuntimeAgentNodesRole', 'AgentRuntimeAgentPersonaPanelRole', 'AgentRuntimeAgentConductorRole']) {
      const resources = s3Resources(template, role);
      expect(resources, role).toContain(`/ws/ws_${'?'.repeat(26)}/prototypes/*`);
      expect(resources, role).toContain('/prototypes/*');
      expect(resources, role).not.toMatch(/\/ws\/\*/);
    }
  });

  it('keeps every new role policy under 70% of the inline IAM quota', () => {
    for (const prefix of [
      'MemoryWorkersMemoryExtractorRole', 'MemoryWorkersMemoryScannerRole', 'MemoryWorkersMemoryRetentionRole',
      'AgentRuntimeAgentConductorRole', 'AgentRuntimeAgentNodesRole', 'AgentRuntimeAgentPersonaPanelRole', 'AgentRuntimeAgentHeartbeatRole',
    ]) {
      expect(policyChars(template, prefix), prefix).toBeLessThan(INLINE_POLICY_LIMIT * WARN_FRACTION);
    }
  });
});

// ─────────────────────────────────────────────────────────────────────────────
// Api: memory + agents APIs, settings additions, stream delegation, routes
// ─────────────────────────────────────────────────────────────────────────────

function synthApi(): Template {
  const app = new cdk.App({ context: { ...committedFeatureFlags(), 'aws:cdk:bundling-stacks': [], skipFrontendBuildCheck: true } });
  const deps = new cdk.Stack(app, 'TestDeps', { env: ENV });
  const table = indexedTableFactory(deps);
  const dependencies = apiStackDependencyProps(deps, ENV, table);
  const stack = new VocApiStack(app, 'TestApiStack', {
    env: ENV,
    ...dependencies,
    brandName: 'TestBrand',
    enabledSources: [],
  });
  applyAppAspects(app, { auditRowTables: dependencies }); // the rewrites bin/voc-datalake.ts applies
  const template = Template.fromStack(stack);
  rememberCoreStack(template, deps); // the roles' VocCoreStack policies (core-held-policies.ts)
  return template;
}

/** One API synth shared by the API suite and the grants manifest suite. */
let apiTemplate: Template | undefined;
function api(): Template {
  apiTemplate ??= synthApi();
  return apiTemplate;
}

const MethodSchema = z.object({
  Properties: z.object({ HttpMethod: z.string(), AuthorizationType: z.string().optional(), ResourceId: z.unknown() }),
});
const ResourceSchema = z.object({ Properties: z.object({ PathPart: z.string(), ParentId: z.unknown() }) });

/** `METHOD /full/path` → AuthorizationType, for every method in the API. */
function routeAuthorization(template: Template): Map<string, string> {
  const resources = template.findResources('AWS::ApiGateway::Resource');
  const pathOf = (ref: unknown): string => {
    const id = z.object({ Ref: z.string() }).safeParse(ref).data?.Ref;
    const resource = id === undefined ? undefined : resources[id];
    if (!resource) return '';
    const parsed = ResourceSchema.parse(resource).Properties;
    return `${pathOf(parsed.ParentId)}/${parsed.PathPart}`;
  };
  const routes = new Map<string, string>();
  for (const method of Object.values(template.findResources('AWS::ApiGateway::Method'))) {
    const p = MethodSchema.parse(method).Properties;
    routes.set(`${p.HttpMethod} ${pathOf(p.ResourceId)}`, p.AuthorizationType ?? 'NONE');
  }
  return routes;
}

describe('memory + agents APIs (VocApiStack)', () => {
  let template: Template;
  beforeAll(() => { template = api(); }, SYNTH_TIMEOUT_MS);

  it('serves /memory, /agents and /workflows — collection and proxy — all behind Cognito', () => {
    const routes = routeAuthorization(template);
    const expected = ['/memory', '/agents', '/workflows'].flatMap((root) => [
      `GET ${root}`, `POST ${root}`, `ANY ${root}/{proxy+}`,
    ]);
    for (const route of expected) {
      expect(routes.get(route), route).toBe('COGNITO_USER_POOLS');
    }
    const fresh = [...routes.entries()].filter(([route]) => /^\S+ \/(memory|agents|workflows)(\/|$)/.test(route) && !route.startsWith('OPTIONS'));
    expect(fresh.filter(([, auth]) => auth !== 'COGNITO_USER_POOLS')).toStrictEqual([]);
  });

  it('memory API: feeds the memory-extract queue', () => {
    const s = statementsOfRole(template, 'MemoryLambdaRole');
    expect(allActions(s)).toContain('sqs:SendMessage');
  });

  it('memory API: imports put/get without delete, Titan V2, its own handler', () => {
    const s = statementsOfRole(template, 'MemoryLambdaRole');
    expect(allActions(s).filter((a) => a.startsWith('s3:Delete'))).toStrictEqual([]);
    expect(s.map((st) => st.resource).join(' ')).toContain('/memory-imports/*');
    expect(s.map((st) => st.resource).join(' ')).toContain(`foundation-model/${EMBEDDING_MODEL_ID}`);
    expect(functionProps(template, 'MemoryApi').Handler).toBe('memory_handler.lambda_handler');
  });

  it("memory API: a workspace's imports under ws/{one id}/memory-imports/ only", () => {
    const resources = s3Resources(template, 'MemoryLambdaRole');
    expect(resources).toContain(`/${WORKSPACE_MEMORY_IMPORTS_PREFIX}*`);
    expect(resources).not.toContain('/ws/*');
  });

  it('agents API: starts + stops voc-agent-run', () => {
    const s = statementsOfRole(template, 'AgentsLambdaRole');
    expect(allActions(s)).toStrictEqual(expect.arrayContaining(['states:StartExecution', 'states:StopExecution', 'states:DescribeExecution']));
    expect(functionProps(template, 'AgentsApi').Handler).toBe('agents_handler.lambda_handler');
  });

  it('agents API: stops executions of voc-agent-run only', () => {
    const stop = statementsOfRole(template, 'AgentsLambdaRole').filter((st) => st.actions.includes('states:StopExecution'));
    expect(stop).toHaveLength(1);
    expect(itemAt(stop, 0).resource).toContain(':execution:');
    expect(itemAt(stop, 0).resource).toContain('FnGetAttAgentRun');
  });

  it('settings API: reads/writes the deployment\'s design-tool tokens\' SecureString alone, no secret (8.00.00)', () => {
    // (8.00.00: the grant is in the role's customer-managed policy in VocCoreStack, api-data-lambdas.ts)
    const s = rolePermissionsOf(template, 'SettingsLambdaRole');
    const tokens = s.filter((st) => st.resource.includes('parameter/voc/design/integrations'));
    expect(tokens.flatMap((st) => st.actions).sort(byCodeUnit)).toStrictEqual(['ssm:GetParameter', 'ssm:PutParameter']);
    expect(s.filter((st) => st.resource.includes('design-integrations'))).toStrictEqual([]);
  });

  it('settings API: writes company-context/* without delete, and is told both names', () => {
    const s = statementsOfRole(template, 'SettingsLambdaRole');
    const companyContext = s.filter((st) => st.resource.includes('/company-context/*'));
    expect(companyContext.flatMap((st) => st.actions)).toStrictEqual(expect.arrayContaining(['s3:PutObject']));
    expect(companyContext.flatMap((st) => st.actions).filter((a) => a.startsWith('s3:Delete'))).toStrictEqual([]);
    expect(Object.keys(functionProps(template, 'SettingsApi').Environment.Variables)).toStrictEqual(
      expect.arrayContaining(['DESIGN_INTEGRATIONS_PARAMETER', 'DEPLOYMENT_PARAMETER_KEY_ARN', 'RAW_DATA_BUCKET']),
    );
  });

  it('settings API: its one S3 delete is the logo preview keys, every version (5.47.00 archive, 6.00.00 versions)', () => {
    const deletes = statementsOfRole(template, 'SettingsLambdaRole')
      .filter((st) => st.actions.some((a) => a.startsWith('s3:Delete')));
    expect(deletes.map((st) => st.actions)).toStrictEqual([
      ['s3:DeleteObject', 's3:DeleteObjectVersion', 's3:ListBucketVersions'],
    ]);
    expect(itemAt(deletes, 0).resource).toContain('"/company-context/design/logo_preview_*"');
    expect(itemAt(deletes, 0).resource).toContain('"/company-context/design/icons_*"');
  });

  it("settings API: a workspace's archive deletes its own previews and icons only, each in one workspace (part 2b)", () => {
    const [deletes] = statementsOfRole(template, 'SettingsLambdaRole')
      .filter((st) => st.actions.some((a) => a.startsWith('s3:Delete')));
    const workspaceDesign = `/${WORKSPACE_DESIGN_PREFIX}`;
    expect(deletes?.resource).toContain(`"${workspaceDesign}logo_preview_*"`);
    expect(deletes?.resource).toContain(`"${workspaceDesign}icons_*"`);
    expect(deletes?.resource).not.toContain(`"${workspaceDesign}*"`);
    expect(deletes?.resource).not.toContain('"/ws/*');
  });

  it('hands the stream assistant the memory and agents function names', () => {
    const vars = functionProps(template, 'ChatStreamApi').Environment.Variables;
    expect(vars).toHaveProperty('MEMORY_FUNCTION');
    expect(vars).toHaveProperty('AGENTS_FUNCTION');
  });

  it('keeps the new API role policies under 70% of the inline IAM quota', () => {
    for (const prefix of ['MemoryLambdaRole', 'AgentsLambdaRole', 'SettingsLambdaRole']) {
      expect(policyChars(template, prefix), prefix).toBeLessThan(INLINE_POLICY_LIMIT * WARN_FRACTION);
    }
  });
});

// ─────────────────────────────────────────────────────────────────────────────
// DynamoDB grants: the stack equals memory-agents-dynamodb-grants.json, which
// the backend suite enforces on every moto call (lambda/shared/test/strict_iam.py)
// ─────────────────────────────────────────────────────────────────────────────

const GrantsManifestSchema = z.object({
  tables: z.record(z.string(), z.string()),
  roles: z.record(z.string(), z.object({
    stack: z.enum(['processing', 'api']),
    entry: z.string(),
    grants: z.record(z.string(), z.array(z.string())),
  })),
});
const grantsManifest = GrantsManifestSchema.parse(JSON.parse(
  fs.readFileSync(path.join(__dirname, 'memory-agents-dynamodb-grants.json'), 'utf8'),
));

/** Each memory/agents role's own actions on voc-workspaces (the statements on the role; a managed policy's are not
 *  counted): GetItem for a workspace's status or member row and for the migration's freeze row (the memory scanner
 *  and retention, 3h-M3s-3; the brief dispatch, 3h-M3s-4; the agents' heartbeat, 3h-M3s-5); retention's
 *  Query of the WORKSPACES listing. */
const WORKSPACES_ACTIONS: Record<string, string[]> = {
  MemoryWorkersMemoryExtractorRole: ['dynamodb:GetItem'],
  MemoryWorkersMemoryScannerRole: ['dynamodb:GetItem'],
  MemoryWorkersMemoryRetentionRole: ['dynamodb:GetItem', 'dynamodb:Query'],
  AgentRuntimeAgentConductorRole: ['dynamodb:GetItem'],
  // (8.00.00, G118) and PutItem of a workspace's agent or workflow delete record (AUDIT#WS#* only).
  AgentsLambdaRole: ['dynamodb:GetItem', 'dynamodb:PutItem'],
  // The brief dispatch's freeze read (3h-M3s-4); a workspace's brief (3h-S10): its reader's membership and the
  // platform's listing of the active workspaces.
  BriefingWorkerBriefingRole: ['dynamodb:GetItem', 'dynamodb:Query'],
  // The agents' heartbeat's freeze read (3h-M3s-5).
  AgentRuntimeAgentHeartbeatRole: ['dynamodb:GetItem'],
};

describe('memory + agents DynamoDB grants (memory-agents-dynamodb-grants.json)', () => {
  const roles = Object.entries(grantsManifest.roles);
  const tables = Object.keys(grantsManifest.tables);

  it('names every memory/agents Lambda role, each with an entry module that exists', () => {
    expect(roles.map(([role]) => role).sort(byCodeUnit)).toStrictEqual([
      'AgentRuntimeAgentConductorRole', 'AgentRuntimeAgentHeartbeatRole', 'AgentRuntimeAgentNodesRole',
      'AgentRuntimeAgentPersonaPanelRole', 'AgentsLambdaRole', 'BriefingWorkerBriefingRole', 'MemoryLambdaRole',
      'MemoryWorkersMemoryExtractorRole', 'MemoryWorkersMemoryRetentionRole', 'MemoryWorkersMemoryScannerRole',
    ]);
    for (const [role, spec] of roles) {
      expect(fs.existsSync(path.join(__dirname, '../../lambda', spec.entry)), role).toBe(true);
    }
  });

  it.each(roles)('%s holds exactly the manifest actions on each table', (role, spec) => {
    // (an API role with its VocCoreStack policies: the agents API's PRD check is there, 8.00.00)
    const s = spec.stack === 'api' ? apiRoleGrants(api(), role) : statementsOfRole(processing(), role);
    for (const table of tables) {
      expect(allowedActions(s, 'dynamodb:', `FnGetAtt${table}`), `${role} on ${table}`)
        .toStrictEqual([...(spec.grants[table] ?? [])].sort(byCodeUnit));
    }
    // voc-workspaces' actions on the role itself, pinned here (not in the manifest: its readers' reads go through
    // the stack's workspace-resolution policy too, which strict_iam.py cannot see per role).
    expect(allowedActions(s, 'dynamodb:', 'Workspaces'), `${role} on Workspaces`)
      .toStrictEqual(WORKSPACES_ACTIONS[role] ?? []);
    // Nothing on a table the manifest does not name, and never a delete but the pinned ones (PINNED_DELETES). The
    // engineering agents' own table (on by default; the Agents API's skills, cards and repositories rows there) is
    // pinned by its own suites (api-engineering-reads.test.ts and its neighbours), not by this manifest.
    const granted = new Set([...Object.values(spec.grants).flat(), ...(WORKSPACES_ACTIONS[role] ?? [])]);
    const offEngineering = s.filter((statement) => !/Engineering[0-9A-F]{8}Arn/.test(statement.resource));
    expect(allActions(offEngineering).filter((a) => a.startsWith('dynamodb:') && !granted.has(a))).toStrictEqual([]);
    const deletes = s.filter((st) => st.effect === 'Allow' && st.actions.includes('dynamodb:DeleteItem'))
      .map((st) => [st.actions, /Aggregates/.test(st.resource)]);
    expect(deletes, `${role} deletes`).toStrictEqual(PINNED_DELETES[role] ?? []);
  });

  it('gives both session-cursor readers the BatchGetItem store.get_cursors sends', () => {
    for (const role of ['MemoryWorkersMemoryScannerRole', 'MemoryWorkersMemoryExtractorRole']) {
      expect(allowedActions(statementsOfRole(processing(), role), 'dynamodb:', 'FnGetAttMemory'), role)
        .toContain('dynamodb:BatchGetItem');
    }
  });
});

// ─────────────────────────────────────────────────────────────────────────────
// Core: tables + secret
// ─────────────────────────────────────────────────────────────────────────────

describe('memory + agents storage (VocCoreStack)', () => {
  let template: Template;
  beforeAll(() => {
    // -c protectData=false: these cases pin the unprotected (demo) teardown shape.
    const app = new cdk.App({ context: { 'aws:cdk:bundling-stacks': [], protectData: false } });
    const stack = new VocCoreStack(app, 'TestCore', { env: ENV });
    applyAppAspects(app, { auditRowTables: stack }); // the rewrites bin/voc-datalake.ts applies
    template = Template.fromStack(stack);
  }, SYNTH_TIMEOUT_MS);

  const TableSchema = z.object({
    DeletionPolicy: z.string(),
    Properties: z.object({
      TableName: z.unknown(),
      ...EncryptedTableShape,
      GlobalSecondaryIndexes: z.array(z.object({ IndexName: z.string() })),
    }),
  });
  const table = (prefix: string) => TableSchema.parse(
    template.findResources('AWS::DynamoDB::Table')[logicalIdStartingWith(template, 'AWS::DynamoDB::Table', prefix)],
  );

  it.each([
    ['MemoryTable', 'voc-memory-', 'gsi1-by-memory-status'],
    ['AgentsTable', 'voc-agents-', 'gsi1-by-agents-listing'],
  ])('%s is deleted with the stack, under its name, with its gsi1', (prefix, name, index) => {
    const t = table(prefix);
    expect(t.DeletionPolicy).toBe('Delete');
    expect(physicalName(t.Properties.TableName)).toContain(name);
    expect(t.Properties.GlobalSecondaryIndexes.map((i) => i.IndexName)).toStrictEqual([index]);
  });

  it('indexes voc-conversations by kind + updated_at (keys both writers store; slim projection) and (8.00.00, decision #4) by scope_kind + updated_at, keys only', () => {
    const indexes = z.object({ Properties: z.object({ GlobalSecondaryIndexes: z.array(z.unknown()) }) }).parse(
      template.findResources('AWS::DynamoDB::Table')[logicalIdStartingWith(template, 'AWS::DynamoDB::Table', 'ConversationsTable')],
    ).Properties.GlobalSecondaryIndexes;
    expect(indexes).toStrictEqual([{
      IndexName: CONVERSATIONS_BY_KIND_INDEX,
      KeySchema: [{ AttributeName: 'kind', KeyType: 'HASH' }, { AttributeName: 'updated_at', KeyType: 'RANGE' }],
      Projection: { ProjectionType: 'INCLUDE', NonKeyAttributes: ['message_count'] },
    }, {
      IndexName: CONVERSATIONS_BY_SCOPE_KIND_INDEX,
      KeySchema: [{ AttributeName: 'scope_kind', KeyType: 'HASH' }, { AttributeName: 'updated_at', KeyType: 'RANGE' }],
      Projection: { ProjectionType: 'KEYS_ONLY' },
    }]);
  });

  it.each(['MemoryTable', 'AgentsTable'])('%s is on-demand, KMS-encrypted, with PITR', (prefix) => {
    const t = table(prefix);
    expect(t.Properties.BillingMode).toBe('PAY_PER_REQUEST');
    expect(t.Properties.PointInTimeRecoverySpecification.PointInTimeRecoveryEnabled).toBe(true);
    expect(t.Properties.SSESpecification).toStrictEqual({ SSEEnabled: true, SSEType: 'KMS', KMSMasterKeyId: expect.anything() });
  });

  it('keeps the retired voc/design-integrations secret one release, KMS-encrypted, with the data\'s removal policy', () => {
    // (8.00.00: the tokens are an SSM SecureString; the secret stays only for the deployed VocApiStack's import.)
    const secrets = Object.values(template.findResources('AWS::SecretsManager::Secret'))
      .map((s) => z.object({ DeletionPolicy: z.string().optional(), Properties: z.object({ Name: z.unknown(), KmsKeyId: z.unknown() }) }).parse(s))
      .filter((s) => physicalName(s.Properties.Name).includes('voc/design-integrations-'));
    expect(secrets).toHaveLength(1);
    expect(itemAt(secrets, 0).DeletionPolicy).toBe('Delete');
    expect(itemAt(secrets, 0).Properties.KmsKeyId).toBeDefined();
  });
});
