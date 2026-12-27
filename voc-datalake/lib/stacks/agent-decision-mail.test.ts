/**
 * The agent decision email (8.00.00, G258; lib/stacks/agent-decision-mail.ts): with `-c emailFrom` only, the worker
 * `voc-agent-decision-mail` exists with exactly its grants (`ses:SendEmail` pinned to the From address, the opt-in
 * partitions of voc-aggregates, reads elsewhere), the conductor may invoke exactly it and is told its name, and the
 * settings API is told the email exists. Without the flag none of it is there.
 */
import { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { buildApiStack, apiTemplate, serviceEnvironment } from '../test-support/api-stack-template';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction, pinnedStatements } from '../test-support/worker-function';
import { byCodeUnit } from '../utils/compare';
import { DECISION_MAIL_FUNCTION_ENV, DECISION_MAIL_PARTITIONS } from './agent-decision-mail';

const EMAIL_FROM = 'noreply@voc.example.com';
const withEmail = () => synthProcessingTemplate({ withIndexes: true, context: { emailFrom: EMAIL_FROM } });
const withoutEmail = () => synthProcessingTemplate({ withIndexes: true });
const apiWithEmail: { template?: Template } = {};
const settingsWithEmail = () => {
  apiWithEmail.template ??= Template.fromStack(buildApiStack({ emailFrom: EMAIL_FROM }));
  return serviceEnvironment(apiWithEmail.template, 'voc-settings-api');
};

beforeAll(() => {
  withEmail();
  withoutEmail();
}, SYNTH_TIMEOUT_MS);

function functionsJson(template: Template): string {
  return JSON.stringify(Object.values(template.findResources('AWS::Lambda::Function')));
}

const roleOf = (template: Template, fragment: string): string => findWorkerFunction(template, fragment).Role['Fn::GetAtt'][0];

/** `values` in the order of their JSON (an order-free comparison of statements). */
function sortedByJson<T>(values: readonly T[]): T[] {
  return [...values].sort((a, b) => byCodeUnit(JSON.stringify(a), JSON.stringify(b)));
}

describe('without -c emailFrom', () => {
  it('builds no decision mail worker and grants nobody SES', () => {
    expect(functionsJson(withoutEmail())).not.toContain('voc-agent-decision-mail');
    expect(JSON.stringify(withoutEmail().toJSON())).not.toContain('ses:SendEmail');
  });

  it('tells the conductor of no worker and lets it invoke none', () => {
    const conductor = findWorkerFunction(withoutEmail(), 'voc-agent-conductor-');
    expect(conductor.Environment.Variables).not.toHaveProperty(DECISION_MAIL_FUNCTION_ENV);
    const invokes = pinnedStatements(withoutEmail(), roleOf(withoutEmail(), 'voc-agent-conductor-'))
      .filter((s) => s.sid === 'InvokeDecisionMail');
    expect(invokes).toStrictEqual([]);
  });

  it('does not tell the settings API the email exists', () => {
    expect(serviceEnvironment(apiTemplate(), 'voc-settings-api')).not.toHaveProperty('AGENT_DECISION_MAIL');
  }, SYNTH_TIMEOUT_MS);
});

describe('with -c emailFrom', () => {
  const worker = () => findWorkerFunction(withEmail(), 'voc-agent-decision-mail-');
  const statements = () => pinnedStatements(withEmail(), roleOf(withEmail(), 'voc-agent-decision-mail-'));

  it('builds the worker, told its tables, the user pool and the sender, with no retry', () => {
    expect(worker().Handler).toBe('agents/decision_mail/handler.lambda_handler');
    expect(Object.keys(worker().Environment.Variables).sort(byCodeUnit)).toStrictEqual([
      'AGENTS_TABLE', 'AGGREGATES_TABLE', 'APP_VERSION', 'EMAIL_FROM', 'LOG_LEVEL', 'POWERTOOLS_SERVICE_NAME',
      'USER_POOL_ID', 'WORKSPACES_TABLE']); // APP_VERSION: every reader of voc-aggregates (7.133.00, lib/utils/app-version-env.ts)
    expect(worker().Environment.Variables.EMAIL_FROM).toBe(EMAIL_FROM);
  });

  it('sends only from the configured address, on its SES identities', () => {
    const ses = statements().filter((s) => s.actions.some((action) => action.startsWith('ses:')));
    expect(ses.map((s) => [s.actions, s.condition])).toStrictEqual([
      [['ses:SendEmail'], { StringEquals: { 'ses:FromAddress': EMAIL_FROM } }]]);
    expect(ses[0]?.resource).toContain('identity/voc.example.com');
    expect(ses[0]?.resource).toContain(`identity/${EMAIL_FROM}`);
  });

  it('queries, puts and updates voc-aggregates only in the opt-in partitions, and deletes nothing anywhere', () => {
    const onAggregates = statements().filter((s) => s.actions.some((a) => a.startsWith('dynamodb:'))
      && s.resource.includes('Aggregates'));
    const pinned = { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': DECISION_MAIL_PARTITIONS } };
    expect(sortedByJson(onAggregates.map((s) => [s.actions, s.condition]))).toStrictEqual(sortedByJson([
      [['dynamodb:PutItem', 'dynamodb:UpdateItem'], pinned], [['dynamodb:Query'], pinned]]));
    expect(DECISION_MAIL_PARTITIONS).toStrictEqual(['AGENTMAIL', `WS#ws_${'?'.repeat(26)}#AGENTMAIL`]);
    const actions = statements().flatMap((s) => s.actions);
    expect(actions.filter((a) => /Delete|BatchWrite|Scan/.test(a))).toStrictEqual([]);
  });

  it('reads one agent and run row, and a member\'s role and status, never writes voc-agents or voc-workspaces', () => {
    const on = (fragment: string) => statements()
      .filter((s) => s.actions.some((a) => a.startsWith('dynamodb:')) && s.resource.includes(fragment))
      .flatMap((s) => s.actions);
    expect(on('Agents')).toStrictEqual(['dynamodb:GetItem']);
    expect(on('Workspaces')).toStrictEqual(['dynamodb:GetItem']);
  });

  it('re-checks each person in Cognito, no directory write', () => {
    const cognito = statements().flatMap((s) => s.actions).filter((a) => a.startsWith('cognito-idp:')).sort(byCodeUnit);
    expect(cognito).toStrictEqual(['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser']);
  });

  it('lets the conductor invoke exactly the worker, by name, and tells it the name', () => {
    const conductor = findWorkerFunction(withEmail(), 'voc-agent-conductor-');
    expect(JSON.stringify(conductor.Environment.Variables[DECISION_MAIL_FUNCTION_ENV])).toContain('voc-agent-decision-mail');
    const invokes = pinnedStatements(withEmail(), roleOf(withEmail(), 'voc-agent-conductor-'))
      .filter((s) => s.sid === 'InvokeDecisionMail');
    expect(invokes.map((s) => s.actions)).toStrictEqual([['lambda:InvokeFunction']]);
    expect(invokes[0]?.resource).toContain(':function:voc-agent-decision-mail');
  });

  it('tells the settings API the email exists', () => {
    expect(settingsWithEmail().AGENT_DECISION_MAIL).toBe('on');
  }, SYNTH_TIMEOUT_MS);
});
