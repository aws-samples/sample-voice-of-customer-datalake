/**
 * The Silver rewrite queue (the 8.00.00 review's cdk-iam-06, decision #10; retention-rewrite-queue.ts): the processor
 * asks voc-retention for a passed recheck's Silver rewrite through its own queue, never by an invoke (which IAM cannot
 * hold to one mode), and voc-retention consumes that queue alone through one event source mapping whose grant sits in
 * its migration policy. The queue is CMK-encrypted and TLS-only with a dead-letter queue, and costs nothing at rest.
 * (The worker's refusal of any other mode from a delivery: lambda/jobs/retention/test/test_rewrite_queue.py. The
 * processor's statements and environment: retention-silver-redaction.test.ts; voc-retention's invokers:
 * lib/retention-invokers.test.ts.)
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { isRecord, recordAt } from '../test-support/guards';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

let template: Template;
beforeAll(() => {
  template = synthProcessingTemplate({ withIndexes: true });
}, SYNTH_TIMEOUT_MS);

/** The one resource of `type` whose logical id starts with `prefix`: `[logical id, properties, resource]`. */
function one(type: string, prefix: string): [string, Record<string, unknown>, Record<string, unknown>] {
  const found = Object.entries(template.findResources(type)).filter(([id]) => id.startsWith(prefix));
  expect(found.map(([id]) => id), `one ${type} ${prefix}`).toHaveLength(1);
  const [id, resource] = found[0] ?? ['', {}];
  const properties = recordAt(resource, 'Properties') ?? {};
  return [id, properties, isRecord(resource) ? resource : {}];
}

/** Whether `value` names `logicalId` (a Ref or a GetAtt); nothing for an absent value. */
const refersTo = (value: unknown, logicalId: string): boolean =>
  value !== undefined && JSON.stringify(value).includes(`"${logicalId}"`);

describe('the Silver rewrite queue', () => {
  it('is CMK-encrypted with a dead-letter queue after three receives, its visibility six worker timeouts', () => {
    const [, queue] = one('AWS::SQS::Queue', 'SilverRewriteQueue');
    const [dlqId, dlq] = one('AWS::SQS::Queue', 'SilverRewriteDLQ');
    const redrive = recordAt(queue, 'RedrivePolicy');
    expect([queue.VisibilityTimeout, redrive?.maxReceiveCount, refersTo(redrive?.deadLetterTargetArn, dlqId),
      'KmsMasterKeyId' in queue, 'KmsMasterKeyId' in dlq, dlq.MessageRetentionPeriod])
      .toStrictEqual([5400, 5, true, true, true, 1_209_600]);
  });

  it('accepts TLS only, both queues', () => {
    const [queueId] = one('AWS::SQS::Queue', 'SilverRewriteQueue');
    const [dlqId] = one('AWS::SQS::Queue', 'SilverRewriteDLQ');
    const tlsOnly = Object.values(template.findResources('AWS::SQS::QueuePolicy'))
      .filter((policy) => JSON.stringify(policy).includes('"aws:SecureTransport":"false"'));
    expect([queueId, dlqId].map((id) => tlsOnly.some((policy) => refersTo(recordAt(policy, 'Properties'), id))))
      .toStrictEqual([true, true]);
  });

  it('is mapped to voc-retention alone, one message at a time, at most two at once, after its grant', () => {
    const [queueId] = one('AWS::SQS::Queue', 'SilverRewriteQueue');
    const mappings = Object.values(template.findResources('AWS::Lambda::EventSourceMapping'))
      .filter((mapping) => refersTo(recordAt(mapping, 'Properties', 'EventSourceArn'), queueId));
    expect(mappings).toHaveLength(1);
    const [, mapping, resource] = one('AWS::Lambda::EventSourceMapping', 'RetentionWorkerSilverRewriteSource');
    const [functionId] = one('AWS::Lambda::Function', 'RetentionWorkerRetention');
    const [policyId] = one('AWS::IAM::ManagedPolicy', 'RetentionWorkerRetentionMigrationPolicy');
    expect([refersTo(mapping.FunctionName, functionId), mapping.BatchSize, recordAt(mapping, 'ScalingConfig'),
      [resource.DependsOn ?? []].flat().includes(policyId)])
      .toStrictEqual([true, 1, { MaximumConcurrency: 2 }, true]);
  });

  it('is consumed by the worker from its migration policy, on that queue alone, and sent to by no other role', () => {
    const [queueId] = one('AWS::SQS::Queue', 'SilverRewriteQueue');
    const onQueue = [...Object.entries(template.findResources('AWS::IAM::Policy')),
      ...Object.entries(template.findResources('AWS::IAM::ManagedPolicy'))]
      .flatMap(([id, policy]) => IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement
        .filter((statement) => statement.Effect === 'Allow' && refersTo(statement.Resource, queueId))
        .map((statement) => [id.replace(/[0-9A-F]{8}$/, ''), statementActions(statement), statement.Resource]));
    expect(onQueue.map(([id, actions]) => [id, actions])).toStrictEqual([
      ['ProcessingLambdaRoleDefaultPolicy', ['sqs:SendMessage']],
      ['RetentionWorkerRetentionMigrationPolicy', ['sqs:ReceiveMessage', 'sqs:DeleteMessage', 'sqs:GetQueueAttributes']],
    ]);
    expect(onQueue.every(([, , resource]) => !Array.isArray(resource))).toBe(true);
  });
});
