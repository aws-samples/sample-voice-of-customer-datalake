/**
 * lib/utils/exact-grants.ts: CDK grant wildcards become exact actions and per-index ARNs, cross-stack included,
 * with statement minimization still applied and a Deny left as it is.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as s3 from 'aws-cdk-lib/aws-s3';
import { Construct } from 'constructs';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { cmkTableReadWriteKms, grantActions, GrantStatementSchema, kmsGrants, type GrantStatement } from '../test-support/exact-grant-statements';
import { byCodeUnit } from './compare';
import { applyExactGrants, EXACT_ACTIONS } from './exact-grants';

const env = { account: '111111111111', region: 'us-east-1' };

type Statement = GrantStatement;
const PoliciesSchema = z.record(z.string(), z.object({
  Properties: z.object({ PolicyDocument: z.object({ Statement: z.array(GrantStatementSchema) }) }),
}));

function fixture() {
  const app = new cdk.App({ context: { '@aws-cdk/aws-iam:minimizePolicies': true } });
  const producer = new cdk.Stack(app, 'Producer', { env });
  const consumer = new cdk.Stack(app, 'Consumer', { env });
  const key = new kms.Key(producer, 'Key');
  const table = new dynamodb.Table(producer, 'Feedback', {
    partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
    sortKey: { name: 'sk', type: dynamodb.AttributeType.STRING },
    encryption: dynamodb.TableEncryption.CUSTOMER_MANAGED, encryptionKey: key,
  });
  table.addGlobalSecondaryIndex({ indexName: 'gsi1-by-date', partitionKey: { name: 'd', type: dynamodb.AttributeType.STRING } });
  table.addGlobalSecondaryIndex({ indexName: 'gsi2-by-category', partitionKey: { name: 'c', type: dynamodb.AttributeType.STRING } });
  table.addLocalSecondaryIndex({ indexName: 'lsi-by-score', sortKey: { name: 's', type: dynamodb.AttributeType.NUMBER } });
  const plain = new dynamodb.Table(producer, 'Plain', { partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING } });
  const bucket = new s3.Bucket(producer, 'Raw', { encryptionKey: key, encryption: s3.BucketEncryption.KMS, enforceSSL: true, versioned: true });
  const fn = (scope: cdk.Stack, id: string) => new lambda.Function(scope, id, {
    runtime: lambda.Runtime.PYTHON_3_15, handler: 'h.handler', code: lambda.Code.fromInline('def handler(e, c): pass'),
  });
  return { app, producer, consumer, table, plain, bucket, fn };
}

function statements(stack: cdk.Stack, rolePrefix: string): Statement[] {
  const policies = PoliciesSchema.parse(Template.fromStack(stack).findResources('AWS::IAM::Policy'));
  const match = Object.entries(policies).find(([id]) => id.startsWith(rolePrefix));
  if (match === undefined) throw new Error(`no policy ${rolePrefix}`);
  return match[1].Properties.PolicyDocument.Statement;
}

/** Grants `job` 60 SQS statements, each kept apart by its own condition (so minimization merges none), together
 *  past IAM's inline size: what is granted after them is moved by CDK to the role's overflow policy. */
function pastInlineSize(job: lambda.Function): void {
  for (let n = 0; n < 60; n += 1) {
    job.addToRolePolicy(new iam.PolicyStatement({ actions: ['sqs:SendMessage'],
      resources: [`arn:aws:sqs:us-east-1:111111111111:q${n}-${'x'.repeat(150)}`],
      conditions: { StringEquals: { 'aws:ResourceTag/lane': `lane-${n}` } } }));
  }
}

const actionsOf = grantActions;
const allActions = (list: readonly Statement[]) => list.flatMap(actionsOf);

describe('applyExactGrants', () => {
  it('a CMK-encrypted table read/write grant in another stack: exact KMS actions, one ARN per index', () => {
    const { app, consumer, table, plain, fn } = fixture();
    const job = fn(consumer, 'Job');
    table.grantReadWriteData(job);
    plain.grantReadData(job);
    applyExactGrants(app);
    const list = statements(consumer, 'JobServiceRoleDefaultPolicy');

    expect(kmsGrants(list)).toStrictEqual(cmkTableReadWriteKms('us-east-1'));
    const exportOf = (id: string) => ({ 'Fn::ImportValue': expect.stringMatching(new RegExp(`^Producer:ExportsOutputFnGetAtt${id}`)) });
    const indexArn = (name: string) => ({ 'Fn::Join': ['', [exportOf('Feedback'), `/index/${name}`]] });
    const dynamo = list.find((statement) => actionsOf(statement).includes('dynamodb:PutItem'));
    expect(dynamo?.Resource).toStrictEqual(expect.arrayContaining([
      exportOf('Feedback'), indexArn('gsi1-by-date'), indexArn('gsi2-by-category'), indexArn('lsi-by-score'),
    ]));
    expect(JSON.stringify(list)).not.toContain('/index/*');
    expect(allActions(list).filter((action) => action.includes('*'))).toStrictEqual([]);
  });

  it('a grant CDK moves to the role\'s overflow policy at synthesis keeps its exact actions (7.618.00)', () => {
    // A role past IAM's inline size: CDK's own aspect splits its default policy at synthesis, after applyExactGrants,
    // into `<role>/OverflowPolicy<n>` managed policies. The CMK grant comes last, so it is the one moved.
    const { app, consumer, table, fn } = fixture();
    const job = fn(consumer, 'Big');
    for (let n = 0; n < 60; n += 1) {
      job.addToRolePolicy(new iam.PolicyStatement({ actions: [`dynamodb:GetItem`],
        resources: [`arn:aws:dynamodb:us-east-1:111111111111:table/t${n}-${'x'.repeat(150)}`],
        conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`P${n}#*`] } } }));
    }
    table.grantReadWriteData(job);
    applyExactGrants(app);
    const managed = PoliciesSchema.parse(Template.fromStack(consumer).findResources('AWS::IAM::ManagedPolicy'));
    const overflow = Object.entries(managed).filter(([id]) => /^BigServiceRoleOverflowPolicy\d+/.test(id))
      .flatMap(([, policy]) => policy.Properties.PolicyDocument.Statement);
    expect(overflow.some((statement) => actionsOf(statement).some((action) => action.startsWith('kms:')))).toBe(true);
    expect(allActions(overflow).filter((action) => Object.hasOwn(EXACT_ACTIONS, action))).toStrictEqual([]);
    expect(kmsGrants(overflow)).toStrictEqual(cmkTableReadWriteKms('us-east-1'));
  });

  it('a role\'s DynamoDB-only KMS actions follow its KMS grant into an overflow that holds no DynamoDB action (7.619.00)', () => {
    // The table's grant first (it stays inline), then statements of another service past IAM's inline size, then the
    // key's grant: CDK moves the key's statement to the overflow with no `dynamodb:` action beside it. The role uses
    // DynamoDB all the same, so the overflow keeps what DynamoDB needs of the key, through DynamoDB only.
    const { app, consumer, table, fn } = fixture();
    const job = fn(consumer, 'Split');
    table.grant(job, 'dynamodb:GetItem', 'dynamodb:PutItem');
    pastInlineSize(job);
    table.encryptionKey?.grantEncryptDecrypt(job);
    applyExactGrants(app);
    const managed = PoliciesSchema.parse(Template.fromStack(consumer).findResources('AWS::IAM::ManagedPolicy'));
    const overflow = Object.entries(managed).filter(([id]) => /^SplitServiceRoleOverflowPolicy\d+/.test(id))
      .flatMap(([, policy]) => policy.Properties.PolicyDocument.Statement);
    // (the split this case is about: the key's grant overflowed, and no DynamoDB action with it)
    expect(allActions(overflow).filter((action) => action.startsWith('dynamodb:'))).toStrictEqual([]);
    const kms = kmsGrants(overflow);
    expect(kms.map(([actions]) => actions)).toContainEqual(['kms:Decrypt', 'kms:Encrypt', 'kms:GenerateDataKey']);
    expect(kms).toContainEqual(cmkTableReadWriteKms('us-east-1')[1]);
  });

  it('a role that uses no DynamoDB gets no DynamoDB-only KMS actions, beside one that does', () => {
    const { app, consumer, table, fn } = fixture();
    table.grant(fn(consumer, 'Reader'), 'dynamodb:GetItem');   // (another role of the stack: it lends nothing)
    const job = fn(consumer, 'NoTable');
    pastInlineSize(job);
    table.encryptionKey?.grantEncryptDecrypt(job);
    applyExactGrants(app);
    const template = Template.fromStack(consumer);
    const all = [template.findResources('AWS::IAM::ManagedPolicy'), template.findResources('AWS::IAM::Policy')]
      .flatMap((found) => Object.entries(PoliciesSchema.parse(found)))
      .filter(([id]) => id.startsWith('NoTableServiceRole'))
      .flatMap(([, policy]) => policy.Properties.PolicyDocument.Statement);
    expect(allActions(all).filter((action) => action.startsWith('kms:'))).toContain('kms:Decrypt');
    expect(allActions(all).filter((action) => /WithoutPlaintext|ReEncrypt/.test(action))).toStrictEqual([]);
  });

  it('a policy document another aspect writes at synthesis is wrapped after it (the READONLY priority, 7.619.00)', () => {
    // An aspect of the app's own, at the default priority and added after the call, writes the role's policy document
    // anew with a CDK grant wildcard: the wrap's aspect runs after every other on that node, so the wildcard is rewritten.
    const { app, producer, bucket, fn } = fixture();
    bucket.grantRead(fn(producer, 'Late'));
    applyExactGrants(app);
    cdk.Aspects.of(app).add({ visit: (node) => {
      if (node instanceof iam.CfnPolicy && node.node.path.startsWith('Producer/Late/')) {
        node.policyDocument = { Version: '2012-10-17',
          Statement: [{ Effect: 'Allow', Action: 's3:GetObject*', Resource: bucket.arnForObjects('raw/*') }] };
      }
    } });
    expect(statements(producer, 'LateServiceRoleDefaultPolicy').map(actionsOf)).toStrictEqual([['s3:GetObject']]);
  });

  it('a raw-bucket read grant: GetObject and ListBucket only, KMS Decrypt', () => {
    const { app, producer, bucket, fn } = fixture();
    bucket.grantRead(fn(producer, 'Reader'), 'raw/*');
    applyExactGrants(app);
    const list = statements(producer, 'ReaderServiceRoleDefaultPolicy');
    expect(list.map(actionsOf)).toStrictEqual([['s3:GetObject', 's3:ListBucket'], ['kms:Decrypt', 'kms:DescribeKey']]);
  });

  it('a write grant drops Abort*/GetBucket* and keeps DeleteObject; no DynamoDB means no ViaService extras', () => {
    const { app, producer, bucket, fn } = fixture();
    bucket.grantReadWrite(fn(producer, 'Writer'));
    applyExactGrants(app);
    const list = statements(producer, 'WriterServiceRoleDefaultPolicy');
    expect(allActions(list).sort(byCodeUnit)).toStrictEqual([
      'kms:Decrypt', 'kms:DescribeKey', 'kms:Encrypt', 'kms:GenerateDataKey', 's3:DeleteObject', 's3:GetObject', 's3:ListBucket',
      's3:PutObject', 's3:PutObjectLegalHold', 's3:PutObjectRetention', 's3:PutObjectTagging',
    ]);   // (7.594.00) never s3:PutObjectVersionTagging: no role tags a version (D1, core-buckets.ts)
    expect(list.some((statement) => statement.Condition !== undefined)).toBe(false);
  });

  it('drops an explicit grant of a version\'s tagging too (D1: no role tags a version)', () => {
    const { app, producer, bucket } = fixture();
    const role = new iam.Role(producer, 'Tagger', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      actions: ['s3:PutObjectTagging', 's3:PutObjectVersionTagging'], resources: [bucket.arnForObjects('raw/*')],
    }));
    applyExactGrants(app);
    expect(statements(producer, 'TaggerDefaultPolicy').map(actionsOf)).toStrictEqual([['s3:PutObjectTagging']]);
  });

  it('keeps a Deny wildcard and explicit delete actions as they are (the retention pattern)', () => {
    const { app, producer, bucket } = fixture();
    const role = new iam.Role(producer, 'Eraser', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      actions: ['s3:DeleteObject', 's3:DeleteObjectVersion'], resources: [bucket.arnForObjects('raw/*')],
    }));
    role.addToPrincipalPolicy(new iam.PolicyStatement({
      effect: iam.Effect.DENY, actions: ['s3:DeleteObject*'], resources: [bucket.arnForObjects('raw/csv_upload/*')],
    }));
    applyExactGrants(app);
    const list = statements(producer, 'EraserDefaultPolicy');
    expect(list.map((statement) => [statement.Effect, actionsOf(statement)])).toStrictEqual([
      ['Allow', ['s3:DeleteObject', 's3:DeleteObjectVersion']], ['Deny', ['s3:DeleteObject*']],
    ]);
  });

  it('rewrites a statement added to an existing policy after the call, and is idempotent', () => {
    const { app, producer, table, bucket, fn } = fixture();
    const late = fn(producer, 'Late');
    bucket.grantRead(late);
    applyExactGrants(app);
    applyExactGrants(app);
    table.grantReadData(late);
    const list = statements(producer, 'LateServiceRoleDefaultPolicy');
    expect(JSON.stringify(list)).not.toContain('/index/*');
    expect(JSON.stringify(list)).toContain('/index/gsi1-by-date');
  });

  it('gives the CDK BucketDeployment handler what its own code calls', () => {
    const app = new cdk.App();
    const stack = new cdk.Stack(app, 'S', { env });
    const handler = new Construct(stack, 'Custom::CDKBucketDeployment1234');
    const role = new iam.Role(handler, 'ServiceRole', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    role.addToPrincipalPolicy(new iam.PolicyStatement({ actions: ['s3:Abort*', 's3:GetBucket*', 's3:List*'], resources: ['arn:aws:s3:::b'] }));
    applyExactGrants(app);
    expect(statements(stack, 'CustomCDKBucketDeployment1234ServiceRoleDefaultPolicy').map(actionsOf)).toStrictEqual([
      ['s3:AbortMultipartUpload', 's3:GetBucketLocation', 's3:GetBucketTagging', 's3:ListBucket'],
    ]);
  });

  it('leaves an index wildcard it cannot trace to a table', () => {
    const app = new cdk.App();
    const stack = new cdk.Stack(app, 'S', { env });
    const role = new iam.Role(stack, 'Other', { assumedBy: new iam.ServicePrincipal('lambda.amazonaws.com') });
    const arn = 'arn:aws:dynamodb:us-east-1:111111111111:table/x/index/*';
    role.addToPrincipalPolicy(new iam.PolicyStatement({ actions: ['dynamodb:Query'], resources: [arn] }));
    applyExactGrants(app);
    expect(statements(stack, 'OtherDefaultPolicy')).toStrictEqual([{ Effect: 'Allow', Action: 'dynamodb:Query', Resource: arn }]);
  });
});
