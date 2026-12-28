/**
 * The re-enrich pass (8.00.00, G177; lambda/jobs/category_reprocess/pending.py): the category reprocess worker runs it
 * on an hourly EventBridge schedule (`{mode: 'pending'}`, pay per use), its bundle ships the pass beside the job, and
 * its role reads and deletes the pending registry's rows only there, and the workspaces' listing ids and status only.
 */
import { describe, expect, it } from 'vitest';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { allowedWithConditions } from '../test-support/iam-statements';
import { recordAt } from '../test-support/guards';
import {
  PENDING_ENRICHMENT_EVENT, PENDING_ENRICHMENT_RATE, PENDING_ENRICHMENT_SCHEDULE_BASE_NAME,
} from './category-reprocess-worker';
import { ENRICH_PENDING_PARTITIONS } from './processing-roles';

const template = synthProcessingTemplate();
const REGISTRY = { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...ENRICH_PENDING_PARTITIONS] } };

function workerId(): string {
  const ids = Object.entries(template.findResources('AWS::Lambda::Function'))
    .filter(([, fn]) => recordAt(fn, 'Properties', 'Environment', 'Variables')?.POWERTOOLS_SERVICE_NAME
      === 'voc-category-reprocess')
    .map(([id]) => id);
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
}

function roleId(): string {
  const ids = Object.keys(template.findResources('AWS::IAM::Role')).filter((id) => id.startsWith('CategoryReprocessRole'));
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
}

function pendingRules(): Record<string, unknown>[] {
  return Object.values(template.findResources('AWS::Events::Rule'))
    .map((rule) => recordAt(rule, 'Properties') ?? {})
    // (the name carries the account and region: a Fn::Join)
    .filter((properties) => JSON.stringify(properties.Name ?? '').includes(PENDING_ENRICHMENT_SCHEDULE_BASE_NAME));
}

function onlyTarget(): Record<string, unknown> | undefined {
  const targets = pendingRules()[0]?.Targets;
  return Array.isArray(targets) && targets.length === 1 ? recordAt(targets[0]) : undefined;
}

describe('the re-enrich pass runs on the worker\'s own schedule', () => {
  it('is one EventBridge rule, every hour', () => {
    expect(PENDING_ENRICHMENT_RATE.toHours()).toBe(1);
    expect(pendingRules().map((properties) => properties.ScheduleExpression)).toStrictEqual(['rate(1 hour)']);
  });

  it('targets the worker alone, sending {mode: pending}', () => {
    expect(JSON.stringify(onlyTarget()?.Arn)).toContain(workerId());
    expect(JSON.parse(String(onlyTarget()?.Input))).toStrictEqual(PENDING_ENRICHMENT_EVENT);
  });

  it('ships the job package, so the pass is beside its handler', () => {
    const fn = template.findResources('AWS::Lambda::Function')[workerId()];
    expect(recordAt(fn, 'Properties')?.Handler).toBe('jobs/category_reprocess/handler.lambda_handler');
  });
});

describe('the pass reaches the registry\'s partitions only', () => {
  const statements = allowedWithConditions(template, roleId());

  it('queries voc-aggregates only in ENRICH_PENDING and one workspace id\'s WS#{ws}#ENRICH_PENDING', () => {
    const queries = statements.filter((s) => s.actions.includes('dynamodb:Query') && s.resource.includes('Aggregates'));
    expect(queries.map(({ actions, condition }) => ({ actions, condition })))
      .toStrictEqual([{ actions: ['dynamodb:Query'], condition: REGISTRY }]);
  });

  it('deletes a registry row with a DeleteItem pinned there, and nothing else of voc-aggregates', () => {
    const deletes = statements.filter((s) => s.actions.includes('dynamodb:DeleteItem'));
    expect(deletes.map(({ actions, condition }) => ({ actions, condition })))
      .toStrictEqual([{ actions: ['dynamodb:DeleteItem'], condition: REGISTRY }]);
    expect(deletes[0]?.resource).toContain('Aggregates');
  });

  it('reads the workspaces\' listing partition only', () => {
    const listing = statements.filter((s) => s.actions.includes('dynamodb:Query') && s.resource.includes('Workspaces'));
    expect(listing.map((s) => s.condition)).toStrictEqual([
      { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['WORKSPACES'] } },
    ]);
  });

  it('holds no PutItem on voc-aggregates: rows are the processor\'s to put', () => {
    expect(statements.filter((s) => s.actions.includes('dynamodb:PutItem') && s.resource.includes('Aggregates')))
      .toStrictEqual([]);
  });
});
