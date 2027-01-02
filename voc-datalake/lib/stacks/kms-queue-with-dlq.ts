/**
 * A KMS-encrypted SQS queue and its dead-letter queue, both TLS-only through the stack's policy: the processing queue's
 * (ingestion-processing-queue.ts) and the email inbox's (email-intake.ts), which each built the same pair before.
 *
 * Each queue's TLS statement lands in a policy resource of its own under that queue, so the templates are the ones the
 * two stacks built themselves before.
 */
import * as cdk from 'aws-cdk-lib';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import type { Construct } from 'constructs';

export interface KmsQueueWithDlqProps {
  /** The construct ids of the queue and its DLQ. */
  ids: { queue: string; dlq: string };
  /** Their physical names. */
  names: { queue: string; dlq: string };
  /** The stack's data key, for both. */
  key: kms.IKey;
  visibilityTimeout: cdk.Duration;
  /** The queue's own retention (unset: SQS's default, 4 days); its DLQ keeps every message 14 days. */
  retentionPeriod?: cdk.Duration;
  /** Receives before a message moves to the DLQ. */
  maxReceiveCount: number;
  /** Both queues' message limit, in bytes (unset: SQS's default). */
  maxMessageSizeBytes?: number;
  /** The stack's TLS-only queue policy. */
  denyInsecureTransport: (queue: sqs.Queue) => void;
}

/** The queue and its DLQ, on *scope*: KMS, destroyed with the stack. */
export function kmsQueueWithDlq(scope: Construct, props: KmsQueueWithDlqProps): { queue: sqs.Queue; dlq: sqs.Queue } {
  const shared = {
    encryption: sqs.QueueEncryption.KMS,
    encryptionMasterKey: props.key,
    maxMessageSizeBytes: props.maxMessageSizeBytes,
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  };
  const dlq = new sqs.Queue(scope, props.ids.dlq, {
    ...shared, queueName: props.names.dlq, retentionPeriod: cdk.Duration.days(14),
  });
  const queue = new sqs.Queue(scope, props.ids.queue, {
    ...shared,
    queueName: props.names.queue,
    retentionPeriod: props.retentionPeriod,
    visibilityTimeout: props.visibilityTimeout,
    deadLetterQueue: { queue: dlq, maxReceiveCount: props.maxReceiveCount },
  });
  props.denyInsecureTransport(dlq);
  props.denyInsecureTransport(queue);
  return { queue, dlq };
}
