/**
 * The retention worker's grants for an erasure by email's walk of the engineering runs' actors (7.499.00, TENETS.md
 * D5; lambda/jobs/retention/engineering_actors.py; lib/stacks/retention-engineering-actors.ts), with
 * -c engineeringAgents=true: in `RetentionEngineeringPolicy`, a Query of the runs list and the run partitions for the
 * keys, a run's status and the attributes that name who acted only, and an UpdateItem of those attributes only (never
 * the status), asking for nothing back; no delete or put.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { ONE_WORKSPACE } from '../test-support/iam-conditions';
import { byCodeUnit } from '../utils/compare';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

/** (8.00.00, G70: a reactions read's `asked_by` and a conversation row's `message` too.) */
const ACTORS = ['started_by', 'stop_requested_by', 'parent', 'actor', 'posted_by', 'updated_by', 'lease_agent', 'by',
  // (8.00.00, stream A5) and a person's typed note or reason, the erased address out of it
  'asked_by', 'message', 'note', 'reason'];
/** `default`'s, then (8.00.00 per workspace) any one workspace id's (26 characters, never `*`). */
const RUN_READS = ['WS#default#RUNLIST#*', 'WS#default#RUN#*', `WS#${ONE_WORKSPACE}#RUNLIST#*`,
  `WS#${ONE_WORKSPACE}#RUN#*`];
/** (A child run's list row keeps its restarter too: `parent.by`, updated there as on its META.) */
const RUN_UPDATES = RUN_READS;
/** (8.00.00, stream A5) The runs' audit partitions, their history rows since 8.00.00: read, never updated. */
const RUN_HISTORY = ['WS#default#AUDIT#engineering#run#*', `WS#${ONE_WORKSPACE}#AUDIT#engineering#run#*`];

let engineering: Template;
beforeAll(() => {
  engineering = synthProcessingTemplate({ withIndexes: true, context: { engineeringAgents: true } });
}, SYNTH_TIMEOUT_MS);

/** The statements of the worker's engineering policy. */
function engineeringPolicy(): IamStatement[] {
  const [policy] = Object.entries(engineering.findResources('AWS::IAM::ManagedPolicy'))
    .filter(([id]) => id.startsWith('RetentionWorkerRetentionEngineeringPolicy')).map(([, resource]) => resource);
  return policy === undefined ? [] : IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement;
}

/** The conditions of the statements of `action` that name an actor attribute. */
function actorConditions(action: string): unknown[] {
  return engineeringPolicy().filter((statement) => statementActions(statement).includes(action)
    && JSON.stringify(statement.Condition).includes('"stop_requested_by"')).map((statement) => statement.Condition);
}

describe('the engineering runs\' actors (7.499.00)', () => {
  it('reads the runs list and a run\'s rows (its history too) for their keys, its status and who acted, nothing else', () => {
    expect(actorConditions('dynamodb:Query')).toStrictEqual([{
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...RUN_READS, ...RUN_HISTORY] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'status', ...ACTORS, 'feedback'] },
      StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
    }]);
  });

  it('updates who acted only, on a run\'s or a runs list\'s partition, asking for nothing back', () => {
    expect(actorConditions('dynamodb:UpdateItem')).toStrictEqual([{
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': RUN_UPDATES },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', ...ACTORS] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE'] },
    }]);
  });

  it('neither deletes nor puts there', () => {
    const named = engineeringPolicy().filter((statement) => JSON.stringify(statement.Condition ?? {})
      .includes('"lease_agent"'));
    expect(named.flatMap(statementActions).sort(byCodeUnit)).toStrictEqual(['dynamodb:Query', 'dynamodb:UpdateItem']);
  });
});
