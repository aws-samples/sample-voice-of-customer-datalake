/**
 * The one-writer rows (lib/utils/one-writer-rows.ts, 8.00.00): the model check's row in voc-aggregates
 * (`SETTINGS#model_check`) has one writer, the settings API and its assist twin; every other role or customer-managed
 * policy whose write reaches that partition is denied every write there.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import { afterAll, describe, expect, it } from 'vitest';

import { itemAt } from '../test-support/guards';
import { IamPolicySchema, statementActions, statementsByRole, type IamStatement } from '../test-support/iam-statements';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from './compare';
import { grantKeyScopedWrites } from './table-write-grants';
import {
  applyOneWriterRowGuard, MODEL_CHECK_PARTITION, MODEL_CHECK_WRITER, ONE_WRITER_ROW_DENY_SID, oneWriterRowsFor,
} from './one-writer-rows';

const WRITES = /^dynamodb:(PutItem|UpdateItem|DeleteItem|BatchWriteItem|\*)$/;
const AGGREGATES_TABLE = /AggregatesTable[0-9A-F]{8}/;
const DENIED = ['dynamodb:BatchWriteItem', 'dynamodb:DeleteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'];
const DENY_CONDITION = { 'ForAnyValue:StringEquals': { 'dynamodb:LeadingKeys': [MODEL_CHECK_PARTITION] } };

const deny = (statements: IamStatement[]) => statements.filter((statement) => statement.Sid === ONE_WRITER_ROW_DENY_SID);

/** The one Deny, of every write, on the model check's partition alone. */
function expectTheDeny(denies: IamStatement[]): IamStatement {
  expect(denies).toHaveLength(1);
  const statement = itemAt(denies, 0);
  expect(statement.Effect).toBe('Deny');
  expect([...statementActions(statement)].sort(byCodeUnit)).toStrictEqual(DENIED);
  expect(statement.Condition).toStrictEqual(DENY_CONDITION);
  return statement;
}

describe('applyOneWriterRowGuard (one stack)', () => {
  function guarded(grant: (table: dynamodb.Table, role: iam.Role) => void, roleId = 'R'): IamStatement[] {
    const app = new cdk.App();
    const stack = new cdk.Stack(app, 'S');
    const table = new dynamodb.Table(stack, 'T', { partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING } });
    const role = new iam.Role(stack, roleId, { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    grant(table, role);
    applyOneWriterRowGuard(app, oneWriterRowsFor({ aggregatesTable: table }));
    return Object.values(Template.fromStack(stack).findResources('AWS::IAM::Policy'))
      .flatMap((policy) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement);
  }
  it('denies a table-wide writer every write on the model check\'s partition', () => {
    expectTheDeny(deny(guarded((table, role) => table.grant(role, 'dynamodb:PutItem'))));
  });

  it('denies a full read-write grant too, and an update grant held only by attributes', () => {
    expect(deny(guarded((table, role) => table.grantReadWriteData(role)))).toHaveLength(1);
    expect(deny(guarded((table, role) => {
      role.addToPrincipalPolicy(new iam.PolicyStatement({ actions: ['dynamodb:UpdateItem'], resources: [table.tableArn],
        conditions: { 'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'status'] } } }));
    }))).toHaveLength(1);
  });

  it('adds nothing to a reader, nor to a write held by LeadingKeys to other partitions', () => {
    expect(deny(guarded((table, role) => table.grantReadData(role)))).toStrictEqual([]);
    expect(deny(guarded((table, role) => grantKeyScopedWrites(table, role, ['PutItem'], ['BRIEFSUB'])))).toStrictEqual([]);
  });

  it('denies a write whose LeadingKeys pattern matches the partition', () => {
    expect(deny(guarded((table, role) => grantKeyScopedWrites(table, role, ['PutItem'], ['SETTINGS#*'])))).toHaveLength(1);
  });

  it('leaves the model check\'s one writer, the settings role, without the Deny', () => {
    const writer = MODEL_CHECK_WRITER.replace(/^\//, '');
    expect(deny(guarded((table, role) => table.grant(role, 'dynamodb:PutItem'), writer))).toStrictEqual([]);
  });

  it('guards nothing without voc-aggregates', () => {
    expect(oneWriterRowsFor({})).toStrictEqual([]);
  });
});

const synthed = synthApp();
afterAll(cleanupAssemblyDirs);

/** Whether a statement allows a write on voc-aggregates that can reach the model check's row: no LeadingKeys pin. */
const reachesModelCheck = (statement: IamStatement): boolean => (statement.Effect ?? 'Allow') === 'Allow'
  && statementActions(statement).some((action) => WRITES.test(action))
  && AGGREGATES_TABLE.test(JSON.stringify(statement.Resource))
  && !JSON.stringify(statement.Condition ?? {}).includes('dynamodb:LeadingKeys');

describe('the model check\'s row (SETTINGS#model_check) across every stack', () => {
  const byRole = [...statementsByRole(synthed)];
  const writers = byRole.filter(([, statements]) => statements.some(reachesModelCheck));
  const others = writers.filter(([role]) => role !== `VocApiStack${MODEL_CHECK_WRITER}`);

  it('finds the settings role and many other table-wide writers of voc-aggregates', () => {
    expect(writers.map(([role]) => role)).toContain(`VocApiStack${MODEL_CHECK_WRITER}`);
    expect(others.length).toBeGreaterThan(10);
  }, SYNTH_TIMEOUT_MS);

  it.each(others)('denies %s every write on the model check\'s partition', (_role, statements) => {
    expect(JSON.stringify(expectTheDeny(deny(statements)).Resource)).toMatch(AGGREGATES_TABLE);
  });

  it('leaves the settings API and its assist twin (one role), its one writer, without the Deny', () => {
    const [, statements] = byRole.find(([role]) => role === `VocApiStack${MODEL_CHECK_WRITER}`) ?? ['', []];
    expect(deny(statements)).toStrictEqual([]);
  });
});
