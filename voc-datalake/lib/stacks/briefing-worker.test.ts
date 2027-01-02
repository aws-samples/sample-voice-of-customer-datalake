/**
 * The morning brief's infrastructure (briefing-worker.ts, docs/briefing.md): pay-per-use only,
 * a KMS-encrypted queue + DLQ and topic, at most 2 builds at once, and least-privilege roles
 * on the worker and on the settings API that subscribes a user's own email.
 */
import { describe, it, expect, beforeAll } from 'vitest';
import { Match, Template } from 'aws-cdk-lib/assertions';

import { BRIEFCITE_PARTITIONS, BRIEFING_MAX_CONCURRENCY } from './briefing-worker';
import { actionsWithPrefix, apiTemplateAllPlugins, policyStatementsOf, serviceEnvironment } from '../test-support/api-stack-template';
import { MIGRATION_FREEZE_READ_CONDITION, MIGRATION_MARK_READ_CONDITION } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const holder: { processing?: Template; api?: Template } = {};
const processing = (): Template => holder.processing ?? (holder.processing = synthProcessingTemplate());
const api = (): Template => holder.api ?? (holder.api = apiTemplateAllPlugins());

/** Properties of the `type` resources whose rendered name property contains `fragment`. */
function named(type: string, fragment: string): Record<string, unknown>[] {
  return Object.values(processing().findResources(type)).flatMap((resource) => {
    const props: unknown = resource.Properties;
    if (typeof props !== 'object' || props === null) return [];
    const name = JSON.stringify(['QueueName', 'TopicName', 'Name'].map((key) => (key in props ? Reflect.get(props, key) : null)));
    return name.includes(fragment) ? [Object.fromEntries(Object.entries(props))] : [];
  });
}

beforeAll(() => {
  processing();
  api();
}, SYNTH_TIMEOUT_MS);

describe('VocProcessingStack: the brief worker', () => {
  it('builds from the queue one message at a time, at most two at once', () => {
    const mappings = Object.values(processing().findResources('AWS::Lambda::EventSourceMapping', {
      Properties: { EventSourceArn: { 'Fn::GetAtt': [Match.stringLikeRegexp('^BriefingWorkerQueue'), 'Arn'] } },
    }));
    expect(mappings.map((m) => m.Properties)).toStrictEqual([expect.objectContaining({
      BatchSize: 1,
      ScalingConfig: { MaximumConcurrency: BRIEFING_MAX_CONCURRENCY },
      FunctionResponseTypes: ['ReportBatchItemFailures'],
    })]);
  });

  it('encrypts the queue, its DLQ and the topic with a customer-managed key', () => {
    expect(named('AWS::SQS::Queue', 'voc-briefing-dlq').map((p) => 'KmsMasterKeyId' in p)).toStrictEqual([true]);
    const [queue] = named('AWS::SQS::Queue', '"voc-briefing-"');
    expect(queue).toMatchObject({ KmsMasterKeyId: expect.anything(), RedrivePolicy: { maxReceiveCount: 3 } });
    expect(named('AWS::SNS::Topic', 'voc-briefing').map((p) => 'KmsMasterKeyId' in p)).toStrictEqual([true]);
  });

  it('dispatches on a 15-minute schedule and creates no subscription in the template', () => {
    expect(named('AWS::Events::Rule', 'voc-briefing-dispatch').map((p) => p.ScheduleExpression))
      .toStrictEqual(['rate(15 minutes)']);
    expect(Object.keys(processing().findResources('AWS::SNS::Subscription'))).toStrictEqual([]);
  });

  it('reads, no Scan, and its one delete is pinned to the citation index (W7b): a brief row is never deleted', () => {
    const statements = policyStatementsOf(processing(), 'BriefingWorkerBriefingRole');
    expect(actionsWithPrefix(statements, 'dynamodb:')).not.toContain('dynamodb:Scan');
    const deletes = statements.filter((s) => s.actions.includes('dynamodb:DeleteItem'));
    expect(deletes.map((s) => [s.actions, s.condition])).toStrictEqual([[['dynamodb:DeleteItem'],
      { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...BRIEFCITE_PARTITIONS] } }]]);
  });

  it("puts each brief's citation index rows and reads the erasure marks back with the aggregates grant (W7b)", () => {
    const actions = actionsWithPrefix(policyStatementsOf(processing(), 'BriefingWorkerBriefingRole'), 'dynamodb:');
    expect(actions).toStrictEqual(expect.arrayContaining(['dynamodb:PutItem', 'dynamodb:UpdateItem',
      'dynamodb:BatchGetItem', 'dynamodb:Query']));
  });

  it('re-checks the reader in Cognito and publishes only to the brief topic', () => {
    const statements = policyStatementsOf(processing(), 'BriefingWorkerBriefingRole');
    expect(actionsWithPrefix(statements, 'cognito-idp:')).toStrictEqual(['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser']);
    const publish = statements.filter((s) => s.actions.includes('sns:Publish'));
    expect(publish.map((s) => s.resource)).toStrictEqual([expect.stringContaining('BriefingWorkerTopic')]);
  });

  it('reads voc-radar for the Radar cards, and only reads it (GetItem + Query)', () => {
    const env = serviceEnvironment(processing(), 'voc-briefing');
    expect(JSON.stringify(env.RADAR_TABLE)).toMatch(/Radar/);
    const radar = policyStatementsOf(processing(), 'BriefingWorkerBriefingRole').filter((s) => /Radar/.test(s.resource));
    expect(actionsWithPrefix(radar, 'dynamodb:')).toStrictEqual(['dynamodb:GetItem', 'dynamodb:Query']);
  });

  it("reads voc-workspaces' migration freeze row, its keys (3h-M3s-4: the dispatch skips while frozen)", () => {
    const env = serviceEnvironment(processing(), 'voc-briefing');
    expect(JSON.stringify(env.WORKSPACES_TABLE)).toMatch(/Workspaces/);
    const onWorkspaces = policyStatementsOf(processing(), 'BriefingWorkerBriefingRole')
      .filter((s) => /Workspaces/.test(s.resource));
    // ... and, beside it, the cut-over's mark, its keys and migrated_to (7.581.00: the dispatch skips once moved).
    expect(onWorkspaces.slice(0, 2).map((s) => ({ actions: s.actions, condition: s.condition }))).toStrictEqual([
      { actions: ['dynamodb:GetItem'], condition: MIGRATION_FREEZE_READ_CONDITION },
      { actions: ['dynamodb:GetItem'], condition: MIGRATION_MARK_READ_CONDITION },
    ]);
  });

  it("reads a workspace's member row and status by the resolver's projections, and the listing only (3h-S10)", () => {
    const onWorkspaces = policyStatementsOf(processing(), 'BriefingWorkerBriefingRole')
      .filter((s) => /Workspaces/.test(s.resource)).slice(2);
    expect(onWorkspaces.map((s) => s.actions)).toStrictEqual([['dynamodb:GetItem'], ['dynamodb:Query']]);
    const [member, listing] = onWorkspaces.map((s) => JSON.stringify(s.condition));
    expect(member).toContain('"dynamodb:Attributes":["pk","sk","role","status","name","slug"]');
    expect(member).not.toContain('email');
    expect(listing).toBe(JSON.stringify({ 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['WORKSPACES'] } }));
  });

  it("names its schedule as the migration's dry run counts its deployment skip", () => {
    // scripts/workspaces/migration_quiet.py SCHEDULE_SKIPS (LOCKSTEP): the rule's exact id and its suffix.
    expect(Object.keys(processing().findResources('AWS::Events::Rule'))
      .filter((id) => id.startsWith('BriefingWorker'))
      .map((id) => /^(BriefingWorkerDispatchSchedule)[0-9A-F]{8}$/.exec(id)?.[1] ?? id))
      .toStrictEqual(['BriefingWorkerDispatchSchedule']);
  });
});

describe('VocApiStack: the settings API serves /settings/my-briefing', () => {
  it('names the queue, the topic and the user pool', () => {
    const env = serviceEnvironment(api(), 'voc-settings-api');
    expect(JSON.stringify(env.BRIEFING_QUEUE_URL)).toContain('voc-briefing-');
    expect(JSON.stringify(env.BRIEFING_TOPIC_ARN)).toContain(':sns:');
    expect(env.USER_POOL_ID).toBeDefined();
  });

  it('may subscribe and read subscriptions on the brief topic only, and only read users', () => {
    const statements = policyStatementsOf(api(), 'SettingsLambdaRole');
    const snsStatements = statements.filter((s) => s.actions.some((a) => a.startsWith('sns:')));
    expect(snsStatements.map((s) => [s.actions, s.resource.includes('voc-briefing-')])).toStrictEqual([
      [['sns:Subscribe', 'sns:Unsubscribe', 'sns:GetSubscriptionAttributes', 'sns:SetSubscriptionAttributes'], true],
    ]);
    // AdminGetUser: the brief's email; with AdminListGroupsForUser, the live platform-admin check of
    // PUT /settings/appearance (lambda/shared/platform_admin_gate.py). Reads only.
    expect([...actionsWithPrefix(statements, 'cognito-idp:')].sort((a, b) => a.localeCompare(b))).toStrictEqual(
      ['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser']);
    expect(actionsWithPrefix(statements, 'sns:')).not.toContain('sns:Publish');
  });
});
