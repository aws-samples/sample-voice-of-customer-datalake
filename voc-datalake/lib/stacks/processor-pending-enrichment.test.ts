/**
 * Feedback stored unenriched on an enrichment outage's last receive (8.01.00, G177; lambda/shared/enrichment_pending.py):
 * the processor learns which receive is the last from `MAX_RECEIVE_COUNT`, the processing queue's dead-letter
 * `maxReceiveCount`, and puts each pending item's registry row with a PutItem held to the registry's partitions.
 */
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as kms from 'aws-cdk-lib/aws-kms';
import { describe, expect, it } from 'vitest';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { allowedWithConditions } from '../test-support/iam-statements';
import { recordAt } from '../test-support/guards';
import { PROCESSING_QUEUE_MAX_RECEIVE_COUNT, createProcessingQueues } from './ingestion-processing-queue';
import { ENRICH_PENDING_PARTITIONS } from './processing-roles';

const template = synthProcessingTemplate();

function processorVariables(): Record<string, unknown> | undefined {
  return Object.values(template.findResources('AWS::Lambda::Function'))
    .map((fn) => recordAt(fn, 'Properties', 'Environment', 'Variables'))
    .find((vars) => vars?.POWERTOOLS_SERVICE_NAME === 'voc-processor');
}

function processorRoleId(): string {
  const ids = Object.keys(template.findResources('AWS::IAM::Role')).filter((id) => id.startsWith('ProcessingLambdaRole'));
  expect(ids).toHaveLength(1);
  return ids[0] ?? '';
}

describe('the processor knows its record\'s last receive', () => {
  it('passes the processing queue\'s maxReceiveCount as MAX_RECEIVE_COUNT', () => {
    expect(processorVariables()?.MAX_RECEIVE_COUNT).toBe(String(PROCESSING_QUEUE_MAX_RECEIVE_COUNT));
  });

  it('builds the processing queue\'s DLQ redrive with that same count', () => {
    const stack = new cdk.Stack(new cdk.App(), 'Queues', { env: { account: '111111111111', region: 'us-east-1' } });
    const { queue } = createProcessingQueues(stack, {
      queueName: 'voc-processing', dlqName: 'voc-processing-dlq', key: new kms.Key(stack, 'Key'),
      denyInsecureTransport: () => undefined,
    });
    expect(queue.deadLetterQueue?.maxReceiveCount).toBe(PROCESSING_QUEUE_MAX_RECEIVE_COUNT);
    const redrives = Object.values(Template.fromStack(stack).findResources('AWS::SQS::Queue'))
      .map((resource) => recordAt(resource, 'Properties', 'RedrivePolicy'))
      .filter((policy) => policy !== undefined);
    expect(redrives.map((policy) => policy?.maxReceiveCount)).toStrictEqual([PROCESSING_QUEUE_MAX_RECEIVE_COUNT]);
  });
});

describe('the processor puts pending rows in the registry\'s partitions only', () => {
  it('names the deployment\'s and one workspace id\'s ENRICH_PENDING partition', () => {
    expect([...ENRICH_PENDING_PARTITIONS]).toStrictEqual(['ENRICH_PENDING', `WS#ws_${'?'.repeat(26)}#ENRICH_PENDING`]);
  });

  it('holds a PutItem on voc-aggregates pinned by dynamodb:LeadingKeys to those partitions', () => {
    const scoped = allowedWithConditions(template, processorRoleId()).filter((statement) => JSON.stringify(
      statement.condition ?? {}).includes('ENRICH_PENDING'));
    expect(scoped).toHaveLength(1);
    expect(scoped[0]?.actions).toStrictEqual(['dynamodb:PutItem']);
    expect(scoped[0]?.resource).toContain('Aggregates');
    expect(scoped[0]?.condition).toStrictEqual({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [...ENRICH_PENDING_PARTITIONS] },
    });
  });
});
