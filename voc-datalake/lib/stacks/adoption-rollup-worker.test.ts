/**
 * voc-adoption-rollup (lib/stacks/adoption-rollup-worker.ts, VocProcessingStack, 7.70.00; docs/leadership-view.md):
 * its settings, its schedule and every statement of its role, pinned, with what it may not do: no Scan, no GetItem,
 * no write but the ADOPTION puts, no read of voc-feedback, no model.
 */
import { readFileSync } from 'node:fs';
import path from 'node:path';

import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { ONE_WORKSPACE as ONE } from '../test-support/iam-conditions';
import { MIGRATION_FREEZE_READ_CONDITION, MIGRATION_MARK_READ_CONDITION } from '../test-support/iam-statements';
import { scheduledRunRecordCondition } from '../test-support/scheduled-run-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import {
  findWorkerFunction, FunctionPropertiesSchema, pinnedStatements, RetryConfigSchema, ScheduleSchema,
} from '../test-support/worker-function';
import { byCodeUnit } from '../utils/compare';
import {
  ADOPTION_PARTITIONS, AGENT_LISTING_PARTITIONS, AGENT_RUN_PARTITIONS, CONVERSATIONS_BY_SCOPE_KIND_INDEX,
  PROJECT_QUERY_ATTRIBUTES, PROJECT_QUERY_PARTITIONS, SCOPE_KIND_PARTITIONS, WALK_MARK_ATTRIBUTES, WALK_STATE_PARTITION,
} from './adoption-rollup-worker';
import { sourceStringConstant } from '../test-support/cross-language-invariants';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

const worker = () => findWorkerFunction(template, 'voc-adoption-rollup-');
/** The role's statements, pinned (the audit-row guard's Denies, every writer's of voc-aggregates, left out). */
const statements = () => pinnedStatements(template, worker().Role['Fn::GetAtt'][0]);
const dynamodbStatements = () => statements().filter((s) => s.actions.some((action) => action.startsWith('dynamodb:')));
/** The table a statement names (the fixture's table id) and the index after it, if any. */
function target(resource: string): string {
  const table = /ExportsOutputFnGetAtt([A-Z][a-z]+)/.exec(resource)?.[1] ?? resource;
  const index = /\/index\/([a-z0-9-]+)/.exec(resource)?.[1];
  return index === undefined ? table : `${table}/${index}`;
}
/** The walk's mark read (8.00.00, decision #4): `CITEINDEX`, its mark attribute alone, a projection required. */
const WALK_MARK_READ_CONDITION = {
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['CITEINDEX'] },
  'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'scope_kinds_done_at'] },
  StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
  Null: { 'dynamodb:Attributes': 'false' },
};
const projected = (partitions: string[], attributes: string[]) => ({
  'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions },
  'ForAllValues:StringEquals': { 'dynamodb:Attributes': attributes },
  StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
});


describe('the voc-adoption-rollup job', () => {
  it('runs the rollup handler 15 minutes at most at 512 MB, with no reserved concurrency and no async retry', () => {
    const fn = Object.values(template.findResources('AWS::Lambda::Function'))
      .map((resource) => FunctionPropertiesSchema.parse(resource).Properties)
      .filter((properties) => JSON.stringify(properties['FunctionName'] ?? '').includes('voc-adoption-rollup-'));
    expect(fn.map((properties) => [properties['Handler'], properties['MemorySize'], properties['Timeout']]))
      .toStrictEqual([['jobs/adoption_rollup/handler.lambda_handler', 512, 900]]);
    expect(fn.filter((properties) => 'ReservedConcurrentExecutions' in properties)).toStrictEqual([]);
    const retries = Object.values(template.findResources('AWS::Lambda::EventInvokeConfig'))
      .map((resource) => RetryConfigSchema.parse(resource).Properties)
      .filter((config) => config.FunctionName.Ref.startsWith('AdoptionRollupWorkerAdoptionRollup'))
      .map((config) => config.MaximumRetryAttempts);
    expect(retries).toStrictEqual([0]);
  });

  it('is told its five tables and nothing else', () => {
    expect(Object.keys(worker().Environment.Variables).sort(byCodeUnit)).toStrictEqual(['AGENTS_TABLE',
      'AGGREGATES_TABLE', 'APP_VERSION', 'CONVERSATIONS_TABLE', 'LOG_LEVEL', 'POWERTOOLS_SERVICE_NAME', 'PROJECTS_TABLE',
      'WORKSPACES_TABLE']);
  });

  it('ticks at 03:05 UTC in scheduled mode: an EventBridge rule, no fixed cost', () => {
    const schedules = Object.keys(template.findResources('AWS::Events::Rule'))
      // The exact logical id and its suffix: M1 names it as skipping (migration_quiet.py SCHEDULE_SKIPS, LOCKSTEP).
      .filter((id) => /^AdoptionRollupWorkerAdoptionRollupSchedule[0-9A-F]{8}$/.test(id))
      .map((id) => ScheduleSchema.parse(template.toJSON().Resources[id]));
    expect(schedules).toStrictEqual([{ expression: 'cron(5 3 * * ? *)', input: JSON.stringify({ mode: 'scheduled' }) }]);
  });

  it('reads by projected Query only and puts only the ADOPTION rows, one workspace id each', () => {
    expect(ADOPTION_PARTITIONS).toStrictEqual(['ADOPTION#ROLLUP', `WS#${ONE}#ADOPTION#ROLLUP`]);
    // The deployment's agents and each workspace's own (8.00.00), one workspace id per pattern.
    expect([AGENT_LISTING_PARTITIONS, AGENT_RUN_PARTITIONS])
      .toStrictEqual([['AGENTS', `WS#${ONE}#AGENTS`], ['AGENT#*', `WS#${ONE}#AGENT#*`]]);
    const grants = dynamodbStatements().map(({ sid, actions, condition, resource }) => ({
      sid, actions, condition, target: target(resource) }));
    grants.sort((a, b) => byCodeUnit(`${a.target}${a.sid ?? ''}`, `${b.target}${b.sid ?? ''}`));
    expect(grants).toStrictEqual([
      { sid: 'QueryAgentListing', actions: ['dynamodb:Query'], target: 'Agents/gsi1-by-agents-listing',
        condition: projected(AGENT_LISTING_PARTITIONS, ['pk', 'sk', 'gsi1pk', 'gsi1sk']) },
      { sid: 'QueryAgentRuns', actions: ['dynamodb:Query'], target: 'Agents',
        condition: projected(AGENT_RUN_PARTITIONS, ['pk', 'sk', 'started_at']) },
      // Its run's row (3h-M1 item 6, shared/scheduled_runs.py): a run row's put only.
      { sid: undefined, actions: ['dynamodb:PutItem'], target: 'Aggregates', condition: scheduledRunRecordCondition('adoption_rollup') },
      { sid: undefined, actions: ['dynamodb:PutItem'], target: 'Aggregates',
        condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ADOPTION_PARTITIONS } } },
      { sid: 'ReadConversationsWalkMark', actions: ['dynamodb:GetItem'], target: 'Aggregates',
        condition: WALK_MARK_READ_CONDITION },
      { sid: 'CountAssistantConversations', actions: ['dynamodb:Query'], target: 'Conversations/gsi1-by-kind-updated-at',
        condition: { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['assistant'] },
          StringEquals: { 'dynamodb:Select': 'COUNT' } } },
      // (8.00.00, decision #4) each scope's own partition of the per-scope index, a count alone.
      { sid: 'CountScopeConversations', actions: ['dynamodb:Query'], target: 'Conversations/gsi2-by-scope-kind-updated-at',
        condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['assistant', `WS#${ONE}#assistant`] },
          StringEquals: { 'dynamodb:Select': 'COUNT' } } },
      { sid: 'QueryProjects', actions: ['dynamodb:Query'], target: 'Projects',
        condition: projected(PROJECT_QUERY_PARTITIONS, PROJECT_QUERY_ATTRIBUTES) },
      // The migration's freeze row (3h-M3s-6): its keys only, its one GetItem; and the cut-over's mark (7.581.00):
      // its keys and migrated_to.
      { sid: undefined, actions: ['dynamodb:GetItem'], target: 'Workspaces', condition: MIGRATION_FREEZE_READ_CONDITION },
      { sid: undefined, actions: ['dynamodb:GetItem'], target: 'Workspaces', condition: MIGRATION_MARK_READ_CONDITION },
      { sid: 'QueryWorkspaceListing', actions: ['dynamodb:Query'], target: 'Workspaces',
        condition: projected(['WORKSPACES'], ['pk', 'sk', 'workspace_id', 'status']) },
    ]);
  });

  it('never Scans, gets (but the freeze row, the mark and the walk\'s mark), updates, deletes or batches, and never reaches voc-feedback', () => {
    const actions = new Set(dynamodbStatements().flatMap((s) => s.actions));
    expect([...actions].sort(byCodeUnit)).toStrictEqual(['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:Query']);
    expect(dynamodbStatements().filter((s) => s.actions.includes('dynamodb:GetItem')).map((s) => s.condition))
      .toStrictEqual([MIGRATION_FREEZE_READ_CONDITION, MIGRATION_MARK_READ_CONDITION, WALK_MARK_READ_CONDITION]);
    expect(dynamodbStatements().map((s) => target(s.resource)).filter((t) => t.startsWith('Feedback'))).toStrictEqual([]);
  });

  it('calls no model and reaches nothing but its tables, the key, its logs and itself', () => {
    const services = new Set(statements().flatMap((s) => s.actions).map((action) => action.split(':')[0] ?? ''));
    expect([...services].sort(byCodeUnit).filter((service) => service !== 'logs'))
      .toStrictEqual(['dynamodb', 'kms', 'lambda']);
    expect(statements().filter((s) => s.effect !== 'Allow')).toStrictEqual([]);
  });

  it('may invoke itself alone, by its own name (8.00.00: the hand-over of the day\'s remaining scopes)', () => {
    const invokes = statements().filter((s) => s.actions.some((action) => action.startsWith('lambda:')));
    expect(invokes.map((s) => [s.sid, s.actions])).toStrictEqual([['InvokeItself', ['lambda:InvokeFunction']]]);
    const [invoke] = invokes;
    expect(invoke?.resource).toContain('function:voc-adoption-rollup-');
    expect(invoke?.resource).not.toContain('*');
  });

  it('holds a project Query to exactly the attributes the code projects (lambda/shared/adoption_rollup.py)', () => {
    const source = readFileSync(path.join(__dirname, '../../lambda/shared/adoption_rollup.py'), 'utf8');
    const listed = /PROJECT_ATTRIBUTES: Final = \(([^)]*)\)/s.exec(source)?.[1] ?? '';
    const named = [...listed.matchAll(/'([a-z_]+)'/g)].map((match) => match[1] ?? '');
    // The two from shared/adoption_validation.py, named by their constants there, and the registry's delete mark.
    expect([...named, 'synthetic', 'validation', 'results', 'deleted_at'].sort(byCodeUnit))
      .toStrictEqual([...PROJECT_QUERY_ATTRIBUTES].sort(byCodeUnit));
  });

  it('(8.00.00, decision #4) names the per-scope index, its partitions and the walk\'s mark as the Python does', () => {
    expect(CONVERSATIONS_BY_SCOPE_KIND_INDEX)
      .toBe(sourceStringConstant('CONVERSATIONS_BY_SCOPE_KIND_INDEX', 'lambda', 'shared', 'indexes.py'));
    expect(SCOPE_KIND_PARTITIONS).toStrictEqual([sourceStringConstant('ASSISTANT_KIND', 'lambda', 'shared',
      'conversations.py'), `WS#${ONE}#assistant`]);
    expect([WALK_STATE_PARTITION, WALK_MARK_ATTRIBUTES[2]]).toStrictEqual(['CITEINDEX',
      sourceStringConstant('WALK_SCOPE_KINDS_DONE', 'lambda', 'shared', 'review_citations.py')]);
    expect(readFileSync(path.join(__dirname, '../../lambda/shared/review_citations.py'), 'utf8'))
      .toContain(`WALK_STATE_KEY: Final = {'pk': '${WALK_STATE_PARTITION}', 'sk': 'review_copies'}`);
  });
});
