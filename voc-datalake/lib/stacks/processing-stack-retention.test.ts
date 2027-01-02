/**
 * voc-retention — the per-source retention / erasure worker (retention-worker.ts,
 * docs/source-policies.md). The one role allowed to delete customer data, so its
 * grants are pinned EXACTLY: any widening (a Put on feedback, a bucket-wide delete,
 * a delete on aggregates outside the test responses' own partitions) fails here.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { IgnoreStrategy } from 'aws-cdk-lib';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { DEPLOYMENT_QUERY_ATTRIBUTES, RETENTION_ENGINEERING_FILES } from './retention-worker';
import { RETENTION_OWN_EXCLUDES } from './retention-bundle';
import { RETENTION_FUNCTION_BASE_NAME } from '../utils/function-names';
import { PY_LAMBDA_ASSET_EXCLUDES, WORKER_TREE_ASSET_EXCLUDES } from '../utils/lambda-asset-excludes';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { itemAt } from '../test-support/guards';
import { resolvedPolicySize } from '../test-support/policy-size';
import {
  DEFAULT_GUARD_READ_CONDITION, IamPolicySchema, allowedActions, isAttachedToRole, isAuditRowGuardStatement,
  roleStatements, statementActions, type NormalizedStatement,
} from '../test-support/iam-statements';
import { byCodeUnit } from '../utils/compare';
import { HISTORY_DENY_SID } from '../utils/history-row-guard';
import { MODEL_CHECK_PARTITION, ONE_WRITER_ROW_DENY_SID } from '../utils/one-writer-rows';
import { expectSelfInvokeOnly, findWorkerFunction, reachesTable, scheduleRules } from '../test-support/worker-function';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { ONE_WORKSPACE } from '../test-support/iam-conditions';

const RuleSchema = z.object({
  Properties: z.object({
    ScheduleExpression: z.string(),
    Targets: z.array(z.object({ Input: z.string().optional() })),
  }),
});

const ManagedPolicySchema = z.object({
  Properties: z.object({ PolicyDocument: z.object({ Statement: z.array(z.object({
    Effect: z.string(), Action: z.union([z.string(), z.array(z.string())]),
  })) }) }),
});

// The build without the engineering agents and the voice personas (both deploy by default): the one with the agents is
// the describe below, the voice scratch's erasure is retention-voice-scratch.test.ts'.
let template: Template;
beforeAll(() => {
  template = synthProcessingTemplate({ withIndexes: true, context: { ...ENGINEERING_OFF, voicePersonas: false } });
}, SYNTH_TIMEOUT_MS);

/** One workspace id's partition prefix in an IAM pattern (`WS#` and lib/test-support/iam-conditions.ts's id). */
const WS = `WS#${ONE_WORKSPACE}`;
/** A statement's `ForAllValues:StringLike` partition keys. */
const LeadingKeysLikeSchema = z.object({ 'ForAllValues:StringLike': z.object({
  'dynamodb:LeadingKeys': z.array(z.string()) }) });
/** Whether IAM's StringLike `pattern` (`*` any run, `?` one character) matches `value`. */
function likeMatches(pattern: string, value: string): boolean {
  const literal = pattern.split(/([*?])/).map((part) => {
    if (part === '*') return '.*';
    if (part === '?') return '.';
    return part.replace(/[.+^${}()|[\]\\]/g, '\\$&');
  });
  return new RegExp(`^${literal.join('')}$`).test(value);
}
/** The whole template, as JSON. */
const templateJson = () => JSON.stringify(template.toJSON());
/** The retention worker's customer-managed policies, by logical id. */
const retentionManaged = (synthesized: Template) => Object.entries(synthesized.findResources('AWS::IAM::ManagedPolicy'))
  .filter(([id]) => id.startsWith('RetentionWorker'));
/** The actions a managed policy allows. */
const allowedIn = (resource: unknown) => ManagedPolicySchema.parse(resource).Properties.PolicyDocument.Statement
  .filter((statement) => statement.Effect === 'Allow').flatMap((statement) => [statement.Action].flat());
/** A policy document's size as IAM counts it (test-support/policy-size.ts). */
const resolvedSize = resolvedPolicySize;
/** The size of what IAM would count as the role's own inline policy: its policy, any part CDK split off it and its
 *  object writes' policy. */
const ownPolicySize = (synthesized: Template): number => [...Object.entries(synthesized.findResources('AWS::IAM::Policy')),
  ...Object.entries(synthesized.findResources('AWS::IAM::ManagedPolicy'))]
  .filter(([id]) => /^RetentionWorkerRetentionRole(DefaultPolicy|OverflowPolicy|ObjectWritesPolicy)/.test(id))
  .reduce((total, [, resource]) => total + resolvedSize(resource.Properties.PolicyDocument), 0);
/** Any overflow policy CDK split off the role's own (none may exist: it would move statements of its choosing). */
const overflowPolicies = (synthesized: Template) => Object.keys(synthesized.findResources('AWS::IAM::ManagedPolicy'))
  .filter((id) => id.startsWith('RetentionWorkerRetentionRoleOverflow'));

/** Every statement of the policies attached to `role`, its inline and its managed ones, the audit-row guard's too. */
function everyStatementOf(synthesized: Template, role: string) {
  return [...Object.values(synthesized.findResources('AWS::IAM::Policy')),
    ...Object.values(synthesized.findResources('AWS::IAM::ManagedPolicy'))]
    .map((resource) => IamPolicySchema.parse(resource).Properties)
    .filter((policy) => isAttachedToRole(policy, role))
    .flatMap((policy) => policy.PolicyDocument.Statement);
}

/** The pool's ARN as the processing stack names it: an import of the user pool's own `Arn` attribute (a GetAtt of the
 *  pool in its stack), never a pattern or a hand-written ARN. */
const POOL_ARN = /^\{"Fn::ImportValue":"[^"]*:ExportsOutputFnGetAttUserPool[0-9A-F]{8}Arn[0-9A-F]+"\}$/;

/**
 * The lead's condition 1 (7.170.00): every statement of the role, its inline and managed policies, the audit-row guard's
 * too, that names a cognito-idp action is ONE Allow of `cognito-idp:AdminGetUser` alone, on that pool's ARN exactly:
 * no ListUsers or any other directory action, in every build.
 */
function expectOneAdminGetUserOnThePool(synthesized: Template, role: string): void {
  const directory = everyStatementOf(synthesized, role)
    .filter((statement) => statementActions(statement).some((action) => action.startsWith('cognito-idp:')));
  expect(directory.map((statement) => [statement.Effect ?? 'Allow', statementActions(statement)]))
    .toStrictEqual([['Allow', ['cognito-idp:AdminGetUser']]]);
  const [only] = directory;
  expect([only?.Resource].flat().map((resource) => JSON.stringify(resource))).toStrictEqual([
    expect.stringMatching(POOL_ARN)]);
  expect(only?.Condition).toBeUndefined();
}

const worker = () => findWorkerFunction(template, 'voc-retention-');

const statements = () => roleStatements(template, worker().Role['Fn::GetAtt'][0]);
/** (8.00.00, G113) The layout backfills' two statements on voc-agents (retention-layout-backfills.test.ts pins them). */
const LAYOUT_BACKFILL_ACTIONS = ['dynamodb:Scan', 'dynamodb:PutItem'];

describe('voc-retention worker', () => {
  it('runs the contract handler with a 15-minute ceiling and no hidden re-drive', () => {
    expect(worker().Handler).toBe('jobs/retention/handler.lambda_handler');
    expect(worker().Timeout).toBe(900);
    const functionId = Object.keys(template.findResources('AWS::Lambda::Function'))
      .filter((id) => id.startsWith('RetentionWorkerRetention'));
    const config = Object.values(template.findResources('AWS::Lambda::EventInvokeConfig'))
      .filter((c) => JSON.stringify(c).includes(`"Ref":"${itemAt(functionId, 0)}"`));
    expect(JSON.stringify(config)).toContain('"MaximumRetryAttempts":0');
  });

  it('is handed both tables and the raw bucket, but not its own name (it re-invokes via context.function_name)', () => {
    const variables = worker().Environment.Variables;
    expect(Object.keys(variables)).toStrictEqual(expect.arrayContaining([
      'FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'RAW_DATA_BUCKET', 'RADAR_TABLE', 'PROJECTS_TABLE', 'FEATURE_REQUESTS_TABLE',
      'PARTICIPANTS_TABLE',
    ]));
    expect(variables).not.toHaveProperty('RETENTION_FUNCTION');
  });

  it('prints its alarm\'s metrics under the service the logs API alarms on (7.93.00)', () => {
    // lambda/jobs/retention/registries.py `emit` names POWERTOOLS_SERVICE_NAME; dlq-alarms.ts hands the logs API
    // RETENTION_FUNCTION_BASE_NAME as OPS_ALERTS_RETENTION_SERVICE (api-stack-mcp-global-ops.test.ts).
    expect(worker().Environment.Variables.POWERTOOLS_SERVICE_NAME).toBe(RETENTION_FUNCTION_BASE_NAME);
  });

  it('reads the default slug\'s guard for its workspace id only (7.345.00: the migration\'s default while it copies)', () => {
    const guardReads = everyStatementOf(template, worker().Role['Fn::GetAtt'][0])
      .filter((statement) => JSON.stringify(statement.Condition ?? {}).includes('SLUG#'));
    // The same condition the API roles' guard read holds (M3-2; lib/test-support/iam-statements.ts).
    expect(guardReads.map((statement) => [statement.Action, statement.Condition]))
      .toStrictEqual([['dynamodb:GetItem', DEFAULT_GUARD_READ_CONDITION]]);
    // The function waits for the policy, as for its walks' (a first run before it is attached would fail its read).
    const DependsOnSchema = z.object({ DependsOn: z.array(z.string()).optional() });
    const waits = Object.values(template.findResources('AWS::Lambda::Function'))
      .map((resource) => DependsOnSchema.parse(resource).DependsOn ?? [])
      .filter((dependsOn) => dependsOn.some((id) => id.startsWith('RetentionWorkerRetentionWalksPolicy')));
    expect(waits.map((dependsOn) => dependsOn.some((id) => id.startsWith('RetentionWorkerRetentionMigrationPolicy'))))
      .toStrictEqual([true]);
    // (7.582.00) and for its S3 listings' policy (the raw archive's versions moved there), and (8.00.00) its review copies'.
    expect(waits.map((dependsOn) => ['Listings', 'ReviewCopies'].map((name) => dependsOn.some((id) => id.startsWith(
      `RetentionWorkerRetention${name}Policy`))))).toStrictEqual([[true, true]]);
  });

  it('holds exactly GetItem/Query/Scan/DeleteItem on feedback — never Put, Update or BatchWrite', () => {
    expect(allowedActions(statements(), 'dynamodb:', 'Feedback'))
      .toStrictEqual(['dynamodb:DeleteItem', 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:Scan']);
  });

  it('holds exactly Get/Put/Update/Query plus the tombstone batches on aggregates, and a delete of test responses only', () => {
    // (8.00.00, W7b) and a Scan of the keys alone (the test below).
    expect(allowedActions(statements(), 'dynamodb:', 'Aggregates')).toStrictEqual([
      'dynamodb:BatchGetItem', 'dynamodb:DeleteItem', 'dynamodb:GetItem', 'dynamodb:PutItem',
      'dynamodb:Query', 'dynamodb:Scan', 'dynamodb:UpdateItem',
    ]);
  });

  it('scans voc-aggregates for the keys alone (the briefs\' citation backfill, W7b)', () => {
    const scans = everyStatementOf(template, worker().Role['Fn::GetAtt'][0])
      .filter((statement) => JSON.stringify(statement.Resource).includes('Aggregates')
        && statementActions(statement).includes('dynamodb:Scan'));
    expect(scans.map((statement) => [statementActions(statement), statement.Condition])).toStrictEqual([[
      ['dynamodb:Scan'], { 'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'metric_type', 'ws_counter'] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } }]]);
  });

  /** Every Allow of the role (its inline AND managed policies, the audit-row guard's aside) on aggregates that names
   *  one of `actions`. */
  const aggregatesAllows = (actions: readonly string[]) => everyStatementOf(template, worker().Role['Fn::GetAtt'][0])
    .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow' && !isAuditRowGuardStatement(statement)
      && JSON.stringify(statement.Resource).includes('Aggregates')
      && statementActions(statement).some((a) => actions.includes(a)));
  /** Every Allow of the role that can delete on aggregates. */
  const aggregatesDeletes = () => aggregatesAllows(['dynamodb:DeleteItem', 'dynamodb:BatchWriteItem', 'dynamodb:*']);

  it('deletes on aggregates only in the test responses\' partitions and the prioritization boards\' (form_tests.py, board_ballots.py)', () => {
    // (8.00.00, W7b) and the briefs' citation index, the deployment's and one workspace's (briefs.py).
    // One statement, DeleteItem alone (never a batch), pinned to the deployment's test partition and one workspace
    // id's (`?`: one character each, so the pattern names exactly one workspace id's shape), and (7.170.00) the
    // deployment's board and one workspace id's, where an erasure by email deletes the person's ballots.
    expect(aggregatesDeletes().map((statement) => [statementActions(statement), statement.Condition])).toStrictEqual([
      [['dynamodb:DeleteItem'], { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
        'BRIEFCITE', `WS#ws_${'?'.repeat(26)}#BRIEFCITE`,
        'FEEDBACK_FORM_TEST', `WS#ws_${'?'.repeat(26)}#FEEDBACK_FORM_TEST`, `WS#ws_${'?'.repeat(26)}#EMAIL_SENDER_KEYS`,
        `WS#ws_${'?'.repeat(26)}#WATERMARK_KEYS`,
        'PRIORITIZATION', `WS#ws_${'?'.repeat(26)}#PRIORITIZATION`,
        // (8.00.00, G164) the ballots' own partitions; (8.00.00, G64) the remembered accounts' rows; (8.00.00, G69)
        // the erased person's editor rows of other people's flags (flag_editors.py)
        'PRIORITIZATION_BALLOTS', `WS#ws_${'?'.repeat(26)}#PRIORITIZATION_BALLOTS`, 'IDENTITY#*', 'USERFLAGS#*',
        // (8.00.00, G177) a deleted pending review's registry row
        'ENRICH_PENDING', `WS#ws_${'?'.repeat(26)}#ENRICH_PENDING`] } }],
    ]);
  });

  it('erases a ballot with the boards\' delete, and puts its job\'s records as the aggregates\' audit writer (7.170.00)', () => {
    // A ballot's delete is the statement above; the Query of the board and the updates of a row's lineage_ack and the
    // setup's updated_by are the table's Query and UpdateItem. The job's records, AUDIT#tombstone#prioritization, are
    // the role's to put: no audit-row Deny of the role refuses a put there (the guard only denies it any change of
    // one).
    const unconditioned = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('Aggregates'));
    for (const action of ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:Query']) {
      expect(unconditioned.some((s) => s.actions.includes(action)), action).toBe(true);
    }
    // The audit-row guard's own statements on aggregates, in every policy of the role (8.00.00: the one-writer rows'
    // Deny of the model check's row beside them, lib/utils/one-writer-rows.ts, is not one of them).
    const denies = everyStatementOf(template, worker().Role['Fn::GetAtt'][0])
      .filter((statement) => statement.Effect === 'Deny' && JSON.stringify(statement.Resource).includes('Aggregates'));
    // (8.00.00) Nor the plugin config history's Deny (lib/utils/history-row-guard.ts), a guard of its own.
    const guard = denies.filter((statement) => ![ONE_WRITER_ROW_DENY_SID, HISTORY_DENY_SID].includes(statement.Sid ?? ''));
    expect(denies.filter((statement) => statement.Sid === ONE_WRITER_ROW_DENY_SID).map((statement) => statement.Condition))
      .toStrictEqual([{ 'ForAnyValue:StringEquals': { 'dynamodb:LeadingKeys': [MODEL_CHECK_PARTITION] } }]);
    expect(guard.filter((statement) => statementActions(statement).includes('dynamodb:PutItem'))).toStrictEqual([]);
    // Every change of an audit row stays denied to it, the new tombstone partition's included (AUDIT#*).
    expect(guard.map((statement) => [statementActions(statement).includes('dynamodb:DeleteItem'),
      JSON.stringify(statement.Condition).includes('"AUDIT#*"')])).toStrictEqual([[true, true]]);
  });

  it('cannot delete a form\'s definition, revision or funnel row, nor any other aggregates row', () => {
    // No delete without a partition pin, and none that names a forms partition (FEEDBACK_FORM, a workspace's
    // WS#{ws}#FEEDBACK_FORM: FORM#, FORMREV#, FORMFUNNEL#, FORMSESSION#) or a `*` pattern (it would reach one).
    const pins = aggregatesDeletes().map((statement) => JSON.stringify(statement.Condition ?? null));
    expect(pins.filter((pin) => pin === 'null')).toStrictEqual([]);
    expect(pins.filter((pin) => /FEEDBACK_FORM"/.test(pin))).toStrictEqual([]);
    // (8.00.00: G64's `IDENTITY#*` and G69's `USERFLAGS#*` hold a `*`) no pattern that reaches a forms partition, the
    // deployment's or a workspace's: each pattern matched as IAM's StringLike matches it.
    const forms = ['FEEDBACK_FORM', `WS#ws_${'a'.repeat(26)}#FEEDBACK_FORM`];
    const reaching = aggregatesDeletes().flatMap((statement) => LeadingKeysLikeSchema.parse(statement.Condition)
      ['ForAllValues:StringLike']['dynamodb:LeadingKeys']).filter((pattern) => forms.some((form) => likeMatches(pattern, form)));
    expect(reaching).toStrictEqual([]);
  });

  it('holds exactly Scan/DeleteItem on radar, plus the version bumps pinned to SETTINGS#radar and a workspace\'s, and the person fields\' read and REMOVE (VBF-2)', () => {
    const radar = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('Radar')
      && s.actions.some((a) => a.startsWith('dynamodb:')));
    // (8.00.00, W7b: the delete inline, the Scan and the deployment's version bump in managed policies.)
    expect(radar.map((s) => [...s.actions].sort(byCodeUnit).join(',')).sort(byCodeUnit)).toStrictEqual([
      'dynamodb:DeleteItem', 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:Scan', 'dynamodb:UpdateItem',
      'dynamodb:UpdateItem', 'dynamodb:UpdateItem',
    ]);
    // VBF-2 (lambda/jobs/retention/person_fields.py): a GetItem of the four person-field partitions only, and an
    // UpdateItem there that touches `updated_by` or `requested_by` alone, asking for no returned values: never a
    // brand list, the scan settings or a scan's outcome.
    const peopleKeys = '"dynamodb:LeadingKeys":["SETTINGS#radar","RADARSCAN","WS#ws_??????????????????????????#SETTINGS#radar",'
      + '"WS#ws_??????????????????????????#RADARSCAN"]';
    expect(JSON.stringify(template.toJSON())).toContain(`{"Action":"dynamodb:GetItem","Condition":{"ForAllValues:StringLike":{${peopleKeys}}}`);
    expect(JSON.stringify(template.toJSON())).toContain(`"Condition":{"ForAllValues:StringLike":{${peopleKeys}},`
      + '"ForAllValues:StringEquals":{"dynamodb:Attributes":["pk","sk","updated_by","requested_by"]},'
      + '"StringEqualsIfExists":{"dynamodb:ReturnValues":["NONE"]}}');
  });

  it('queries a workspace\'s Radar reviews and bumps its own Radar version only (R2)', () => {
    // A workspace job's Radar reviews by its owner list (R2): a Query of one workspace id's owner list and Radar
    // partitions only, never another key shape.
    const json = templateJson();
    expect(json).toMatch(/"Action":"dynamodb:Query","Condition":\{"ForAllValues:StringLike":\{"dynamodb:LeadingKeys":\["WS#ws_\?{26}#RADAR_OWNED","WS#ws_\?{26}#RADAR#\*"\]\}\},"Effect":"Allow","Resource":\{"Fn::ImportValue":"[^"]*Radar[^"]*"\},"Sid":"QueryWorkspaceRadarReviews"/);
    expect(json).toContain('"dynamodb:LeadingKeys":["SETTINGS#radar"]');
    // Radar's brand claims, R2: a workspace's own Radar version after its reviews were erased, only the version
    // row's attributes, no returned values: never the brand list or scan settings beside it.
    expect(json).toMatch(new RegExp('"ForAllValues:StringLike":\\{"dynamodb:LeadingKeys":\\["WS#[^"]*#SETTINGS#radar"\\]\\},'
      + '"ForAllValues:StringEquals":\\{"dynamodb:Attributes":\\["pk","sk","updated_at","v"\\]\\},'
      + '"StringEqualsIfExists":\\{"dynamodb:ReturnValues":\\["NONE"\\]\\}'));
  });

  it('holds exactly BatchGetItem/Query/UpdateItem on projects, never a Scan, a delete or a put (7.93.00)', () => {
    expect(allowedActions(statements(), 'dynamodb:', 'Projects'))
      .toStrictEqual(['dynamodb:BatchGetItem', 'dynamodb:Query', 'dynamodb:UpdateItem']);
    const queries = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('Projects')
      && s.actions.includes('dynamodb:Query'));
    // Query alone: on the table, of any one workspace id's partitions (7.43.00) and of the deployment's (7.48.00); and
    // (7.93.00, 3g-d2) one of gsi1-by-type, the gap check's, its one index. The registry lists the projects (a deleted
    // project's META is off the index); the index only checks it.
    expect(queries.map((s) => [s.actions, s.resource.includes('/index/')]).sort(
      (a, b) => byCodeUnit(JSON.stringify(a), JSON.stringify(b))))
      .toStrictEqual([[['dynamodb:Query'], false], [['dynamodb:Query'], false], [['dynamodb:Query'], true]]);
    expect(queries.filter((s) => s.resource.includes('/index/')).map((s) => s.resource))
      .toStrictEqual([expect.stringContaining('/index/gsi1-by-type')]);
  });

  it('batch-gets the project registry\'s rows for their key only (7.93.00, the gap check\'s lookup)', () => {
    const batches = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('Projects')
      && s.actions.includes('dynamodb:BatchGetItem'));
    expect(batches.map((s) => [s.actions, s.resource.includes('/index/')])).toStrictEqual([[['dynamodb:BatchGetItem'],
      false]]);
    expect(JSON.stringify(template.toJSON())).toContain(JSON.stringify({
      'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['PROJECT_IDS'], 'dynamodb:Attributes': ['pk', 'sk'] },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    }));
  });

  it('reads the project index for the keys of the deployment\'s live projects only (7.93.00, the gap check)', () => {
    // Its partition (never a workspace's, never a project's documents), the table's and the index's keys, and
    // SPECIFIC_ATTRIBUTES required: no project row's other attributes can be read through it.
    expect(JSON.stringify(template.toJSON())).toContain(JSON.stringify({
      'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['TYPE#PROJECT'],
        'dynamodb:Attributes': ['pk', 'sk', 'gsi1pk', 'gsi1sk'] },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    }));
  });

  it('reads voc-feedback\'s day and id indexes for a workspace\'s keys only, in the reads policy (7.96.00)', () => {
    const [, reads] = retentionManaged(template).find(([id]) => id.startsWith('RetentionWorkerRetentionReadsPolicy')) ?? [];
    const indexQueries = IamPolicySchema.parse(reads).Properties.PolicyDocument.Statement
      .filter((statement) => JSON.stringify(statement.Resource).includes('Feedback'));
    // Two Queries, each on its own index, a workspace's partitions only, its keys and its filter's attributes only
    // (the erasure's own filter), a projection required.
    // (8.00.00, G95) and the person fields a correction replaced (lambda/jobs/retention/silver_history.py)
    const filter = ['author', 'csv_row_id', 'metadata', 'replaced_person_fields', 'source_id', 'source_platform'];
    expect(indexQueries.map((statement) => [statement.Sid, statement.Action,
      /\/index\/[a-z0-9-]+/.exec(JSON.stringify(statement.Resource))?.[0], statement.Condition])).toStrictEqual([
      ['QueryWorkspaceFeedbackDays', 'dynamodb:Query', '/index/gsi1-by-date', {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`${WS}#DATE#*`] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'gsi1pk', 'gsi1sk', ...filter] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } }],
      ['QueryWorkspaceFeedbackIds', 'dynamodb:Query', '/index/gsi4-by-feedback-id', {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`${WS}#FEEDBACK#*`] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'gsi4pk', ...filter] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } }],
    ]);
    // The META's created_at (where the day walk starts), held to it and the keys, a projection required.
    expect(JSON.stringify(reads)).toContain(JSON.stringify({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'created_at'] },
      StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      Null: { 'dynamodb:Attributes': 'false' },
    }));
    // Nothing on voc-feedback's indexes in the role's own policy or the walks' (the inline quota; 7.72.00's rule).
    const elsewhere = [...Object.entries(template.findResources('AWS::IAM::Policy')), ...retentionManaged(template)]
      .filter(([id]) => /^RetentionWorkerRetention(RoleDefaultPolicy|WalksPolicy)/.test(id))
      .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement)
      .filter((statement) => JSON.stringify(statement.Resource).includes('Feedback'));
    expect(elsewhere.map((statement) => JSON.stringify(statement.Resource))
      .filter((resource) => resource.includes('/index/'))).toStrictEqual([]);
  });

  // And (7.104.00, review round 1) a product link's address and where it ended, and a product proposal's id, fields,
  // questions and sources, (7.109.01) the sources it left out, and (round 2) the product context's text fields, for
  // the address in them (lambda/jobs/retention/project_people.py).
  const PRODUCT_ERASURE_ATTRIBUTES = ['url', 'final_url', 'proposal_id', 'fields', 'questions', 'sources',
    'skipped_sources', 'product_name', 'one_liner', 'product_summary', 'target_users', 'problem_solved', 'key_features', 'differentiators',
    'known_limitations', 'non_goals', 'success_metrics', 'free_form_notes'];

  it('queries exactly these project partitions: one workspace id\'s and the deployment\'s, its registries included', () => {
    const json = templateJson();
    expect(json).toContain(JSON.stringify({ 'ForAllValues:StringLike': {
      'dynamodb:LeadingKeys': [`${WS}#PROJECT_IDS`, `${WS}#PROJECT#*`, `${WS}#DCOMMENTS#*`, `${WS}#DOCSHARE_IDS`,
        // (8.00.00, Q6) and its document versions, whose saved revisions the lineage passes read
        `${WS}#DOCSHARE#*`, `${WS}#LIBRARY`, `${WS}#DOCUMENT_VERSIONS#PROJECT#*`],
    } }));
    // The deployment's: its own partitions and its registries, each read only for the attributes the erasure and
    // the lineage marks read (7.48.00).
    expect(json).toContain(JSON.stringify({
      // And (7.62.00) the Documents Library's items, for the address in their metadata (title, source, tags, and the
      // names of who made and changed it).
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PROJECT#*', 'DCOMMENTS#*', 'DOCSHARE#*', 'PROJECT_IDS',
        'DOCSHARE_IDS', 'COMMENT_SERIES_IDS', 'LIBRARY', 'DOCUMENT_VERSIONS#PROJECT#*'] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': DEPLOYMENT_QUERY_ATTRIBUTES },
      // A Query naming no attribute would pass ForAllValues and read whole rows: SPECIFIC_ATTRIBUTES is required.
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    }));
    // Exactly these, by the walk that reads each (a new attribute is a wider grant: it is added here too, with why).
    expect(new Set(DEPLOYMENT_QUERY_ATTRIBUTES)).toStrictEqual(new Set([
      // (7.498.00) a copied persona's provenance, for its copier (lambda/jobs/retention/person_walks.py).
      'copied_from',
      // (8.00.00, Q5) a document's text, for the reviews it cites (lambda/jobs/retention/lineage_text.py), and (Q7)
      // a persona's quotes and a persona revision's persona, for the reviews they name (lineage_personas.py)
      'persona', 'quotes', 'analysis', 'content',
      // (8.00.00, G75) a document's derivation, for its board requests (lambda/jobs/retention/lineage.py)
      'derivation',
      // The lineage marks' id lists and mark, and the registries walk's counts.
      'erased_evidence', 'evidence_updates', 'input_feature_request_ids', 'evidence_feedback_ids', 'input_feedback_ids',
      'projects_found', 'series_found', 'links_found', 'release', 'completed_at', 'deletion_started_at', 'deleted_at',
      // (7.62.00) the Documents Library's items' metadata, and the product documents' (PRODUCT_ERASURE_ATTRIBUTES).
      'updated_by', 'created_by', 'tags', 'source', 'title', ...PRODUCT_ERASURE_ATTRIBUTES, 'filename',
      's3_extracted_key', 'status', 'content_type', 's3_raw_key',
      // (8.00.00, G90) the people fields and a thread's text, for the address in them (lambda/shared/erasure_redact.py)
      'research_notes', 'members', 'owner_email', 'project_id', 'revoked', 'revoked_by', 'created_by_name', 'audience',
      'text', 'status_by', 'replies', 'author', 'sk', 'pk',
    ]));
  });

  it('asks for no returned values on its attribute-limited updates: the two on projects, the membership one, the participants two, a workspace\'s Radar version and the Radar and agents person fields (VBF-2)', () => {
    // An UpdateItem limited to some attributes could otherwise read the whole row back (ALL_OLD, ALL_NEW).
    const policy = JSON.stringify(template.toJSON().Resources);
    const noReturn = JSON.stringify({ StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] } }).slice(1, -1);
    // The scheduled jobs' run-row puts carry it too, one each (3h-M1 item 6: scheduled-run-records.test.ts), each
    // naming their partition once (8.00.00: each its own job's, `MIGRATION#job_runs#<job>`): left out, the stack's
    // other ones are this worker's eight.
    const runRecords = policy.split('"MIGRATION#job_runs#').length - 1;
    // (7.498.00: and three more people fields, a journal line, a plan's approver, a persona's copier; W7b item 6: a
    // conversation's and a memory's redaction. 8.00.00: G99's product text, G104's audit id replacement and G75's
    // persona job results; G83's board sign-up addresses ask it beside a Select condition, so not in this spelling;
    // review retention-04 #2's journal event put, retention-plan-steps.ts; Q6's saved revisions' text.)
    expect(policy.split(noReturn).length - 1 - runRecords).toBe(18);
    const limited = statements().filter((s) => s.effect === 'Allow' && s.actions.includes('dynamodb:UpdateItem')
      && ['Projects', 'Workspaces', 'Participants'].some((table) => s.resource.includes(table)));
    // (7.539.00: and default's saved review link rows', whose no-return condition sits beside its Select one; 8.00.00:
    // G99's product text, G104's audit id replacement and G83's board sign-up addresses; Q6's saved revisions' text.)
    expect(limited).toHaveLength(11);
  });

  it('erases participants with exactly the participant erasure\'s calls, each pinned to its partitions (7.72.00)', () => {
    expect(worker().Environment.Variables).toHaveProperty('PARTICIPANTS_TABLE');
    const onParticipants = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('Participants')
      && s.actions.some((a) => a.startsWith('dynamodb:')));
    // No Scan: each write in a statement of its own on the table (the role's own policy), then the reads together on
    // the table and the people index's Query (the walks' policy). BatchWriteItem would also allow puts in its
    // partitions (IAM cannot tell a batch's deletes from its puts); the code sends deletes only.
    const byStatement = (a: unknown, b: unknown) => byCodeUnit(JSON.stringify(a), JSON.stringify(b));
    expect(onParticipants.map((s) => [[...s.actions].sort(byCodeUnit), s.resource.includes('/index/')]).sort(byStatement))
      .toStrictEqual([
        [['dynamodb:PutItem'], false], [['dynamodb:UpdateItem'], false], [['dynamodb:UpdateItem'], false],
        [['dynamodb:DeleteItem'], false],
        [['dynamodb:BatchWriteItem'], false], [['dynamodb:Query'], true], [['dynamodb:Query'], true],
        [['dynamodb:GetItem'], false],
        [['dynamodb:ConditionCheckItem', 'dynamodb:GetItem', 'dynamodb:Query'], false],
        // (8.00.00, G83) a list board's sign-up addresses, read and removed (`EraseBoardSignupAddresses`)
        [['dynamodb:GetItem', 'dynamodb:UpdateItem'], false],
      ].sort(byStatement));
    const json = templateJson();
    const keys = (partitions: string[]) => JSON.stringify({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } });
    for (const partitions of [
      ['EMAIL#*', 'PERSON#*', `${WS}#EMAIL#*`, `${WS}#PERSON#*`],
      ['AUDIT#tombstone#participant', 'AUDIT#delete'],
      // (7.480.00: a workspace person's tokens, TOKEN#*, each released only while it names the workspace)
      ['EMAIL#*', 'PERSON#*', 'LIST#*', 'TOKEN#*', `${WS}#EMAIL#*`, `${WS}#PERSON#*`, `${WS}#LIST#*`, `${WS}#PARTICIPANTS`],
      ['TOKEN#*', 'PROJECT#*', 'PERSON#*', `${WS}#PROJECT#*`, `${WS}#PERSON#*`],
    ]) {
      expect(json).toContain(keys(partitions));
    }
    // The updates: a person's lists, a list's count, an ask recipient's token hash and error, nothing returned (a
    // workspace's ask's recipient too since 7.454.00's erasure of a workspace person's asks, granted in 7.480.00).
    expect(json).toContain(JSON.stringify({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PERSON#*', 'LIST#*', 'ASK#*', `${WS}#PERSON#*`,
        `${WS}#LIST#*`, `${WS}#ASK#*`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'list_ids', 'member_count',
        'response_token_hash', 'error'] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    }));
  });

  it('reads the participants\' people index for its key alone, and a participant\'s tombstone only (7.72.00)', () => {
    const json = templateJson();
    // The people index's Query: its partitions, the key it reads and the table's and index's keys only (the table's sk
    // too since 7.610.00: DynamoDB counts every key attribute), SPECIFIC_ATTRIBUTES required.
    expect(json).toContain(JSON.stringify({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PEOPLE', `${WS}#PEOPLE`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'gsi1pk', 'gsi1sk'] },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    }));
    // The GetItem of a participant's tombstone the workspace layer's put asks back (ALL_OLD on a taken key).
    expect(json).toContain(JSON.stringify({
      'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['AUDIT#tombstone#participant'] } }));
  });

  it('reads the asks\' listing for each ask\'s key and its sender\'s address alone and removes only that address, in the reads policy (an erasure of a sender)', () => {
    const [, reads] = retentionManaged(template).find(([id]) => id.startsWith('RetentionWorkerRetentionReadsPolicy')) ?? [];
    const [asks] = IamPolicySchema.parse(reads).Properties.PolicyDocument.Statement
      .filter((statement) => statement.Sid === 'QueryParticipantAsksListing');
    expect([asks?.Action].flat()).toStrictEqual(['dynamodb:Query']);
    expect(JSON.stringify(asks?.Resource)).toContain('/index/gsi1');
    expect(asks?.Condition).toStrictEqual({
      // (7.481.00: a workspace's listing too, WS#{one id}#ASKS: the erasure clears a sender's address in each)
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['ASKS', `WS#ws_${'?'.repeat(26)}#ASKS`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'gsi1pk', 'gsi1sk', 'created_by_email'] },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    });
    // And its removal: an update of an ask's rows naming that address alone, nothing returned (no person or list row).
    expect(JSON.stringify(reads)).toContain(JSON.stringify({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['ASK#*', `WS#ws_${'?'.repeat(26)}#ASK#*`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'created_by_email'] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    }));
  });

  it('keeps every delete and put in its own inline policy; the walks\' managed policy reads and updates only (7.72.00; the engineering build: its own engineering test below)', () => {
    const managed = retentionManaged(template);
    // Policies of its own (7.84.00: the reads policy too), never a CDK overflow (which would move the role's last
    // statements, deletes included).
    // (7.582.00: the S3 listings in a policy of their own, reads only.)
    // (8.00.00: and the role's Denies, `<role>DeniesPolicy`: the guards' and the import originals', no Allow.)
    expect(managed.map(([id]) => id.replace(/[0-9A-F]{8}$/, '')).sort(byCodeUnit)).toStrictEqual([
      'RetentionWorkerRetentionListingsPolicy', 'RetentionWorkerRetentionMigrationPolicy',
      'RetentionWorkerRetentionPeopleFieldsPolicy', 'RetentionWorkerRetentionReadsPolicy',
      'RetentionWorkerRetentionReviewCopiesPolicy', 'RetentionWorkerRetentionRoleDeniesPolicy',
      // (8.00.00, M3b) the Silver pass's Comprehend and pinned Claude line (retention-silver-pii.ts)
      'RetentionWorkerRetentionSilverPassPolicy', 'RetentionWorkerRetentionWalksPolicy']);
    // (8.00.00, W7b: and the self hand-over's invoke, in the listings policy, beside the Radar Scan and the keys-only
    // listings; the Radar version bump in the walks policy.)
    const allowed = managed.flatMap(([, resource]) => allowedIn(resource));
    // (8.00.00, G210: and the quarantine's messages read by version, in the listings policy: retention-quarantine.ts)
    expect([...new Set(allowed)].sort(byCodeUnit)).toStrictEqual(['bedrock:InvokeModel', 'cognito-idp:AdminGetUser',
      'comprehend:DetectPiiEntities', 'dynamodb:BatchGetItem',
      'dynamodb:ConditionCheckItem', 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:Scan', 'dynamodb:UpdateItem',
      'lambda:InvokeFunction', 's3:GetObject', 's3:GetObjectVersion', 's3:ListBucketMultipartUploads',
      's3:ListBucketVersions', 'sqs:DeleteMessage', 'sqs:GetQueueAttributes', 'sqs:ReceiveMessage', 'sqs:SendMessage']);
    // (8.00.00, G119: the failure record's send, in the migration policy; G113: the plans' Scan, there too; the
    // review's cdk-iam-06: the Silver rewrite queue's consume, there too: its DeleteMessage acknowledges a delivery,
    // no customer data, and is held to that queue by the test below.)
    expect(overflowPolicies(template)).toStrictEqual([]);
  });

  const readsPolicy = () =>
    retentionManaged(template).find(([id]) => id.startsWith('RetentionWorkerRetentionReadsPolicy'))?.[1];
  /** The tables of the role's Denies whose Sid starts with `sid`, as JSON: (8.00.00) the Denies of the reads policy's
   *  grants are in the role's Denies policy (lib/utils/role-denies.ts), the reads policy being the role's alone. */
  const readsDenyTables = (sid: string): string => IamPolicySchema.parse(retentionManaged(template)
    .find(([id]) => id.startsWith('RetentionWorkerRetentionRoleDeniesPolicy'))?.[1]).Properties.PolicyDocument
    .Statement.filter((statement) => statement.Effect === 'Deny' && (statement.Sid ?? '').startsWith(sid))
    .map((statement) => JSON.stringify(statement.Resource)).join();

  it('holds the boards\' and memberships\' reads and updates in a reads policy of its own, attached to the role alone (7.84.00)', () => {
    const reads = readsPolicy();
    // Reads and the de-identifying updates only, and (7.170.00) the directory's one-account lookup; (8.00.00) the
    // product documents' and the kept Silver versions' reads, moved from the walks' policy, at its quota.
    expect([...new Set(allowedIn(reads))].sort(byCodeUnit)).toStrictEqual(['cognito-idp:AdminGetUser',
      'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:Scan', 'dynamodb:UpdateItem', 's3:GetObject']);
    expect(JSON.stringify(reads)).toContain(`"Roles":[{"Ref":"${worker().Role['Fn::GetAtt'][0]}"}]`);
  });

  // The audit-row guard: the boards and the memberships it updates get the full Deny (no audit row is the worker's
  // there); in voc-participants it is named a writer of the role's two partitions (lib/utils/audit-row-guard.ts), so
  // its Denies there are the change Deny and the other-partition one, never a Deny of the role's own puts
  // (retention-policy-evaluation.test.ts evaluates them together).
  it('denies in the reads policy the participants\' audit changes and other partitions, never the role\'s own puts', () => {
    expect(readsDenyTables('DenyAuditRowWritesByNonWriters')).not.toContain('Participants');
    expect(readsDenyTables('DenyAuditRowChanges')).toContain('Participants');
    expect(readsDenyTables('DenyAuditRowWritesOutsideOwnPartition')).toContain('Participants');
  });

  it('puts the boards\' table in the change-but-id Deny of the reads policy, not the full one (8.00.00, G104)', () => {
    // No put, no change but the +1 records' id replacement.
    expect(readsDenyTables('DenyAuditRowChangesButIdReplacement2')).toContain('FeatureRequests');
    expect(readsDenyTables('DenyAuditRowWritesByNonWriters')).not.toContain('FeatureRequests');
  });

  it('never scans projects: the Scan fallback\'s grant is gone (7.93.00, 3g-d2)', () => {
    const scans = statements().filter((s) => s.resource.includes('Projects') && s.actions.some(
      (a) => a === 'dynamodb:Scan' || a === 'dynamodb:*'));
    expect(scans.filter((s) => s.effect === 'Allow')).toStrictEqual([]);
    expect(JSON.stringify(template.toJSON())).not.toContain('ScanDeploymentReviewRows');
  });

  it('reads and updates feature requests, and puts / deletes only under FR#* and a workspace\'s WS#{ws}#FR#* (it re-keys an erased +1)', () => {
    expect(allowedActions(statements(), 'dynamodb:', 'FeatureRequests')).toStrictEqual([
      'dynamodb:DeleteItem', 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:Scan',
      'dynamodb:UpdateItem',
    ]);
    const writes = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('FeatureRequests')
      && s.actions.some((a) => a === 'dynamodb:PutItem' || a === 'dynamodb:DeleteItem'));
    expect(writes.map((s) => [...s.actions].sort(byCodeUnit).join(','))).toStrictEqual(['dynamodb:DeleteItem,dynamodb:PutItem']);
    // 7.491.00's B4a: a workspace's request partitions too, held to a workspace id's shape (ws_ and 26 characters).
    const partitions = JSON.stringify(['FR#*', `WS#ws_${'?'.repeat(26)}#FR#*`]);
    expect(JSON.stringify(template.toJSON())).toContain(`"dynamodb:LeadingKeys":${partitions}`);
    // A wildcard needs a StringLike-family operator: StringEquals would deny every re-key at runtime.
    expect(JSON.stringify(template.toJSON())).toContain(`"ForAllValues:StringLike":{"dynamodb:LeadingKeys":${partitions}}`);
  });

  it('queries a workspace\'s request listing for its keys alone, never the deployment\'s (7.506.00, B4b)', () => {
    const listing = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('FeatureRequests')
      && s.resource.includes('/index/'));
    expect(listing.map((s) => [s.actions, /\/index\/[a-z0-9-]+/.exec(s.resource)?.[0]]))
      .toStrictEqual([[['dynamodb:Query'], '/index/gsi1']]);
    const text = JSON.stringify(template.toJSON());
    expect(text).toContain(JSON.stringify({
      // 8.00.00 (G83): and its boards' listing (a list board's audience)
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#ws_${'?'.repeat(26)}#FRS`, `WS#ws_${'?'.repeat(26)}#BOARDS`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'gsi1pk', 'gsi1sk'] },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } }));
  });

  it('scans workspaces and updates only email and name under WS#* (it de-identifies membership rows)', () => {
    // GetItem: a META's status only, before an erasure takes a workspace's export lock (jobs/retention/exports.py).
    // Query: the platform's `WORKSPACES` listing only (7.43.00: an erasure by email walks every listed workspace).
    // PutItem: a workspace erasure job's review lists in its own audit only (8.00.00, the test below).
    expect(allowedActions(statements(), 'dynamodb:', 'Workspaces'))
      .toStrictEqual(['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query', 'dynamodb:Scan', 'dynamodb:UpdateItem']);
    const update = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('Workspaces')
      && s.actions.includes('dynamodb:UpdateItem'));
    // 7.539.00: and default's saved review link rows' (GetItem and UpdateItem of a workspace partition, the keys and
    // link only, while M3's freeze stands: processing-stack-retention-saved-links.test.ts)
    // (8.00.00, G104) and a +1 delete record's workspace copy, its id replaced (`AUDIT#WS#{one id}`, the migration policy)
    expect(update.map((s) => s.actions.join(' ')).sort((a, b) => a.localeCompare(b))).toStrictEqual(
      ['dynamodb:GetItem dynamodb:UpdateItem', 'dynamodb:UpdateItem', 'dynamodb:UpdateItem']);
    expect(JSON.stringify(template.toJSON())).toContain(
      '{"ForAllValues:StringLike":{"dynamodb:LeadingKeys":["WS#*"]},'
      + '"ForAllValues:StringEquals":{"dynamodb:Attributes":["email","name","pk","sk"]},'
      + '"StringEqualsIfExists":{"dynamodb:ReturnValues":["NONE"]}}');
    expect(worker().Environment.Variables).toHaveProperty('WORKSPACES_TABLE');
  });

  it('queries workspaces only in the platform\'s WORKSPACES listing (an erasure by email walks every listed workspace)', () => {
    // The listing's partition, on the table and (8.00.00, W7b) on its by-id index, which the walk pages by id.
    const query = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('Workspaces')
      && s.actions.includes('dynamodb:Query'));
    // (8.00.00: in the listings policy; Q7: one statement on the table and the index, which differed only by resource)
    expect(query.map((s) => [s.actions, s.resource.includes('/index/gsi1-listing-by-id'),
      s.resource.includes('"Fn::ImportValue"')])).toStrictEqual([[['dynamodb:Query'], true, true]]);
    const listing = '{"ForAllValues:StringEquals":{"dynamodb:LeadingKeys":["WORKSPACES"]}}';
    expect(JSON.stringify(template.toJSON())).toContain(listing);
  });

  it('deletes objects and versions under raw/*, silver/* and each workspace\'s raw, silver and exports only, and lists versions of those prefixes only', () => {
    const s3 = statements().filter((s) => s.effect === 'Allow' && s.actions.some((a) => a.startsWith('s3:')));
    // (in any order: CDK packs a role's statements into its policy and an overflow policy by size)
    // (8.00.00, G210) the quarantine's own three (retention-quarantine.ts, held there by retention-quarantine.test.ts):
    // its delete, its version listing and its reads.
    expect(s3.map((s) => [...s.actions].sort(byCodeUnit).join(',')).sort(byCodeUnit)).toStrictEqual([
      's3:AbortMultipartUpload',
      's3:DeleteObject,s3:DeleteObjectVersion',
      's3:DeleteObject,s3:DeleteObjectVersion',
      's3:GetObject',
      // (8.00.00, G91, G92) the whole-file originals' read and rewrite (retention-whole-files.ts, held there)
      's3:GetObject',
      // (8.00.00, G95) the kept Silver versions' read (`ReadSilverHistory`, held by the test below)
      's3:GetObject',
      's3:GetObject,s3:GetObjectVersion',
      's3:ListBucketMultipartUploads',
      's3:ListBucketVersions',
      's3:ListBucketVersions',
      's3:PutObject',
      // (8.00.00) the pending window's redacted Silver versions (retention-silver-redaction.test.ts holds it)
      's3:PutObject',
    ]);
    const objectPaths = [...itemAt(s3, 0).resource.matchAll(/"\/([^"]*)"/g)].flatMap((match) => match[1] ?? []);
    // One workspace id per pattern (`ws_` + 26 `?`): IAM's `*` would also match `/`.
    const ws = `ws/ws_${'?'.repeat(26)}`;
    expect(objectPaths).toStrictEqual(['raw/*', 'silver/*', `${ws}/raw/*`, `${ws}/silver/*`, `${ws}/exports/*`]);
    expect(JSON.stringify(template.toJSON())).toContain(
      `"s3:prefix":["raw/*","silver/*","${ws}/raw/*","${ws}/silver/*","${ws}/exports/*"]`);
  });

  it('reads objects only under the product documents and the library\'s text (an erasure by email looks there)', () => {
    // (8.00.00, G210: the quarantine's reads, of its own places, are held by retention-quarantine.test.ts.)
    // (8.00.00: the whole files' read, of their own folders, is held by retention-whole-files.test.ts.)
    const reads = statements().filter((s) => s.effect === 'Allow' && s.actions.includes('s3:GetObject')
      && !s.resource.includes('quarantine/') && !s.resource.includes('csv_upload/'));
    // A workspace's text uploads and extracted text (7.43.00); the deployment's extracted text only (7.48.00); the
    // Documents Library's extracted text, never an original (7.62.00). (8.00.00, G95) And the kept Silver versions of
    // the items whose person value a correction replaced, of the Silver prefixes alone (lambda/jobs/retention/
    // silver_history.py), in either order.
    expect(reads.map((s) => [s.actions, [...s.resource.matchAll(/"\/([^"]*)"/g)].flatMap((match) => match[1] ?? [])])
      .sort((a, b) => byCodeUnit(JSON.stringify(a), JSON.stringify(b))))
      .toStrictEqual([[['s3:GetObject'], ['silver/*', `ws/ws_${'?'.repeat(26)}/silver/*`]],
        [['s3:GetObject'], [`ws/ws_${'?'.repeat(26)}/projects/*/product_docs/raw/*.md`,
          `ws/ws_${'?'.repeat(26)}/projects/*/product_docs/raw/*.txt`,
          `ws/ws_${'?'.repeat(26)}/projects/*/product_docs/extracted/*`, 'projects/*/product_docs/extracted/*',
          'library/*/extracted', `ws/ws_${'?'.repeat(26)}/library/*/extracted`]]]);
  });

  it('updates projects in its statements, each on the deployment\'s and one workspace\'s partitions of its rows only', () => {
    const updates = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('Projects')
      && s.actions.includes('dynamodb:UpdateItem'));
    // (7.498.00: a third, a persona's copier, pinned by retention-people-fields.test.ts; 8.00.00, G99: a fourth, the
    // product rows' text, below; Q6: a fifth, the saved revisions' text, below.)
    expect(updates.map((s) => s.actions)).toStrictEqual([['dynamodb:UpdateItem'], ['dynamodb:UpdateItem'],
      ['dynamodb:UpdateItem'], ['dynamodb:UpdateItem'], ['dynamodb:UpdateItem']]);
    const json = templateJson();
    // 7.48.00: no lineage pass Scans, so the marks are pinned to the project partitions (no longer any partition).
    expect(json).toContain(JSON.stringify({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PROJECT#*', `${WS}#PROJECT#*`] },
      // (8.00.00, G75) and a document's derivation (lineage.py); (Q5) and its text, its erased citations taken out;
      // (Q7) and a persona's quotes, an erased review's taken out
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'input_feedback_ids',
        'evidence_feedback_ids', 'input_feature_request_ids', 'evidence_updates', 'erased_evidence', 'derivation',
        'content', 'analysis', 'quotes'] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    }));
    expect(json).toContain(JSON.stringify({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PROJECT#*', 'DCOMMENTS#*', 'DOCSHARE#*', `${WS}#PROJECT#*`,
        `${WS}#DCOMMENTS#*`, `${WS}#DOCSHARE#*`] },
      // (8.00.00, G90) and a thread's text
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'author', 'replies', 'status_by', 'text', 'audience',
        'created_by_name', 'revoked_by', 'revoked', 'owner_email', 'members', 'research_notes'] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    }));
    // (8.00.00, G99) the product rows' text (lambda/jobs/retention/product_text.py), the projects' partitions only.
    expect(json).toContain(JSON.stringify({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['PROJECT#*', `${WS}#PROJECT#*`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'filename', 'url', 'final_url', 'title',
        'fields', 'questions', 'sources', 'skipped_sources', 'product_name', 'one_liner', 'product_summary',
        'target_users', 'problem_solved', 'key_features', 'differentiators', 'known_limitations', 'non_goals',
        'success_metrics', 'free_form_notes'] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    }));
  });

  it('rewrites a saved revision\'s text or persona and its mark only, on the version partitions only (Q6, Q7)', () => {
    // lambda/jobs/retention/lineage.py `_versions_page` and (Q7) `_persona_revisions_page`; the grant is
    // retention-review-copies.ts'.
    expect(templateJson()).toContain(JSON.stringify({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['DOCUMENT_VERSIONS#PROJECT#*',
        `${WS}#DOCUMENT_VERSIONS#PROJECT#*`] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'content', 'erased_evidence', 'persona'] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    }));
  });

  it('aborts open multipart uploads under each workspace\'s exports only, and lists the bucket\'s upload keys (no data)', () => {
    const s3 = statements().filter((s) => s.effect === 'Allow'
      && s.actions.some((a) => a === 's3:AbortMultipartUpload' || a === 's3:ListBucketMultipartUploads'));
    const ws = `ws/ws_${'?'.repeat(26)}`;
    // ListBucketMultipartUploads takes no s3:prefix condition: the bucket itself, unconditioned (retention-worker.ts).
    expect(s3.map((s) => [...s.resource.matchAll(/"\/([^"]*)"/g)].flatMap((match) => match[1] ?? [])))
      .toStrictEqual([[`${ws}/exports/*`], []]);
  });

  it('carries one Deny of its own: no delete of a workspace\'s S3 import originals (listed for review, never deleted)', () => {
    // Whole-file uploads are reached only by a whole-source erasure (in code); a workspace's import originals by none.
    const denies = statements().filter((s) => s.effect === 'Deny' && s.actions.some((a) => a.startsWith('s3:')));
    expect(denies.map((s) => [...s.actions].sort(byCodeUnit))).toStrictEqual([['s3:DeleteObject', 's3:DeleteObjectVersion']]);
    const objectPaths = [...itemAt(denies, 0).resource.matchAll(/"\/([^"]*)"/g)].flatMap((match) => match[1] ?? []);
    expect(objectPaths).toStrictEqual([`ws/ws_${'?'.repeat(26)}/raw/s3_import/*`]);
  });

  it('may invoke only itself, by an unqualified colon-form ARN, and the users API', () => {
    // (8.00.00, G120, G79) and the users API, by name, which deletes the erased person's accounts (accounts.py).
    const usersApi = (s: { actions: string[]; resource: string }) => s.actions.includes('lambda:InvokeFunction')
      && s.resource.includes(':function:voc-users-api-');
    expectSelfInvokeOnly(statements().filter((s) => !usersApi(s)), 'voc-retention-');
    expect(statements().filter(usersApi).map((s) => [s.actions, s.resource.includes('function/')]))
      .toStrictEqual([[['lambda:InvokeFunction'], false]]);
    expect(statements().filter((s) => s.actions.includes('lambda:InvokeFunction') && s.resource.includes('*'))).toStrictEqual([]);
  });

  it('cannot reach Bedrock, SQS, other tables or anything with a wildcard action', () => {
    // voc-agents only through the people fields' three statements (VBF-2 part b), pinned exactly in the next test.
    // (8.00.00, W7b) voc-conversations and voc-memory only through the erased person's own partitions, the test below.
    // (8.00.00, G101) SQS only to queue a redacted memory's re-embedding, the next test; (8.00.00, G119) and to send
    // its own failure record (processing-stack-retention-failures.test.ts pins it). (8.00.00, M3b) Bedrock only to
    // invoke the Silver pass's Haiku line, never to stream (retention-silver-pii.test.ts pins its three parts).
    const failureRecord = (s: { actions: string[]; resource: string }) =>
      s.actions.join() === 'sqs:SendMessage' && s.resource.includes('RetentionWorkerFailures');
    const silverPass = (s: { actions: string[]; resource: string }) =>
      s.actions.join() === 'bedrock:InvokeModel' && s.resource.includes('claude-haiku')
      && !/claude-(sonnet|opus)/.test(s.resource);
    // (8.00.00, G75) voc-jobs only through a persona job's result, its Query and update (retention-review-copies.test.ts
    // holds them to their partitions and attribute).
    const jobResult = (s: NormalizedStatement) => reachesTable(s, ['Jobs'])
      && ['dynamodb:Query', 'dynamodb:UpdateItem'].includes(s.actions.join());
    // (8.00.00, the review's cdk-iam-06) the Silver rewrite queue it consumes (retention-rewrite-queue.test.ts).
    const rewriteIntake = (s: NormalizedStatement) => s.resource.includes('SilverRewriteQueue')
      && s.actions.join() === 'sqs:ReceiveMessage,sqs:DeleteMessage,sqs:GetQueueAttributes';
    const offenders = statements().filter((s) => !failureRecord(s) && !silverPass(s) && !jobResult(s)
      && !rewriteIntake(s) && (s.actions.some((a) =>
      a.startsWith('bedrock:') || (a.startsWith('sqs:') && !s.resource.includes('MemoryExtractQueue')) || a.endsWith(':*'))
      || reachesTable(s, ['Jobs'])));
    expect(offenders).toStrictEqual([]);
  });

  it('sends to the memory-extract queue and its own failure queue only, SendMessage alone, and consumes the Silver rewrite queue alone (8.00.00, G101, G119, cdk-iam-06)', () => {
    const onQueues = statements().filter((s) => s.actions.some((a) => a.startsWith('sqs:')));
    expect(onQueues.map((s) => [s.effect, s.actions, ['MemoryExtractQueue', 'RetentionWorkerFailures', 'SilverRewriteQueue']
      .filter((queue) => s.resource.includes(queue))]).sort((a, b) => byCodeUnit(JSON.stringify(a), JSON.stringify(b))))
      .toStrictEqual([
        ['Allow', ['sqs:ReceiveMessage', 'sqs:DeleteMessage', 'sqs:GetQueueAttributes'], ['SilverRewriteQueue']],
        ['Allow', ['sqs:SendMessage'], ['MemoryExtractQueue']],
        ['Allow', ['sqs:SendMessage'], ['RetentionWorkerFailures']]]);
    expect(worker().Environment.Variables).toHaveProperty('MEMORY_EXTRACT_QUEUE_URL');
  });

  it('deletes in voc-conversations and voc-memory only the erased person\'s own partitions (W7b)', () => {
    const onThem = statements().filter((s) => reachesTable(s, ['Memory', 'Conversations']))
      .map((s) => [s.actions.join(','), s.resource.includes('Conversations'), s.resource.includes('Memory')]);
    // One DeleteItem on both (the inline policy); the rest reads and updates (retention-review-copies.test.ts).
    expect(onThem.filter(([actions]) => String(actions).includes('Delete'))).toStrictEqual([
      ['dynamodb:DeleteItem', true, true]]);
    const json = templateJson();
    expect(json).toContain(JSON.stringify({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [
      'USER#*', `WS#ws_${'?'.repeat(26)}#USER#*`, `WS#ws_${'?'.repeat(26)}#CONVERSANTS`, 'MEM#user#*',
      `WS#ws_${'?'.repeat(26)}#MEM#user#*`] } }));
  });

  it('reaches voc-agents in every build for the people fields only: the listing\'s ids, each partition\'s keys and people fields, and their clearing (REMOVE, or SET to "Team member") (VBF-2 part b)', () => {
    // (8.00.00, G113) Beside them only the layout backfills' Scan and put, pinned by retention-layout-backfills.test.ts.
    const onAgents = statements().filter((s) => s.effect === 'Allow' && s.resource.includes('Agents')
      && !LAYOUT_BACKFILL_ACTIONS.includes(s.actions.join()));
    // (7.498.00: then a run journal's Query and update and a plan's approver's update, pinned by
    // retention-people-fields.test.ts.)
    // (8.00.00, G68, G69) and a workspace's plans by its registry (Query, GetItem) and the approver's cap row, its key
    // read and the row deleted (retention-people-fields.ts, retention-worker.ts PLAN_CAP_PARTITIONS); (G90) a plan's
    // rows read for their text (a Query; the approver's update rewrites it); (review retention-04 #2) a waiting step's
    // decline and its journal counter (an update; its event's put is filtered with the backfills', both PutItem alone:
    // retention-plan-steps.test.ts pins it).
    expect(onAgents.map((s) => [...s.actions].join(',')).sort(byCodeUnit)).toStrictEqual(
      ['dynamodb:DeleteItem', 'dynamodb:GetItem', 'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:Query',
        'dynamodb:Query', 'dynamodb:Query', 'dynamodb:Query', 'dynamodb:UpdateItem', 'dynamodb:UpdateItem', 'dynamodb:UpdateItem',
        'dynamodb:UpdateItem']);
    const json = templateJson();
    const people = '["pk","sk","created_by","updated_by","paused_by","by","username","requested_by",'
      + '"updated_by_username","archived_by","saved_by","saved_by_username","decision","migration_paused",'
      + '"owner_sub","owner_username","enabled"';
    const partitions = '["AGENT#*","WORKFLOW#*","WS#ws_??????????????????????????#AGENT#*",'
      + '"WS#ws_??????????????????????????#WORKFLOW#*"]';
    // The Query reads the people fields, the owner and whether it is on; the update also turns the pause off (b2).
    expect(json).toContain(`"ForAllValues:StringLike":{"dynamodb:LeadingKeys":${partitions}},`
      + `"ForAllValues:StringEquals":{"dynamodb:Attributes":${people}]},"StringEquals":{"dynamodb:Select":"SPECIFIC_ATTRIBUTES"}`);
    expect(json).toContain(`"ForAllValues:StringLike":{"dynamodb:LeadingKeys":${partitions}},`
      + `"ForAllValues:StringEquals":{"dynamodb:Attributes":${people},"paused","paused_at"]},`
      + '"StringEqualsIfExists":{"dynamodb:ReturnValues":["NONE"]}');
    // (8.00.00, G69) and a hidden plan's listing, `PLANSHIDDEN#*`
    expect(json).toContain('"dynamodb:LeadingKeys":["AGENTS","WORKFLOWS","WS#ws_??????????????????????????#AGENTS",'
      + '"WS#ws_??????????????????????????#WORKFLOWS","PLANS#*","PLANSHIDDEN#*"]},"ForAllValues:StringEquals":{"dynamodb:Attributes":'
      + '["agent_id","workflow_id","pk","sk","gsi1pk","gsi1sk"]}');
  });

  it('is handed voc-agents in every build, for the people fields (VBF-2 part b)', () => {
    expect(worker().Environment.Variables).toHaveProperty('AGENTS_TABLE');
  });

  it('is handed no engineering table, and holds no grant there, without the engineering agents', () => {
    expect(worker().Environment.Variables).not.toHaveProperty('ENGINEERING_TABLE');
    expect(statements().filter((s) => s.resource.includes('Engineering'))).toStrictEqual([]);
  });

  it('is handed the user pool in every build, and looks the erased address up with one AdminGetUser, never a listing (7.170.00)', () => {
    // The prioritization ballots' person (lambda/jobs/retention/board_ballots.py): without USER_POOL_ID the phase
    // would not apply in a build without the engineering agents.
    expect(worker().Environment.Variables).toHaveProperty('USER_POOL_ID');
    expectOneAdminGetUserOnThePool(template, worker().Role['Fn::GetAtt'][0]);
    // In the reads policy, never the role's own (which keeps the deletes and audit puts, near its size).
    const [, reads] = retentionManaged(template).find(([id]) => id.startsWith('RetentionWorkerRetentionReadsPolicy')) ?? [];
    expect(JSON.stringify(reads)).toContain('"Sid":"GetUserForErasure"');
  });

  it('bundles the engineering memory\'s erasure and nothing else of the engineering tree (7.84.00)', () => {
    const excludes = [...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES, ...RETENTION_OWN_EXCLUDES];
    const ignored = (path: string) => IgnoreStrategy.git('/root', excludes).ignores(`/root/${path}`);
    for (const file of RETENTION_ENGINEERING_FILES) expect(ignored(file)).toBe(false);
    for (const kept of ['jobs/retention/handler.py', 'jobs/__init__.py', 'shared/aws.py']) expect(ignored(kept)).toBe(false);
    for (const out of ['engineering/agent_memory/store.py', 'engineering/agent_memory/model.py',
      'engineering/runtime/runs.py', 'engineering/connectors/identity.py', 'jobs/workspace_delete/handler.py',
      'api/settings_handler.py', 'agents/heartbeat/issues.py', 'engineering/agent_memory/test/test_store.py']) {
      expect(ignored(out)).toBe(true);
    }
  });

  it('runs daily in retention mode', () => {
    const rules = scheduleRules(template, 'RetentionWorkerRetentionSchedule').map((rule) => RuleSchema.parse(rule).Properties);
    expect(rules).toHaveLength(1);
    expect(itemAt(rules, 0).ScheduleExpression).toBe('cron(15 4 * * ? *)');
    expect(JSON.parse(itemAt(itemAt(rules, 0).Targets, 0).Input ?? '{}')).toStrictEqual({ mode: 'retention' });
  });
});

describe('voc-retention with the engineering agents (projects 3g3-b)', () => {
  let engineering: Template;
  beforeAll(() => {
    engineering = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true } });
  }, SYNTH_TIMEOUT_MS);
  const engineeringWorker = () => findWorkerFunction(engineering, 'voc-retention-');
  const engineeringStatements = () => roleStatements(engineering, engineeringWorker().Role['Fn::GetAtt'][0]);
  const on = (table: string) => engineeringStatements().filter((s) => s.effect === 'Allow' && s.resource.includes(table)
    && s.actions.some((a) => a.startsWith('dynamodb:')));
  const keys = (partitions: string[]) => ({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } });
  const noReturn = { StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] } };
  const specific = { StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } };

  it('is handed voc-engineering, voc-agents and the user pool', () => {
    expect(Object.keys(engineeringWorker().Environment.Variables)).toStrictEqual(expect.arrayContaining([
      'ENGINEERING_TABLE', 'AGENTS_TABLE', 'USER_POOL_ID']));
  });

  it('reaches voc-agents\' issue claims only: their Query and an update of feedback_id and the mark (beside the people fields\' three, VBF-2 part b)', () => {
    // (7.498.00: and the people fields' journal Query and two updates; 8.00.00: G68's and G69's plans by registry and
    // cap row, a Query, two GetItems and the cap row's delete, G70's Query of a scope's connections, keys alone, and
    // G90's Query of a plan's rows for their text; review retention-04 #2's decline of a waiting step; stream R3D's
    // Query and update of the setup guide's names, retention-engineering-knowledge.test.ts.)
    expect(on('Agents').filter((s) => !LAYOUT_BACKFILL_ACTIONS.includes(s.actions.join()))
      .map((s) => s.actions.join(',')).sort(byCodeUnit)).toStrictEqual(['dynamodb:DeleteItem', 'dynamodb:GetItem',
      'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:Query', 'dynamodb:Query', 'dynamodb:Query', 'dynamodb:Query',
      'dynamodb:Query', 'dynamodb:Query', 'dynamodb:Query', 'dynamodb:UpdateItem', 'dynamodb:UpdateItem',
      'dynamodb:UpdateItem', 'dynamodb:UpdateItem', 'dynamodb:UpdateItem', 'dynamodb:UpdateItem']);
    const json = JSON.stringify(engineering.toJSON());
    const attributes = { 'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'feedback_id',
      'engineering_run_id', 'erased_evidence'] } };
    expect(json).toContain(JSON.stringify({ ...keys(['ISSUE_RUN#default', `ISSUE_RUN#${ONE_WORKSPACE}`]), ...attributes,
      ...specific }));
    expect(json).toContain(JSON.stringify({ ...keys(['ISSUE_RUN#default', `ISSUE_RUN#${ONE_WORKSPACE}`]), ...attributes,
      ...noReturn }));
  });

  it('reads the engineering runs by their list and their META\'s feedback, and updates only that and the mark', () => {
    // (8.00.00 per workspace) under `default` and any one workspace id: every workspace's runs are the erasure's
    const json = JSON.stringify(engineering.toJSON());
    const attributes = { 'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'feedback', 'erased_evidence'] } };
    expect(json).toContain(JSON.stringify({ ...keys(['WS#default#RUNLIST#*', 'WS#default#RUN#*',
      `WS#${ONE_WORKSPACE}#RUNLIST#*`, `WS#${ONE_WORKSPACE}#RUN#*`]), ...attributes, ...specific }));
    expect(json).toContain(JSON.stringify({ ...keys(['WS#default#RUN#*', `WS#${ONE_WORKSPACE}#RUN#*`]), ...attributes,
      ...noReturn }));
  });

  it('erases the agents\' memory in its own partitions only: Query, the person\'s attributes, puts and deletes', () => {
    const byStatement = (a: unknown, b: unknown) => byCodeUnit(JSON.stringify(a), JSON.stringify(b));
    // (7.499.00: and the runs' actors' Query and update, retention-engineering-actors.test.ts; 8.00.00 per workspace:
    // a re-keyed confirmation row's put and the person's rows' deletes in one statement, the inline policy's size;
    // and the person's tombstones and their lifts read by key, `GetAgentMemoryRefusals`, so an erasure after an
    // admin's lift refuses them again: lambda/shared/agent_memory_lifts.py. G70: and the knowledge packs' people, a
    // Query and an update of a connection's partition, retention-engineering-knowledge.test.ts.)
    expect(on('Engineering').filter((s) => !s.resource.includes('Agents')).map((s) => [...s.actions].sort(byCodeUnit))
      .sort(byStatement)).toStrictEqual([['dynamodb:Query'], ['dynamodb:Query'], ['dynamodb:Query'], ['dynamodb:Query'],
      ['dynamodb:UpdateItem'], ['dynamodb:UpdateItem'], ['dynamodb:UpdateItem'], ['dynamodb:UpdateItem'], ['dynamodb:PutItem'],
      ['dynamodb:DeleteItem', 'dynamodb:PutItem'], ['dynamodb:GetItem']].sort(byStatement));
  });

  it('pins the memory erasure\'s statements to its partitions and attributes', () => {
    const json = JSON.stringify(engineering.toJSON());
    const memory = ['WS#default#AMEM#*', `WS#${ONE_WORKSPACE}#AMEM#*`];
    expect(json).toContain(JSON.stringify(keys(memory)));
    expect(json).toContain(JSON.stringify({ ...keys(memory), 'ForAllValues:StringEquals': {
      'dynamodb:Attributes': ['pk', 'sk', 'author', 'prov_person', 'approved_by', 'by'] }, ...noReturn }));
    expect(json).toContain(JSON.stringify(keys(['AUDIT#tombstone#agent_memory_person', 'AUDIT#delete'])));
    // A re-keyed confirmation row is the memory partitions' only put, and a person's row their only delete: held to
    // the row's attributes (7.84.00, S6; a delete names none).
    expect(json).toContain(JSON.stringify({ ...keys(memory), 'ForAllValues:StringEquals': {
      'dynamodb:Attributes': ['pk', 'sk', 'source', 'comment_url', 'at'] } }));
  });

  it('looks the erased address up in the user pool with one AdminGetUser, never a listing', () => {
    expectOneAdminGetUserOnThePool(engineering, engineeringWorker().Role['Fn::GetAtt'][0]);
  });

  it('keeps every delete and put in the role\'s own inline policy, the managed ones reading and updating only', () => {
    const managed = retentionManaged(engineering);
    // What the role's own policy would hold, the part CDK split off included (none may be: 10,240 characters).
    const inline = ownPolicySize(engineering);
    // (8.00.00: and the role's Denies, `<role>DeniesPolicy`: the guards' and the import originals', no Allow.)
    expect(managed.map(([id]) => id.replace(/[0-9A-F]{8}$/, '')).sort(byCodeUnit),
      `the role's own policy needs ${inline} of 10240 characters`).toStrictEqual([
      // (8.00.00: the knowledge packs' people in the engineering policy, and the Silver pass's policy)
      'RetentionWorkerRetentionEngineeringPolicy', 'RetentionWorkerRetentionListingsPolicy',
      'RetentionWorkerRetentionMigrationPolicy',
      'RetentionWorkerRetentionPeopleFieldsPolicy', 'RetentionWorkerRetentionReadsPolicy',
      'RetentionWorkerRetentionReviewCopiesPolicy', 'RetentionWorkerRetentionRoleDeniesPolicy',
      'RetentionWorkerRetentionSilverPassPolicy', 'RetentionWorkerRetentionWalksPolicy']);
    // (8.00.00, the review's cdk-iam-06: but the Silver rewrite queue's DeleteMessage, a delivery's acknowledgement
    // in the migration policy, held to that queue by 'consumes the Silver rewrite queue alone' above.)
    expect(managed.flatMap(([, resource]) => allowedIn(resource))
      .filter((a) => /Delete|Put|BatchWrite/.test(a) && a !== 'sqs:DeleteMessage')).toStrictEqual([]);
    const policy = (name: string) => allowedIn(managed.find(([id]) => id.startsWith(name))?.[1]);
    // (The directory's AdminGetUser is the reads policy's since 7.170.00, in every build. 8.00.00: and the person's
    // tombstones and their lifts read by key, `GetAgentMemoryRefusals`.)
    expect([...new Set(policy('RetentionWorkerRetentionEngineeringPolicy'))].sort(byCodeUnit)).toStrictEqual([
      'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem']);
    const [, engineeringPolicy] = managed.find(([id]) => id.startsWith('RetentionWorkerRetentionEngineeringPolicy')) ?? [];
    expect(JSON.stringify(engineeringPolicy)).toContain(`"Roles":[{"Ref":"${engineeringWorker().Role['Fn::GetAtt'][0]}"}]`);
    expect(overflowPolicies(engineering)).toStrictEqual([]);
  });

  it('reports the role\'s inline policy\'s size with the engineering agents, a margin under CDK\'s split', () => {
    const [, inline] = Object.entries(engineering.findResources('AWS::IAM::Policy'))
      .find(([id]) => id.startsWith('RetentionWorkerRetentionRoleDefaultPolicy')) ?? [];
    const size = resolvedSize(inline?.Properties.PolicyDocument);
    // The size as IAM counts it, ARN tokens at 90 characters: 7,958 since the reads policy (7.84.00). At 9,776 (the
    // slice's first layout) CDK split it, so the policy keeps at least 1,500 characters below that.
    expect(size, `the role's inline policy with the engineering agents: ${size} of 10240 characters`)
      .toBeLessThan(9776 - 1500);
    expect(overflowPolicies(engineering)).toStrictEqual([]);
  });

  it('keeps the role\'s inline policy under its size quota (10,240 characters once its ARNs resolve)', () => {
    for (const [build, synthesized] of [['default', template], ['engineering', engineering]] as const) {
      // The role's own policy and any part CDK split off it: what IAM would count as its inline policy.
      const size = ownPolicySize(synthesized);
      expect(size, `${build}: ${size} of 10240`).toBeLessThan(10240);
    }
  });

  it('keeps each managed policy under its size quota (6,144 characters once its ARNs resolve)', () => {
    for (const synthesized of [template, engineering]) {
      for (const [id, resource] of retentionManaged(synthesized)) {
        const size = resolvedSize(resource.Properties.PolicyDocument);
        console.info(`${id}: ${size} of 6144`);
        expect(size, id).toBeLessThan(6144);
      }
    }
  });
});
