/**
 * voc-workspace-export (lib/stacks/workspace-export-worker.ts, VocProcessingStack; docs/multi-workspace.md "Export
 * and delete"): its function settings and its role's exact grants.
 */
import { IgnoreStrategy } from 'aws-cdk-lib';
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { ONE_WORKSPACE, leadingKeysLike } from '../test-support/iam-conditions';
import { allowedWithConditions, dynamodbStatementsOn, roleStatements } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { expectSelfInvokeOnly, findWorkerFunction, workerSettings } from '../test-support/worker-function';
import { byCodeUnit } from '../utils/compare';
import { PY_LAMBDA_ASSET_EXCLUDES, WORKER_TREE_ASSET_EXCLUDES } from '../utils/lambda-asset-excludes';
import {
  AGENT_TABLE_PARTITIONS, CONTROL_PARTITIONS, CONVERSANTS_ATTRIBUTES, CONVERSANTS_PARTITION, CONVERSATION_OWNER_PARTITIONS, EXPORT_JOB_PARTITION, MEMORY_TABLE_PARTITIONS, PARTICIPANT_PARTITIONS, PROJECT_PARTITIONS, PROJECT_TABLE_PARTITIONS, WORKSPACE_DATE_PARTITIONS,
  EXPORT_ENGINEERING_EXCLUDES, EXPORT_ENGINEERING_FILES, WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES,
  WORKSPACE_EXPORT_RESERVED_CONCURRENCY,
} from './workspace-export-worker';
import { WORKSPACE_OBJECTS_PREFIX } from './core-buckets';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

/** The engineering scope's workspace id `-c engineeringWorkspace` names in these tests (a valid ULID id). */
const SCOPE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';

let template: Template;
// Without the engineering agents: their grants (every workspace's since 8.00.00) are pinned below with them on.
beforeAll(() => {
  template = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: false } });
}, SYNTH_TIMEOUT_MS);

const keys = leadingKeysLike;

const worker = () => findWorkerFunction(template, 'voc-workspace-export-');
const statements = () => roleStatements(template, worker().Role['Fn::GetAtt'][0]);
/** The role's Allow statements with their conditions (the audit-row guard's Denies left out). */
const allowed = () => allowedWithConditions(template, worker().Role['Fn::GetAtt'][0]);
const on = (table: string) => dynamodbStatementsOn(allowed(), table)
  .map((s) => ({ actions: [...s.actions].sort(byCodeUnit), condition: s.condition }))
  .sort((a, b) => byCodeUnit(a.actions.join(), b.actions.join()));

describe('the voc-workspace-export job', () => {
  it('runs one vCPU for 15 minutes, at most ten at once, no async retry, no event older than 40 minutes', () => {
    expect(worker().Handler).toBe('jobs/workspace_export/handler.lambda_handler');
    const { sizing, invokeConfigs } = workerSettings(template, 'WorkspaceExportWorkerExport');
    expect(sizing).toStrictEqual([1769, 900, WORKSPACE_EXPORT_RESERVED_CONCURRENCY]);
    expect([...invokeConfigs, [WORKSPACE_EXPORT_RESERVED_CONCURRENCY, WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES]])
      // 40 minutes of throttling retries plus the 15-minute timeout stay inside the lock's hour.
      .toStrictEqual([[0, WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES * 60], [10, 40]]);
  });

  it('is told its tables and bucket, and no secret, parameter or key', () => {
    const variables = worker().Environment.Variables;
    expect(Object.keys(variables)).toStrictEqual(expect.arrayContaining([
      'FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'WORKSPACES_TABLE', 'MEMORY_TABLE', 'CONVERSATIONS_TABLE', 'RAW_DATA_BUCKET']));
    for (const name of ['SECRETS_ARN', 'WORKSPACE_PARAMETER_PREFIX', 'KMS_KEY_ARN']) expect(variables).not.toHaveProperty(name);
  });

  it('reads voc-feedback by date only: Query of gsi1-by-date on one workspace\'s days, never the table, never a Scan', () => {
    expect(WORKSPACE_DATE_PARTITIONS).toBe(`WS#${ONE_WORKSPACE}#DATE#*`);
    expect(on('Feedback')).toStrictEqual([{ actions: ['dynamodb:Query'], condition: keys([WORKSPACE_DATE_PARTITIONS]) }]);
    const feedback = allowed().filter((s) => s.resource.includes('Feedback'));
    expect(feedback.map((s) => s.resource)).toStrictEqual([expect.stringContaining('/index/gsi1-by-date')]);
  });

  it('reads one workspace\'s partitions of voc-aggregates and updates only its export jobs and lock', () => {
    expect(on('Aggregates')).toStrictEqual([
      { actions: ['dynamodb:GetItem', 'dynamodb:Query'], condition: keys([`WS#${ONE_WORKSPACE}#*`]) },
      { actions: ['dynamodb:UpdateItem'], condition: keys([EXPORT_JOB_PARTITION]) },
    ]);
  });

  it('reads one workspace\'s partitions of voc-radar, GetItem and Query only: no Scan, no write (7.614.00)', () => {
    expect([on('Radar'), worker().Environment.Variables.RADAR_TABLE === undefined]).toStrictEqual([
      [{ actions: ['dynamodb:GetItem', 'dynamodb:Query'], condition: keys([`WS#${ONE_WORKSPACE}#*`]) }], false]);
  });

  it('only Queries voc-workspaces, in a workspace\'s own two control partitions', () => {
    expect(CONTROL_PARTITIONS).toStrictEqual([`WS#${ONE_WORKSPACE}`, `AUDIT#WS#${ONE_WORKSPACE}`]);
    expect(on('Workspaces')).toStrictEqual([{ actions: ['dynamodb:Query'], condition: keys(CONTROL_PARTITIONS) }]);
  });

  it('only Queries voc-memory, in one workspace\'s company memory partitions and its personal counts (4c)', () => {
    expect(MEMORY_TABLE_PARTITIONS).toStrictEqual([`WS#${ONE_WORKSPACE}#MEM#company`, `WS#${ONE_WORKSPACE}#MEMEVT#*`,
      `WS#${ONE_WORKSPACE}#MEMIMPORT`]);
    const memory = allowed().filter((s) => s.actions.some((action) => action.startsWith('dynamodb:'))
      && s.resource.includes('Memory'))
      .map((s) => ({ actions: s.actions, index: s.resource.includes('/index/gsi1-by-memory-status'),
        condition: s.condition }));
    const countOnly = (partition: string) => ({ ...keys([partition]), StringEquals: { 'dynamodb:Select': 'COUNT' } });
    expect(memory).toStrictEqual([
      { actions: ['dynamodb:Query'], index: false, condition: keys(MEMORY_TABLE_PARTITIONS) },
      // The members' sessions and personal memories: a count only, so no statement or owner can be read there.
      { actions: ['dynamodb:Query'], index: false, condition: countOnly(`WS#${ONE_WORKSPACE}#MEMCURSOR`) },
      { actions: ['dynamodb:Query'], index: true, condition: countOnly(`WS#${ONE_WORKSPACE}#MEMSTATUS#personal#*`) },
    ]);
    expect(worker().Environment.Variables).toHaveProperty('MEMORY_TABLE');
  });

  it('only Queries voc-conversations: the owner list for its sk alone, each owner\'s partition counted (7.24.00)', () => {
    expect([CONVERSANTS_PARTITION, CONVERSATION_OWNER_PARTITIONS, CONVERSANTS_ATTRIBUTES]).toStrictEqual([
      `WS#${ONE_WORKSPACE}#CONVERSANTS`, `WS#${ONE_WORKSPACE}#USER#*`, ['pk', 'sk']]);
    const conversations = allowed().filter((s) => s.resource.includes('Conversations'))
      .map((s) => ({ actions: s.actions, index: s.resource.includes('/index/'), condition: s.condition }));
    expect(conversations).toStrictEqual([
      // Each owner's subject (the row's key) and nothing else of the list (never first_at): a projection must be sent.
      { actions: ['dynamodb:Query'], index: false, condition: {
        ...keys([`WS#${ONE_WORKSPACE}#CONVERSANTS`]),
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        Null: { 'dynamodb:Attributes': 'false' },
      } },
      // A person's conversations: a count only, so no title or message can be read there. IAM cannot fix the count's
      // limit, key condition, filter or start key, so no limit would count a person's conversations and a narrower
      // begins_with, a BETWEEN or a filter could probe their CONV# ids; only the code holds it (one Limit 1 request,
      // pinned by lambda/jobs/workspace_export/test/test_conversations.py).
      { actions: ['dynamodb:Query'], index: false, condition: {
        ...keys([`WS#${ONE_WORKSPACE}#USER#*`]), StringEquals: { 'dynamodb:Select': 'COUNT' } } },
    ]);
    expect(worker().Environment.Variables).toHaveProperty('CONVERSATIONS_TABLE');
  });

  it('only Queries one workspace\'s project partitions of voc-projects, voc-jobs and voc-participants (7.39.00)', () => {
    expect([PROJECT_TABLE_PARTITIONS, PROJECT_PARTITIONS]).toStrictEqual([[`WS#${ONE_WORKSPACE}#PROJECT_IDS`,
      `WS#${ONE_WORKSPACE}#PROJECT#*`, `WS#${ONE_WORKSPACE}#DOCUMENT_VERSIONS#PROJECT#*`,
      `WS#${ONE_WORKSPACE}#DCOMMENTS#*`, `WS#${ONE_WORKSPACE}#DOCSHARE_IDS`, `WS#${ONE_WORKSPACE}#DOCSHARE#*`,
      // The Documents Library's items (7.62.00, jobs/workspace_export/library.py): never its passages.
      `WS#${ONE_WORKSPACE}#LIBRARY`],
    [`WS#${ONE_WORKSPACE}#PROJECT#*`]]);
    // Never a deployment-wide row (a project's, a link's routing row, a claim) nor a reviewer's DCRATE# counters.
    expect(on('Projects')).toStrictEqual([{ actions: ['dynamodb:Query'], condition: keys(PROJECT_TABLE_PARTITIONS) }]);
    // The jobs and the list links: one statement for both tables, a workspace's project partitions only (the
    // participants' own partitions have a statement of their own, 8.00.00, below).
    expect([on('Jobs'), on('Participants')]).toStrictEqual([
      [{ actions: ['dynamodb:Query'], condition: keys([`WS#${ONE_WORKSPACE}#PROJECT#*`]) }],
      expect.arrayContaining([{ actions: ['dynamodb:Query'], condition: keys([`WS#${ONE_WORKSPACE}#PROJECT#*`]) }])]);
    expect(allowed().filter((s) => /Projects|Jobs|Participants/.test(s.resource)).map((s) => s.resource))
      .not.toContainEqual(expect.stringContaining('/index/'));
  });

  it('only Queries one workspace\'s participant partitions of voc-participants, never an address guard (8.00.00)', () => {
    expect(PARTICIPANT_PARTITIONS).toStrictEqual([`WS#${ONE_WORKSPACE}#SETTINGS`, `WS#${ONE_WORKSPACE}#PARTICIPANTS`,
      `WS#${ONE_WORKSPACE}#PERSON#*`, `WS#${ONE_WORKSPACE}#LIST#*`, `WS#${ONE_WORKSPACE}#ASK#*`]);
    // Its project links' statement and its own, whatever their order: Query only, no index, never EMAIL# or TOKEN#.
    const byCondition = (s: { condition: unknown }) => JSON.stringify(s.condition);
    expect(on('Participants').map(byCondition).sort(byCodeUnit)).toStrictEqual([
      { actions: ['dynamodb:Query'], condition: keys([`WS#${ONE_WORKSPACE}#PROJECT#*`]) },
      { actions: ['dynamodb:Query'], condition: keys(PARTICIPANT_PARTITIONS) }].map(byCondition).sort(byCodeUnit));
    expect(JSON.stringify(on('Participants'))).not.toMatch(/EMAIL#|TOKEN#/);
  });

  it('is told the project tables', () => {
    expect(Object.keys(worker().Environment.Variables)).toStrictEqual(expect.arrayContaining([
      'PROJECTS_TABLE', 'JOBS_TABLE', 'PARTICIPANTS_TABLE']));
  });

  it('only Queries one workspace\'s agents registry, agents, workflows and engineering settings of voc-agents, on the table (7.80.00, 3g3-c)', () => {
    expect(AGENT_TABLE_PARTITIONS).toStrictEqual([`WS#${ONE_WORKSPACE}#AGENT_REGISTRY`, `WS#${ONE_WORKSPACE}#AGENT#*`,
      `WS#${ONE_WORKSPACE}#RUN#*`, `WS#${ONE_WORKSPACE}#WORKFLOW#*`, `WS#${ONE_WORKSPACE}#SETTINGS#engineering`,
      `WS#${ONE_WORKSPACE}#SETTINGS#engineering_setup`,
      // (8.00.00, stream A3) the settings' history since, in their audit partitions (never the engineering audit itself)
      `WS#${ONE_WORKSPACE}#AUDIT#engineering#settings#*`,
      // (stream A4) and each agent's pause and resume history since, in its audit partition
      `WS#${ONE_WORKSPACE}#AUDIT#agent#*`]);
    // (W6c) its runs' journals too; never the deployment's agents, workflows or engineering rows, nor the listing
    // index; and (W6b)
    // the plans, PLAN#* and (8.00.00, review cdk-08 #2) one workspace id's WS#{id}#PLAN#*, read only (the code reads a
    // plan's rows once its META names the export's workspace).
    expect(on('Agents')).toStrictEqual([{ actions: ['dynamodb:GetItem', 'dynamodb:Query'],
      condition: keys(['PLAN#*', `WS#${ONE_WORKSPACE}#PLAN#*`]) },
      { actions: ['dynamodb:Query'], condition: keys(AGENT_TABLE_PARTITIONS) }]);
    expect(allowed().filter((s) => s.resource.includes('Agents')).map((s) => s.resource))
      .not.toContainEqual(expect.stringContaining('/index/'));
    expect(worker().Environment.Variables).toHaveProperty('AGENTS_TABLE');
  });

  it('holds no Scan, BatchWrite or table delete, and deletes only its own work objects', () => {
    const actions = new Set(allowed().flatMap((s) => s.actions));
    expect([...actions].filter((action) => action.startsWith('dynamodb:')).sort(byCodeUnit))
      .toStrictEqual(['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem']);
    expect([...actions].filter((action) => /Delete|Scan|BatchWrite/.test(action))).toStrictEqual(['s3:DeleteObject']);
    const deletes = allowed().filter((s) => s.actions.includes('s3:DeleteObject'));
    expect(deletes.map((s) => [s.actions, [...s.resource.matchAll(/"\/([^"]*)"/g)].map((match) => match[1])]))
      .toStrictEqual([[['s3:DeleteObject'], [`ws/${ONE_WORKSPACE}/exports/*/work/*`]]]);
  });

  it('writes, tags, reads, aborts and lists the parts of objects under one workspace\'s exports only', () => {
    const s3 = allowed().filter((s) => s.actions.includes('s3:PutObject'));
    expect(s3.map((s) => [...s.actions].sort(byCodeUnit))).toStrictEqual([[
      's3:AbortMultipartUpload', 's3:GetObject', 's3:ListMultipartUploadParts', 's3:PutObject', 's3:PutObjectTagging']]);
    expect(s3[0]?.resource).toContain(`/ws/${ONE_WORKSPACE}/exports/*`);
    expect(s3[0]?.resource).not.toMatch(/\/(raw|silver)\//);
    const writes = allowed().filter((s) => s.actions.some((action) => /^s3:(Put|Abort|Delete)/.test(action)));
    expect(writes.every((s) => s.resource.includes(`/ws/${ONE_WORKSPACE}/exports/`))).toBe(true);
  });

  it('lists and reads one workspace\'s own objects, and nothing else of the bucket (slice 4b)', () => {
    expect(WORKSPACE_OBJECTS_PREFIX).toBe(`ws/${ONE_WORKSPACE}/*`);
    const lists = allowed().filter((s) => s.actions.some((action) => action.startsWith('s3:List')
      && action !== 's3:ListMultipartUploadParts'));
    // The bucket itself (no object path), only with that one workspace's prefix.
    expect(lists.map((s) => ({ actions: s.actions, condition: s.condition, objects: s.resource.includes('/*') })))
      .toStrictEqual([{ actions: ['s3:ListBucket'], objects: false,
        condition: { StringLike: { 's3:prefix': [`ws/${ONE_WORKSPACE}/*`] } } }]);
    const reads = allowed().filter((s) => s.actions.length === 1 && s.actions[0] === 's3:GetObject');
    expect(reads.map((s) => ({ paths: [...s.resource.matchAll(/"\/([^"]*)"/g)].map((match) => match[1]),
      condition: s.condition }))).toStrictEqual([{ paths: [`ws/${ONE_WORKSPACE}/*`], condition: undefined }]);
  });

  it('never reads a credential, and reaches nothing else', () => {
    const services = new Set(allowed().flatMap((s) => s.actions).map((action) => action.split(':')[0]));
    expect([...services].filter((service) => !['dynamodb', 's3', 'kms', 'lambda', 'logs', 'xray']
      .includes(service ?? ''))).toStrictEqual([]);
  });

  it('invokes only itself, by its unqualified name', () => {
    expectSelfInvokeOnly(statements(), 'voc-workspace-export-');
  });

  it('is told no engineering table or bucket without the engineering agents, and reaches neither', () => {
    for (const name of ['ENGINEERING_TABLE', 'ENGINEERING_WORKSPACE_BUCKET']) {
      expect(worker().Environment.Variables).not.toHaveProperty(name);
    }
    expect(allowed().filter((s) => /Engineering/.test(s.resource))).toStrictEqual([]);
  });
});

// 3g3-c part 3, 8.00.00: with the engineering agents on (the default) every workspace's export carries its engineering
// rows and objects (lambda/jobs/workspace_export/engineering.py), with or without -c engineeringWorkspace: a Scan of
// voc-engineering's keys (LeadingKeys cannot bind a Scan; the code filters it to the exported workspace's keys), its
// rows by BatchGetItem in one workspace id's partitions (8.00.00 review, cdk-iam-07), and the
// listing of voc-eng-workspace under one workspace id's exact shape (`ONE_WORKSPACE`, never `default`, a literal id or
// a bare `*`); since part 4 its objects read there (GetObject under that folder alone, the bucket key's decrypt); no
// write.
describe.each([
  ['with the engineering agents', {}],
  ['with the engineering agents and -c engineeringWorkspace', { engineeringWorkspace: SCOPE_ID }],
])('the voc-workspace-export job %s', (_name, extra) => {
  let engineering: Template;
  beforeAll(() => {
    engineering = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true, ...extra } });
  }, SYNTH_TIMEOUT_MS);
  const exportRole = () => findWorkerFunction(engineering, 'voc-workspace-export-');
  const reaching = () => allowedWithConditions(engineering, exportRole().Role['Fn::GetAtt'][0])
    .filter((s) => /Engineering/.test(s.resource));

  it('is told the engineering table and bucket', () => {
    expect(Object.keys(exportRole().Environment.Variables)).toStrictEqual(expect.arrayContaining([
      'ENGINEERING_TABLE', 'ENGINEERING_WORKSPACE_BUCKET']));
  });

  it('Scans voc-engineering\'s keys, reads one workspace id\'s rows by key, lists and reads its folder of voc-eng-workspace, nothing else there', () => {
    // (3g3-c part 4: GetObject of the objects under that folder, which the export copies into the zip)
    expect(reaching().filter((s) => !s.actions.some((action) => action.startsWith('kms:')))
      .map((s) => ({ actions: [...s.actions].sort(byCodeUnit), condition: s.condition,
        objects: s.resource.includes('/*') }))).toStrictEqual([
      // (8.00.00 review, cdk-iam-07) the Scan reads keys alone, the rows by key in one workspace id's partitions only
      { actions: ['dynamodb:Scan'], condition: {
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' }, Null: { 'dynamodb:Attributes': 'false' } },
      objects: false },
      { actions: ['dynamodb:BatchGetItem'], condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#${ONE_WORKSPACE}#*`] } }, objects: false },
      { actions: ['s3:ListBucket'], condition: { StringLike: { 's3:prefix': [`ws/${ONE_WORKSPACE}/*`] } },
        objects: false },
      { actions: ['s3:GetObject'], condition: undefined, objects: true },
    ]);
    const read = reaching().find((s) => s.actions.includes('s3:GetObject'));
    expect(read?.resource).toContain(`/ws/${ONE_WORKSPACE}/*`);
    expect(JSON.stringify(reaching())).not.toMatch(new RegExp(`${SCOPE_ID}|ws/default/|ws/\\*`));
  });

  // The statement the copy is written against. It restricts nothing on its own: the bucket's key is the stack's, on
  // which the role already holds an unconditioned grantEncryptDecrypt (for the tables).
  it('names the objects\' decrypt through S3 in its region (kms:ViaService; moot beside the role\'s key grant)', () => {
    const decrypts = allowedWithConditions(engineering, exportRole().Role['Fn::GetAtt'][0])
      .filter((s) => s.actions.includes('kms:Decrypt') && JSON.stringify(s.condition ?? {}).includes('kms:ViaService'));
    expect(decrypts.map((s) => ({ actions: s.actions, condition: s.condition }))).toStrictEqual([
      { actions: ['kms:Decrypt'], condition: { StringEquals: { 'kms:ViaService': 's3.us-east-1.amazonaws.com' } } }]);
  });

  it('writes, tags and deletes nothing in voc-eng-workspace', () => {
    expect(reaching().flatMap((s) => s.actions).filter((action) => /^s3:(Put|Delete|Abort)/.test(action)))
      .toStrictEqual([]);
  });

  it('Queries one workspace id\'s engineering agents\' rows in voc-agents, never the setup states or listings (W7d)', () => {
    const onAgents = allowedWithConditions(engineering, exportRole().Role['Fn::GetAtt'][0])
      .filter((s) => s.resource.includes('Agents') && JSON.stringify(s.condition ?? {}).includes('CONNECTIONS#'));
    // (8.00.00, stream A2) and the connections' audit partition of that workspace, the new audit rows' own
    expect(onAgents.map((s) => ({ actions: s.actions, condition: s.condition }))).toStrictEqual([{
      actions: ['dynamodb:Query'], condition: leadingKeysLike([`CONNECTIONS#${ONE_WORKSPACE}`,
        `CONNECTIONS#${ONE_WORKSPACE}#CI#*`, `ISSUE_RUN#${ONE_WORKSPACE}`, `ISSUE_TRIAGE#${ONE_WORKSPACE}`,
        `WS#${ONE_WORKSPACE}#AUDIT#engineering#connections`]) }]);
  });
});

describe('the voc-workspace-export job\'s bundle (W7d)', () => {
  it('ships the secret patterns its scan reuses and nothing else of the engineering tree', () => {
    const excludes = [...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES, '/jobs/*', '!/jobs/__init__.py',
      '!/jobs/workspace_export/', ...EXPORT_ENGINEERING_EXCLUDES];
    const ignored = (path: string) => IgnoreStrategy.git('/root', excludes).ignores(`/root/${path}`);
    expect([...EXPORT_ENGINEERING_FILES, 'jobs/workspace_export/secret_scan.py'].filter(ignored)).toStrictEqual([]);
    expect(['engineering/quality_gate/runner.py', 'engineering/runtime/runs.py', 'engineering/connectors/identity.py']
      .filter((path) => !ignored(path))).toStrictEqual([]);
  });
});
