/**
 * The engineering hard cap's row in voc-agents (`SETTINGS#engineering`: `HARD_CAP` and its `LOG#` history,
 * lambda/engineering/settings.py) and the repository connections' rows (`CONNECTIONS#<ws>`: each connection and its
 * `LOG#` audit rows, lambda/engineering/connectors/connections.py) across the whole app, with the engineering module
 * on: the Agents API is their one writer, and every other role that may write voc-agents is explicitly denied
 * writing those partitions (engineering-runtime-grants.ts denyHardCapWrites).
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { statementsByRole, type IamStatement } from '../test-support/iam-statements';
import { byCodeUnit } from '../utils/compare';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import {
  CONNECTIONS_PARTITIONS, HARD_CAP_DENY_SID, HARD_CAP_PARTITION, ISSUE_TRIAGE_DENY_SID, ISSUE_TRIAGE_PARTITIONS,
  KIRO_LISTING_DENY_SID, KIRO_LISTING_PARTITIONS,
} from './engineering-runtime-grants';

const WRITES = /^dynamodb:(PutItem|UpdateItem|DeleteItem|BatchWriteItem|\*)$/;
const AGENTS_TABLE = /AgentsTable[0-9A-F]{8}/;
/** The hard cap's one writer (PUT /agents/engineering/settings). */
const WRITER = 'VocApiStack/AgentsLambdaRole';

const synthed = synthApp({ engineeringAgents: 'true' });
afterAll(cleanupAssemblyDirs);

const writesAgentsTable = (statements: IamStatement[]): boolean => statements.some((statement) =>
  (statement.Effect ?? 'Allow') === 'Allow' && [statement.Action].flat().some((action) => WRITES.test(action))
  && AGENTS_TABLE.test(JSON.stringify(statement.Resource)));

const byRole = [...statementsByRole(synthed)].filter(([, statements]) => writesAgentsTable(statements));
const others = byRole.filter(([role]) => !role.endsWith(WRITER.split('/')[1] ?? WRITER));

describe('the engineering hard cap\'s row in voc-agents', () => {
  it('finds the Agents API and the agents\' runtime roles among voc-agents\' writers', () => {
    expect(byRole.map(([role]) => role)).toContain(WRITER);
    expect(others.length).toBeGreaterThanOrEqual(4);   // the conductor, the nodes, the persona panel, the heartbeat
  }, SYNTH_TIMEOUT_MS);

  it.each(others)('denies %s every write on SETTINGS#engineering and the connections\' partitions', (_role, statements) => {
    const deny = statements.find((statement) => statement.Sid === HARD_CAP_DENY_SID);
    expect(deny).toMatchObject({
      Effect: 'Deny',
      // (sorted by the app's exact-grants rewrite)
      Action: ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
      Condition: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [HARD_CAP_PARTITION, CONNECTIONS_PARTITIONS] } },
    });
    expect(JSON.stringify(deny?.Resource)).toMatch(AGENTS_TABLE);
  });

  it('leaves the Agents API, its one writer, without the Deny', () => {
    const [, statements] = byRole.find(([role]) => role === WRITER) ?? [WRITER, []];
    expect(statements.some((statement) => statement.Sid === HARD_CAP_DENY_SID)).toBe(false);
  });
});

/** An issue's trusted triage row's one writer (7.50.00, lambda/engineering/runtime/triage_end.py). */
const TRIAGE_WRITER = 'EngineeringSupervisorRole';
const triageOthers = byRole.filter(([role]) => !role.includes(TRIAGE_WRITER));

describe('an issue\'s trusted triage rows in voc-agents (7.50.00)', () => {
  it('finds the engineering runtime among voc-agents\' writers, beside the Agents API and the agents\' runtime', () => {
    expect(byRole.some(([role]) => role.includes(TRIAGE_WRITER))).toBe(true);
    expect(triageOthers.map(([role]) => role)).toContain(WRITER);
  }, SYNTH_TIMEOUT_MS);

  it.each(triageOthers)('denies %s every write on ISSUE_TRIAGE#', (_role, statements) => {
    const deny = statements.find((statement) => statement.Sid === ISSUE_TRIAGE_DENY_SID);
    expect(deny).toMatchObject({
      Effect: 'Deny',
      Action: ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'],
      Condition: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [ISSUE_TRIAGE_PARTITIONS] } },
    });
  });

  it('lets the engineering runtime write voc-agents only there and its Kiro listings, create-only (PutItem), and nothing else of it', () => {
    const [, statements] = byRole.find(([role]) => role.includes(TRIAGE_WRITER)) ?? ['', []];
    const allows = statements.filter((statement) => (statement.Effect ?? 'Allow') === 'Allow'
      && AGENTS_TABLE.test(JSON.stringify(statement.Resource))
      && [statement.Action].flat().some((action) => WRITES.test(action)));
    // (7.615.00, D2b-2: a Kiro key's models listing's one result row, KiroListingRows, engineering-runtime-grants.ts)
    expect(allows.map((statement) => [statement.Action, statement.Condition])).toStrictEqual([
      ['dynamodb:PutItem', { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [ISSUE_TRIAGE_PARTITIONS] } }],
      ['dynamodb:PutItem', { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['KIRO_LISTING#*'] } }],
    ]);
    expect(statements.some((statement) => statement.Sid === ISSUE_TRIAGE_DENY_SID)).toBe(false);
  });
});

/** A resource of a synthesized stack, as far as these checks read it: its type, statements and attached roles. */
const ResourceSchema = z.object({
  Type: z.string(),
  Properties: z.object({
    PolicyDocument: z.object({ Statement: z.array(z.custom<IamStatement>()) }).optional(),
    Roles: z.array(z.unknown()).optional(),
  }).optional(),
});
const TemplateSchema = z.object({ Resources: z.record(z.string(), ResourceSchema) });
type PolicyResource = z.infer<typeof ResourceSchema>;

/** The policy resources of `stack`, by logical id. */
function policiesOf(stack: string): [string, PolicyResource][] {
  const { Resources: resources } = TemplateSchema.parse(synthed.template(stack));
  return Object.entries(resources).filter(([, resource]) => /^AWS::IAM::(Policy|ManagedPolicy)$/.test(resource.Type));
}

const refsOf = (roles: unknown[] | undefined): string[] => (roles ?? []).map((role) => JSON.stringify(role));

/** Whether the writer `key` (statementsByRole's `<stack>/<policy id>`) is denied KIRO_LISTING#* writes: by a
 *  statement of its own, or by a policy of its stack holding the Deny attached to the same role. */
function deniesKiroListings(key: string, statements: IamStatement[]): boolean {
  if (statements.some((statement) => statement.Sid === KIRO_LISTING_DENY_SID)) return true;
  const [stack = '', prefix = ''] = key.split(/\/(.*)/s);
  const policies = policiesOf(stack);
  const roles = policies.filter(([id]) => id.startsWith(prefix)).flatMap(([, policy]) => refsOf(policy.Properties?.Roles));
  return policies.some(([, policy]) => (policy.Properties?.PolicyDocument?.Statement ?? [])
    .some((statement) => statement.Sid === KIRO_LISTING_DENY_SID
      && statement.Effect === 'Deny'
      && JSON.stringify(statement.Condition) === JSON.stringify({
        'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [KIRO_LISTING_PARTITIONS] } }))
    && refsOf(policy.Properties?.Roles).some((role) => roles.includes(role)));
}

/** Whether the voc-agents writer `key` is among the writers and denied KIRO_LISTING#* writes. */
function writerDeniedKiroListings(key: string): boolean {
  const found = byRole.find(([role]) => role === key);
  return found !== undefined && deniesKiroListings(...found);
}

describe('a Kiro key\'s models listings in voc-agents (7.617.00)', () => {
  it('denies the Agents API\'s role every write on KIRO_LISTING#', () => {
    expect(writerDeniedKiroListings('VocApiStack/AgentsLambdaRole')).toBe(true);
  }, SYNTH_TIMEOUT_MS);

  it('denies the agents\' conductor\'s role every write on KIRO_LISTING#', () => {
    expect(writerDeniedKiroListings('VocProcessingStack/AgentRuntimeAgentConductorRole')).toBe(true);
  });

  it('denies the agents\' nodes\' role every write on KIRO_LISTING#', () => {
    expect(writerDeniedKiroListings('VocProcessingStack/AgentRuntimeAgentNodesRole')).toBe(true);
  });

  it('denies the persona panel\'s role every write on KIRO_LISTING#', () => {
    expect(writerDeniedKiroListings('VocProcessingStack/AgentRuntimeAgentPersonaPanelRole')).toBe(true);
  });

  it('denies the heartbeat\'s role every write on KIRO_LISTING#', () => {
    expect(writerDeniedKiroListings('VocProcessingStack/AgentRuntimeAgentHeartbeatRole')).toBe(true);
  });

  it('denies the retention\'s people fields policy every write on KIRO_LISTING#', () => {
    expect(writerDeniedKiroListings('VocProcessingStack/RetentionWorkerRetentionPeopleFieldsPolicy')).toBe(true);
  });

  it('denies the retention\'s engineering policy every write on KIRO_LISTING#', () => {
    expect(writerDeniedKiroListings('VocProcessingStack/RetentionWorkerRetentionEngineeringPolicy')).toBe(true);
  });

  it('names every voc-agents writer but the engineering runtime above', () => {
    expect(triageOthers.map(([role]) => role).sort(byCodeUnit)).toStrictEqual([
      'VocApiStack/AgentsLambdaRole', 'VocProcessingStack/AgentRuntimeAgentConductorRole',
      'VocProcessingStack/AgentRuntimeAgentHeartbeatRole', 'VocProcessingStack/AgentRuntimeAgentNodesRole',
      'VocProcessingStack/AgentRuntimeAgentPersonaPanelRole', 'VocProcessingStack/RetentionWorkerRetentionEngineeringPolicy',
      'VocProcessingStack/RetentionWorkerRetentionPeopleFieldsPolicy']);
  });

  it('leaves the engineering runtime, their one writer, without the Deny', () => {
    const [role, statements] = byRole.find(([name]) => name.includes(TRIAGE_WRITER)) ?? ['', []];
    expect(deniesKiroListings(role, statements)).toBe(false);
  });
});
