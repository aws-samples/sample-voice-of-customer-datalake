/**
 * The Silver rewrite queue, `voc-pii-silver-rewrite` (the 8.00.00 review's cdk-iam-06, decision #10; TENETS.md D5).
 *
 * A passed `pii_check` recheck that redacts more asks voc-retention to redact the Silver versions kept while the item
 * was marked (lambda/shared/pii_silver_rewrite.py). Until this queue the processor invoked voc-retention by name, and
 * IAM cannot hold an invoke's payload to one mode: the processor could start an erasure or the daily window too. Now
 * the processor holds `sqs:SendMessage` on this queue alone (processing-roles.ts `RequestPiiSilverRewrite`), the queue's
 * event source mapping delivers to voc-retention, and the worker runs nothing but the rewrite mode from a delivery
 * (lambda/jobs/retention/rewrite_queue.py: any other mode is refused, logged and counted).
 *
 * - CMK-encrypted (the stack's data key) and TLS-only, like every queue of the app; destroyed with the stack (a message
 *   names an item, its window and the changed fields, never a text).
 * - Its dead-letter queue takes a message after `MAX_RECEIVES` receives that raised (a try the rewrite cannot finish
 *   re-invokes the worker itself, silver_redaction.py, so only an error it does not catch comes back); alerting
 *   watches it (dlq-alarms.ts, slug `pii-silver-rewrite-dlq`), as it watches the other failure queues. Five, not three
 *   (REVIEW-3 cdk-iam-01): a delivery the worker's concurrency throttles counts as a receive too (the worker's erasures
 *   and daily window share it), and AWS's guidance for an SQS event source is five or more; a request is idempotent,
 *   and one that still lands there is sent back by a DLQ redrive (docs/deployment.md → the alarm's row).
 * - Visibility: 6 × the worker's 15-minute timeout (AWS's guidance for an SQS event source, as the briefing and memory
 *   queues): a delivery is never redelivered while its invocation runs.
 * - One message an invocation, at most `MAX_CONCURRENCY` at a time: a rewrite is rare (a pending check that passes and
 *   redacts more), and each calls Comprehend.
 * - The consume grant (Receive, Delete, GetQueueAttributes: what the mapping needs) is a statement of one of the
 *   worker's own managed policies (`host`: its inline policy is at its size margin, and with the engineering agents the
 *   role holds IAM's ten managed policies, retention-invoke.ts); the key's use is the role's grant on the tables' CMK,
 *   which encrypts the queue too. The mapping waits for that policy, so CloudFormation finds the grant when it creates
 *   the mapping.
 * No fixed cost: SQS and the mapping's polling are billed per request (tenet 7).
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import { Construct } from 'constructs';

import { RETENTION_TIMEOUT } from './retention-function';

export const PII_SILVER_REWRITE_QUEUE_BASE_NAME = 'voc-pii-silver-rewrite';
export const PII_SILVER_REWRITE_DLQ_BASE_NAME = 'voc-pii-silver-rewrite-dlq';
/** The dead-letter queue's slug in alerting's queue list (OPS_ALERTS_QUEUES) and on the logs page. */
export const PII_SILVER_REWRITE_DLQ_SLUG = 'pii-silver-rewrite-dlq';
/** The worker's timeouts in the queue's visibility (AWS's guidance for an SQS event source). */
const VISIBILITY_TIMEOUTS = 6;
const MAX_RECEIVES = 5;
const MAX_CONCURRENCY = 2;

/** A CMK-encrypted, TLS-only queue of the pair, destroyed with the stack. */
function queueOf(scope: Construct, id: string, key: kms.IKey, props: sqs.QueueProps): sqs.Queue {
  return new sqs.Queue(scope, id, {
    ...props, encryption: sqs.QueueEncryption.KMS, encryptionMasterKey: key, enforceSSL: true,
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  });
}

/** The queue and its dead-letter queue, under one construct `id` of `scope` (the header). */
export function createSilverRewriteQueue(scope: Construct, id: string, uniqueName: (baseName: string) => string,
  key: kms.IKey): sqs.Queue {
  const construct = new Construct(scope, id);
  const dlq = queueOf(construct, 'DLQ', key, {
    queueName: uniqueName(PII_SILVER_REWRITE_DLQ_BASE_NAME), retentionPeriod: cdk.Duration.days(14),
  });
  return queueOf(construct, 'Queue', key, {
    queueName: uniqueName(PII_SILVER_REWRITE_QUEUE_BASE_NAME),
    visibilityTimeout: cdk.Duration.seconds(RETENTION_TIMEOUT.toSeconds() * VISIBILITY_TIMEOUTS),
    deadLetterQueue: { queue: dlq, maxReceiveCount: MAX_RECEIVES },
  });
}

/** The processor's send, on the queue alone (no GetQueueUrl: it is told the URL). */
export function silverRewriteSendStatement(queue: sqs.IQueue): iam.PolicyStatement {
  return new iam.PolicyStatement({
    sid: 'RequestPiiSilverRewrite', actions: ['sqs:SendMessage'], resources: [queue.queueArn],
  });
}

/** voc-retention's mapping of the queue, its consume grant a statement of `host` (the header). */
export function consumeSilverRewrites(worker: Construct, fn: lambda.IFunction, queue: sqs.IQueue,
  host: iam.ManagedPolicy): lambda.EventSourceMapping {
  host.addStatements(new iam.PolicyStatement({
    sid: 'ConsumePiiSilverRewrites',
    actions: ['sqs:ReceiveMessage', 'sqs:DeleteMessage', 'sqs:GetQueueAttributes'],
    resources: [queue.queueArn],
  }));
  const mapping = new lambda.EventSourceMapping(worker, 'SilverRewriteSource', {
    target: fn, eventSourceArn: queue.queueArn, batchSize: 1, maxConcurrency: MAX_CONCURRENCY,
  });
  mapping.node.addDependency(host);
  return mapping;
}
