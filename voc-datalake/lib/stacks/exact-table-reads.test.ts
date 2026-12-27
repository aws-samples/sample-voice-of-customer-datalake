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
 * - voc-engagement-api: api-stack-engagement.test.ts (its two tables without Scan; voc-projects GetItem alone).
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { apiTemplate } from '../test-support/api-stack-template';
import { itemAt } from '../test-support/guards';
import { allowedActions, roleStatements } from '../test-support/iam-statements';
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
];

describe('exact table reads in VocApiStack', { timeout: SYNTH_TIMEOUT_MS }, () => {
  beforeAll(() => {
    apiTemplate();
  }, SYNTH_TIMEOUT_MS);

  it.each(API_CASES)('%s reads %s with exactly the reads its code makes', (role, table, reads) => {
    expect(readsOn(apiTemplate(), role, table)).toStrictEqual(reads);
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
});
