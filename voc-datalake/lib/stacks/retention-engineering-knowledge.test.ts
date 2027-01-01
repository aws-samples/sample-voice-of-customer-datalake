/**
 * The retention worker's grants for an erasure by email's walk of the engineering agents' knowledge packs (8.00.00,
 * G70; TENETS.md D5; lambda/jobs/retention/engineering_knowledge.py; lib/stacks/retention-engineering-knowledge.ts),
 * with -c engineeringAgents=true: in the role's engineering policy (`RetentionEngineeringPolicy`, attached to the
 * retention role alone; 8.00.00: a policy of its own, `RetentionKnowledgePolicy`, until the Denies left the engineering
 * policy, which gave it room), a Query of the
 * scopes' connection partitions in voc-agents for their keys only, a Query of the connections' partitions in
 * voc-engineering for the keys and the person attributes only, and an UpdateItem there of those attributes only, asking
 * for nothing back; no delete or put. Without the engineering agents there is no such grant.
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

/** (8.00.00, stream R3D) With the notes walk's skill attributes: one statement each for both walks (the policy's size). */
const PERSON_ATTRIBUTES = ['pk', 'sk', 'author', 'approved_by', 'rejected_by', 'decided_by', 'accepted_by', 'by',
  'rejected_reason', 'reason', 'note', 'comment'];
/** `default`'s, then (8.00.00 per workspace) any one workspace id's (26 characters, never `*`). */
const CONNECTIONS = ['CONNECTIONS#default', `CONNECTIONS#${ONE_WORKSPACE}`];
const REPOS = ['WS#default#REPO#*', `WS#${ONE_WORKSPACE}#REPO#*`, 'WS#default#SKILL#*', `WS#${ONE_WORKSPACE}#SKILL#*`];
/** (8.00.00, stream R3D) The setup guide's partitions in voc-agents: the deployment's and any one workspace's. */
const SETUP_GUIDE = ['SETTINGS#engineering_setup', `WS#${ONE_WORKSPACE}#SETTINGS#engineering_setup`];
const WALKS_POLICY_ID = /^RetentionWorkerRetentionWalksPolicy[0-9A-F]{8}$/;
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

/** The setup guide's statements in the walks' policy: those that name its partitions. */
function setupGuide(template: Template): IamStatement[] {
  return Object.entries(template.findResources('AWS::IAM::ManagedPolicy')).filter(([id]) => WALKS_POLICY_ID.test(id))
    .flatMap(([, policy]) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement)
    .filter((statement) => JSON.stringify(statement.Condition).includes('SETTINGS#engineering_setup'));
}

describe('the setup guide\'s names of before 8.00.00 (8.00.00, stream R3D)', () => {
  it('reads and updates the setup guide\'s partitions for `by` and `updated_by` only, with the engineering agents', () => {
    expect(setupGuide(plain)).toStrictEqual([]);
    expect(setupGuide(engineering).map((statement) => [tableOf(statement), statementActions(statement),
      statement.Condition])).toStrictEqual([
      ['Agents', ['dynamodb:Query'], {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': SETUP_GUIDE },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'by', 'updated_by'] },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      }],
      ['Agents', ['dynamodb:UpdateItem'], {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': SETUP_GUIDE },
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'by', 'updated_by'] },
        StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
      }],
    ]);
  });

  it('never names the hard cap\'s or the connections\' partitions, which the role is denied writing', () => {
    const named = JSON.stringify(setupGuide(engineering).map((statement) => statement.Condition));
    expect(named).not.toMatch(/"(WS#[^"]*#)?SETTINGS#engineering"|CONNECTIONS#/);
  });
});
