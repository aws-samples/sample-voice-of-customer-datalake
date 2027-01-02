/**
 * VocIngestionStack's processing queue, which every ingestor sends to, and its dead-letter queue: moved here from
 * ingestion-stack.ts in 7.624.00 (that file is at its 400-line cap), unchanged but for their message limit, and built
 * by kms-queue-with-dlq.ts, as the email inbox's are.
 *
 * Resources are created on the stack itself (logical ids `ProcessingQueue*`, `ProcessingDLQ*`), encrypted with the
 * stack's key, TLS-only through the stack's `denyInsecureTransport` (a policy of its own on each queue).
 */
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as sqs from 'aws-cdk-lib/aws-sqs';
import type { Construct } from 'constructs';
import { kmsQueueWithDlq } from './kms-queue-with-dlq';
import { PROCESSING_QUEUE_VISIBILITY_TIMEOUT } from './processor-timing';

/**
 * Both queues' message limit, in bytes: 1 MiB, SQS's default for a queue created today. A queue created before SQS
 * raised its limit may still be at 256 KiB, so this sets 1 MiB on every deployment's queue and DLQ: a raise, never a
 * cut, so no message the queues took before is refused. It is set here so it cannot drift from the ingestors'
 * `MAX_MESSAGE_BYTES` (plugins/_shared/sqs_utils.py, pinned equal by plugins/_shared/test/test_sqs_queue_limit.py),
 * which sets aside a longer message before it is sent. A message between 256 KiB and 1 MiB, refused at the send before,
 * now reaches the processor, which stores the widest review whole; an item it would build past DynamoDB's 400 KB (a
 * failed translation stores the text twice; metadata keys and form answers have no count cap) fails its record to the
 * DLQ, with its alarm (lambda/processor/test/test_large_message.py).
 */
export const PROCESSING_QUEUE_MAX_MESSAGE_BYTES = 1_048_576;

/** The deliveries of a processing message before the DLQ. On the last one an enrichment outage stores the item
 * pending instead of raising (lambda/shared/enrichment_pending.py; the processor's `MAX_RECEIVE_COUNT`). */
export const PROCESSING_QUEUE_MAX_RECEIVE_COUNT = 3;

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
  return kmsQueueWithDlq(scope, {
    ids: { queue: 'ProcessingQueue', dlq: 'ProcessingDLQ' },
    names: { queue: props.queueName, dlq: props.dlqName },
    key: props.key,
    // 6 x the processor timeout + its batching window (AWS Lambda SQS guidance, processor-timing.ts).
    visibilityTimeout: PROCESSING_QUEUE_VISIBILITY_TIMEOUT,
    maxReceiveCount: PROCESSING_QUEUE_MAX_RECEIVE_COUNT,
    // (on the DLQ too: a message the processing queue took must fit there when it is redriven)
    maxMessageSizeBytes: PROCESSING_QUEUE_MAX_MESSAGE_BYTES,
    denyInsecureTransport: props.denyInsecureTransport,
  });
}
