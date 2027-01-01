/**
 * The retention worker's grants for an erasure by email's walk of the engineering agents' knowledge packs (8.00.00,
 * G70; TENETS.md D5; lambda/jobs/retention/engineering_knowledge.py; lib/stacks/retention-engineering-knowledge.ts),
 * with -c engineeringAgents=true: in the role's engineering policy (`RetentionEngineeringPolicy`, attached to the
 * retention role alone; 8.00.00: a policy of its own, `RetentionKnowledgePolicy`, until the Denies left the engineering
 * policy, which gave it room), a Query of the
 * scopes' connection partitions in voc-agents for their keys only, a Query of the connections' partitions in
 * voc-engineering for the keys and the person attributes only, and an UpdateItem there of those attributes only, asking
 * for nothing back; no delete or put. Without the engineering agents there is no such grant. (8.00.00, stream R3D) The
 * notes walk's administrators' rows: a Query and an UpdateItem of their names and typed texts, and the role's copy of
 * the hard cap's Deny with that one exception, in the Silver pass's policy.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { ONE_WORKSPACE } from '../test-support/iam-conditions';
import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { byCodeUnit } from '../utils/compare';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { AGENT_ROLES } from './engineering-runtime';
import {
  CONNECTIONS_PARTITIONS, ENGINEERING_SETTINGS_PARTITIONS, HARD_CAP_DENY_BUT_NAMES_SID, HARD_CAP_DENY_OTHER_ATTRIBUTES_SID,
  HARD_CAP_DENY_SID,
} from './engineering-runtime-grants';

/** (8.00.00, stream R3D) With the notes walk's skill attributes: one statement each for both walks (the policy's size). */
const PERSON_ATTRIBUTES = ['pk', 'sk', 'author', 'approved_by', 'rejected_by', 'decided_by', 'accepted_by', 'by',
  'rejected_reason', 'reason', 'note', 'comment'];
/** `default`'s, then (8.00.00 per workspace) any one workspace id's (26 characters, never `*`). */
const CONNECTIONS = ['CONNECTIONS#default', `CONNECTIONS#${ONE_WORKSPACE}`];
const REPOS = ['WS#default#REPO#*', `WS#${ONE_WORKSPACE}#REPO#*`, 'WS#default#SKILL#*', `WS#${ONE_WORKSPACE}#SKILL#*`];
/** (8.00.00, stream R3D) The administrators' partitions in voc-agents, the deployment's then any one workspace's: the
 *  setup guide's, the engineering settings', the connections' and each connection's attestations'. */
const ADMIN_ROWS = ['default', ONE_WORKSPACE].flatMap((scope) => [
  ...['SETTINGS#engineering_setup', 'SETTINGS#engineering'].map((partition) =>
    (scope === 'default' ? partition : `WS#${scope}#${partition}`)),
  `CONNECTIONS#${scope}`, `CONNECTIONS#${scope}#CI#*`]);
const SILVER_POLICY_ID = /^RetentionWorkerRetentionSilverPassPolicy[0-9A-F]{8}$/;
const POLICY_ID = /^RetentionWorkerRetentionEngineeringPolicy[0-9A-F]{8}$/;
/** The walk's Sids (its update has none: the statement of every attribute-limited update, table-write-grants.ts). */
const KNOWLEDGE_SIDS = ['QueryKnowledgeConnections', 'QueryKnowledgePackPeople'];

let engineering: Template;
let plain: Template;
beforeAll(() => {
  engineering = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true } });
  plain = synthProcessingTemplate({ withIndexes: true, context: { ...ENGINEERING_OFF } });
}, SYNTH_TIMEOUT_MS);

function knowledgePolicies(template: Template): [string, unknown][] {
  return Object.entries(template.findResources('AWS::IAM::ManagedPolicy')).filter(([id]) => POLICY_ID.test(id));
}

/** The walk's Allow statements in the engineering policy: its two Queries by Sid, and the update of the connections'
 *  partitions (the only statement there on them). */
function allowed(): IamStatement[] {
  const [[, policy] = ['', undefined]] = knowledgePolicies(engineering);
  return IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement
    .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow')
    .filter((statement) => KNOWLEDGE_SIDS.includes(statement.Sid ?? '')
      || JSON.stringify(statement.Condition).includes(JSON.stringify(REPOS)));
}

/** The table a statement names: the fixture's logical id (`Engineering`, `Agents`) in its ARN, a `Fn::GetAtt` or the
 *  export of one (the tables are the fixture's other stack's). */
function tableOf(statement: IamStatement): string {
  const found = /(?:GetAtt|")(Engineering|Agents)[0-9A-F]{8}/.exec(JSON.stringify(statement.Resource));
  return found?.[1] ?? '';
}

describe('the engineering knowledge packs\' people (8.00.00, G70)', () => {
  it('is in the engineering policy, only with the engineering agents, attached to the retention role alone', () => {
    expect(knowledgePolicies(plain)).toStrictEqual([]);
    expect(Object.keys(engineering.findResources('AWS::IAM::ManagedPolicy'))
      .filter((id) => id.startsWith('RetentionWorkerRetentionKnowledgePolicy'))).toStrictEqual([]);
    const policies = knowledgePolicies(engineering);
    expect(policies).toHaveLength(1);
    expect(JSON.stringify(policies[0]?.[1])).toMatch(/"Roles":\[\{"Ref":"RetentionWorkerRetentionRole[0-9A-F]{8}"\}\]/);
  });

  it('lists a scope\'s connections in voc-agents by their keys alone', () => {
    const reads = allowed().filter((statement) => tableOf(statement) === 'Agents');
    expect(reads.map((statement) => [statementActions(statement), statement.Condition])).toStrictEqual([[
      ['dynamodb:Query'], {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': CONNECTIONS },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk'] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      }]]);
  });

  it('reads a connection\'s partition for its keys and the person attributes only, and updates those only', () => {
    const repo = allowed().filter((statement) => tableOf(statement) === 'Engineering');
    expect(repo.map((statement) => [statementActions(statement), statement.Condition])).toStrictEqual([
      [['dynamodb:Query'], {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPOS },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': PERSON_ATTRIBUTES },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      }],
      [['dynamodb:UpdateItem'], {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': REPOS },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': PERSON_ATTRIBUTES },
        StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
      }],
    ]);
  });

  it('neither deletes nor puts', () => {
    expect([...new Set(allowed().flatMap(statementActions))].sort(byCodeUnit)).toStrictEqual([
      'dynamodb:Query', 'dynamodb:UpdateItem']);
  });
});

/** The notes walk's statements on the administrators' rows, in the Silver pass's policy (the role's with room). */
function administratorRows(template: Template): IamStatement[] {
  return Object.entries(template.findResources('AWS::IAM::ManagedPolicy')).filter(([id]) => SILVER_POLICY_ID.test(id))
    .flatMap(([, policy]) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement)
    .filter((statement) => statement.Condition !== undefined
      && JSON.stringify(statement.Condition).includes('SETTINGS#engineering'));
}

/** What the walk reads and writes there: the key, the names, the typed texts and each role's model's setter. */
const ADMIN_ATTRIBUTES = ['pk', 'sk', 'by', 'by_name', 'created_by', 'updated_by', 'removed_by', 'stored_by',
  'owner_name', 'token_owner_name', 'reason', 'note', ...AGENT_ROLES.map((role) => `by:${role}`)];
/** The Deny's partitions: every engineering settings partition and every connections' one. */
const GUARDED = [...ENGINEERING_SETTINGS_PARTITIONS, CONNECTIONS_PARTITIONS];

describe('the administrators\' rows (8.00.00, stream R3D)', () => {
  it('reads and updates the scopes\' administrators\' partitions for their names and typed texts only', () => {
    const allows = administratorRows(engineering).filter((statement) => (statement.Effect ?? 'Allow') === 'Allow');
    expect(allows.map((statement) => [tableOf(statement), statementActions(statement), statement.Condition]))
      .toStrictEqual([
        ['Agents', ['dynamodb:Query'], {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ADMIN_ROWS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': ADMIN_ATTRIBUTES },
          StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
        }],
        ['Agents', ['dynamodb:UpdateItem'], {
          'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ADMIN_ROWS },
          'ForAllValues:StringEquals': { 'dynamodb:Attributes': ADMIN_ATTRIBUTES },
          StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
        }],
      ]);
  });

  it('keeps the hard cap\'s Deny on the role but for those attributes\' update, in every build', () => {
    for (const template of [plain, engineering]) {
      const denies = administratorRows(template).filter((statement) => statement.Effect === 'Deny');
      expect(denies.map((statement) => [statement.Sid, tableOf(statement),
        [...statementActions(statement)].sort(byCodeUnit), statement.Condition])).toStrictEqual([
        [HARD_CAP_DENY_BUT_NAMES_SID, 'Agents',
          ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem'],
          { 'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': GUARDED } }],
        [HARD_CAP_DENY_OTHER_ATTRIBUTES_SID, 'Agents', ['dynamodb:UpdateItem'], {
          'ForAnyValue:StringLike': { 'dynamodb:LeadingKeys': GUARDED },
          'ForAnyValue:StringNotEquals': { 'dynamodb:Attributes': ADMIN_ATTRIBUTES },
        }],
      ]);
    }
  });

  it('holds no other copy of the hard cap\'s Deny, and no Allow there without the engineering agents', () => {
    for (const template of [plain, engineering]) {
      // (the role's policies: its inline one and every managed one, each its alone)
      const all = [...Object.entries(template.findResources('AWS::IAM::ManagedPolicy')),
        ...Object.entries(template.findResources('AWS::IAM::Policy'))]
        .filter(([id]) => id.startsWith('RetentionWorker'))
        .flatMap(([, policy]) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement);
      expect(all.filter((statement) => statement.Sid === HARD_CAP_DENY_SID)).toStrictEqual([]);
    }
    expect(administratorRows(plain).filter((statement) => (statement.Effect ?? 'Allow') === 'Allow'))
      .toStrictEqual([]);
  });

  it('lets no attribute that decides anything through the Deny', () => {
    // (the hard cap, a role's model and its time, the Fable switch, the Kiro key's state and its listing lock, a
    // connection's repository, credential, kind, version or removal, an attestation's state)
    for (const decides of ['hard_cap', 'model:fixer', 'at:fixer', 'on', 'set', 'last4', 'listing', 'done',
      'repository', 'credential_set', 'connection_kind', 'version', 'removed', 'state', 'owner_subject',
      'token_owner']) {
      expect(ADMIN_ATTRIBUTES).not.toContain(decides);
    }
  });
});
