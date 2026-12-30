/**
 * The agents' heartbeat and the engineering agents (7.47.00, agent-heartbeat-engineering.ts): with
 * `-c engineeringAgents=true` it may invoke voc-engineering-start (by name, nothing else of the runtime), read a run's
 * META in voc-engineering (GetItem on the runs' partitions only) and re-check an agent's owner in Cognito; without the
 * flag it has none of it.
 */
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { FunctionVariablesSchema as VariablesSchema } from '../test-support/template-resources';

const HEARTBEAT_ROLE = 'AgentRuntimeAgentHeartbeatRole';

function heartbeatPolicies(template: Template): string {
  return JSON.stringify(template.findResources('AWS::IAM::Policy', {
    Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp(HEARTBEAT_ROLE) }]) },
  }));
}

function heartbeatEnv(template: Template): Record<string, unknown> {
  const [found] = Object.entries(template.findResources('AWS::Lambda::Function'))
    .filter(([id]) => /^AgentRuntimeAgentHeartbeat[0-9A-F]{8}$/.test(id)).map(([, resource]) => resource);
  return VariablesSchema.parse(found).Properties.Environment.Variables;
}

/** The heartbeat's statement named ``sid``, as text. */
function statement(template: Template, sid: string): string {
  const policies = Object.values(template.findResources('AWS::IAM::Policy', {
    Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp(HEARTBEAT_ROLE) }]) },
  }));
  const found = policies.flatMap((policy) => z.object({ Properties: z.object({ PolicyDocument: z.object({
    Statement: z.array(z.record(z.string(), z.unknown())) }) }) }).parse(policy).Properties.PolicyDocument.Statement)
    .filter((entry) => entry.Sid === sid);
  return JSON.stringify(found);
}

describe('the heartbeat without the engineering agents', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('holds no grant and no setting of theirs', () => {
    const template = synthProcessingTemplate({ context: ENGINEERING_OFF });
    expect(heartbeatPolicies(template)).not.toMatch(/StartEngineeringRuns|EngineeringRunStatus|cognito-idp/);
    expect(Object.keys(heartbeatEnv(template))).not.toContain('ENGINEERING_START_FUNCTION');
  });
});

describe('the heartbeat with -c engineeringAgents=true', { timeout: SYNTH_TIMEOUT_MS }, () => {
  let template: Template;
  beforeAll(() => {
    template = synthProcessingTemplate({ context: { engineeringAgents: 'true' } });
  }, SYNTH_TIMEOUT_MS);

  it('invokes voc-engineering-start by name and no other engineering function', () => {
    const start = statement(template, 'StartEngineeringRuns');
    expect(start).toMatch(/"Action":"lambda:InvokeFunction"/);
    expect(start).toMatch(/:function:voc-engineering-start/);
    expect(start).not.toMatch(/:\*"|\*"/);   // (unqualified: no version or alias wildcard)
    expect(heartbeatPolicies(template)).not.toMatch(/voc-engineering-(runtime|broker|board|cache)/);
  });

  it('reads an engineering run\'s META only: GetItem on the runs\' partitions', () => {
    const status = statement(template, 'EngineeringRunStatus');
    expect(status).toMatch(/"Action":"dynamodb:GetItem"/);
    // (8.00.00) `default` and one workspace id's runs, never `WS#*#RUN#*` (lib/utils/engineering-partitions.ts)
    const runs = ['WS#default#RUN#*', `WS#ws_${'?'.repeat(26)}#RUN#*`];
    expect(status).toContain(JSON.stringify({ Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': runs } } })
      .slice(1, -1));
  });

  it('re-checks an agent\'s owner in Cognito, read only', () => {
    const policies = heartbeatPolicies(template);
    expect(policies).toMatch(/"cognito-idp:AdminGetUser","cognito-idp:AdminListGroupsForUser"/);
    expect(policies).not.toMatch(/cognito-idp:Admin(Create|Delete|Update|Disable|Enable|AddUser|RemoveUser)/);
  });

  it('knows the start function, the module, the engineering table, the user pool and the run caps', () => {
    const env = heartbeatEnv(template);
    expect(env).toMatchObject({ ENGINEERING_AGENTS: 'on', ENGINEERING_RUN_CAP_USD: '50',
      ENGINEERING_RUN_TOKEN_CAP: '10000000' });
    expect(JSON.stringify(env.ENGINEERING_START_FUNCTION)).toMatch(/voc-engineering-start/);
    expect(Object.keys(env)).toStrictEqual(expect.arrayContaining(['ENGINEERING_TABLE', 'USER_POOL_ID']));
  });

  it('reads an issue\'s trusted triage row (its voc-agents grant) and may never write one (7.50.00)', () => {
    const deny = statement(template, 'DenyIssueTriageWrites');
    expect(deny).toMatch(/"Effect":"Deny"/);
    for (const action of ['BatchWriteItem', 'DeleteItem', 'PutItem', 'UpdateItem']) {
      expect(deny).toContain(`"dynamodb:${action}"`);
    }
    expect(deny).toMatch(/"ForAnyValue:StringLike":\{"dynamodb:LeadingKeys":\["ISSUE_TRIAGE#\*"\]\}/);
    expect(heartbeatPolicies(template)).toMatch(/"dynamodb:GetItem"/);
  });
});

// W1 (7.617.00, agent-runtime.ts): the tick wakes every workspace's agents (the registry, shared/agents_on.py), each
// run acting as its owner, so it reads the membership of any workspace (GetItem on `WS#*`, the resolver's projections
// only, as the API's functions), with or without `-c engineeringWorkspace` (whose one-workspace read, 3g3-r2b, it
// replaces).
describe('the heartbeat\'s membership reads (W1)', { timeout: SYNTH_TIMEOUT_MS }, () => {
  const WORKSPACE_ID = 'ws_01JD8X6V3KQ0Z5R7T9W2M4N6PA';

  /** Any workspace's members, the resolver's projections only, never the flag's one-workspace read. */
  function expectAnyWorkspacesMembers(policies: string): void {
    expect(policies).toMatch(/"dynamodb:LeadingKeys":\["WS#\*"\]/);
    expect(policies).toMatch(/"dynamodb:Attributes":\["pk","sk","role","status","name","slug"\]/);
    expect(policies).not.toMatch(/ReadDefaultsMembers/);
  }

  it('reads any workspace\'s members, the resolver\'s projections only, without -c engineeringWorkspace', () => {
    expectAnyWorkspacesMembers(heartbeatPolicies(synthProcessingTemplate()));
  });

  it('reads any workspace\'s members, the resolver\'s projections only, with -c engineeringWorkspace', () => {
    expectAnyWorkspacesMembers(heartbeatPolicies(synthProcessingTemplate({ context: { engineeringWorkspace: WORKSPACE_ID } })));
  });
});

describe('the heartbeat without the engineering agents, on triage', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('holds no triage Deny either', () => {
    expect(heartbeatPolicies(synthProcessingTemplate({ context: ENGINEERING_OFF }))).not.toMatch(/DenyIssueTriageWrites/);
  });
});
