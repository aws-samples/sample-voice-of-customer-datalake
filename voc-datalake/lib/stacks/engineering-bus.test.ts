/**
 * The engineering bus (engineering-bus.ts, docs/autonomous-engineering.md): on by default, absent with
 * -c engineeringAgents=false; on, one custom bus with no archive, ONE rule sending every event to the inbox router, which
 * pushes to the delivery function (no queue per role or agent: only the DLQ), and the board API behind an
 * IAM-authenticated function URL with no resource-based permission, each role holding exactly the calls its code
 * makes.
 */
import * as fs from 'fs';
import * as path from 'path';

import { describe, expect, it } from 'vitest';
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { ENGINEERING_DLQ_BASE_NAME, ENGINEERING_WORKSPACE_READER_SERVICES } from './dlq-alarms';
import { ENGINEERING_API_DETAIL_TYPES, ENGINEERING_REPORTS_FUNCTION_BASE_NAME, OTHERS_ROWS } from './engineering-bus';
import { MEMORY_SIZES } from '../sizing/policy';
import {
  AGENT_ROLE_NAME_PATTERN_JOIN, ENGINEERING_OFF, functionRoleId, functionStatements as statementsOf, functionUrlAuthTypes,
  policiesWithStatement, processingSynths,
} from '../test-support/engineering-template';
import { byCodeUnit } from '../utils/compare';
import { FREEZE_REFUSAL_READS, freezeRefusalReadsOf } from '../test-support/iam-statements';
import { ONE_WORKSPACE } from '../test-support/iam-conditions';

const template = processingSynths({
  off: ENGINEERING_OFF, on: { engineeringAgents: true },
  // Step 1 of 7.608.00's upgrade (CHANGELOG 7.608.00): the agent roles drained off the bus's policy.
  drain: { engineeringAgents: true, engineeringBusDrain: true },
});
/** The Agents API's role (VocApiStack's), by the fixed name the bus's policy admits it by (7.51.02). */
const AGENTS_API_ROLE_ARN = { 'Fn::Join': ['', ['arn:', { Ref: 'AWS::Partition' }, ':iam::111111111111:role/voc-agents-api-',
  { Ref: 'AWS::AccountId' }, '-', { Ref: 'AWS::Region' }]] };

/** The logical id of the ONE function whose physical name starts with `baseName`. */
function functionId(synthesized: Template, baseName: string): string {
  const ids = Object.entries(synthesized.findResources('AWS::Lambda::Function'))
    .filter(([, resource]) => JSON.stringify(resource.Properties?.FunctionName ?? '').includes(`"${baseName}-"`))
    .map(([id]) => id);
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
}

/** The calls the function's role is allowed (its Deny of the cost rows has a test of its own). */
function actionsOf(synthesized: Template, fnId: string): string[] {
  return [...new Set(statementsOf(synthesized, fnId).filter((statement) => statement.Effect !== 'Deny')
    .flatMap((statement) => [statement.Action].flat()))].sort(byCodeUnit);
}

/** The logical ids of the queues whose physical name starts with `baseName`. */
function queueIds(synthesized: Template, baseName: string): string[] {
  return Object.entries(synthesized.findResources('AWS::SQS::Queue'))
    .filter(([, queue]) => JSON.stringify(queue.Properties?.QueueName ?? '').includes(`"${baseName}`))
    .map(([id]) => id);
}

/** The bus's one dead-letter queue. */
function dlqId(synthesized: Template): string {
  const ids = queueIds(synthesized, `${ENGINEERING_DLQ_BASE_NAME}-`);
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
}

function busId(synthesized: Template): string {
  return Object.keys(synthesized.findResources('AWS::Events::EventBus'))[0] ?? '';
}

/** The stack key's actions: only what a table read or write and a queue send need. */
const KEY_ACTIONS = ['kms:Decrypt', 'kms:GenerateDataKey'];

/** The services the function's key statement lets the key be used through (kms:ViaService); asserts one statement. */
function keyServices(on: Template, fnId: string): unknown {
  const keyStatements = statementsOf(on, fnId).filter((statement) => JSON.stringify(statement.Action).includes('kms:'));
  expect(keyStatements).toHaveLength(1);
  return z.looseObject({ Condition: z.object({ StringEquals: z.object({ 'kms:ViaService': z.unknown() }) }) })
    .parse(keyStatements[0]).Condition.StringEquals['kms:ViaService'];
}
const TABLE_ACTIONS = ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'];
/** The fixture's voc-engineering table, imported from the test's dependency stack. */
const TABLE_ARN_IMPORT = /Fn::ImportValue.*TestDeps:ExportsOutputFnGetAttEngineering[0-9A-F]+Arn/;
/** The fixture's workspace bucket, imported from the test's dependency stack. */
const WORKSPACE_IMPORT = /Fn::ImportValue.*TestDeps:ExportsOutput\w*EngineeringWorkspace/;

/** The router's environment variables in the flag-on synth. */
function routerEnv(on: Template): Record<string, unknown> {
  const props = on.findResources('AWS::Lambda::Function')[functionId(on, 'voc-engineering-router')]?.Properties;
  return z.record(z.string(), z.unknown()).parse(props?.Environment?.Variables);
}

/** A bus policy's length as EventBridge counts it: its JSON with these statements. */
function policyLength(statements: Iterable<unknown>): number {
  return JSON.stringify({ Version: '2012-10-17', Statement: [...statements] }).length;
}

const ACCOUNT = '123456789012';
const WIDEST_REGION = 'ap-southeast-7';

/** `value` with every reference resolved at its longest: a generated role name is at most 64 characters, the fixed
 *  names are the template's with a deployment's prefix, in the widest region. */
function atLongest(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(atLongest);
  if (value === null || typeof value !== 'object') return value;
  const record = z.record(z.string(), z.unknown()).parse(value);
  if ('Ref' in record) {
    return { 'AWS::Partition': 'aws', 'AWS::AccountId': ACCOUNT, 'AWS::Region': WIDEST_REGION }[String(record.Ref)];
  }
  if ('Fn::GetAtt' in record) {
    const [id] = z.tuple([z.string(), z.string()]).parse(record['Fn::GetAtt']);
    return id.includes('Bus') ? `arn:aws:events:${WIDEST_REGION}:${ACCOUNT}:event-bus/b-voc-engineering-${ACCOUNT}-${WIDEST_REGION}`
      : `arn:aws:iam::${ACCOUNT}:role/${'r'.repeat(64)}`;
  }
  if ('Fn::Join' in record) {
    const [separator, parts] = z.tuple([z.string(), z.array(z.unknown())]).parse(record['Fn::Join']);
    return parts.map((part) => String(atLongest(part))).join(separator).replace(':role/voc-', ':role/b-voc-');
  }
  return Object.fromEntries(Object.entries(record).map(([key, inner]) => [key, atLongest(inner)]));
}

/** The bus policy's resources in the order CloudFormation writes them (each waits for the one before), each statement
 *  resolved at its longest. */
function busPolicies(on: Template): { id: string; statement: unknown }[] {
  const policies = on.findResources('AWS::Events::EventBusPolicy');
  const after = new Map(Object.entries(policies).flatMap(([id, policy]) =>
    z.array(z.string()).parse([policy.DependsOn ?? []].flat()).filter((dep) => dep in policies).map((dep) => [dep, id])));
  const ordered: string[] = [];
  let at = Object.keys(policies).find((id) => ![...after.values()].includes(id));
  while (at !== undefined && ordered.length < Object.keys(policies).length) {
    ordered.push(at);
    at = after.get(at);
  }
  return ordered.map((id) => ({ id, statement: atLongest(policies[id]?.Properties?.Statement) }));
}

/** 7.607.00's bus policy, by logical id, at worst-case names (5115aaa68's code without the plan reviewer's role). */
function deployed7607(): Map<string, unknown> {
  return new Map(Object.entries(z.record(z.string(), z.unknown()).parse(JSON.parse(fs.readFileSync(
    path.join(__dirname, '../test-support/engineering-bus-policy-7.607.json'), 'utf8')))));
}

/** The largest the policy grows while `policies` are written over `deployed` in their order: CloudFormation updates a
 *  logical id in place or creates it, and deletes what the new template leaves out only at its cleanup. */
function peakOver(deployed: ReadonlyMap<string, unknown>, policies: readonly { id: string; statement: unknown }[]): number {
  const state = new Map(deployed);
  let peak = policyLength(state.values());
  for (const { id, statement } of policies) {
    state.set(id, statement);
    peak = Math.max(peak, policyLength(state.values()));
  }
  return peak;
}

/** The ARNs the pin (`OnlyTheEngineeringPublishers`) admits, each as its JSON. */
function pinnedPublishers(on: Template): string[] {
  const pin = Object.values(on.findResources('AWS::Events::EventBusPolicy'))
    .map((policy) => z.looseObject({ Sid: z.string(), Condition: z.unknown() }).parse(policy.Properties?.Statement))
    .find((statement) => statement.Sid === 'cdk-OnlyTheEngineeringPublishers');
  return z.object({ ArnNotEquals: z.object({ 'aws:PrincipalArn': z.array(z.unknown()) }) }).parse(pin?.Condition)
    .ArnNotEquals['aws:PrincipalArn'].map((arn) => JSON.stringify(arn));
}

/** The fixer's agent role's logical id. */
function fixerRoleId(on: Template): string {
  return Object.keys(on.findResources('AWS::IAM::Role')).find((id) => /EngineeringAgentFixerRole/.test(id)) ?? '';
}

/** The bus policy's statements that hold a publisher to its own source (`addPublisher`). */
function ownSourceStatements(on: Template) {
  const Statement = z.looseObject({
    Sid: z.string(), Effect: z.string(),
    Condition: z.object({ ArnEquals: z.object({ 'aws:PrincipalArn': z.unknown() }),
      StringNotEquals: z.object({ 'events:source': z.unknown() }) }),
  });
  return Object.values(on.findResources('AWS::Events::EventBusPolicy'))
    .map((policy) => z.looseObject({ Sid: z.string() }).parse(policy.Properties?.Statement))
    .filter((statement) => statement.Sid.startsWith('cdk-OwnSourceOnly')).map((statement) => Statement.parse(statement));
}

describe('the engineering bus', () => {
  it.each(['ReportsRole', 'RouterRole', 'BoardRole'])(
    'denies %s every write of the spend ledger and the budget alerts (the runtime\'s), whatever it may write elsewhere', (role) => {
      expect(policiesWithStatement(template('on'), role, {
        Sid: 'DenyCostRowWrites', Effect: 'Deny', Resource: Match.objectLike({ 'Fn::ImportValue': Match.stringLikeRegexp('Engineering') }),
        Action: ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'],
        // (8.00.00: every scope's: `default` and any one workspace id's exact shape)
        Condition: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': ['WS#default#SPEND#20??-??',
          `WS#${ONE_WORKSPACE}#SPEND#20??-??`, 'WS#default#BUDGET#20??-??', `WS#${ONE_WORKSPACE}#BUDGET#20??-??`] } },
      })).toHaveLength(1);
    });

  it.each(['ReportsRole', 'RouterRole', 'BoardRole'])(
    '(review cdk-04, cdk-iam-04: the board too) denies %s every write of the learning rows and of the rows other code trusts', (role) => {
      const writes = ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'];
      expect(policiesWithStatement(template('on'), role, {
        Sid: 'DenyLearningWrites', Effect: 'Deny', Action: writes,
        Condition: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#SKILL#*', 'WS#*#AMEM#*', 'WS#*#SCORE#*',
          'WS#*#REACTFAIL#*'] } },
      })).toHaveLength(1);
      // The repositories' (counters with an acceptance or an approval, drafts), a run's routing rows, the broker's
      // write claims and host-write audit rows, the cache writer's claims.
      expect(OTHERS_ROWS).toStrictEqual(['WS#*#REPO#*', 'RUN_SCOPE#*', 'RUN_SCOPES', 'WS#*#WRITES#*', 'WS#*#DOCS#*',
        'WS#*#CACHE#*']);
      expect(policiesWithStatement(template('on'), role, {
        Sid: 'DenyOthersRowWrites', Effect: 'Deny', Action: writes,
        Condition: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': OTHERS_ROWS } },
      })).toHaveLength(1);
    });

  it('runs the board and the report builder under the services the denied-reads alarm sums (dlq-alarms.ts)', () => {
    const on = template('on');
    const service = (base: string) => z.record(z.string(), z.unknown()).parse(
      on.findResources('AWS::Lambda::Function')[functionId(on, base)]?.Properties?.Environment?.Variables)
      .POWERTOOLS_SERVICE_NAME;
    expect([service('voc-engineering-board'), service(ENGINEERING_REPORTS_FUNCTION_BASE_NAME)])
      .toStrictEqual(ENGINEERING_WORKSPACE_READER_SERVICES.slice(1, 3));
  });

  it('is absent with the engineering agents off: no bus, rule, router, board, queue or function URL', () => {
    const off = template('off');
    expect(Object.keys(off.findResources('AWS::Events::EventBus'))).toStrictEqual([]);
    expect(JSON.stringify(off.toJSON())).not.toMatch(/voc-engineering-(router|board|reports)|voc-eng-tasks/);
    expect(Object.keys(off.findResources('AWS::Lambda::Url'))).toStrictEqual([]);
  });

  it('is one custom bus with no archive', () => {
    const on = template('on');
    const buses = Object.values(on.findResources('AWS::Events::EventBus'));
    expect(buses.map((bus) => bus.Properties?.Name)).toStrictEqual([
      { 'Fn::Join': ['', ['voc-engineering-', { Ref: 'AWS::AccountId' }, '-', { Ref: 'AWS::Region' }]] },
    ]);
    expect(Object.keys(on.findResources('AWS::Events::Archive'))).toStrictEqual([]);
  });

  it('has a bus policy that denies PutEvents to every principal but the board\'s role, the runtime\'s two, the agent roles and the Agents API\'s', () => {
    const on = template('on');
    const [boardRole, supervisorRole, deliveryRole] = ['voc-engineering-board', 'voc-engineering-runtime',
      'voc-engineering-delivery'].map((name) => functionRoleId(on, functionId(on, name)));
    const agentRoles = Object.keys(on.findResources('AWS::IAM::Role'))
      .filter((id) => /EngineeringAgent.*Role/.test(id)).sort(byCodeUnit);
    expect(agentRoles).toHaveLength(14);   // (7.608.00: plan-reviewer)
    // Every agent role speaks (the coach as its run's coach).
    const speaking = agentRoles;
    const statements = Object.values(on.findResources('AWS::Events::EventBusPolicy'))
      .map((policy) => z.looseObject({ Sid: z.string(), Condition: z.unknown() }).parse(policy.Properties?.Statement));
    const only = statements.find((statement) => statement.Sid === 'cdk-OnlyTheEngineeringPublishers');
    const allowed = z.object({ ArnNotEquals: z.object({ 'aws:PrincipalArn': z.array(z.unknown()) }) })
      .parse(only?.Condition).ArnNotEquals['aws:PrincipalArn'];
    // (the Agents API's role is VocApiStack's, by its fixed name: 7.51.02)
    expect(allowed).toStrictEqual([{ 'Fn::GetAtt': [boardRole, 'Arn'] }, AGENTS_API_ROLE_ARN,
      ...[...speaking, supervisorRole, deliveryRole].map((id) => ({ 'Fn::GetAtt': [id, 'Arn'] }))]);
    expect(JSON.stringify(only)).toContain(busId(on));
  });

  it('admits the Agents API\'s role with its own source alone, the types its grant and the router hold (7.51.02)', () => {
    const statements = Object.values(template('on').findResources('AWS::Events::EventBusPolicy'))
      .map((policy) => z.looseObject({ Sid: z.string() }).parse(policy.Properties?.Statement))
      .filter((statement) => statement.Sid.endsWith('AgentsApi'));
    expect(statements.map(({ Sid, Effect, Action, Condition }) => ({ Sid, Effect, Action, Condition }))).toStrictEqual([
      { Sid: 'cdk-OwnSourceOnlyAgentsApi', Effect: 'Deny', Action: 'events:PutEvents',
        Condition: { ArnEquals: { 'aws:PrincipalArn': AGENTS_API_ROLE_ARN },
          StringNotEquals: { 'events:source': 'voc.engineering/api' } } },
    ]);
    // Its grant's detail types (api-engineering-voice.ts) are the router's for that source (bus/senders.py API_TYPES).
    const senders = fs.readFileSync(path.join(__dirname, '../../lambda/engineering/bus/senders.py'), 'utf8');
    const apiTypes = /^API_TYPES = frozenset\(\{([^}]*)\}\)$/m.exec(senders)?.[1] ?? '';
    expect([...apiTypes.matchAll(/'([a-z_.]+)'/g)].map((found) => found[1] ?? '').sort(byCodeUnit))
      .toStrictEqual([...ENGINEERING_API_DETAIL_TYPES].sort(byCodeUnit));
  });

  it('keeps the bus\'s policy under EventBridge\'s 10,240 characters, every generated name at its longest (7.51.02)', () => {
    // (one past the quota fails the deploy with PolicyLengthExceededException; since 7.608.00 a publisher sharing a
    // source adds one ARN to two lists. The live b- policy measured 8,897 characters with 17 statements before the
    // Agents API's.)
    const statements = busPolicies(template('on')).map(({ statement }) => statement);
    expect(policyLength(statements)).toBeLessThan(10_240);
  });

  it('takes a deployed 7.607.00 bus to this shape in two deploys under the quota: drained first, then the agents back', () => {
    // Step 1, -c engineeringBusDrain=true: the pin shrinks in place, the agents' statements go at the cleanup. Step 2,
    // without it: the shared statements and the pin's ARNs come back over step 1's.
    const step1 = peakOver(deployed7607(), busPolicies(template('drain')));
    const step2 = peakOver(new Map(busPolicies(template('drain')).map(({ id, statement }) => [id, statement])),
      busPolicies(template('on')));
    expect([step1 < 10_240, step2 < 10_240]).toStrictEqual([true, true]);
  });

  it('drains every agent role off the bus under -c engineeringBusDrain=true: in no statement, and denied by the pin', () => {
    const drain = template('drain');
    const agentArns = Object.keys(drain.findResources('AWS::IAM::Role')).filter((id) => /EngineeringAgent.*Role/.test(id))
      .map((id) => JSON.stringify({ 'Fn::GetAtt': [id, 'Arn'] }));
    expect(agentArns).toHaveLength(14);
    const policyText = JSON.stringify(Object.values(drain.findResources('AWS::Events::EventBusPolicy')));
    expect(agentArns.filter((arn) => policyText.includes(arn))).toStrictEqual([]);
    expect(ownSourceStatements(drain).map((statement) => statement.Sid).sort(byCodeUnit))
      .toStrictEqual(['cdk-OwnSourceOnlyAgentsApi', 'cdk-OwnSourceOnlyBoard', 'cdk-OwnSourceOnlySupervisor']);
  });

  it('cannot take a deployed 7.607.00 bus to this shape in one deploy: 7.608.00\'s Upgrade notes\' two deploys', () => {
    // CloudFormation updates or creates each policy resource in the chain's order and deletes the removed ones only
    // at its cleanup, so for a moment the policy holds 7.607.00's statements and the new ones together. Measured from
    // 7.607.00's statements at worst-case names (lib/test-support/engineering-bus-policy-7.607.json: 5115aaa68's code
    // without the plan reviewer's role), the peak is over the quota: so the upgrade takes the agents off, then on
    // again. Red if a later change made one deploy fit, so that the note does not go stale unseen.
    const deployed = deployed7607();
    const policies = busPolicies(template('on'));
    expect([policyLength(deployed.values()) < 10_240, peakOver(deployed, policies) > 10_240,
      policyLength(policies.map(({ statement }) => statement)) < 10_240]).toStrictEqual([true, true, true]);
  });

  it('pins the board and the runtime\'s two roles to their own service source on the bus', () => {
    const on = template('on');
    const statements = ownSourceStatements(on);
    const source = (sid: string): unknown => statements.find((statement) => statement.Sid === `cdk-OwnSourceOnly${sid}`)
      ?.Condition.StringNotEquals['events:source'];
    expect(['Board', 'Supervisor'].map(source)).toStrictEqual(['voc.engineering/board', 'voc.engineering/supervisor']);
    // The runtime's two roles share the supervisor's source, so one statement holds both (7.608.00).
    const [supervisorRole, deliveryRole] = ['voc-engineering-runtime', 'voc-engineering-delivery']
      .map((name) => ({ 'Fn::GetAtt': [functionRoleId(on, functionId(on, name)), 'Arn'] }));
    expect(statements.find((statement) => statement.Sid === 'cdk-OwnSourceOnlySupervisor')
      ?.Condition.ArnEquals['aws:PrincipalArn']).toStrictEqual([supervisorRole, deliveryRole]);
  });

  it('denies each publisher every bus source but its own, whatever its own policy says', () => {
    const on = template('on');
    const statements = ownSourceStatements(on);
    // One per source (7.608.00: the policy's 10,240 characters): the board's, the Agents API's, the runtime's two
    // roles', the coordinator's (as its run's conductor), the coach's, and every other agent role's.
    expect(statements.map((statement) => statement.Sid).sort(byCodeUnit)).toStrictEqual(['cdk-OwnSourceOnlyAgents',
      'cdk-OwnSourceOnlyAgentsApi', 'cdk-OwnSourceOnlyBoard', 'cdk-OwnSourceOnlyCoach', 'cdk-OwnSourceOnlyCoordinator',
      'cdk-OwnSourceOnlySupervisor']);
    expect(statements.every((statement) => statement.Effect === 'Deny')).toBe(true);
    // Every publisher the policy admits is held to a source, by exactly one statement.
    const held = statements.flatMap((statement) => [statement.Condition.ArnEquals['aws:PrincipalArn']].flat())
      .map((arn) => JSON.stringify(arn));
    expect([...held].sort(byCodeUnit)).toStrictEqual([...pinnedPublishers(on)].sort(byCodeUnit));
  });

  it('holds every agent role but the coordinator and the coach in one statement, its role segment the role\'s own tag', () => {
    const on = template('on');
    const agents = ownSourceStatements(on).find((statement) => statement.Sid === 'cdk-OwnSourceOnlyAgents');
    expect(agents?.Condition.StringNotEquals['events:source']).toBe(
      'voc.engineering/agent/${aws:PrincipalTag/agent-role}/${aws:PrincipalTag/ws}/${aws:PrincipalTag/run}/${aws:PrincipalTag/agent}');
    expect(JSON.stringify(agents?.Condition.ArnEquals['aws:PrincipalArn'])).toContain(`{"Fn::GetAtt":["${fixerRoleId(on)}","Arn"]}`);
  });

  it('tags the fixer\'s role `fixer`, a tag no session tag can stand in for: its trust takes no other tag key', () => {
    const on = template('on');
    const fixer = on.findResources('AWS::IAM::Role')[fixerRoleId(on)]?.Properties;
    expect(fixer?.Tags).toContainEqual({ Key: 'agent-role', Value: 'fixer' });
    expect(JSON.stringify(fixer?.AssumeRolePolicyDocument)).toContain(
      '"ForAllValues:StringEquals":{"aws:TagKeys":["ws","run","agent","connection"]}');
  });

  it('lets each launcher tag an agent role\'s session with the four session tag keys and no other (7.608.00\'s role tag)', () => {
    // The bus holds 12 agent roles to their source by the role's own `agent-role` tag (engineering-bus-source.ts): a
    // session tag of that key would override it, so every launcher's trust statement takes only the four keys.
    const Trust = z.object({ Statement: z.array(z.looseObject({ Action: z.unknown(), Condition: z.unknown().optional() })) });
    const launches = Object.entries(template('on').findResources('AWS::IAM::Role'))
      .filter(([id]) => /EngineeringAgent.*Role/.test(id))
      .flatMap(([, role]) => Trust.parse(role.Properties?.AssumeRolePolicyDocument).Statement)
      .filter((statement) => JSON.stringify(statement.Action).includes('sts:TagSession'));
    expect(launches).toHaveLength(28);   // the supervisor's and the delivery function's, on each of the 14
    expect(launches.map((statement) => z.looseObject({ 'ForAllValues:StringEquals': z.unknown() }).safeParse(statement.Condition)
      .data?.['ForAllValues:StringEquals'])).toStrictEqual(Array.from({ length: 28 },
      () => ({ 'aws:TagKeys': ['ws', 'run', 'agent', 'connection'] })));
  });

  it('writes the bus policy one statement at a time (each resource waits for the one before)', () => {
    const policies = Object.entries(template('on').findResources('AWS::Events::EventBusPolicy'));
    expect(policies).toHaveLength(7);   // (7.608.00: one statement per source)
    const ids = new Set(policies.map(([id]) => id));
    // Each policy's one dependency among them: the one written before it.
    const before = new Map(policies.map(([id, policy]) => [id,
      z.array(z.string()).parse([policy.DependsOn ?? []].flat()).filter((dep) => ids.has(dep))]));
    const first = [...before].filter(([, deps]) => deps.length === 0).map(([id]) => id);
    expect(first).toHaveLength(1);
    // Walking back from every other policy, one step at a time, reaches all 7: one chain, no fan-out.
    const next = new Map([...before].filter(([, deps]) => deps.length === 1).map(([id, [dep]]) => [dep, id]));
    expect(next.size).toBe(6);
    let at: string | undefined = first[0];
    const seen: string[] = [];
    while (at !== undefined) {
      seen.push(at);
      at = next.get(at);
    }
    expect(seen).toHaveLength(7);
  });

  it('hands the agent roles the real board and broker, and no role queue (they serve every run)', () => {
    const on = template('on');
    const fixer = JSON.stringify(on.findResources('AWS::IAM::Policy', {
      Properties: { Roles: [{ Ref: Match.stringLikeRegexp('EngineeringAgentFixerRole') }] },
    }));
    const board = functionId(on, 'voc-engineering-board');
    const broker = functionId(on, 'voc-engineering-broker');
    expect(fixer).toContain(`{"Fn::GetAtt":["${board}","Arn"]}`);
    expect(fixer).toContain(`{"Fn::GetAtt":["${broker}","Arn"]}`);
    expect(fixer).not.toContain('sqs:');
  });

  it('has ONE rule on the bus, matching every event of the account, with the inbox router its only target', () => {
    const on = template('on');
    const rules = Object.values(on.findResources('AWS::Events::Rule'))
      .filter((rule) => JSON.stringify(rule.Properties?.EventBusName ?? '').includes(`"${busId(on)}"`));
    expect(rules).toHaveLength(1);
    const router = functionId(on, 'voc-engineering-router');
    expect(rules[0]?.Properties?.EventPattern).toStrictEqual({ account: ['111111111111'] });
    expect(rules[0]?.Properties?.Targets).toMatchObject([{
      Arn: { 'Fn::GetAtt': [router, 'Arn'] }, RetryPolicy: { MaximumRetryAttempts: 2 },
      DeadLetterConfig: { Arn: { 'Fn::GetAtt': [dlqId(on), 'Arn'] } },
    }]);
    expect(rules[0]?.Properties?.Targets).toHaveLength(1);
  });

  it('sends the router\'s async invocations that fail every retry to the dead-letter queue', () => {
    const on = template('on');
    const router = functionId(on, 'voc-engineering-router');
    const configs = Object.values(on.findResources('AWS::Lambda::EventInvokeConfig'))
      .filter((config) => JSON.stringify(config.Properties?.FunctionName).includes(`"${router}"`));
    expect(configs.map((config) => config.Properties)).toMatchObject([{
      MaximumRetryAttempts: 2,
      DestinationConfig: { OnFailure: { Destination: { 'Fn::GetAtt': [dlqId(on), 'Arn'] } } },
    }]);
  });

  it('lets EventBridge send only the inbox rule\'s and the supervisor rule\'s undelivered events to the DLQ', () => {
    const on = template('on');
    const allows = Object.values(on.findResources('AWS::SQS::QueuePolicy'))
      .filter((policy) => JSON.stringify(policy.Properties?.Queues).includes(`"${dlqId(on)}"`))
      .flatMap((policy) => z.array(z.looseObject({ Effect: z.string() })).parse(policy.Properties?.PolicyDocument?.Statement))
      .filter((statement) => statement.Effect === 'Allow')
      .sort((a, b) => byCodeUnit(JSON.stringify(a.Condition), JSON.stringify(b.Condition)));
    const fromRule = (rule: RegExp) => ({
      Principal: { Service: 'events.amazonaws.com' }, Action: 'sqs:SendMessage',
      Condition: { ArnEquals: { 'aws:SourceArn': { 'Fn::GetAtt': [expect.stringMatching(rule), 'Arn'] } } },
    });
    // EngineeringBus… sorts before EngineeringRuntime….
    expect(allows).toHaveLength(2);
    expect(allows).toMatchObject([fromRule(/InboxRule/), fromRule(/SupervisorRule/)]);
  });

  it('sends the runtime\'s undelivered supervisor ticks to the same dead-letter queue, on the stack\'s key', () => {
    const on = template('on');
    const supervisorRules = Object.values(on.findResources('AWS::Events::Rule'))
      .filter((rule) => JSON.stringify(rule.Properties?.Name ?? '').includes('voc-engineering-supervisor'));
    expect(supervisorRules.map((rule) => rule.Properties?.Targets)).toMatchObject([[{
      DeadLetterConfig: { Arn: { 'Fn::GetAtt': [dlqId(on), 'Arn'] } },
    }]]);
    expect(on.findResources('AWS::SQS::Queue')[dlqId(on)]?.Properties?.KmsMasterKeyId).toBeDefined();
  });

  it('runs the inbox router as one arm64 Python function at its size', () => {
    const on = template('on');
    expect(on.findResources('AWS::Lambda::Function')[functionId(on, 'voc-engineering-router')]?.Properties).toMatchObject({
      Handler: 'engineering/bus/router.handler', Runtime: 'python3.15', Architectures: ['arm64'],
      MemorySize: MEMORY_SIZES['voc-engineering-router'],
    });
  });

  it('gives the router the table and the delivery function\'s name', () => {
    const env = routerEnv(template('on'));
    // The fixture's voc-engineering table, imported from the test's dependency stack.
    expect(JSON.stringify(env.ENGINEERING_TABLE)).toMatch(/Fn::ImportValue.*Engineering/);
    expect(JSON.stringify(env.ENGINEERING_DELIVERY_FUNCTION)).toContain('voc-engineering-delivery-');
  });

  it('has no queue but the dead-letter queue, KMS-encrypted: every message is pushed per run', () => {
    const on = template('on');
    const queues = on.findResources('AWS::SQS::Queue');
    // Every engineering queue's name starts with voc-eng (voc-engineering-dlq; the old role queues were voc-eng-tasks-).
    expect(queueIds(on, 'voc-eng')).toStrictEqual([dlqId(on)]);
    expect(queues[dlqId(on)]?.Properties?.KmsMasterKeyId).toBeDefined();
    expect(routerEnv(on)).not.toHaveProperty('ENGINEERING_ROLE_QUEUE_URLS');
  });

  it('grants the router the table\'s item calls, an invoke on exactly the delivery function, its failure records and the key', () => {
    const on = template('on');
    const router = functionId(on, 'voc-engineering-router');
    expect(actionsOf(on, router)).toStrictEqual([...TABLE_ACTIONS, ...KEY_ACTIONS, 'lambda:InvokeFunction',
      'logs:CreateLogStream', 'logs:PutLogEvents', 'sqs:SendMessage'].sort(byCodeUnit));
    expect(keyServices(on, router)).toStrictEqual(['dynamodb.us-east-1.amazonaws.com', 'sqs.us-east-1.amazonaws.com']);
    const table = statementsOf(on, router).find((statement) => JSON.stringify(statement.Action).includes('dynamodb:'));
    expect(JSON.stringify(table?.Resource)).toMatch(TABLE_ARN_IMPORT);
  });

  it('lets the router invoke only the delivery function, by its name, and send only its failure records', () => {
    const on = template('on');
    const router = functionId(on, 'voc-engineering-router');
    // By name: the delivery function is the runtime's and is not deployed by this stack.
    const invokes = statementsOf(on, router).filter((statement) => statement.Action === 'lambda:InvokeFunction')
      .map((statement) => JSON.stringify(statement.Resource));
    expect(invokes).toHaveLength(1);
    expect(invokes[0]).toContain(':function:voc-engineering-delivery-');
    // The one send: the DLQ, as the failure destination.
    const sends = statementsOf(on, router).filter((statement) => statement.Action === 'sqs:SendMessage')
      .map((statement) => statement.Resource);
    expect(sends).toStrictEqual([{ 'Fn::GetAtt': [dlqId(on), 'Arn'] }]);
  });

  it('runs the board API behind a function URL with IAM authentication and no resource-based permission', () => {
    const on = template('on');
    const board = functionId(on, 'voc-engineering-board');
    expect(on.findResources('AWS::Lambda::Function')[board]?.Properties).toMatchObject({
      Handler: 'engineering/board/api.handler', Runtime: 'python3.15', Architectures: ['arm64'],
      MemorySize: MEMORY_SIZES['voc-engineering-board'],
      Environment: {
        Variables: {
          AGENT_ROLE_NAME_PATTERN: AGENT_ROLE_NAME_PATTERN_JOIN,
          ENGINEERING_BUS_NAME: { Ref: busId(on) },
        },
      },
    });
    expect(functionUrlAuthTypes(on, board)).toStrictEqual(['AWS_IAM']);
    const permissions = Object.values(on.findResources('AWS::Lambda::Permission'))
      .filter((permission) => JSON.stringify(permission.Properties).includes(`"${board}"`));
    expect(permissions).toStrictEqual([]);
  });

  it('grants the board the table\'s item calls, its inbox query and its flow checks, a put on exactly the bus, the runtime\'s invoke and the knowledge packs\' reads, nothing else', () => {
    const on = template('on');
    const board = functionId(on, 'voc-engineering-board');
    // ConditionCheckItem: the flow step's checks inside its post, launch and close transactions.
    expect(actionsOf(on, board)).toStrictEqual(
      [...TABLE_ACTIONS, 'dynamodb:Query', 'dynamodb:ConditionCheckItem', ...KEY_ACTIONS, 'events:PutEvents', 'lambda:InvokeFunction',
        'logs:CreateLogStream', 'logs:PutLogEvents', 's3:GetObject'].sort(byCodeUnit));
    const put = statementsOf(on, board).find((statement) => statement.Action === 'events:PutEvents');
    expect(put?.Resource).toStrictEqual({ 'Fn::GetAtt': [busId(on), 'Arn'] });
    // The key: decrypt and data keys through DynamoDB (the table), only decrypt through S3 (it reads the packs and
    // writes no object).
    const keyUse = statementsOf(on, board)
      .filter((statement) => JSON.stringify(statement.Action).includes('kms:'))
      .map((statement) => [[statement.Action].flat(), z.looseObject({
        Condition: z.object({ StringEquals: z.object({ 'kms:ViaService': z.unknown() }) }),
      }).parse(statement).Condition.StringEquals['kms:ViaService']]);
    expect(keyUse).toStrictEqual([
      [KEY_ACTIONS, ['dynamodb.us-east-1.amazonaws.com']],
      [['kms:Decrypt'], ['s3.us-east-1.amazonaws.com']],
    ]);
  });

  it('denies the board every write of the skills\', the agent memory\'s and the scorecards\' rows it reads (7.50.00)', () => {
    const on = template('on');
    const board = functionId(on, 'voc-engineering-board');
    const deny = statementsOf(on, board).find((statement) => statement.Sid === 'DenyLearningWrites');
    expect(deny).toMatchObject({
      Effect: 'Deny',
      Action: ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'],
      Condition: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': ['WS#*#SKILL#*', 'WS#*#AMEM#*', 'WS#*#SCORE#*',
        'WS#*#REACTFAIL#*'] } },
    });
  });

  it('gives the board a timeout above its wait for the runtime\'s launch, so a slow launch is answered, not cut off', () => {
    const on = template('on');
    const props = on.findResources('AWS::Lambda::Function')[functionId(on, 'voc-engineering-board')]?.Properties;
    // 120 s: above board/api.py's 100 s wait for the launch (LAUNCH_READ_TIMEOUT_SECONDS), never retried.
    expect(props?.Timeout).toBe(120);
  });

  it('lets the board invoke the runtime by name (its launch op) and read only the knowledge packs\' objects and the gate records', () => {
    const on = template('on');
    const board = functionId(on, 'voc-engineering-board');
    const invoke = statementsOf(on, board).find((statement) => statement.Action === 'lambda:InvokeFunction');
    expect(JSON.stringify(invoke?.Resource)).toContain(':function:voc-engineering-runtime-');
    const reads = statementsOf(on, board).filter((statement) => statement.Action === 's3:GetObject')
      .map((statement) => [statement.Sid, JSON.stringify(statement.Resource)]);
    expect(reads.map(([sid]) => sid)).toStrictEqual(['ReadKnowledgePacks', 'ReadGateRecords', 'ReadRecordedOutputs',
      'NoTranscriptsOrCheckpoints']);   // (7.51.00: a done step's assertions, the test below)
    expect(reads[0]?.[1]).toContain('/ws/default/knowledge/*');
    // (the GO ledger's read of a flow's quality gate: the records only, lambda/engineering/flow/ledger.py)
    expect(reads[1]?.[1]).toContain('/ws/*/runs/*/*/commits/*/_gate/attempt-*/record.json');
  });

  it('lets the board read a done step\'s recorded outputs for its assertions, never a transcript or checkpoint (7.51.00)', () => {
    const on = template('on');
    const statements = statementsOf(on, functionId(on, 'voc-engineering-board'));
    const outputs = JSON.stringify(statements.find((statement) => statement.Sid === 'ReadRecordedOutputs')?.Resource);
    // (7.52.00: and a Tenets run's draft, for tenets.recorded; 7.54.00: a reviewer's verdict, for review.no_blocking)
    expect(['/_patches/*', '/_triage/*', '/attempt-*/*.jsonl', '/_tenets/*', '/_review/*']
      .map((keys) => outputs.includes(keys))).toStrictEqual([true, true, true, true, true]);
    const denied = statements.find((statement) => statement.Sid === 'NoTranscriptsOrCheckpoints');
    expect([denied?.Effect, JSON.stringify(denied?.Resource).includes('/_transcripts/*'),
      JSON.stringify(denied?.Resource).includes('/_checkpoints/*')]).toStrictEqual(['Deny', true, true]);
  });

  it('denies the report builder every transcript and checkpoint, whose reports people read (the PR #606 review)', () => {
    const on = template('on');
    const statements = statementsOf(on, functionId(on, 'voc-engineering-reports'));
    const denied = statements.find((statement) => statement.Sid === 'NoTranscriptsOrCheckpoints');
    expect([denied?.Effect, denied?.Action, JSON.stringify(denied?.Resource).includes('/ws/default/runs/*/*/commits/*/_transcripts/*'),
      JSON.stringify(denied?.Resource).includes('/_checkpoints/*')]).toStrictEqual(['Deny', 's3:GetObject', true, true]);
  });

  it('lets the board write a run\'s direction and assertion rows in its partition, and no cost or learning row (7.51.00)', () => {
    const on = template('on');
    const board = functionId(on, 'voc-engineering-board');
    const text = JSON.stringify(statementsOf(on, board));
    // (DIRECTION#v<n>, ASSERT#<step>#<attempt>: rows of the run's own partition, on the board's table grant)
    expect(text).toContain('dynamodb:PutItem');
    expect(text).not.toMatch(/DIRECTION|ASSERT#/);
    expect(text).not.toMatch(/s3:PutObject|bedrock-agentcore/);
  });

  it("reads M3's freeze row, the mark and the guard for the board's writes, and names the table (3g3-c, slice 2)", () => {
    const on = template('on');
    const board = functionId(on, 'voc-engineering-board');
    expect(freezeRefusalReadsOf(statementsOf(on, board))).toStrictEqual(FREEZE_REFUSAL_READS);
    expect(on.findResources('AWS::Lambda::Function')[board]?.Properties?.Environment?.Variables)
      .toHaveProperty('WORKSPACES_TABLE');
  });

  it('names the runtime, the workspace bucket and the image languages to the board', () => {
    const on = template('on');
    const board = functionId(on, 'voc-engineering-board');
    expect(on.findResources('AWS::Lambda::Function')[board]?.Properties?.Environment?.Variables).toMatchObject({
      ENGINEERING_RUNTIME_FUNCTION: expect.anything(), ENGINEERING_WORKSPACE_BUCKET: expect.anything(),
      // No images configured by default: the board refuses every launch before it numbers an agent.
      ENGINEERING_IMAGE_LANGUAGES: '',
    });
  });

  it('runs the report builder as one arm64 Python function with the table and the workspace bucket', () => {
    const on = template('on');
    const props = on.findResources('AWS::Lambda::Function')[functionId(on, ENGINEERING_REPORTS_FUNCTION_BASE_NAME)]
      ?.Properties;
    expect(props).toMatchObject({
      Handler: 'engineering/reports/handler.handler', Runtime: 'python3.15', Architectures: ['arm64'],
      MemorySize: MEMORY_SIZES[ENGINEERING_REPORTS_FUNCTION_BASE_NAME],
    });
    const env = z.record(z.string(), z.unknown()).parse(props?.Environment?.Variables);
    expect(JSON.stringify(env.ENGINEERING_TABLE)).toMatch(/Fn::ImportValue.*Engineering/);
    expect(JSON.stringify(env.ENGINEERING_WORKSPACE_BUCKET)).toMatch(WORKSPACE_IMPORT);
  });

  it('lets the runtime\'s supervisor alone invoke the report builder, by an identity grant', () => {
    const on = template('on');
    const reports = functionId(on, ENGINEERING_REPORTS_FUNCTION_BASE_NAME);
    // (8.00.00) Its caller is the runtime's supervisor role (an identity grant: no resource-based permission).
    const permissions = Object.values(on.findResources('AWS::Lambda::Permission'))
      .filter((permission) => JSON.stringify(permission.Properties).includes(`"${reports}"`));
    expect(permissions).toStrictEqual([]);
    const asking = [...Object.values(on.findResources('AWS::IAM::Policy')),
      ...Object.values(on.findResources('AWS::IAM::ManagedPolicy'))]
      .map((policy) => JSON.stringify(policy.Properties)).filter((text) => text.includes('"AskTheReportBuilder"'));
    expect(asking).toHaveLength(1);
    const [text = ''] = asking;
    expect([/EngineeringSupervisorRole/.test(text), text.includes('"lambda:InvokeFunction"'),
      text.includes(':function:voc-engineering-reports-')]).toStrictEqual([true, true, true]);
  });

  it('tells the runtime\'s supervisor the report builder\'s name', () => {
    const supervisor = Object.values(template('on').findResources('AWS::Lambda::Function'))
      .find((fn) => JSON.stringify(fn.Properties?.FunctionName ?? '').includes('"voc-engineering-runtime-"'));
    expect(JSON.stringify(supervisor?.Properties?.Environment?.Variables?.ENGINEERING_REPORTS_FUNCTION))
      .toMatch(/voc-engineering-reports-/);
  });

  it('keeps the report builder\'s failed builds in the DLQ, never retried', () => {
    const on = template('on');
    const reports = functionId(on, ENGINEERING_REPORTS_FUNCTION_BASE_NAME);
    const configs = Object.values(on.findResources('AWS::Lambda::EventInvokeConfig'))
      .filter((config) => JSON.stringify(config.Properties?.FunctionName).includes(`"${reports}"`));
    expect(configs.map((config) => config.Properties)).toMatchObject([{
      MaximumRetryAttempts: 0, DestinationConfig: { OnFailure: { Destination: { 'Fn::GetAtt': [dlqId(on), 'Arn'] } } },
    }]);
  });

  it('grants the report builder its table, bucket and key calls and its failure records, nothing else', () => {
    const on = template('on');
    const reports = functionId(on, ENGINEERING_REPORTS_FUNCTION_BASE_NAME);
    expect(actionsOf(on, reports)).toStrictEqual([
      'dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem', ...KEY_ACTIONS, 'logs:CreateLogStream',
      'logs:PutLogEvents', 's3:GetObject', 's3:PutObject', 'sqs:SendMessage',
    ].sort(byCodeUnit));
    expect(keyServices(on, reports)).toStrictEqual(
      ['dynamodb.us-east-1.amazonaws.com', 's3.us-east-1.amazonaws.com', 'sqs.us-east-1.amazonaws.com']);
  });

  it('scopes the report builder to reading the runs\' objects and writing the reports', () => {
    const on = template('on');
    const statements = statementsOf(on, functionId(on, ENGINEERING_REPORTS_FUNCTION_BASE_NAME));
    const resourceOf = (action: string) => JSON.stringify(statements.find((statement) => statement.Action === action)
      ?.Resource);
    expect({ get: resourceOf('s3:GetObject'), put: resourceOf('s3:PutObject') }).toStrictEqual({
      // The one workspace spelled out: an IAM `*` crosses `/`, so `ws/*/reports/*` would reach run objects too.
      get: expect.stringMatching(/"\/ws\/default\/runs\/\*"/), put: expect.stringMatching(/"\/ws\/default\/reports\/\*"/),
    });
    expect(JSON.parse(resourceOf('sqs:SendMessage'))).toStrictEqual({ 'Fn::GetAtt': [dlqId(on), 'Arn'] });
  });

  it('lets only the rule invoke the router', () => {
    const on = template('on');
    const router = functionId(on, 'voc-engineering-router');
    const permissions = Object.values(on.findResources('AWS::Lambda::Permission'))
      .filter((permission) => JSON.stringify(permission.Properties?.FunctionName).includes(`"${router}"`));
    expect(permissions.map((permission) => permission.Properties?.Principal)).toStrictEqual(['events.amazonaws.com']);
  });
});
