/**
 * The re-enrich pass (8.01.00, G177; lambda/jobs/category_reprocess/pending.py): the category reprocess worker runs it
 * on an hourly EventBridge schedule (`{mode: 'pending'}`, pay per use), its bundle ships the pass beside the job, and
 * its role reads and deletes the pending registry's rows only there, and the workspaces' listing ids and status only.
 */
import { describe, expect, it } from 'vitest';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { allowedWithConditions } from '../test-support/iam-statements';
import { recordAt } from '../test-support/guards';
import {
  PENDING_ENRICHMENT_EVENT, PENDING_ENRICHMENT_RATE, PENDING_ENRICHMENT_SCHEDULE_BASE_NAME, PENDING_LISTING_ATTRIBUTES,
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

describe('the re-enrich pass runs on the worker\'s own schedule', () => {
  it('is one EventBridge rule, every hour, sending {mode: pending} to the worker', () => {
    const rules = Object.values(template.findResources('AWS::Events::Rule'))
      .filter((rule) => String(recordAt(rule, 'Properties')?.Name ?? '').includes(PENDING_ENRICHMENT_SCHEDULE_BASE_NAME));
    expect(rules).toHaveLength(1);
    const properties = recordAt(rules[0], 'Properties');
    expect(PENDING_ENRICHMENT_RATE.toHours()).toBe(1);
    expect(properties?.ScheduleExpression).toBe('rate(1 hour)');
    const targets = properties?.Targets;
    expect(Array.isArray(targets) ? targets : []).toHaveLength(1);
    const [target] = Array.isArray(targets) ? targets : [];
    expect(JSON.stringify(recordAt(target, 'Arn'))).toContain(workerId());
    expect(JSON.parse(String(recordAt(target)?.Input))).toStrictEqual(PENDING_ENRICHMENT_EVENT);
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
    expect(deletes).toHaveLength(1);
    expect(deletes[0]?.actions).toStrictEqual(['dynamodb:DeleteItem']);
    expect(deletes[0]?.resource).toContain('Aggregates');
    expect(deletes[0]?.condition).toStrictEqual(REGISTRY);
  });

  it('reads the workspaces\' listing for ids and status only', () => {
    const listing = statements.filter((s) => s.actions.includes('dynamodb:Query') && s.resource.includes('Workspaces'));
    expect(listing).toHaveLength(1);
    expect(listing[0]?.condition).toStrictEqual({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WORKSPACES'] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': PENDING_LISTING_ATTRIBUTES },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    });
  });

  it('holds no PutItem on voc-aggregates: rows are the processor\'s to put', () => {
    expect(statements.filter((s) => s.actions.includes('dynamodb:PutItem') && s.resource.includes('Aggregates')))
      .toStrictEqual([]);
  });
});
