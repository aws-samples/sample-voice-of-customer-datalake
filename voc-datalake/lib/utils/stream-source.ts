/**
 * A DynamoDB stream's consumer that loses nothing in silence (#253): the feedback aggregator's and, with
 * `-c enableProjectsTtl=true`, voc-projects' TTL audit (lib/stacks/projects-ttl-audit.ts, 8.00.00).
 *
 * Records the stream source gives up on (after `retryAttempts`) are otherwise DROPPED. The on-failure destination
 * keeps a pointer to each discarded shard range (shard id + sequence numbers, not the record bodies), so the gap is
 * visible and can be replayed from the stream within its 24 h retention. CMK-encrypted, TLS-only, 14 days like the
 * app's other terminal-failure queues; nothing consumes it, hence no DLQ of its own.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as lambdaEventSources from 'aws-cdk-lib/aws-lambda-event-sources';
import type * as sqs from 'aws-cdk-lib/aws-sqs';
import type { Construct } from 'constructs';

import { terminalFailureQueue } from './terminal-failure-queue';

/** The shard ranges a stream's event source gives up on (the module's doc), as construct `id` under `scope`. */
export function streamFailureQueue(scope: Construct, id: string, queueName: string, kmsKey: kms.IKey): sqs.Queue {
  return terminalFailureQueue(scope, id, queueName, kmsKey, 'a DynamoDB stream event source');
}

/**
 * The event source of `table`'s stream: batches of up to 100 within 30 s, from the oldest record kept, retried 3
 * times with partial responses, then the range to `failures`; `filters` (none by default) drop records before an
 * invocation. A FUNCTION error (timeout, crash, or Powertools raising because every record failed) has no partial
 * response to checkpoint on, so without bisection one poison record retries, and finally discards, its whole batch
 * of up to 100 valid records. Bisecting halves the batch on each error until the poison record is isolated; only its
 * range reaches the failure queue. Partial responses still checkpoint as before (#253).
 */
export function retriedStreamSource(table: dynamodb.ITable, failures: sqs.IQueue,
  filters?: Array<Record<string, unknown>>): lambdaEventSources.DynamoEventSource {
  return new lambdaEventSources.DynamoEventSource(table, {
    startingPosition: lambda.StartingPosition.TRIM_HORIZON,
    batchSize: 100,
    maxBatchingWindow: cdk.Duration.seconds(30),
    retryAttempts: 3,
    reportBatchItemFailures: true,
    bisectBatchOnError: true,
    onFailure: new lambdaEventSources.SqsDlq(failures),
    ...(filters === undefined ? {} : { filters }),
  });
}
