/**
 * VocIngestionStack's processing queue, which every ingestor sends to, and its dead-letter queue: moved here from
 * ingestion-stack.ts in 7.624.00 (that file is at its 400-line cap), unchanged but for their message limit.
 *
 * Resources are created on the stack itself (logical ids `ProcessingQueue*`, `ProcessingDLQ*`), encrypted with the
 * stack's key, TLS-only through the stack's shared queue policy.
 */
import * as cdk from 'aws-cdk-lib';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import type { Construct } from 'constructs';
import { PROCESSING_QUEUE_VISIBILITY_TIMEOUT } from './processor-timing';

/**
 * Both queues' message limit, in bytes: 1 MiB, SQS's default for a queue created today. A queue created before SQS
 * raised its limit may still be at 256 KiB, so this sets 1 MiB on every deployment's queue and DLQ: a raise, never a
 * cut, so no message the queues took before is refused. It is set here so it cannot drift from the ingestors'
 * `MAX_MESSAGE_BYTES` (plugins/_shared/sqs_utils.py, pinned equal by plugins/_shared/test/test_sqs_queue_limit.py),
 * which sets aside a longer message before it is sent.
 */
export const PROCESSING_QUEUE_MAX_MESSAGE_BYTES = 1_048_576;

export interface ProcessingQueuesProps {
  /** The processing queue's physical name, and its DLQ's (the stack's `uniqueName(...)`). */
  queueName: string;
  dlqName: string;
  /** The stack's data key. */
  key: kms.IKey;
  /** The stack's TLS-only queue policy, shared with its other queues. */
  denyInsecureTransport: (queue: sqs.Queue) => void;
}

/** The processing queue and its DLQ, on *scope*. */
export function createProcessingQueues(scope: Construct, props: ProcessingQueuesProps): {
  queue: sqs.Queue; dlq: sqs.Queue;
} {
  const dlq = new sqs.Queue(scope, 'ProcessingDLQ', {
    queueName: props.dlqName,
    encryption: sqs.QueueEncryption.KMS,
    encryptionMasterKey: props.key,
    retentionPeriod: cdk.Duration.days(14),
    // (a message the processing queue took must fit here when it is redriven)
    maxMessageSizeBytes: PROCESSING_QUEUE_MAX_MESSAGE_BYTES,
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  });
  props.denyInsecureTransport(dlq);
  const queue = new sqs.Queue(scope, 'ProcessingQueue', {
    queueName: props.queueName,
    encryption: sqs.QueueEncryption.KMS,
    encryptionMasterKey: props.key,
    // 6 x the processor timeout + its batching window (AWS Lambda SQS guidance, processor-timing.ts).
    visibilityTimeout: PROCESSING_QUEUE_VISIBILITY_TIMEOUT,
    deadLetterQueue: { queue: dlq, maxReceiveCount: 3 },
    maxMessageSizeBytes: PROCESSING_QUEUE_MAX_MESSAGE_BYTES,
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  });
  props.denyInsecureTransport(queue);
  return { queue, dlq };
}
