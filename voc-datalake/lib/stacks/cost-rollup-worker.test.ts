/**
 * voc-cost-rollup (lib/stacks/cost-rollup-worker.ts, VocProcessingStack; docs/multi-workspace.md "Cost per
 * workspace"): its settings, its schedule and every statement of its role, pinned.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import {
  MIGRATION_FREEZE_READ_CONDITION, MIGRATION_MARK_READ_CONDITION, WORKSPACE_STATUS_READ_CONDITION,
} from '../test-support/iam-statements';
import { scheduledRunRecordCondition } from '../test-support/scheduled-run-statements';
import { itemAt } from '../test-support/guards';
import { ONE_WORKSPACE as ONE } from '../test-support/iam-conditions';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import {
  findWorkerFunction, FunctionPropertiesSchema, pinnedStatements, RetryConfigSchema, ScheduleSchema,
} from '../test-support/worker-function';
import { byCodeUnit } from '../utils/compare';
import { COST_PARTITIONS } from './cost-rollup-worker';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

const worker = () => findWorkerFunction(template, 'voc-cost-rollup-');
/** The role's statements, pinned, actions sorted (the audit-row guard's Denies, every writer's of voc-aggregates, left
 *  out). */
const statements = () => pinnedStatements(template, worker().Role['Fn::GetAtt'][0]);
const on = (service: string) => statements().filter((s) => s.actions.some((action) => action.startsWith(service)));


describe('the voc-cost-rollup job', () => {
  it('reserves no concurrency, which a Workshop Studio account cannot spare (CHANGELOG 7.23.00, Known issues)', () => {
    const rollups = Object.values(template.findResources('AWS::Lambda::Function'))
      .map((fn) => FunctionPropertiesSchema.parse(fn).Properties)
      .filter((properties) => JSON.stringify(properties['FunctionName'] ?? '').includes('voc-cost-rollup-'));
    expect(rollups).toHaveLength(1);
    const rollup = itemAt(rollups, 0);
    expect(rollup).not.toHaveProperty('ReservedConcurrentExecutions');
    expect([rollup['MemorySize'], rollup['Timeout']]).toStrictEqual([256, 900]);
  });

  it('runs the rollup handler 15 minutes at most, with no async retry', () => {
    expect(worker().Handler).toBe('jobs/cost_rollup/handler.lambda_handler');
    const retries = Object.values(template.findResources('AWS::Lambda::EventInvokeConfig'))
      .map((resource) => RetryConfigSchema.parse(resource).Properties)
      .filter((config) => config.FunctionName.Ref.startsWith('CostRollupWorkerCostRollup'))
      .map((config) => config.MaximumRetryAttempts);
    expect(retries).toStrictEqual([0]);
  });

  it('is told its two tables and the log groups it reads, and no secret', () => {
    const variables = worker().Environment.Variables;
    expect(Object.keys(variables).sort(byCodeUnit)).toStrictEqual(['AGGREGATES_TABLE', 'APP_VERSION', 'LOG_LEVEL',
      'POWERTOOLS_SERVICE_NAME', 'SYSTEM_EXTRA_LOG_GROUPS', 'SYSTEM_LOG_GROUP_PATTERN', 'WORKSPACES_TABLE']); // APP_VERSION: every reader of voc-aggregates (7.133.00, lib/utils/app-version-env.ts)
    expect(JSON.stringify(variables.SYSTEM_LOG_GROUP_PATTERN)).toContain('/aws/lambda/voc-*-');
    // 8.00.00: the product-document extractor's CloudFormation-named group (the fixture's tables are TestDeps').
    expect(variables.SYSTEM_EXTRA_LOG_GROUPS).toBe('product-doc-extractor=TestDeps-ProductDocExtractorLambdaLogs');
  });

  it('ticks at 02:15 UTC in scheduled mode', () => {
    const schedules = Object.keys(template.findResources('AWS::Events::Rule'))
      // The exact logical id and its suffix: M1 names it as skipping (migration_quiet.py SCHEDULE_SKIPS, LOCKSTEP).
      .filter((id) => /^CostRollupWorkerCostRollupSchedule[0-9A-F]{8}$/.test(id))
      .map((id) => ScheduleSchema.parse(template.toJSON().Resources[id]));
    expect(schedules).toStrictEqual([{ expression: 'cron(15 2 * * ? *)', input: JSON.stringify({ mode: 'scheduled' }) }]);
  });

  it('lists the log groups, queries the deployment\'s voc-* Lambda groups only, and polls and stops by query id', () => {
    const search = on('logs:').filter((s) => !s.actions.includes('logs:PutLogEvents')).map((s) => ({
      actions: s.actions, condition: s.condition,
      // Each granted log-group name (the account and region are tokens), or `*`.
      groups: s.resource === '"*"' ? ['*'] : [...s.resource.matchAll(/log-group:([^"]*)"/g)].map((match) => match[1]),
    }));
    expect(search).toStrictEqual([
      { actions: ['logs:DescribeLogGroups'], condition: undefined, groups: ['*'] },
      { actions: ['logs:StartQuery'], condition: undefined,
        groups: ['/aws/lambda/voc-*-', '/aws/lambda/voc-*-', 'TestDeps-ProductDocExtractorLambdaLogs*'] },
      { actions: ['logs:GetQueryResults', 'logs:StopQuery'], condition: undefined, groups: ['*'] },
    ]);
    // The groups themselves and their streams (`…:*`), as System → Logs is granted them.
    expect(on('logs:StartQuery')[0]?.resource).toContain(':*"');
  });

  it('puts only the cost rows in voc-aggregates, one workspace id each, reads only those and a workspace\'s status', () => {
    expect(COST_PARTITIONS).toStrictEqual([`WS#${ONE}#COST`, 'DEPLOYMENT#COST', 'UNATTRIBUTED#COST']);
    const dynamodb = on('dynamodb:').map(({ actions, condition, resource }) => ({ actions, condition,
      table: /ExportsOutputFnGetAtt([A-Z][a-z]+)/.exec(resource)?.[1] ?? resource }));
    dynamodb.sort((a, b) => byCodeUnit(a.table, b.table));
    expect(dynamodb).toStrictEqual([
      // Its run's row (3h-M1 item 6, shared/scheduled_runs.py): a run row's put only.
      { actions: ['dynamodb:PutItem'], condition: scheduledRunRecordCondition('cost_rollup'), table: 'Aggregates' },
      // 8.00.00: a workspace's day (is it counted already?) and the deployment's days the freeze left: a GetItem each
      // (granted with the job's other reads, before its cost rows' put).
      { actions: ['dynamodb:GetItem'],
        condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`WS#${ONE}#COST`, 'DEPLOYMENT#COST'] } },
        table: 'Aggregates' },
      { actions: ['dynamodb:PutItem'], condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': COST_PARTITIONS } },
        table: 'Aggregates' },
      { actions: ['dynamodb:GetItem'], condition: WORKSPACE_STATUS_READ_CONDITION, table: 'Workspaces' },
      // The migration's freeze row (3h-M3s-6): its keys only.
      { actions: ['dynamodb:GetItem'], condition: MIGRATION_FREEZE_READ_CONDITION, table: 'Workspaces' },
    ]);
  });

  it('reads the migration\'s freeze row alone, never the cut-over\'s mark (7.581.00: DEPLOYMENT#COST is kept)', () => {
    // Only the freeze leaves the deployment's row; the move never does, so the job has no mark read to fail on.
    const conditions = on('dynamodb:GetItem').map((s) => s.condition);
    expect(conditions).toContainEqual(MIGRATION_FREEZE_READ_CONDITION);
    expect(conditions).not.toContainEqual(MIGRATION_MARK_READ_CONDITION);
  });

  it('calls no model and reaches nothing but its logs, the two tables and the key', () => {
    const services = new Set(statements().flatMap((s) => s.actions).map((action) => action.split(':')[0] ?? ''));
    expect([...services].sort(byCodeUnit)).toStrictEqual(['dynamodb', 'kms', 'logs']);
    expect(statements().filter((s) => s.effect !== 'Allow')).toStrictEqual([]);
  });
});
