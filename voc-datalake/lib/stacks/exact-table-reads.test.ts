/**
 * Exact table reads (8.00.00, G148; lib/utils/table-write-grants.ts grantExactReads): each role converted from
 * `grantReadData` holds, on each table, exactly the reads its code calls, so none holds a Scan (a whole table's read),
 * the stream reads (GetRecords, GetShardIterator: a stream's ARN only) or a DescribeTable it never makes.
 *
 * Per role, the reads its code makes (the trace is in each grant's comment):
 * - voc-chat-stream (lambda/stream/src: Get and Query commands only): voc-feedback Query; voc-aggregates GetItem, Query;
 * - voc-plan-step (the same bundle's plan-step handler): voc-feedback Query;
 * - voc-data-explorer-api: voc-feedback GetItem, Query (beside its UpdateItem);
 * - voc-feedback-form-api: voc-feedback Query;
 * - voc-metrics-api: voc-feedback and voc-aggregates GetItem, Query, BatchGetItem;
 * - the four project job Lambdas and voc-research-step: voc-feedback and voc-aggregates GetItem, Query, BatchGetItem
 *   (a window's Query, a sample's BatchGetItem, a review's or a settings row's GetItem: shared/feedback.py,
 *   shared/feedback_sampling.py); their voc-projects and voc-jobs grants are unchanged (their transactions condition
 *   on a project's META: ConditionCheckItem);
 * - voc-chat-api: voc-conversations GetItem, Query (beside its writes);
 * - voc-engagement-api: api-stack-engagement.test.ts (its two tables without Scan; voc-projects GetItem alone);
 * - the voc-aggregates readers: the integrations and logs APIs GetItem, Query, BatchGetItem (the breakers' one batch
 *   read, shared/plugin_circuit.py read_circuits); the scrapers, manual import, settings and forms APIs GetItem, Query;
 *   the import processor GetItem;
 * - the job roles' voc-projects (the persona generator and the document jobs GetItem, Query, ConditionCheckItem: META,
 *   the partition, the project-writable check; the persona importer none, its one call a transaction of a Put and an
 *   Update) and voc-jobs (GetItem: the job's own row); voc-research-step voc-projects Query, voc-jobs GetItem;
 * - the processor voc-feedback and voc-aggregates GetItem, and (8.00.00, the feedback re-key) a Query of voc-feedback's
 *   gsi4-by-feedback-id alone (lambda/shared/feedback_rekey.py `live_key`); the aggregator voc-aggregates GetItem;
 * - every ingestor role voc-watermarks GetItem (beside PutItem: plugins/_shared/base_ingestor.py), voc-aggregates
 *   GetItem, Query;
 * - the projects API: api-projects-tables.test.ts (its reads in VocCoreStack's policy).
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { apiTemplate } from '../test-support/api-stack-template';
import { itemAt } from '../test-support/guards';
import { allowedActions, allowedWithConditions, dynamodbStatementsOn, roleStatements } from '../test-support/iam-statements';
import {
  LEGACY_GUARD_MOVE_ATTRIBUTES, WORKSPACE_PLUGIN_CONFIG_PARTITION, WORKSPACE_RADAR_BRAND_GUARD_PARTITION,
} from '../utils/radar-brand-guard-grants';
import { synthIngestionTemplate } from '../test-support/ingestion-stack-fixture';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

/** Every DynamoDB read `grantReadData` hands a role. */
const READS = new Set(['dynamodb:BatchGetItem', 'dynamodb:ConditionCheckItem', 'dynamodb:DescribeTable',
  'dynamodb:GetItem', 'dynamodb:GetRecords', 'dynamodb:GetShardIterator', 'dynamodb:Query', 'dynamodb:Scan']);

/** The reads the role whose logical id starts with `rolePrefix` holds on the table whose reference names `table`:
 *  its inline policy and the managed ones CDK moves a long inline policy's overflow into. */
function readsOn(template: Template, rolePrefix: string, table: string): string[] {
  return allowedActions(roleStatements(template, roleIdStartingWith(template, rolePrefix)), 'dynamodb:', table)
    .filter((action) => READS.has(action));
}

/** The logical id of the one role whose id starts with `prefix` (a function's own service role). */
function roleIdStartingWith(template: Template, prefix: string): string {
  const ids = Object.keys(template.findResources('AWS::IAM::Role')).filter((id) => id.startsWith(prefix));
  expect(ids, `expected one role whose id starts with ${prefix}`).toHaveLength(1);
  return itemAt(ids, 0);
}

/** A role (its id prefix), a table (its reference's fragment) and the reads the role holds on it, sorted. */
type ReadCase = [role: string, table: string, reads: string[]];
const JOB_READS = ['dynamodb:BatchGetItem', 'dynamodb:GetItem', 'dynamodb:Query'];
const API_CASES: ReadCase[] = [
  ['MetricsLambdaRole', 'Feedback', JOB_READS],
  ['MetricsLambdaRole', 'Aggregates', JOB_READS],
  ['DataExplorerLambdaRole', 'Feedback', ['dynamodb:GetItem', 'dynamodb:Query']],
  ['FeedbackFormLambdaRole', 'Feedback', ['dynamodb:Query']],
  ['ChatLambdaRole', 'Conversations', ['dynamodb:GetItem', 'dynamodb:Query']],
  ...['PersonaGeneratorRole', 'DocumentGeneratorRole', 'DocumentMergerRole']
    .map((role): ReadCase => [role, 'Feedback', JOB_READS]),
  ...['PersonaGeneratorRole', 'DocumentGeneratorRole', 'DocumentMergerRole', 'PersonaImporterRole']
    .map((role): ReadCase => [role, 'Aggregates', JOB_READS]),
  // (8.00.00, G148 part 4) the voc-aggregates readers: none holds a Scan, a ConditionCheckItem or a DescribeTable in
  // its exact reads. (8.00.00, G225) The integrations and scrapers APIs' one ConditionCheckItem is the Radar brand
  // guard's check, a statement of its own pinned to one workspace's `WS#{ws}#PLUGIN_CONFIG` partition
  // (lib/utils/radar-brand-guard-grants.ts `RadarBrandGuardCheck`), not a read of their exact grant.
  ['IntegrationsLambdaRole', 'Aggregates', ['dynamodb:BatchGetItem', 'dynamodb:ConditionCheckItem', 'dynamodb:GetItem',
    'dynamodb:Query']],
  ['LogsLambdaRole', 'Aggregates', JOB_READS],
  ['ScrapersLambdaRole', 'Aggregates', ['dynamodb:ConditionCheckItem', 'dynamodb:GetItem', 'dynamodb:Query']],
  ...['ManualImportLambdaRole', 'SettingsLambdaRole', 'FeedbackFormLambdaRole']
    .map((role): ReadCase => [role, 'Aggregates', ['dynamodb:GetItem', 'dynamodb:Query']]),
  ['ManualImportProcessorRole', 'Aggregates', ['dynamodb:GetItem']],
  // The job roles' voc-projects and voc-jobs reads.
  ...['PersonaGeneratorRole', 'DocumentGeneratorRole', 'DocumentMergerRole']
    .map((role): ReadCase => [role, 'Projects', ['dynamodb:ConditionCheckItem', 'dynamodb:GetItem', 'dynamodb:Query']]),
  ['PersonaImporterRole', 'Projects', []],
  ...['PersonaGeneratorRole', 'DocumentGeneratorRole', 'DocumentMergerRole', 'PersonaImporterRole']
    .map((role): ReadCase => [role, 'Jobs', ['dynamodb:GetItem']]),
];

describe('exact table reads in VocApiStack', { timeout: SYNTH_TIMEOUT_MS }, () => {
  beforeAll(() => {
    apiTemplate();
  }, SYNTH_TIMEOUT_MS);

  it.each(API_CASES)('%s reads %s with exactly the reads its code makes', (role, table, reads) => {
    expect(readsOn(apiTemplate(), role, table)).toStrictEqual(reads);
  });

  it.each(['IntegrationsLambdaRole', 'ScrapersLambdaRole'])('holds %s\'s ConditionCheckItem on voc-aggregates in the Radar brand guard\'s pinned statement alone', (role) => {
    const checks = dynamodbStatementsOn(allowedWithConditions(apiTemplate(), roleIdStartingWith(apiTemplate(), role)),
      'Aggregates').filter((statement) => statement.actions.includes('dynamodb:ConditionCheckItem'));
    expect(checks.map((statement) => [statement.actions, statement.condition])).toStrictEqual([[
      ['dynamodb:ConditionCheckItem'],
      // (the PR #606 review, cdk-08) the guard's own partition and, for a legacy guard, the config lists'
      { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_RADAR_BRAND_GUARD_PARTITION,
        WORKSPACE_PLUGIN_CONFIG_PARTITION] } }]]);
  });

  it('(review cdk-08) gives the Radar API no write in the config lists\' partition that could replace a list', () => {
    const writes = dynamodbStatementsOn(allowedWithConditions(apiTemplate(), roleIdStartingWith(apiTemplate(),
      'RadarLambdaRole')), 'Aggregates').filter((statement) => JSON.stringify(statement.condition ?? {})
      .includes('#PLUGIN_CONFIG') || JSON.stringify(statement.condition ?? {}).includes('#RADAR_BRAND_GUARD'));
    expect(writes.map((statement) => [statement.actions, statement.condition])).toStrictEqual([
      [['dynamodb:PutItem'], { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_RADAR_BRAND_GUARD_PARTITION] } }],
      [['dynamodb:ConditionCheckItem'], { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_PLUGIN_CONFIG_PARTITION] } }],
      [['dynamodb:UpdateItem'], { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_PLUGIN_CONFIG_PARTITION] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': LEGACY_GUARD_MOVE_ATTRIBUTES },
        StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' } }],
    ]);
    expect(LEGACY_GUARD_MOVE_ATTRIBUTES).toStrictEqual(['pk', 'sk', 'moved_at']);
  });

  it('gives the chat stream Query on voc-feedback and GetItem + Query on voc-aggregates, nothing else', () => {
    expect(readsOn(apiTemplate(), 'ChatStreamApiServiceRole', 'Feedback')).toStrictEqual(['dynamodb:Query']);
    expect(readsOn(apiTemplate(), 'ChatStreamApiServiceRole', 'Aggregates'))
      .toStrictEqual(['dynamodb:GetItem', 'dynamodb:Query']);
  });

  it('keeps each converted role\'s Query on the indexes it reads, each named (no /index/*)', () => {
    for (const role of ['MetricsLambdaRole', 'FeedbackFormLambdaRole', 'ChatStreamApiServiceRole']) {
      const onFeedback = roleStatements(apiTemplate(), roleIdStartingWith(apiTemplate(), role))
        .filter((statement) => statement.resource.includes('Feedback') && statement.actions.includes('dynamodb:Query'))
        .map((statement) => statement.resource).join(' ');
      expect(onFeedback).toContain('/index/');
      expect(onFeedback).not.toContain('/index/*');
    }
  });
});

describe('exact table reads in VocProcessingStack', { timeout: SYNTH_TIMEOUT_MS }, () => {
  let template: Template;
  beforeAll(() => {
    template = synthProcessingTemplate({ withIndexes: true });
  }, SYNTH_TIMEOUT_MS);

  it('gives voc-plan-step Query alone on voc-feedback (a think step\'s search_feedback)', () => {
    expect(readsOn(template, 'AgentRuntimePlanStepRole', 'Feedback')).toStrictEqual(['dynamodb:Query']);
  });

  it.each(['Feedback', 'Aggregates'])('gives voc-research-step GetItem, Query and BatchGetItem on %s, no Scan', (table) => {
    expect(readsOn(template, 'ResearchLambdaRole', table)).toStrictEqual(JOB_READS);
  });

  it('gives voc-research-step Query alone on voc-projects and GetItem alone on voc-jobs', () => {
    expect(readsOn(template, 'ResearchLambdaRole', 'Projects')).toStrictEqual(['dynamodb:Query']);
    expect(readsOn(template, 'ResearchLambdaRole', 'Jobs')).toStrictEqual(['dynamodb:GetItem']);
  });

  it('gives the processor a Query of gsi4-by-feedback-id alone, never of the table or another index', () => {
    const queries = roleStatements(template, roleIdStartingWith(template, 'ProcessingLambdaRole'))
      .filter((statement) => statement.effect === 'Allow' && statement.actions.includes('dynamodb:Query'));
    expect(queries.map((statement) => statement.resource)).toHaveLength(1);
    const resource = itemAt(queries, 0).resource;
    expect(resource).toContain('Feedback');
    expect(resource).toContain('/index/gsi4-by-feedback-id');
  });

  it.each<ReadCase>([
    ['ProcessingLambdaRole', 'Feedback', ['dynamodb:GetItem', 'dynamodb:Query']],
    ['ProcessingLambdaRole', 'Aggregates', ['dynamodb:GetItem']],
    ['AggregatorLambdaRole', 'Aggregates', ['dynamodb:GetItem']],
  ])('gives %s exactly its reads on %s', (role, table, reads) => {
    expect(readsOn(template, role, table)).toStrictEqual(reads);
  });
});

describe('exact table reads in VocIngestionStack', { timeout: SYNTH_TIMEOUT_MS }, () => {
  let template: Template;
  beforeAll(() => {
    template = synthIngestionTemplate(['webscraper', 'app_reviews_ios']);
  }, SYNTH_TIMEOUT_MS);

  /** Every ingestor role of the template: the shared one and each plugin's own (lib/stacks/ingestion-roles.ts). */
  const ingestorRoles = (): string[] => Object.keys(template.findResources('AWS::IAM::Role'))
    .filter((id) => id.startsWith('IngestorRole') || id.startsWith('IngestionLambdaRole'));

  it('finds the ingestor roles to assert about', () => {
    expect(ingestorRoles().length).toBeGreaterThan(0);
  });

  it('gives every ingestor role GetItem and PutItem on voc-watermarks, nothing else', () => {
    for (const role of ingestorRoles()) {
      expect(allowedActions(roleStatements(template, role), 'dynamodb:', 'Watermarks'), role)
        .toStrictEqual(['dynamodb:GetItem', 'dynamodb:PutItem']);
    }
  });

  it('gives every ingestor role GetItem and Query on voc-aggregates, no Scan and no batch read', () => {
    for (const role of ingestorRoles()) expect(readsOn(template, role, 'Aggregates'), role).toStrictEqual(
      ['dynamodb:GetItem', 'dynamodb:Query']);
  });
});
