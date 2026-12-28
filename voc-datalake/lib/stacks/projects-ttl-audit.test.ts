/**
 * voc-projects-ttl-audit (8.00.00, G123; lib/stacks/projects-ttl-audit.ts, lambda/jobs/projects_ttl_audit/handler.py):
 * built only on a voc-projects with its stream (VocCoreStack gives it one only with `-c enableProjectsTtl=true`), it
 * reads the stream through a filter that passes TTL's own removals alone, puts one AUDIT#delete row each (its only
 * write, the audit-row guard naming it that partition's writer), and sends what it gives up on to its failure queue.
 * On a stack of its own with VocCoreStack's kinds of table and key, as bin/voc-datalake.ts adds it to VocProcessingStack.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { pkSkTable } from '../test-support/api-stack-fixture';
import { itemAt } from '../test-support/guards';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction, pinnedStatements } from '../test-support/worker-function';
import { OPTIONAL_FUNCTION_SIZES } from '../sizing/policy';
import { applyAppAspects } from '../utils/app-aspects';
import { byCodeUnit } from '../utils/compare';
import { addProjectsTtlAudit, TTL_USER_IDENTITY } from './projects-ttl-audit';

const LAYER_ARN = 'arn:aws:lambda:us-east-1:111111111111:layer:deps:1';
let template: Template;

function stackWith(table: (stack: cdk.Stack) => dynamodb.Table): { app: cdk.App; stack: cdk.Stack; projectsTable: dynamodb.Table } {
  const app = new cdk.App({ context: { 'aws:cdk:bundling-stacks': [] } });
  const stack = new cdk.Stack(app, 'Ttl', { env: { account: '111111111111', region: 'us-east-1' } });
  return { app, stack, projectsTable: table(stack) };
}

beforeAll(() => {
  const { app, stack, projectsTable } = stackWith((stack) => new dynamodb.Table(stack, 'Projects', {
    partitionKey: { name: 'pk', type: dynamodb.AttributeType.STRING },
    sortKey: { name: 'sk', type: dynamodb.AttributeType.STRING },
    timeToLiveAttribute: 'ttl', stream: dynamodb.StreamViewType.KEYS_ONLY,
  }));
  addProjectsTtlAudit(stack, {
    projectsTable, kmsKey: new kms.Key(stack, 'Key'),
    layer: lambda.LayerVersion.fromLayerVersionArn(stack, 'Layer', LAYER_ARN),
  });
  // The app's rewrites (the audit-row guard among them), as bin/voc-datalake.ts applies them.
  applyAppAspects(app, { auditRowTables: { projectsTable } });
  template = Template.fromStack(stack);
}, SYNTH_TIMEOUT_MS);

const RoleIdSchema = z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) });
const fn = () => findWorkerFunction(template, 'voc-projects-ttl-audit');
const roleId = () => RoleIdSchema.parse(fn().Role)['Fn::GetAtt'][0];
const MappingSchema = z.object({ Properties: z.object({
  FilterCriteria: z.object({ Filters: z.array(z.object({ Pattern: z.string() })) }),
  BisectBatchOnFunctionError: z.boolean(), MaximumRetryAttempts: z.number(), FunctionResponseTypes: z.array(z.string()),
  DestinationConfig: z.object({ OnFailure: z.object({ Destination: z.unknown() }) }), StartingPosition: z.string(),
}).loose() });
const mapping = () => {
  const mappings = Object.values(template.findResources('AWS::Lambda::EventSourceMapping'));
  expect(mappings).toHaveLength(1);
  return MappingSchema.parse(itemAt(mappings, 0)).Properties;
};

describe('the voc-projects-ttl-audit function', () => {
  it('runs the TTL audit handler at its pin, told voc-projects only', () => {
    expect(fn().Handler).toBe('jobs/projects_ttl_audit/handler.lambda_handler');
    expect(Object.keys(fn().Environment.Variables).sort(byCodeUnit))
      .toStrictEqual(['LOG_LEVEL', 'POWERTOOLS_SERVICE_NAME', 'PROJECTS_TABLE']);
    const [only] = Object.values(template.findResources('AWS::Lambda::Function'));
    expect(only).toMatchObject({ Properties: { MemorySize: OPTIONAL_FUNCTION_SIZES['voc-projects-ttl-audit'] } });
  });

  it('puts in voc-projects only AUDIT#delete rows, and reads, updates or deletes no row', () => {
    const allowed = pinnedStatements(template, roleId()).filter((s) => s.effect === 'Allow');
    // The stream's reads (the event source's own grant) are on the table's stream alone, never on its rows.
    const streamReads = allowed.filter((s) => s.actions.includes('dynamodb:GetRecords'));
    expect(streamReads.map((s) => [s.actions, JSON.parse(s.resource)])).toStrictEqual([[
      ['dynamodb:DescribeStream', 'dynamodb:GetRecords', 'dynamodb:GetShardIterator'],
      { 'Fn::GetAtt': [expect.stringMatching(/^Projects/), 'StreamArn'] },
    ]]);
    const rows = allowed.filter((s) => !streamReads.includes(s)).flatMap((s) => s.actions)
      .filter((a) => /^dynamodb:(Get|Put|Update|Delete|Query|Scan|Batch)/.test(a));
    expect(rows).toStrictEqual(['dynamodb:PutItem']);
    const put = allowed.find((s) => s.actions.includes('dynamodb:PutItem'));
    expect(JSON.stringify(put?.condition)).toContain('"dynamodb:LeadingKeys":["AUDIT#delete"]');
  });

  it('is denied changing any audit row, and putting one outside AUDIT#delete (the guard names it that writer)', () => {
    const guard = pinnedStatements(template, roleId(), { guard: true });
    expect(guard.every((s) => s.effect === 'Deny')).toBe(true);
    const outside = guard.find((s) => s.sid === 'DenyAuditRowWritesOutsideOwnPartition');
    expect(JSON.stringify(outside?.condition)).toContain('"ForAnyValue:StringNotEquals":{"dynamodb:LeadingKeys":["AUDIT#delete"]}');
  });
});

describe('its stream event source', () => {
  it('passes only TTL\'s own removals (REMOVE by dynamodb.amazonaws.com / Service)', () => {
    const filter = itemAt(mapping().FilterCriteria.Filters, 0);
    expect(JSON.parse(filter.Pattern)).toStrictEqual({
      eventName: ['REMOVE'], userIdentity: { type: [TTL_USER_IDENTITY.type], principalId: [TTL_USER_IDENTITY.principalId] },
    });
  });

  it('retries with partial responses, bisects a failing batch and sends what it gives up on to its queue', () => {
    const props = mapping();
    expect([props.BisectBatchOnFunctionError, props.MaximumRetryAttempts, props.FunctionResponseTypes, props.StartingPosition])
      .toStrictEqual([true, 3, ['ReportBatchItemFailures'], 'TRIM_HORIZON']);
    const queues = template.findResources('AWS::SQS::Queue');
    expect(JSON.stringify(props.DestinationConfig.OnFailure.Destination)).toContain(itemAt(Object.keys(queues), 0));
  });
});

describe('without a stream', () => {
  it('refuses to build: the audit exists only with -c enableProjectsTtl=true', () => {
    const { stack, projectsTable } = stackWith((stack) => pkSkTable(stack, 'Projects'));
    expect(() => addProjectsTtlAudit(stack, { projectsTable, kmsKey: new kms.Key(stack, 'Key'),
      layer: lambda.LayerVersion.fromLayerVersionArn(stack, 'Layer', LAYER_ARN) })).toThrow(/enableProjectsTtl/);
  });
});
