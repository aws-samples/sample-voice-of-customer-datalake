/**
 * The counters' workers (lib/stacks/aggregates-check-worker.ts, VocProcessingStack, 8.00.00; G134, G135):
 * `voc-aggregates-check`, the daily aggregates reconciliation, and `voc-aggregates-rebuild`, the rebuild an admin
 * starts. Their settings, the check's schedule and what each role may do, pinned: the check only reads and puts its
 * result rows; the rebuild puts counters and updates its job and the watermark; neither deletes.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { ONE_WORKSPACE as ONE } from '../test-support/iam-conditions';
import { globMatches } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction, pinnedStatements, ScheduleSchema } from '../test-support/worker-function';
import { byCodeUnit } from '../utils/compare';
import {
  AFTER_CANCEL_MODE, AFTER_CANCEL_ROW_ATTRIBUTES, AFTER_CANCEL_WRITE_ATTRIBUTES, CHECK_PARTITIONS, COUNTER_PARTITIONS,
  DAY_PARTITIONS, JOB_PARTITIONS, META_PARTITIONS, STALE_DAYS_READ_ATTRIBUTES,
} from './aggregates-check-worker';
import { STALE_DAY_ATTRIBUTES } from './processing-roles';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

const check = () => findWorkerFunction(template, 'voc-aggregates-check-');
const rebuild = () => findWorkerFunction(template, 'voc-aggregates-rebuild-');
const dynamodb = (roleId: string) => pinnedStatements(template, roleId)
  .filter((s) => s.actions.some((action) => action.startsWith('dynamodb:')));
const leading = (partitions: string[]) => ({ 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } });
const withAction = (roleId: string, action: string) => dynamodb(roleId).filter((s) => s.actions.includes(action));

describe('the partitions, one workspace id per pattern', () => {
  it.each([
    ['days', DAY_PARTITIONS, ['DATE#*', `WS#${ONE}#DATE#*`]],
    ['counters', COUNTER_PARTITIONS, ['METRIC#*', `WS#${ONE}#METRIC#*`]],
    ['check rows', CHECK_PARTITIONS, ['AGGREGATES_CHECK', `WS#${ONE}#AGGREGATES_CHECK`]],
    ['reprocess jobs', JOB_PARTITIONS, ['JOB#category_reprocess', `WS#${ONE}#JOB#category_reprocess`]],
    ['version meta', META_PARTITIONS, ['METRIC#meta', `WS#${ONE}#METRIC#meta`]],
  ])('names the %s family the code writes and reads, the deployment\'s and one workspace\'s', (_family, partitions, expected) => {
    expect(partitions).toStrictEqual(expected);
  });

  // (8.00.00, the owner's decision of 2026-12-27) The per-source subcategory counters are counter rows: both workers'
  // counter grants reach them, the deployment's and a workspace's, and no new grant was needed.
  it.each([
    'METRIC#daily_source_subcategory#webscraper#shipping#late',
    'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#METRIC#daily_source_subcategory#webscraper#shipping#late',
  ])('covers the per-source subcategory counter %s', (partition) => {
    expect(COUNTER_PARTITIONS.some((pattern) => globMatches(pattern, partition))).toBe(true);
  });
});

describe('the voc-aggregates-check job', () => {
  const role = () => check().Role['Fn::GetAtt'][0];

  it('runs the check handler from a 04:20 UTC rule (pay per use)', () => {
    expect(check().Handler).toBe('jobs/aggregates_check/handler.lambda_handler');
    const schedules = Object.keys(template.findResources('AWS::Events::Rule'))
      // The exact logical id: M1 names it as skipping (migration_quiet.py SCHEDULE_SKIPS, LOCKSTEP).
      .filter((id) => /^AggregatesCheckWorkerAggregatesCheckSchedule[0-9A-F]{8}$/.test(id))
      .map((id) => ScheduleSchema.parse(template.toJSON().Resources[id]));
    expect(schedules).toStrictEqual([{ expression: 'cron(20 4 * * ? *)', input: JSON.stringify({ mode: 'scheduled' }) }]);
  });

  it('is told the three tables it reads', () => {
    expect(Object.keys(check().Environment.Variables)).toStrictEqual(
      expect.arrayContaining(['FEEDBACK_TABLE', 'AGGREGATES_TABLE', 'WORKSPACES_TABLE']));
  });

  it('reads the day partitions and the counters by key, and puts only its result rows and its run row', () => {
    expect(withAction(role(), 'dynamodb:Query').some((s) => JSON.stringify(s.condition) === JSON.stringify(
      leading(DAY_PARTITIONS)))).toBe(true);
    expect(withAction(role(), 'dynamodb:BatchGetItem').map((s) => s.condition))
      .toStrictEqual([leading([...COUNTER_PARTITIONS, ...CHECK_PARTITIONS])]);
    const puts = withAction(role(), 'dynamodb:PutItem').map((s) => JSON.stringify(s.condition));
    expect(puts).toContain(JSON.stringify(leading(CHECK_PARTITIONS)));
    expect(puts).toHaveLength(2); // the result rows and the run row for the migration
  });

  it('never Scans, updates, deletes or batch-writes: it rewrites no counter', () => {
    const actions = new Set(dynamodb(role()).flatMap((s) => s.actions));
    for (const forbidden of ['dynamodb:Scan', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem']) {
      expect(actions.has(forbidden), forbidden).toBe(false);
    }
  });
});

describe('the voc-aggregates-rebuild worker', () => {
  const role = () => rebuild().Role['Fn::GetAtt'][0];

  it('runs the rebuild handler 15 minutes at most', () => {
    expect([rebuild().Handler, rebuild().Timeout]).toStrictEqual(['jobs/aggregates_check/rebuild.lambda_handler', 900]);
  });

  it('puts counters and (8.00.00) a workspace\'s rebuild jobs only, and updates its job partitions, the watermark row and the delete rows\' rebuild state', () => {
    expect(withAction(role(), 'dynamodb:PutItem').map((s) => s.condition))
      .toStrictEqual([leading(COUNTER_PARTITIONS), leading([`WS#${ONE}#JOB#category_reprocess`])]);
    expect(withAction(role(), 'dynamodb:UpdateItem').map((s) => s.condition))
      .toStrictEqual([leading([...JOB_PARTITIONS, ...META_PARTITIONS]), AFTER_CANCEL_UPDATE]);
  });

  it('never Scans, deletes or batch-writes (8.00.00, review cdk-01: no Scan of voc-aggregates)', () => {
    const actions = [...new Set(dynamodb(role()).flatMap((s) => s.actions))].sort(byCodeUnit);
    expect(actions).toStrictEqual(['dynamodb:BatchGetItem', 'dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query',
      'dynamodb:UpdateItem']);
  });

  it('lists each scope\'s counters on its own partition of the counters index, the deployment\'s `COUNTERS` too', () => {
    const listing = dynamodb(role()).filter((s) => s.resource.includes('gsi2-by-workspace-counter'));
    expect(listing.map((s) => [s.actions, s.condition])).toStrictEqual([
      [['dynamodb:Query'], leading(['COUNTERS', `WS#${ONE}#COUNTERS`])]]);
  });

  it('reads the layout backfills\' marks in voc-agents by key, nothing else there (a deployment job waits for its mark)', () => {
    const marks = dynamodb(role()).filter((s) => JSON.stringify(s.condition ?? {}).includes('PLAN#registry_backfill'));
    expect(marks.map((s) => [s.actions, s.condition])).toStrictEqual([[['dynamodb:GetItem'],
      { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['PLAN#registry_backfill'] } }]]);
    expect(Object.keys(rebuild().Environment.Variables)).toContain('AGENTS_TABLE');
  });
});

/** (8.00.00, G114) The after-cancel run's UpdateItem: the delete rows' partition, the rebuild state and the stale days. */
const AFTER_CANCEL_UPDATE = {
  'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['WSDELETE'],
    'dynamodb:Attributes': ['pk', 'sk', 'counters_rebuild', 'stale_days'] },
  StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' },
};
const onDeleteRows = (roleId: string) => dynamodb(roleId)
  .filter((s) => JSON.stringify(s.condition ?? {}).includes('"WSDELETE"'))
  .map((s) => ({ actions: s.actions, condition: s.condition }));

describe('(8.00.00, G114) the counters rebuild after a cancelled workspace delete', () => {
  const role = () => rebuild().Role['Fn::GetAtt'][0];

  it('names what the code reads and writes, LOCKSTEP with after_cancel.py and stale_counter_days.py', () => {
    expect({ AFTER_CANCEL_MODE, AFTER_CANCEL_ROW_ATTRIBUTES, STALE_DAYS_READ_ATTRIBUTES, AFTER_CANCEL_WRITE_ATTRIBUTES,
      STALE_DAY_ATTRIBUTES }).toStrictEqual({
      AFTER_CANCEL_MODE: 'after_cancel',
      AFTER_CANCEL_ROW_ATTRIBUTES: ['pk', 'sk', 'status', 'workspace_id', 'counters_rebuild', 'deleting_at',
        'cancelled_at'],
      STALE_DAYS_READ_ATTRIBUTES: ['pk', 'sk', 'stale_days'],
      AFTER_CANCEL_WRITE_ATTRIBUTES: ['pk', 'sk', 'counters_rebuild', 'stale_days'],
      STALE_DAY_ATTRIBUTES: ['pk', 'sk', 'stale_days'],
    });
  });

  it('runs the rebuild worker once a day at 05:10 UTC in its after-cancel mode (an EventBridge rule: pay per use)', () => {
    const schedules = Object.keys(template.findResources('AWS::Events::Rule'))
      // The exact logical id: M1 counts it as having no deployment branch (migration_quiet.py, LOCKSTEP).
      .filter((id) => /^AggregatesRebuildWorkerAggregatesRebuildAfterCancelSchedule[0-9A-F]{8}$/.test(id))
      .map((id) => ScheduleSchema.parse(template.toJSON().Resources[id]));
    expect(schedules).toStrictEqual([{ expression: 'cron(10 5 * * ? *)', input: JSON.stringify({ mode: 'after_cancel' }) }]);
  });

  it('reaches the delete rows by a projected Query, a projected GetItem of the stale days and an UpdateItem of the rebuild state alone', () => {
    expect(onDeleteRows(role())).toStrictEqual([
      { actions: ['dynamodb:Query'], condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WSDELETE'] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': AFTER_CANCEL_ROW_ATTRIBUTES },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' } } },
      { actions: ['dynamodb:GetItem'], condition: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WSDELETE'] },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': STALE_DAYS_READ_ATTRIBUTES },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        Null: { 'dynamodb:Attributes': 'false' } } },
      { actions: ['dynamodb:UpdateItem'], condition: AFTER_CANCEL_UPDATE },
    ]);
  });

  it('reads a workspace\'s rebuild jobs by key (the job it started, the lock\'s dead-holder check)', () => {
    expect(withAction(role(), 'dynamodb:GetItem').map((s) => s.condition))
      .toContainEqual(leading([`WS#${ONE}#JOB#category_reprocess`]));
  });

  it('lets the aggregator record a skipped record\'s day: an UpdateItem of the stale days alone on WSDELETE, nothing returned', () => {
    const aggregator = findWorkerFunction(template, 'voc-aggregation-processor-').Role['Fn::GetAtt'][0];
    expect(onDeleteRows(aggregator)).toStrictEqual([{ actions: ['dynamodb:UpdateItem'], condition: {
      'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['WSDELETE'], 'dynamodb:Attributes': STALE_DAY_ATTRIBUTES },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': 'NONE' } } }]);
  });
});
