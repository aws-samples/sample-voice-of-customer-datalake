/**
 * voc-workspace-delete (lib/stacks/workspace-delete-worker.ts, VocProcessingStack; docs/multi-workspace.md "Export
 * and delete"): its function settings and every statement of its role, pinned.
 */
import { readdirSync, readFileSync } from 'node:fs';
import { join, relative } from 'node:path';

import * as cdk from 'aws-cdk-lib';
import type { Template } from 'aws-cdk-lib/assertions';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import {
  IamPolicySchema, dynamodbStatementsOn, isAttachedToRole, roleStatements, statementActions,
} from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { expectSelfInvokeOnly, findWorkerFunction, workerSettings } from '../test-support/worker-function';
import { byCodeUnit } from '../utils/compare';
import {
  AGENTS_ON_PARTITIONS, MCP_TOKEN_ATTRIBUTES, MCP_TOKEN_PARTITIONS, PLAN_PARTITIONS, PLAN_SLOT_PARTITIONS,
  REQUIRED_DELETE_SWEEPS, WORKSPACE_DELETE_GRANTS, deleteGrants, requireDeleteSweeps,
} from '../utils/workspace-delete-grants';
import { WORKSPACE_HARD_DELETE_CONTEXT, workspaceHardDeleteEnabled } from '../utils/workspace-hard-delete';
import { MIGRATION_LOCK_PARTITION } from '../utils/migration-lock-grant';
import { PROCESSOR_DROP_COUNT_ATTRIBUTES, PROCESSOR_HOLD_ATTRIBUTES } from './processing-roles';
import {
  engineeringAgentPartitionsOf, engineeringObjectsOf, engineeringPartitionsOf,
} from './workspace-delete-engineering';
import {
  AGENT_PARTITIONS, CONTROL_ROW_DELETES, CONVERSATION_PARTITIONS, DELETE_AUDIT_PARTITION, DELETE_JOB_PARTITION,
  MEMORY_PARTITIONS, PROJECT_CLAIM_PARTITIONS, PARTICIPANT_PARTITIONS,
  PARTICIPANT_TOKEN_PARTITIONS, PROJECTS_TABLE_PARTITIONS, REVIEW_LINK_REGISTRY, REVIEW_LINK_ROUTE_PARTITIONS,
  REVIEW_LINK_ROWS,
  TOMBSTONE_PARTITIONS, VOICE_SESSION_PARTITIONS,
  WORKSPACE_DELETE_MAX_EVENT_AGE_MINUTES, WORKSPACE_DELETE_RESERVED_CONCURRENCY,
} from './workspace-delete-worker';

let template: Template;
afterAll(cleanupAssemblyDirs);
beforeAll(() => {
  // The job with -c workspaceHardDelete=true: its grants are pinned here, without the engineering agents (their
  // grants, every workspace's since 8.00.00, are pinned below with them on).
  template = synthProcessingTemplate({ withIndexes: true,
    context: { [WORKSPACE_HARD_DELETE_CONTEXT]: true, engineeringAgents: false } });
}, SYNTH_TIMEOUT_MS);

const LIB = join(__dirname, '..');
const ROOT = join(LIB, '..');
/** Every non-test TypeScript file of the app: bin/ and lib/ (lib/test-support is the harness, not the app). */
function appSources(): { path: string; source: string }[] {
  const files: string[] = [];
  const walk = (dir: string): void => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const path = join(dir, entry.name);
      if (entry.isDirectory()) walk(path);
      else if (/\.ts$/.test(entry.name) && !/\.(test|d)\.ts$/.test(entry.name)) files.push(path);
    }
  };
  walk(join(ROOT, 'bin'));
  walk(LIB);
  return files.map((path) => ({ path: relative(ROOT, path), source: readFileSync(path, 'utf8') }));
}

/** Every context key the app reads: `tryGetContext('key')`, or of a module constant naming the key. */
function contextKeysRead(): string[] {
  const keys = new Set<string>();
  for (const { source } of appSources()) {
    for (const [, literal, name] of source.matchAll(/tryGetContext\(\s*(?:['"]([^'"]+)['"]|([A-Z][A-Z0-9_]*))/g)) {
      if (literal !== undefined) keys.add(literal);
      const constant = name === undefined ? undefined
        : new RegExp(`const ${name}\\s*(?::[^=]+)?=\\s*['"]([^'"]+)['"]`).exec(source)?.[1];
      if (constant !== undefined) keys.add(constant);
    }
  }
  return [...keys].sort(byCodeUnit);
}

describe('the hard delete is built by default; only -c workspaceHardDelete=false leaves it out', () => {
  const cdkJson = z.object({ context: z.record(z.string(), z.unknown()) }).parse(
    JSON.parse(readFileSync(join(ROOT, 'cdk.json'), 'utf8'))).context;
  const enabledWith = (context: Record<string, unknown>) =>
    workspaceHardDeleteEnabled(new cdk.Stack(new cdk.App({ context }), 'Probe'));

  const keys = contextKeysRead();
  const everyKeyOff = Object.fromEntries([...keys, ...Object.keys(cdkJson)].map((key) => [key, false]));
  const allButTheFlag = Object.fromEntries(Object.entries(everyKeyOff)
    .filter(([key]) => key !== WORKSPACE_HARD_DELETE_CONTEXT));

  it('finds the context keys the app reads, the flag among them, and cdk.json does not set it', () => {
    expect(keys).toContain(WORKSPACE_HARD_DELETE_CONTEXT);
    expect(keys.length).toBeGreaterThan(10);
    expect(cdkJson).not.toHaveProperty(WORKSPACE_HARD_DELETE_CONTEXT);
  });

  it('the flag alone leaves it out; no flag, or every other key and cdk.json value set to false, builds it', () => {
    expect(enabledWith({})).toBe(true);
    expect(enabledWith(everyKeyOff)).toBe(false);
    expect(enabledWith(allButTheFlag)).toBe(true);
    expect(enabledWith({ ...cdkJson, ...allButTheFlag })).toBe(true);
  });

  it('a value other than true or false fails the synth', () => {
    expect(() => enabledWith({ [WORKSPACE_HARD_DELETE_CONTEXT]: 'yes' })).toThrow(/workspaceHardDelete/);
  });

  it('the job and the delete routes are built only behind that one check', () => {
    const sources = appSources();
    const builders = sources.filter(({ source }) => /createWorkspaceDeleteWorker\(this/.test(source));
    expect(builders.map(({ path }) => path)).toStrictEqual(['lib/stacks/processing-stack-consolidated.ts']);
    expect(builders[0]?.source).toMatch(/if \(workspaceHardDeleteEnabled\(this\)\) \{[\s\S]{0,800}?createWorkspaceDeleteWorker\(this/);
    expect(sources.find(({ path }) => path === 'lib/stacks/api-workspace-delete.ts')?.source)
      .toMatch(/const enabled = workspaceHardDeleteEnabled\(ctx\.stack\)/);
  });
});

/** The feedback processor's writes on voc-workspaces, and its WORKSPACE_HARD_DELETE. */
function processorDropCount(on: Template): { env: unknown; statements: unknown[] } {
  const processor = findWorkerFunction(on, 'voc-feedback-processor-');
  const statements = Object.values(on.findResources('AWS::IAM::Policy'))
    .map((resource) => IamPolicySchema.parse(resource).Properties)
    .filter((properties) => isAttachedToRole(properties, processor.Role['Fn::GetAtt'][0]))
    .flatMap((properties) => properties.PolicyDocument.Statement)
    .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow' && JSON.stringify(statement.Resource).includes('Workspaces')
      && [...statementActions(statement)].some((action) => /PutItem|UpdateItem|DeleteItem|BatchWriteItem/.test(action)))
    .map((statement) => ({ actions: [...statementActions(statement)].sort(byCodeUnit), condition: statement.Condition }));
  return { env: processor.Environment.Variables.WORKSPACE_HARD_DELETE, statements };
}

describe('with -c workspaceHardDelete=false', () => {
  const OFF = { [WORKSPACE_HARD_DELETE_CONTEXT]: false };
  it('builds no delete job, no role and no grant at all', () => {
    const off = JSON.stringify(synthProcessingTemplate({ withIndexes: true, context: OFF }).toJSON());
    expect([off.includes('voc-workspace-delete'), off.includes('WorkspaceDeleteWorker')]).toStrictEqual([false, false]);
  }, SYNTH_TIMEOUT_MS);

  it('gives the feedback processor no drop count: no flag in its environment, no write on voc-workspaces', () => {
    expect(processorDropCount(synthProcessingTemplate({ withIndexes: true, context: OFF }))).toStrictEqual({
      env: undefined, statements: [] });
  }, SYNTH_TIMEOUT_MS);
});

describe('-c workspaceHardDelete=true (owner decision, 7.40.00)', () => {
  it('synthesizes the whole app with the delete job', () => {
    const synthed = synthApp({ workspaceHardDelete: true });
    const templates = synthed.stackNames.map((name) => JSON.stringify(synthed.template(name)));
    expect(templates.some((body) => body.includes('voc-workspace-delete'))).toBe(true);
  }, SYNTH_TIMEOUT_MS);
});

describe('the feedback processor with the hard delete built', () => {
  it('adds its drops to the workspace\'s counter alone: UpdateItem of `dropped` on WS#{one id}, nothing returned, no job row', () => {
    expect(PROCESSOR_DROP_COUNT_ATTRIBUTES).toStrictEqual(['dropped', 'pk', 'sk']);
    // (8.00.00, G107) and holds a message while the delete can be cancelled: the held row's three attributes alone.
    expect(PROCESSOR_HOLD_ATTRIBUTES).toStrictEqual(['held_at', 'held_body', 'held_sent', 'pk', 'sk']);
    expect(processorDropCount(template)).toStrictEqual({ env: 'true', statements: [{
      actions: ['dynamodb:UpdateItem'],
      condition: { ...keys([`WS#${ONE}`]),
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['dropped', 'pk', 'sk'] },
        StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' } } }, {
      actions: ['dynamodb:UpdateItem'],
      condition: { ...keys([`WS#${ONE}`]),
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['held_at', 'held_body', 'held_sent', 'pk', 'sk'] },
        StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' } } }] });
    expect(JSON.stringify(processorDropCount(template).statements)).not.toContain(DELETE_JOB_PARTITION);
  });

  it('(8.00.00, G107) reaches the job rows only by a ConditionCheckItem of WSDELETE, which reads and writes nothing', () => {
    const processor = findWorkerFunction(template, 'voc-feedback-processor-');
    const checks = Object.values(template.findResources('AWS::IAM::Policy'))
      .map((resource) => IamPolicySchema.parse(resource).Properties)
      .filter((properties) => isAttachedToRole(properties, processor.Role['Fn::GetAtt'][0]))
      .flatMap((properties) => properties.PolicyDocument.Statement)
      .filter((statement) => JSON.stringify(statement.Condition ?? {}).includes(DELETE_JOB_PARTITION))
      .map((statement) => ({ actions: [...statementActions(statement)], condition: statement.Condition }));
    expect(checks).toStrictEqual([{ actions: ['dynamodb:ConditionCheckItem'],
      condition: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': [DELETE_JOB_PARTITION] } } }]);
  });
});

/** One workspace id in an IAM pattern: `ws_` and 26 `?` (lib/stacks/core-buckets.ts WORKSPACE_ID_PATTERN). */
const ONE = `ws_${'?'.repeat(26)}`;
const keys = (partitions: string[]) => ({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } });
/** A keys-only Query's condition (sweeps.py KEYS_ONLY): the key attributes alone, named. */
const keysOnly = (partitions: string[]) => ({ ...keys(partitions),
  'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
  StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' }, Null: { 'dynamodb:Attributes': 'false' } });

const worker = () => findWorkerFunction(template, 'voc-workspace-delete-');
const statements = () => roleStatements(template, worker().Role['Fn::GetAtt'][0]);
/** The role's policies, its inline one and the managed ones CDK moves what does not fit into. */
const rolePolicies = () => [...Object.values(template.findResources('AWS::IAM::Policy')),
  ...Object.values(template.findResources('AWS::IAM::ManagedPolicy'))];
/** The role's Allow statements with their conditions (the audit-row guard's Denies kept apart). */
const policy = (effect: 'Allow' | 'Deny') => rolePolicies()
  .map((resource) => IamPolicySchema.parse(resource).Properties)
  .filter((properties) => isAttachedToRole(properties, worker().Role['Fn::GetAtt'][0]))
  .flatMap((properties) => properties.PolicyDocument.Statement)
  .filter((statement) => (statement.Effect ?? 'Allow') === effect)
  .map((statement) => ({ actions: [...statementActions(statement)].sort(byCodeUnit),
    resource: JSON.stringify(statement.Resource), condition: statement.Condition }));
const allowed = () => policy('Allow');
/** The DynamoDB statements on one table (by its fixture id), each `{actions, index, condition}`, sorted. */
const on = (table: string) => dynamodbStatementsOn(allowed(), table)
  .map((s) => ({ actions: s.actions, index: /\/index\/([a-z0-9-]+)/.exec(s.resource)?.[1] ?? null,
    condition: s.condition }))
  .sort((a, b) => byCodeUnit(JSON.stringify(a), JSON.stringify(b)));
const sorted = <T>(rows: T[]) => [...rows].sort((a, b) => byCodeUnit(JSON.stringify(a), JSON.stringify(b)));

describe('the voc-workspace-delete job', () => {
  it('runs 15 minutes, at most two at once, no async retry, no event older than 40 minutes', () => {
    expect(worker().Handler).toBe('jobs/workspace_delete/handler.lambda_handler');
    expect([WORKSPACE_DELETE_RESERVED_CONCURRENCY, WORKSPACE_DELETE_MAX_EVENT_AGE_MINUTES]).toStrictEqual([2, 40]);
    expect(workerSettings(template, 'WorkspaceDeleteWorkerDelete')).toStrictEqual({
      sizing: [1024, 900, 2], invokeConfigs: [[0, 2400]] });
  });

  it('is told its tables, bucket, credentials path and plugins, and no secret or key', () => {
    const variables = worker().Environment.Variables;
    expect(Object.keys(variables)).toStrictEqual(expect.arrayContaining([
      'FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'WORKSPACES_TABLE', 'MEMORY_TABLE', 'WATERMARKS_TABLE', 'RAW_DATA_BUCKET',
      'WORKSPACE_PARAMETER_PREFIX', 'PLUGIN_IDS', 'PROJECTS_TABLE', 'JOBS_TABLE', 'PARTICIPANTS_TABLE',
      'S3_IMPORT_BUCKET', 'PROCESSING_QUEUE_URL']));
    expect([variables.WORKSPACE_PARAMETER_PREFIX, variables.WORKSPACE_HARD_DELETE]).toStrictEqual(['/voc/ws', 'true']);
    expect(JSON.parse(String(variables.PLUGIN_IDS))).toStrictEqual(expect.arrayContaining(['webscraper']));
    for (const name of ['SECRETS_ARN', 'KMS_KEY_ARN', 'WORKSPACE_PARAMETER_KEY_ARN']) expect(variables).not.toHaveProperty(name);
  });

  it('every sweep names its grants, and the job holds exactly their union', () => {
    // In the docs' order (REQUIRED_DELETE_SWEEPS, which test_registry.py holds to the Python registry's SWEEPS).
    expect(Object.keys(WORKSPACE_DELETE_GRANTS)).toStrictEqual([...REQUIRED_DELETE_SWEEPS]);
    expect(Object.keys(WORKSPACE_DELETE_GRANTS)).toContain('participant_settings');
    expect(Object.keys(WORKSPACE_DELETE_GRANTS)).toContain('category_access');
    expect([...deleteGrants()].sort(byCodeUnit)).toStrictEqual(['agents', 'agentsOn', 'aggregates', 'controlRows', 'conversations',
      'credentials', 'docshares', 'engineering', 'engineeringAgents', 'exportJobs', 'featureRequests', 'feedback',
      'importObjects', 'mcpTokens', 'memory', 'metricTypeIndex', 'objects', 'participantTokens', 'participants', 'plans', 'projects',
      'radar', 'tombstones', 'watermarks', 'workspaceCounterIndex']);
  });


  it('voc-agents: BatchWriteItem and a keys-only Query of one workspace\'s registry and the partitions it names', () => {
    expect(AGENT_PARTITIONS).toStrictEqual([`WS#${ONE}#AGENT_REGISTRY`, `WS#${ONE}#AGENT#*`, `WS#${ONE}#WORKFLOW#*`,
      `WS#${ONE}#RUN#*`, `WS#${ONE}#SETTINGS#engineering`, `WS#${ONE}#SETTINGS#engineering_setup`]);
    // (W6, 7.617.00) and the heartbeat's registry row of the workspace: DeleteItem alone in AGENTS_ON, the code's
    // condition keeping it to the workspace's own; no read.
    // (W6b) and the plans its registry lists, outside its keys, with their approvers' slots: the code's META check
    // keeping them to the workspace's own plans (lambda/shared/plans_store.py workspace_plan).
    expect([AGENTS_ON_PARTITIONS, PLAN_PARTITIONS, PLAN_SLOT_PARTITIONS]).toStrictEqual([['AGENTS_ON'], ['PLAN#*'],
      ['PLANCAP#*']]);
    expect(on('Agents')).toStrictEqual(sorted([
      { actions: ['dynamodb:DeleteItem'], index: null, condition: keys(['AGENTS_ON']) },
      { actions: ['dynamodb:DeleteItem', 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem'], index: null,
        condition: keys(['PLAN#*']) },
      { actions: ['dynamodb:UpdateItem'], index: null, condition: keys(['PLANCAP#*']) },
      { actions: ['dynamodb:BatchWriteItem'], index: null, condition: keys(AGENT_PARTITIONS) },
      { actions: ['dynamodb:Query'], index: null, condition: keysOnly(AGENT_PARTITIONS) },
    ]));
    expect(worker().Environment.Variables).toHaveProperty('AGENTS_TABLE');
  });

  it('refuses to be built while the registry lacks a sweep the docs require (the conversations, say)', () => {
    expect(REQUIRED_DELETE_SWEEPS.filter((name) => !(name in WORKSPACE_DELETE_GRANTS))).toStrictEqual([]);
    expect(() => requireDeleteSweeps(WORKSPACE_DELETE_GRANTS)).not.toThrow();
    const without = Object.fromEntries(Object.entries(WORKSPACE_DELETE_GRANTS).filter(([name]) => name !== 'conversations'));
    expect(() => requireDeleteSweeps(without)).toThrow(/needs the delete sweeps conversations/);
  });

  it('voc-conversations: BatchWriteItem and a keys-only Query of one workspace\'s owner list and owners\' partitions', () => {
    expect(CONVERSATION_PARTITIONS).toStrictEqual([`WS#${ONE}#CONVERSANTS`, `WS#${ONE}#USER#*`]);
    expect(on('Conversations')).toStrictEqual(sorted([
      { actions: ['dynamodb:BatchWriteItem'], index: null, condition: keys(CONVERSATION_PARTITIONS) },
      { actions: ['dynamodb:Query'], index: null, condition: keysOnly(CONVERSATION_PARTITIONS) },
    ]));
    expect(worker().Environment.Variables).toHaveProperty('CONVERSATIONS_TABLE');
  });

  it('voc-projects: one workspace\'s registries, project, comment and link partitions; claims\' GetItem and DeleteItem, routes\' DeleteItem', () => {
    // With the Documents Library's (7.62.00): its partition and its items' passages, which the library sweep deletes.
    expect(PROJECTS_TABLE_PARTITIONS).toStrictEqual([`WS#${ONE}#PROJECT#*`, `WS#${ONE}#DOCUMENT_VERSIONS#PROJECT#*`,
      `WS#${ONE}#DCOMMENTS#*`, `WS#${ONE}#PROJECT_IDS`, `WS#${ONE}#LIBRARY`, `WS#${ONE}#LIBRARY_CHUNKS#*`]);
    // And (the entry after 7.299.00) its projects' voice session rows, by DeleteItem alone; (8.00.00, G111) the MCP
    // credentials' one partition and the five attributes read there.
    expect([PROJECT_CLAIM_PARTITIONS, REVIEW_LINK_ROUTE_PARTITIONS, VOICE_SESSION_PARTITIONS, REVIEW_LINK_REGISTRY,
      REVIEW_LINK_ROWS, MCP_TOKEN_PARTITIONS, MCP_TOKEN_ATTRIBUTES]).toStrictEqual([
      ['PROJECT_ID#*'], ['DOCSHARE#*'], ['VOICE#*'], [`WS#${ONE}#DOCSHARE_IDS`], [`WS#${ONE}#DOCSHARE#*`], ['MCPGTOKEN'],
      ['pk', 'sk', 'workspace', 'token_id', 'created_by']]);
    expect(on('Projects')).toStrictEqual(sorted([
      { actions: ['dynamodb:BatchWriteItem', 'dynamodb:Query'], index: null, condition: keys(PROJECTS_TABLE_PARTITIONS) },
      { actions: ['dynamodb:BatchWriteItem', 'dynamodb:Query'], index: null, condition: keys(REVIEW_LINK_REGISTRY) },
      { actions: ['dynamodb:BatchWriteItem'], index: null, condition: keys(REVIEW_LINK_ROWS) },
      { actions: ['dynamodb:DeleteItem', 'dynamodb:GetItem'], index: null, condition: keys(['PROJECT_ID#*']) },
      { actions: ['dynamodb:DeleteItem'], index: null, condition: keys(['DOCSHARE#*']) },
      // Deployment-wide keys: the code deletes a row only while it names the workspace and its project; no read.
      { actions: ['dynamodb:DeleteItem'], index: null, condition: keys(['VOICE#*']) },
      // (8.00.00, G111) the MCP credentials acting in the workspace: their one partition read for five attributes,
      // never a secret_hash, and DeleteItem alone there (the code's condition keeps it to the workspace's rows).
      { actions: ['dynamodb:DeleteItem'], index: null, condition: keys(['MCPGTOKEN']) },
      { actions: ['dynamodb:Query'], index: null, condition: { ...keys(['MCPGTOKEN']),
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'workspace', 'token_id', 'created_by'] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' }, Null: { 'dynamodb:Attributes': 'false' } } },
    ]));
  });

  it('voc-jobs: Query and BatchWriteItem of one workspace\'s project partitions only', () => {
    expect(on('Jobs')).toStrictEqual([
      { actions: ['dynamodb:BatchWriteItem', 'dynamodb:Query'], index: null, condition: keys([`WS#${ONE}#PROJECT#*`]) },
    ]);
  });

  it('voc-participants: its project partitions, and a keys-only sweep of one workspace\'s index, people and lists', () => {
    expect(PARTICIPANT_PARTITIONS).toStrictEqual([`WS#${ONE}#PARTICIPANTS`, `WS#${ONE}#LIST#*`, `WS#${ONE}#PERSON#*`,
      `WS#${ONE}#EMAIL#*`, `WS#${ONE}#SETTINGS`, `WS#${ONE}#ASK#*`]);
    // (7.480.00) its tokens' rows, deployment-wide by design: DeleteItem alone, the code's condition keeping it to the
    // workspace's; no read.
    expect(PARTICIPANT_TOKEN_PARTITIONS).toStrictEqual(['TOKEN#*']);
    expect(on('Participants')).toStrictEqual(sorted([
      { actions: ['dynamodb:DeleteItem'], index: null, condition: keys(['TOKEN#*']) },
      { actions: ['dynamodb:BatchWriteItem', 'dynamodb:Query'], index: null, condition: keys([`WS#${ONE}#PROJECT#*`]) },
      { actions: ['dynamodb:BatchWriteItem'], index: null, condition: keys(PARTICIPANT_PARTITIONS) },
      { actions: ['dynamodb:Query'], index: null, condition: keysOnly(PARTICIPANT_PARTITIONS) },
    ]));
  });

  // CDK keeps a role's inline policy under IAM's limit by its own estimate (150 characters an unresolved ARN) and moves
  // the rest to managed policies of the role: no override of that estimate, so a long prefix or region cannot take
  // the real policy past IAM's limit. What moves is held as tightly (every statement above reads both kinds).
  it('keeps its statements in its own policies: the inline one and at most a few managed overflow ones, each its role\'s alone', () => {
    const managed = Object.entries(template.findResources('AWS::IAM::ManagedPolicy'))
      .filter(([id]) => id.startsWith('WorkspaceDeleteWorker'))
      .map(([, resource]) => IamPolicySchema.parse(resource).Properties);
    expect(managed.length).toBeLessThanOrEqual(2);
    for (const properties of managed) {
      expect(properties.Roles).toStrictEqual([{ Ref: worker().Role['Fn::GetAtt'][0] }]);
    }
  });

  it('voc-feedback: Query of one workspace\'s days and source partitions, BatchWriteItem on those only', () => {
    expect(on('Feedback')).toStrictEqual(sorted([
      { actions: ['dynamodb:BatchWriteItem', 'dynamodb:Query'], index: null, condition: keys([`WS#${ONE}#SOURCE#*`]) },
      { actions: ['dynamodb:Query'], index: 'gsi1-by-date', condition: keys([`WS#${ONE}#DATE#*`]) },
    ]));
  });

  it('voc-aggregates: reads and batch deletes of one workspace, its tombstones and its export rows\' mark only', () => {
    expect(TOMBSTONE_PARTITIONS).toBe('AUDIT#tombstone#*');
    // No deployment settings row: the closed counter families' names come from the workspace's own
    // WS#{id}#SETTINGS#categories and #dimensions rows, under the GetItem on WS#{id}#* below (7.08.00).
    expect(on('Aggregates')).toStrictEqual(sorted([
      { actions: ['dynamodb:BatchWriteItem', 'dynamodb:GetItem', 'dynamodb:Query'], index: null,
        condition: keys([`WS#${ONE}#*`]) },
      { actions: ['dynamodb:PutItem'], index: null, condition: keys(['AUDIT#tombstone#*']) },
      { actions: ['dynamodb:UpdateItem'], index: null, condition: keys([`WS#${ONE}#JOB#export`]) },
      { actions: ['dynamodb:Query'], index: 'gsi1-by-metric-type', condition: keys([`WS#${ONE}#*`]) },
      // (7.616.00, P3-3) the workspace's every counter, on the keys-only counters index: a Query, nothing else
      { actions: ['dynamodb:Query'], index: 'gsi2-by-workspace-counter', condition: keys([`WS#${ONE}#*`]) },
      // M4's discard: the migration lock's one row, nothing else of the deployment's (discard_lock.py).
      { actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'], index: null, condition: keys(['MIGRATION#lock']) },
    ]));
  });

  it('voc-aggregates: the migration lock\'s partition is the one lambda/shared/migration_lock.py writes', () => {
    const source = readFileSync(join(ROOT, 'lambda', 'shared', 'migration_lock.py'), 'utf8');
    expect(MIGRATION_LOCK_PARTITION).toBe('MIGRATION#lock');
    expect(source).toMatch(/MIGRATION_LOCK_KEY: Final\[Mapping\[str, str\]\] = \{'pk': 'MIGRATION#lock', 'sk': 'LOCK'\}/);
  });

  it('voc-memory: Query of one workspace\'s partitions and personal status partitions, BatchWriteItem there', () => {
    expect(MEMORY_PARTITIONS).toStrictEqual([`WS#${ONE}#MEM#company`, `WS#${ONE}#MEMCURSOR`, `WS#${ONE}#MEMIMPORT`,
      `WS#${ONE}#MEMEVT#*`]);
    expect(on('Memory')).toStrictEqual(sorted([
      { actions: ['dynamodb:BatchWriteItem'], index: null, condition: keys([`WS#${ONE}#*`]) },
      { actions: ['dynamodb:Query'], index: null, condition: keys(MEMORY_PARTITIONS) },
      { actions: ['dynamodb:Query'], index: 'gsi1-by-memory-status', condition: keys([`WS#${ONE}#MEMSTATUS#personal#*`]) },
    ]));
  });

  it('voc-watermarks: BatchWriteItem of one workspace\'s watermarks only, no read', () => {
    expect(on('Watermarks')).toStrictEqual([
      { actions: ['dynamodb:BatchWriteItem'], index: null, condition: keys([`WS#${ONE}#*`]) }]);
  });

  it('voc-radar: reads and batch deletes of one workspace\'s partitions only (its Radar rows)', () => {
    expect(on('Radar')).toStrictEqual([
      { actions: ['dynamodb:BatchWriteItem', 'dynamodb:GetItem', 'dynamodb:Query'], index: null,
        condition: keys([`WS#${ONE}#*`]) },
    ]);
  });

  it('voc-feature-requests: its two listings read on the index, its own partitions read and batch-deleted only', () => {
    expect(on('FeatureRequests')).toStrictEqual(sorted([
      { actions: ['dynamodb:BatchWriteItem', 'dynamodb:GetItem', 'dynamodb:Query'], index: null,
        condition: keys([`WS#${ONE}#*`]) },
      { actions: ['dynamodb:Query'], index: 'gsi1', condition: {
        ...keys([`WS#${ONE}#BOARDS`, `WS#${ONE}#FRS`]),
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'slug'] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' }, Null: { 'dynamodb:Attributes': 'false' } } },
    ]));
  });

  it('voc-workspaces: its job row, its audit partition, and the workspace\'s control rows by their partitions', () => {
    expect(CONTROL_ROW_DELETES).toStrictEqual([`WS#${ONE}`, 'FORM#*', 'PLUGIN#*', 'USER#*', 'WORKSPACES']);
    expect(on('Workspaces')).toStrictEqual(sorted([
      // The `default` slug's guard only, of all the guards: M4's discard releases it.
      { actions: ['dynamodb:DeleteItem'], index: null, condition: keys([...CONTROL_ROW_DELETES, 'SLUG#default']) },
      { actions: ['dynamodb:GetItem', 'dynamodb:PutItem'], index: null, condition: keys([DELETE_AUDIT_PARTITION]) },
      { actions: ['dynamodb:Query'], index: null, condition: keys([`WS#${ONE}`]) },
      { actions: ['dynamodb:UpdateItem'], index: null, condition: keys([DELETE_JOB_PARTITION]) },
      { actions: ['dynamodb:UpdateItem'], index: null, condition: {
        ...keys(['SLUG#*']),
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['deleted_at', 'pk', 'sk', 'workspace_id'] } } },
    ]));
  });

  it('holds no Scan, no table delete and no PutItem but on the audit partitions', () => {
    const actions = new Set(allowed().flatMap((s) => s.actions));
    expect([...actions].filter((action) => /Scan|DeleteTable|PartiQL/.test(action))).toStrictEqual([]);
    const puts = allowed().filter((s) => s.actions.includes('dynamodb:PutItem'));
    expect(puts.map((s) => s.condition)).toStrictEqual(expect.arrayContaining([
      keys(['AUDIT#tombstone#*']), keys([DELETE_AUDIT_PARTITION])]));
    expect(puts).toHaveLength(2);
    const batches = allowed().filter((s) => s.actions.includes('dynamodb:BatchWriteItem'));
    expect(batches.every((s) => JSON.stringify(s.condition).includes(`WS#${ONE}#`))).toBe(true);
  });

  it('S3: in the raw and the import bucket, lists one workspace\'s versions, deletes them by version id and aborts its uploads, nothing else', () => {
    // Each statement's bucket, by the fixture's logical id in its ARN (lib/test-support/processing-stack-fixture.ts).
    const bucketsOf = (resource: string) => ['RawData', 'S3Import'].filter((id) => resource.includes(id));
    const s3 = allowed().filter((s) => s.actions.some((action) => action.startsWith('s3:')))
      .map((s) => ({ actions: s.actions, buckets: bucketsOf(s.resource),
        paths: [...s.resource.matchAll(/"\/([^"]*)"/g)].map((match) => match[1]), condition: s.condition }));
    const oneWorkspace = (bucket: string) => [
      { actions: ['s3:ListBucketVersions'], buckets: [bucket], paths: [],
        condition: { StringLike: { 's3:prefix': [`ws/${ONE}/*`] } } },
      { actions: ['s3:ListBucketMultipartUploads'], buckets: [bucket], paths: [], condition: undefined },
      { actions: ['s3:AbortMultipartUpload', 's3:DeleteObjectVersion'], buckets: [bucket], paths: [`ws/${ONE}/*`],
        condition: undefined },
    ];
    expect(sorted(s3)).toStrictEqual(sorted([...oneWorkspace('RawData'), ...oneWorkspace('S3Import')]));
  });

  it('is told the import bucket by its name, the bucket its S3 statements reach', () => {
    const variables = worker().Environment.Variables;
    expect(JSON.stringify(variables.S3_IMPORT_BUCKET)).toMatch(/ExportsOutputRefS3Import[0-9A-F]+/);
    expect(JSON.stringify(variables.RAW_DATA_BUCKET)).toMatch(/ExportsOutputRefRawData[0-9A-F]+/);
  });

  it('SSM: lists one workspace\'s credentials path and deletes its parameters, with no decrypt through SSM', () => {
    // By action, not by place: the role's deletes come first (workspace-delete-worker.ts `deletesFirst`, 3g3-c part 4).
    const ssm = allowed().filter((s) => s.actions.some((action) => action.startsWith('ssm:')));
    expect(ssm.map((s) => s.actions).sort((a, b) => byCodeUnit(a.join(), b.join())))
      .toStrictEqual([['ssm:DeleteParameters'], ['ssm:GetParametersByPath']]);
    const of = (action: string) => ssm.find((s) => s.actions.includes(action))?.resource;
    expect(of('ssm:GetParametersByPath')).toContain(`voc/ws/${ONE}/credentials"`);
    expect(of('ssm:DeleteParameters')).toContain(`voc/ws/${ONE}/credentials/*"`);
    const viaSsm = allowed().filter((s) => JSON.stringify(s.condition ?? {}).includes('"ssm.'));
    expect(viaSsm).toStrictEqual([]);
  });

  it('denies kms:Decrypt through SSM outright (the KMS grant on the tables\' key would otherwise allow it)', () => {
    expect(policy('Deny').filter((s) => s.actions.includes('kms:Decrypt'))).toStrictEqual([{
      actions: ['kms:Decrypt'], resource: '"*"',
      condition: { StringEquals: { 'kms:ViaService': 'ssm.us-east-1.amazonaws.com' } } }]);
  });

  it('never reads a secret, and reaches nothing else', () => {
    const services = new Set(allowed().flatMap((s) => s.actions).map((action) => action.split(':')[0] ?? ''));
    // sqs (8.00.00, G107): a cancelled delete's held messages sent back to the processing queue, nothing else of SQS.
    expect([...services].sort(byCodeUnit)).toStrictEqual(['dynamodb', 'kms', 'lambda', 'logs', 's3', 'sqs', 'ssm']);
    expect(allowed().flatMap((s) => s.actions).filter((action) => action.startsWith('sqs:')).sort(byCodeUnit))
      .toStrictEqual(['sqs:GetQueueAttributes', 'sqs:GetQueueUrl', 'sqs:SendMessage']);
    expect(allowed().flatMap((s) => s.actions).filter((action) => /GetParameter$|GetSecretValue/.test(action)))
      .toStrictEqual([]);
  });

  it('is an audit writer of its tombstones and its completed rows only (the audit-row guard)', () => {
    // (W7d: the parameter Deny names no condition, workspace-delete-parameters.ts)
    const denies = policy('Deny').map((s) => JSON.stringify(s.condition ?? {}));
    expect(denies.some((condition) => condition.includes('AUDIT#tombstone#*'))).toBe(true);
    expect(denies.some((condition) => condition.includes(DELETE_AUDIT_PARTITION))).toBe(true);
  });

  it('invokes only itself, by its unqualified name', () => {
    expectSelfInvokeOnly(statements(), 'voc-workspace-delete-');
  });

  it('is told no engineering table or bucket without the engineering agents, and reaches neither', () => {
    expect(worker().Environment.Variables).not.toHaveProperty('ENGINEERING_TABLE');
    expect(worker().Environment.Variables).not.toHaveProperty('ENGINEERING_WORKSPACE_BUCKET');
    expect(allowed().filter((s) => /Engineering/.test(s.resource))).toStrictEqual([]);
  });
});

/** The engineering scope's workspace id `-c engineeringWorkspace` names in these tests (a valid ULID id). */
const SCOPE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';

/** The delete role's statements in `template`: the Allows on an engineering resource, and every Scan. */
function engineeringReach(template: Template) {
  const role = findWorkerFunction(template, 'voc-workspace-delete-').Role['Fn::GetAtt'][0];
  const all = [...Object.values(template.findResources('AWS::IAM::Policy')),
    ...Object.values(template.findResources('AWS::IAM::ManagedPolicy'))]
    .map((resource) => IamPolicySchema.parse(resource).Properties)
    .filter((properties) => isAttachedToRole(properties, role))
    .flatMap((properties) => properties.PolicyDocument.Statement);
  return {
    reaching: all
      .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow' && /Engineering/.test(JSON.stringify(statement.Resource)))
      .map((statement) => ({ actions: [...statementActions(statement)].sort(byCodeUnit),
        paths: [...JSON.stringify(statement.Resource).matchAll(/"\/([^"]*)"/g)].map((match) => match[1]),
        condition: statement.Condition })),
    scans: all.filter((statement) => [...statementActions(statement)].some((action) => /Scan/.test(action))),
    /** Every Allow of the role, `{actions, resource, condition}` (3g3-c part 4: voc-agents' and SSM's read here). */
    allows: all.filter((statement) => (statement.Effect ?? 'Allow') === 'Allow')
      .map((statement) => ({ actions: [...statementActions(statement)].sort(byCodeUnit),
        resource: JSON.stringify(statement.Resource), condition: statement.Condition })),
  };
}

/** voc-engineering's two statements, for any one workspace id (`ONE`): a keys-only Scan and a BatchWriteItem
 *  LeadingKeys binds. */
/** The variables of the `nameFragment` function of `synthesized`, held to name the engineering table and bucket. */
function engineeringVariables(synthesized: Template, nameFragment: string): Record<string, unknown> {
  const variables = findWorkerFunction(synthesized, nameFragment).Environment.Variables;
  expect(Object.keys(variables)).toStrictEqual(expect.arrayContaining(['ENGINEERING_TABLE', 'ENGINEERING_WORKSPACE_BUCKET']));
  return variables;
}

function expectEveryWorkspacesEngineeringRows(reaching: ReturnType<typeof engineeringReach>['reaching']): void {
  expect(sorted(reaching.filter((s) => s.actions.some((action) => action.startsWith('dynamodb:'))))).toStrictEqual(sorted([
    { actions: ['dynamodb:BatchWriteItem'], paths: [], condition: keys([`WS#${ONE}#*`]) },
    { actions: ['dynamodb:Scan'], paths: [], condition: keysOnly([`WS#${ONE}#*`]) },
    // (8.00.00) its runs' routing rows, keyed by no workspace: DeleteItem alone, the code's condition holds each to
    // the deleted workspace (lambda/jobs/workspace_delete/engineering_routing.py)
    { actions: ['dynamodb:DeleteItem'], paths: [], condition: keys(['RUN_SCOPE#*', 'RUN_SCOPES']) },
  ]));
}

/** No engineering resource or condition of the role names the deployment's `default` scope, a literal workspace id,
 *  or a bare `*` in the workspace segment: one workspace id's exact shape (`ONE`) alone. */
function expectOnlyTheExactWorkspacePattern(template: Template): void {
  const { reaching, allows } = engineeringReach(template);
  const engineering = JSON.stringify([...reaching, ...allows.filter((s) =>
    /CONNECTIONS#|ISSUE_RUN#|ISSUE_TRIAGE#/.test(JSON.stringify(s.condition ?? {})))]);
  expect(engineering).toContain(ONE);
  expect({
    literalId: engineering.includes(SCOPE_ID),
    wideOrDefault: /WS#\*|ws\/\*|WS#default#|ws\/default\/|CONNECTIONS#\*|ISSUE_RUN#\*|ISSUE_TRIAGE#\*/.test(engineering),
  }).toStrictEqual({ literalId: false, wideOrDefault: false });
}

// 8.00.00: every workspace has its own engineering agents, keyed by its id, so with the engineering agents on (the
// default) the delete's `engineering` and `engineeringAgents` grants reach every workspace's engineering data by one
// workspace id's exact shape (`ONE`), with or without -c engineeringWorkspace (the deployment's own scope, which no
// delete reaches); the code holds each delete to the deleted workspace (sweeps.py).
describe.each([
  ['with the engineering agents', {}],
  ['with the engineering agents and -c engineeringWorkspace', { engineeringWorkspace: SCOPE_ID }],
])('the voc-workspace-delete job %s', (_name, extra) => {
  let engineering: Template;
  beforeAll(() => {
    engineering = synthProcessingTemplate({ withIndexes: true,
      context: { [WORKSPACE_HARD_DELETE_CONTEXT]: true, engineeringAgents: true, ...extra } });
  }, SYNTH_TIMEOUT_MS);
  const reaching = () => engineeringReach(engineering).reaching;

  it('is told the engineering table and bucket, and no discard', () => {
    expect(engineeringVariables(engineering, 'voc-workspace-delete-')).not.toHaveProperty('DISCARD_ENGINEERING_WORKSPACE');
  });

  it('voc-engineering: a keys-only Scan and BatchWriteItem of one workspace id\'s partitions (LeadingKeys binds the write)', () => {
    expect(engineeringPartitionsOf(ONE)).toStrictEqual([`WS#${ONE}#*`]);
    expectEveryWorkspacesEngineeringRows(reaching());
  });

  it('voc-eng-workspace: lists one workspace id\'s versions, deletes them by version id and aborts its uploads', () => {
    expect(engineeringObjectsOf(ONE)).toBe(`ws/${ONE}/*`);
    expect(sorted(reaching().filter((s) => s.actions.some((action) => action.startsWith('s3:'))))).toStrictEqual(sorted([
      { actions: ['s3:ListBucketVersions'], paths: [], condition: { StringLike: { 's3:prefix': [`ws/${ONE}/*`] } } },
      { actions: ['s3:ListBucketMultipartUploads'], paths: [], condition: undefined },
      { actions: ['s3:AbortMultipartUpload', 's3:DeleteObjectVersion'], paths: [`ws/${ONE}/*`], condition: undefined },
    ]));
  });

  it('names one workspace id\'s exact shape on every engineering resource, never default, a literal id or a bare *', () => {
    expectOnlyTheExactWorkspacePattern(engineering);
  });

  it('holds no Scan but the one keys-only Scan of voc-engineering', () => {
    expect(engineeringReach(engineering).scans.map((statement) => JSON.stringify(statement.Resource))).toStrictEqual(
      [expect.stringMatching(/Engineering/)]);
  });

  it('keeps its statements in its inline policy and at most three managed overflow ones, each its role\'s alone', () => {
    const managed = Object.entries(engineering.findResources('AWS::IAM::ManagedPolicy'))
      .filter(([id]) => id.startsWith('WorkspaceDeleteWorker'))
      .map(([, resource]) => IamPolicySchema.parse(resource).Properties);
    expect(managed.length).toBeLessThanOrEqual(3);
    const role = findWorkerFunction(engineering, 'voc-workspace-delete-').Role['Fn::GetAtt'][0];
    for (const properties of managed) expect(properties.Roles).toStrictEqual([{ Ref: role }]);
  });

  // 3g3-c part 4: the `engineering_agents` sweep.
  it('is told the engineering parameters\' two paths', () => {
    const variables = findWorkerFunction(engineering, 'voc-workspace-delete-').Environment.Variables;
    expect([variables.ENGINEERING_PARAMETER_PREFIX, variables.ENGINEERING_TOKEN_PARAMETER_PREFIX])
      .toStrictEqual(['/voc/engineering/', '/voc/engineering-token/']);
  });

  it('voc-agents: a keys-only Query and DeleteItem of one workspace id\'s engineering families only', () => {
    const families = [`CONNECTIONS#${ONE}`, `CONNECTIONS#${ONE}#CI#*`, `CONNECTIONS#${ONE}#SETUP`,
      `ISSUE_RUN#${ONE}`, `ISSUE_TRIAGE#${ONE}`, `KIRO_LISTING#${ONE}`];   // (W7d: the workspace's Kiro listings)
    expect(engineeringAgentPartitionsOf(ONE)).toStrictEqual(families);
    const onAgents = engineeringReach(engineering).allows
      .filter((s) => s.resource.includes('Agents') && JSON.stringify(s.condition ?? {}).includes('CONNECTIONS#'));
    // The keys-only Query also reads the deployment's own connections (never deleted: no DeleteItem there), to keep
    // the parameters they name.
    expect(sorted(onAgents.map(({ actions, condition }) => ({ actions, condition })))).toStrictEqual(sorted([
      { actions: ['dynamodb:DeleteItem'], condition: keys(families) },
      { actions: ['dynamodb:Query'], condition: keysOnly([...families, 'CONNECTIONS#default']) },
    ]));
  });
  // (W7d) Its SSM grants and the Deny beside them: workspace-delete-parameters.test.ts.
});

// The owner's decision 4 (2026-12-09): M4's discard of the migration's default with the engineering agents on. With
// -c discardWorkspace=<default's id> (before any cut-over) the delete job is told that id, which its sweeps take for
// that discard alone (sweeps.py `is_discard_of_engineering`: no credential deleted); its grants are every workspace's,
// as above (8.00.00), by one id's exact shape, never the literal id.
describe('the voc-workspace-delete job with the engineering agents and -c discardWorkspace', () => {
  let discard: Template;
  beforeAll(() => {
    discard = synthProcessingTemplate({ withIndexes: true,
      context: { [WORKSPACE_HARD_DELETE_CONTEXT]: true, engineeringAgents: true, discardWorkspace: SCOPE_ID } });
  }, SYNTH_TIMEOUT_MS);

  it('is told the engineering table and bucket and the id whose discard its sweeps take', () => {
    expect(engineeringVariables(discard, 'voc-workspace-delete-').DISCARD_ENGINEERING_WORKSPACE).toBe(SCOPE_ID);
  });

  it('reaches voc-engineering, voc-eng-workspace and voc-agents by one workspace id\'s exact shape only', () => {
    const { reaching, allows } = engineeringReach(discard);
    expectEveryWorkspacesEngineeringRows(reaching);
    expect(reaching.filter((s) => s.actions.includes('s3:DeleteObjectVersion')).map((s) => s.paths))
      .toStrictEqual([[`ws/${ONE}/*`]]);
    const deletes = allows.filter((s) => s.resource.includes('Agents') && s.actions.includes('dynamodb:DeleteItem')
      && JSON.stringify(s.condition ?? {}).includes('CONNECTIONS#'));
    expect(deletes.map((s) => s.condition)).toStrictEqual([keys(engineeringAgentPartitionsOf(ONE))]);
    expectOnlyTheExactWorkspacePattern(discard);
  });

  it('gives the workspace export the engineering table and bucket, never the discard\'s id', () => {
    expect(engineeringVariables(discard, 'voc-workspace-export-')).not.toHaveProperty('DISCARD_ENGINEERING_WORKSPACE');
  });
});
