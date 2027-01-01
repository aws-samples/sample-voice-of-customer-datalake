/**
 * The engineering hard cap's row in voc-agents (`SETTINGS#engineering`: `HARD_CAP` and its `LOG#` history,
 * lambda/engineering/settings.py) and the repository connections' rows (`CONNECTIONS#<ws>`: each connection and its
 * `LOG#` audit rows, lambda/engineering/connectors/connections.py) across the whole app, with the engineering module
 * on: the Agents API is their one writer, and every other role that may write voc-agents is explicitly denied
 * writing those partitions (engineering-runtime-grants.ts denyHardCapWrites); voc-retention but for the update of the
 * administrators' names and typed texts (8.00.00, stream R3D).
 */
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { statementsByRole, type IamStatement } from '../test-support/iam-statements';
import { byCodeUnit } from '../utils/compare';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import {
  CONNECTIONS_PARTITIONS, ENGINEERING_SETTINGS_PARTITIONS, HARD_CAP_DENY_BUT_NAMES_SID, HARD_CAP_DENY_OTHER_ATTRIBUTES_SID,
  HARD_CAP_DENY_SID, HARD_CAP_PARTITION, ISSUE_TRIAGE_DENY_SID, ISSUE_TRIAGE_PARTITIONS, KIRO_LISTING_DENY_SID,
  KIRO_LISTING_PARTITIONS,
} from './engineering-runtime-grants';
import { ADMIN_ROW_ATTRIBUTES } from './retention-engineering-knowledge';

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
/**
 * A workspace's hard delete (on by default): it carries none of these Denies by design (workspace-delete-worker.ts
 * `grantEngineeringAgents`: with -c engineeringWorkspace it deletes that one scope's connection rows, which a Deny on
 * `CONNECTIONS#*` would block), so every write it holds on voc-agents is bound by LeadingKeys to partitions none of the
 * guarded ones match: pinned in its own describe below.
 */
const HARD_DELETE = 'VocProcessingStack/WorkspaceDeleteWorkerDeleteRole';
const guarded = byRole.filter(([role]) => role !== HARD_DELETE);
/**
 * (8.00.00, stream R3D) voc-retention: its own copy of the Deny, with one exception, an UpdateItem of the
 * administrators' names and typed texts alone (engineering-runtime-grants.ts `hardCapDenyStatementsButNames`), so an
 * erasure by email reaches them (TENETS.md D1, D5): pinned in its own describe below.
 */
const RETENTION = 'VocProcessingStack/RetentionWorkerRetentionRole';
const others = guarded.filter(([role]) => !role.endsWith(WRITER.split('/')[1] ?? WRITER) && role !== RETENTION);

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
      Condition: { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [...ENGINEERING_SETTINGS_PARTITIONS,
        CONNECTIONS_PARTITIONS] } },
    });
    expect(JSON.stringify(deny?.Resource)).toMatch(AGENTS_TABLE);
  });

  it('leaves the Agents API, its one writer, without the Deny', () => {
    const [, statements] = byRole.find(([role]) => role === WRITER) ?? [WRITER, []];
    expect(statements.some((statement) => statement.Sid === HARD_CAP_DENY_SID)).toBe(false);
  });
});

describe('voc-retention\'s copy of the Deny (8.00.00, stream R3D)', () => {
  it('denies every put, delete and batch write there, and an update of any attribute but the names and texts', () => {
    const [, statements] = byRole.find(([role]) => role === RETENTION) ?? [RETENTION, []];
    expect(statements.some((statement) => statement.Sid === HARD_CAP_DENY_SID)).toBe(false);
    const partitions = { 'dynamodb:LeadingKeys': [...ENGINEERING_SETTINGS_PARTITIONS, CONNECTIONS_PARTITIONS] };
    expect(statements.find((statement) => statement.Sid === HARD_CAP_DENY_BUT_NAMES_SID)).toMatchObject({
      Effect: 'Deny', Action: ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem'],
      Condition: { 'ForAnyValue:StringLike': partitions },
    });
    expect(statements.find((statement) => statement.Sid === HARD_CAP_DENY_OTHER_ATTRIBUTES_SID)).toMatchObject({
      Effect: 'Deny', Action: 'dynamodb:UpdateItem',
      Condition: { 'ForAnyValue:StringLike': partitions,
        'ForAnyValue:StringNotEquals': { 'dynamodb:Attributes': [...ADMIN_ROW_ATTRIBUTES] } },
    });
  }, SYNTH_TIMEOUT_MS);
});

/** An issue's trusted triage row's one writer (7.50.00, lambda/engineering/runtime/triage_end.py). */
const TRIAGE_WRITER = 'EngineeringSupervisorRole';
const triageOthers = guarded.filter(([role]) => !role.includes(TRIAGE_WRITER));

describe('the hard delete\'s writes on voc-agents (it holds none of the Denies)', () => {
  const GUARDED_PREFIXES = [HARD_CAP_PARTITION, CONNECTIONS_PARTITIONS, ISSUE_TRIAGE_PARTITIONS, KIRO_LISTING_PARTITIONS]
    .map((partition) => partition.replace(/\*$/, ''));
  const KeysSchema = z.object({ 'ForAllValues:StringLike': z.object({ 'dynamodb:LeadingKeys': z.array(z.string()) }) });

  it('binds every one to its own partitions: of a guarded family only a workspace\'s own engineering rows, deleted', () => {
    const [, statements] = byRole.find(([role]) => role === HARD_DELETE) ?? [HARD_DELETE, []];
    const writes = statements.filter((statement) => writesAgentsTable([statement]));
    expect(writes.length).toBeGreaterThan(0);
    const keysOf = (statement: (typeof writes)[number]) => KeysSchema.parse(statement.Condition)['ForAllValues:StringLike']
      ['dynamodb:LeadingKeys'];
    const guarded = (key: string) => GUARDED_PREFIXES.some((prefix) => key.startsWith(prefix));
    // (8.00.00: a deleted workspace's own connections, triage rows and (W7d) Kiro listings, `engineering_agents`
    // sweep: DeleteItem alone, keyed by one workspace id's exact shape, never the deployment's or the hard cap's)
    const one = `ws_${'?'.repeat(26)}`;
    const touching = writes.filter((statement) => keysOf(statement).some(guarded));
    expect(touching.map((statement) => [statement.Action].flat())).toStrictEqual([['dynamodb:DeleteItem']]);
    expect(touching.flatMap(keysOf).filter(guarded)).toStrictEqual([`CONNECTIONS#${one}`, `CONNECTIONS#${one}#CI#*`,
      `CONNECTIONS#${one}#SETUP`, `ISSUE_TRIAGE#${one}`, `KIRO_LISTING#${one}`]);
  });
});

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
 *  statement of its own, by a policy of its stack holding the Deny attached to the same role, or (8.00.00) by another
 *  stack's policy holding it that the role imports (its `ManagedPolicyArns`: lib/stacks/api-core-policies.ts). */
function deniesKiroListings(key: string, statements: IamStatement[]): boolean {
  if (statements.some((statement) => statement.Sid === KIRO_LISTING_DENY_SID)) return true;
  const [stack = '', prefix = ''] = key.split(/\/(.*)/s);
  if (importedPoliciesOf(stack, prefix).some(([, policy]) => holdsKiroListingDeny(policy))) return true;
  const policies = policiesOf(stack);
  const roles = policies.filter(([id]) => id.startsWith(prefix)).flatMap(([, policy]) => refsOf(policy.Properties?.Roles));
  return policies.some(([, policy]) => holdsKiroListingDeny(policy)
    && refsOf(policy.Properties?.Roles).some((role) => roles.includes(role)));
}

/** Whether `policy` holds the Kiro listings' Deny. */
function holdsKiroListingDeny(policy: PolicyResource): boolean {
  return (policy.Properties?.PolicyDocument?.Statement ?? []).some((statement) => statement.Sid === KIRO_LISTING_DENY_SID
    && statement.Effect === 'Deny'
    && JSON.stringify(statement.Condition) === JSON.stringify({
      'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': [KIRO_LISTING_PARTITIONS] } }));
}

const RoleImportsSchema = z.object({ Type: z.literal('AWS::IAM::Role'), Properties: z.object({
  ManagedPolicyArns: z.array(z.unknown()).optional() }) });
const ImportSchema = z.object({ 'Fn::ImportValue': z.string() });
const ExportsSchema = z.object({ Outputs: z.record(z.string(), z.object({ Value: z.unknown(),
  Export: z.object({ Name: z.string() }).optional() })).optional() });
const RefSchema = z.object({ Ref: z.string() });
const RawResourcesSchema = z.object({ Resources: z.record(z.string(), z.unknown()) });

/** The policies of other stacks that the role of `stack` whose logical id starts with `prefix` imports. */
function importedPoliciesOf(stack: string, prefix: string): [string, PolicyResource][] {
  // (the raw resources: TemplateSchema keeps only a policy's fields, not a role's ManagedPolicyArns)
  const resources = Object.entries(RawResourcesSchema.parse(synthed.template(stack)).Resources);
  const imports = resources.filter(([id]) => id.startsWith(prefix)).flatMap(([, resource]) => {
    const role = RoleImportsSchema.safeParse(resource);
    return role.success ? (role.data.Properties.ManagedPolicyArns ?? []) : [];
  }).flatMap((arn) => { const parsed = ImportSchema.safeParse(arn); return parsed.success ? [parsed.data['Fn::ImportValue']] : []; });
  return synthed.stackNames.flatMap((producer) => {
    const produced = RawResourcesSchema.parse(synthed.template(producer)).Resources;
    return Object.values(ExportsSchema.parse(synthed.template(producer)).Outputs ?? {})
      .filter((output) => output.Export !== undefined && imports.includes(output.Export.Name))
      .flatMap((output) => { const ref = RefSchema.safeParse(output.Value); return ref.success ? [ref.data.Ref] : []; })
      // (only the policy itself is read: another resource of that stack may not fit ResourceSchema)
      .flatMap((id): [string, PolicyResource][] => {
        const policy = ResourceSchema.safeParse(produced[id]);
        return policy.success && /^AWS::IAM::ManagedPolicy$/.test(policy.data.Type) ? [[id, policy.data]] : [];
      });
  });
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

  // (8.00.00) The retention role: its people fields' and engineering policies, its alone, are judged with it
  // (lib/test-support/iam-statements.ts statementsByRole), and it carries the Denies once (retention-worker.ts).
  it('denies the retention role every write on KIRO_LISTING#', () => {
    expect(writerDeniedKiroListings('VocProcessingStack/RetentionWorkerRetentionRole')).toBe(true);
  });

  it('names every voc-agents writer but the engineering runtime above', () => {
    expect(triageOthers.map(([role]) => role).sort(byCodeUnit)).toStrictEqual([
      'VocApiStack/AgentsLambdaRole', 'VocProcessingStack/AgentRuntimeAgentConductorRole',
      'VocProcessingStack/AgentRuntimeAgentHeartbeatRole', 'VocProcessingStack/AgentRuntimeAgentNodesRole',
      'VocProcessingStack/AgentRuntimeAgentPersonaPanelRole', 'VocProcessingStack/RetentionWorkerRetentionRole']);
  });

  it('leaves the engineering runtime, their one writer, without the Deny', () => {
    const [role, statements] = byRole.find(([name]) => name.includes(TRIAGE_WRITER)) ?? ['', []];
    expect(deniesKiroListings(role, statements)).toBe(false);
  });
});
