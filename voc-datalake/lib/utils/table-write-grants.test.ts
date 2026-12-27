/**
 * A write-only grant on a table encrypted with a customer-managed key must include kms:Decrypt: DynamoDB decrypts the
 * table key for the caller on a write too. Without it the ModelPin custom resource (one UpdateItem, write-only)
 * failed every fresh deployment with "not authorized to perform: kms:Decrypt"; existing deployments never re-ran it.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { exactReadStatement, grantExactReads, grantKeyScopedWrites, grantWrites } from './table-write-grants';

const StatementSchema = z.object({ Action: z.union([z.string(), z.array(z.string())]), Resource: z.unknown().optional() });
const PolicySchema = z.object({ Properties: z.object({ PolicyDocument: z.object({ Statement: z.array(StatementSchema) }) }) });

/** The actions the role's policy allows on the KMS key, after a grant made by `grant`. */
function keyActions(grant: (table: dynamodb.Table, role: iam.Role) => void): string[] {
  const stack = new cdk.Stack(new cdk.App(), 'Grants');
  const key = new kms.Key(stack, 'Key');
  const table = new dynamodb.Table(stack, 'Table', {
    partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
    encryption: dynamodb.TableEncryption.CUSTOMER_MANAGED,
    encryptionKey: key,
  });
  const role = new iam.Role(stack, 'Role', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
  grant(table, role);
  const keyId = stack.resolve(key.keyArn);
  const policies = Object.values(Template.fromStack(stack).findResources('AWS::IAM::Policy')).map((p) => PolicySchema.parse(p));
  return policies
    .flatMap((p) => p.Properties.PolicyDocument.Statement)
    .filter((statement) => [JSON.stringify(keyId), JSON.stringify([keyId])].includes(JSON.stringify(statement.Resource)))
    .flatMap((statement) => (Array.isArray(statement.Action) ? statement.Action : [statement.Action]));
}

describe('table write grants on a customer-managed key', () => {
  it('grantWrites includes kms:Decrypt, so a write-only role can write', () => {
    expect(keyActions((table, role) => grantWrites(table, role, ['UpdateItem']))).toContain('kms:Decrypt');
  });

  it('grantKeyScopedWrites includes kms:Decrypt too', () => {
    expect(keyActions((table, role) => grantKeyScopedWrites(table, role, ['DeleteItem'], ['CIRCUIT#*']))).toContain('kms:Decrypt');
  });

  it('grants exactly the write key actions plus kms:Decrypt, nothing broader', () => {
    const actions = keyActions((table, role) => grantWrites(table, role, ['PutItem']));
    expect([...new Set(actions)].sort((a, b) => a.localeCompare(b))).toStrictEqual(['kms:Decrypt', 'kms:Encrypt', 'kms:GenerateDataKey*', 'kms:ReEncrypt*']);
  });

  it('grantExactReads with writes has kms:Decrypt from its read half', () => {
    expect(keyActions((table, role) => grantExactReads(table, role, ['GetItem'], ['UpdateItem']))).toContain('kms:Decrypt');
  });
});

/** The DynamoDB actions the role's policy allows, after a grant made by `grant`. */
function tableActions(grant: (table: dynamodb.Table, role: iam.Role) => void): string[] {
  const stack = new cdk.Stack(new cdk.App(), 'Reads');
  const table = new dynamodb.Table(stack, 'Table', { partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING } });
  const role = new iam.Role(stack, 'Role', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
  grant(table, role);
  return Object.values(Template.fromStack(stack).findResources('AWS::IAM::Policy')).map((p) => PolicySchema.parse(p))
    .flatMap((p) => p.Properties.PolicyDocument.Statement)
    .flatMap((statement) => (Array.isArray(statement.Action) ? statement.Action : [statement.Action]))
    .filter((action) => action.startsWith('dynamodb:')).sort((a, b) => a.localeCompare(b));
}

describe('exact table reads (8.00.00, G148)', () => {
  it('grantExactReads grants the reads named and the writes named, no Scan, no stream read, no DescribeTable', () => {
    expect(tableActions((table, role) => grantExactReads(table, role, ['GetItem', 'Query'], ['UpdateItem'])))
      .toStrictEqual(['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:UpdateItem']);
  });

  it('grantExactReads adds the table key\'s kms:Decrypt (what grantReadData added), and the write key actions with writes', () => {
    expect(keyActions((table, role) => grantExactReads(table, role, ['Query']))).toStrictEqual(['kms:Decrypt']);
    const withWrites = keyActions((table, role) => grantExactReads(table, role, ['GetItem'], ['PutItem']));
    expect([...new Set(withWrites)].sort((a, b) => a.localeCompare(b)))
      .toStrictEqual(['kms:Decrypt', 'kms:Encrypt', 'kms:GenerateDataKey*', 'kms:ReEncrypt*']);
  });

  it('grantExactReads refuses a grant that names no read', () => {
    expect(() => tableActions((table, role) => grantExactReads(table, role, []))).toThrow(/name at least one read/);
  });

  it('exactReadStatement names the reads on the table and its indexes, and no key action', () => {
    const stack = new cdk.Stack(new cdk.App(), 'Statement');
    const table = new dynamodb.Table(stack, 'Table', { partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING } });
    const statement = stack.resolve(exactReadStatement(table, ['GetItem', 'ConditionCheckItem']).toStatementJson());
    expect(StatementSchema.parse(statement).Action).toStrictEqual(['dynamodb:GetItem', 'dynamodb:ConditionCheckItem']);
    const resources = z.array(z.unknown()).parse(StatementSchema.parse(statement).Resource);
    expect(resources).toHaveLength(2);
    expect(JSON.stringify(resources[1])).toContain('/index/*');
    expect(() => exactReadStatement(table, [])).toThrow(/name at least one read/);
  });
});
