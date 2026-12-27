/**
 * voc-retention's asynchronous invocations (an erasure's start, every hand-over, the daily window): how old an event
 * may run, and what is left when one fails (8.01.00, G80 and G119; TENETS.md D5).
 *
 * **Their age (G80).** An event older than `RETENTION_MAX_EVENT_AGE_MINUTES` is dropped, never run late: the export
 * worker's figure and reason (workspace-export-worker.ts `WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES`): 40 minutes of
 * throttling retries plus the 15-minute timeout stay inside the erasure locks' hour (`STALE_AFTER`,
 * lambda/shared/source_erasure.py), so a late hand-over never runs beside a job that took a lock this one let go
 * stale. Every hand-over moves the job row (lambda/jobs/retention/handler.py `_hand_over`); one that still finds it an
 * hour old runs nothing and ends the job failed (`JobStalled`), and the settings API shows a job that stopped moving
 * as failed (lambda/shared/erasure_jobs.py `job_stalled`). No retry: a hidden re-drive would race the job row's
 * checkpoint; the job and audit rows record failures, and the next daily tick catches up.
 *
 * **Their failure record (G119).** An SQS queue, `voc-retention-failures`, the on-failure destination. An invocation
 * that times out, runs out of memory or is killed prints nothing of its own (the worker's `RetentionRunFailed` line
 * never runs), and an event Lambda drops never runs at all: either leaves a record here, and alerting watches the queue
 * (dlq-alarms.ts `watchedQueues`, slug `retention-failures`) beside the worker's own Lambda `Errors` and
 * `AsyncEventsDropped` (lambda/shared/ops_alerts.py `_retention_alarm`). The record holds the failed event, and an
 * erasure's event carries the erased value (it travels only in the invoke payload, never stored), so the queue keeps a
 * record ONE HOUR (`RETENTION_FAILURE_RECORD_HOURS`): enough for the 5-minute alarm to fire and for an admin to see the
 * count, never a lasting copy of the value; and its bodies are never shown: `GET /logs/system/queues` counts them only
 * (lambda/shared/system_queues.py; dlq-alarms.ts `COUNTED_ONLY_QUEUE_SLUGS`), and the logs API may not receive from it
 * (api-logs-diagnostics.ts). What failed is read from the job and audit rows and the worker's logs. CMK-encrypted like
 * every queue of the app, TLS only, no consumer, no fixed cost. Its send is in a managed policy of the role's own,
 * `RetentionUpkeepPolicy` (the inline policy is at its size margin, the others near their quota); the key's use is
 * the role's grant on the tables' CMK, which encrypts the queue too.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import type { Construct } from 'constructs';

import { acknowledgeNagOnResource } from '../utils/nag-ack';

/** An invoke older than this is dropped, never run late (the header). */
export const RETENTION_MAX_EVENT_AGE_MINUTES = 40;
export const RETENTION_FAILURES_QUEUE_BASE_NAME = 'voc-retention-failures';
/** The failure queue's slug in alerting's queue list (OPS_ALERTS_QUEUES) and on the logs page. */
export const RETENTION_FAILURES_SLUG = 'retention-failures';
/** How long a failure record stays (the header: an erasure's record holds the erased value). */
export const RETENTION_FAILURE_RECORD_HOURS = 1;

/** The failure queue and the managed policy that holds the worker's send to it. */
export interface RetentionFailureRecord {
  queue: sqs.Queue;
  policy: iam.ManagedPolicy;
}

/** The failure queue (its logical id `<worker>Failures…`) and the role's send, on that queue alone. Not
 *  destinations.SqsDestination, whose grant adds every key action. */
export function createRetentionFailureRecord(worker: Construct, role: iam.IRole,
  uniqueName: (baseName: string) => string, key: kms.IKey): RetentionFailureRecord {
  const queue = new sqs.Queue(worker, 'Failures', {
    queueName: uniqueName(RETENTION_FAILURES_QUEUE_BASE_NAME),
    encryption: sqs.QueueEncryption.KMS,
    encryptionMasterKey: key,
    retentionPeriod: cdk.Duration.hours(RETENTION_FAILURE_RECORD_HOURS),
    enforceSSL: true,
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  });
  acknowledgeNagOnResource(queue, [{
    id: 'AwsSolutions-SQS3',
    reason: 'This queue IS the retention worker\'s terminal failure record (its async on-failure destination); '
      + 'nothing consumes it, so it has no DLQ of its own',
  }]);
  const policy = new iam.ManagedPolicy(worker, 'RetentionUpkeepPolicy', {
    description: 'The retention worker\'s own upkeep: the send of its failure record',
    roles: [role],
    statements: [new iam.PolicyStatement({
      sid: 'RetentionFailureRecords', actions: ['sqs:SendMessage'], resources: [queue.queueArn],
    })],
  });
  return { queue, policy };
}

/** The worker's async invoke settings: no retry, the age above, the failure record as its on-failure destination,
 *  bound by ARN as engineering-runtime.ts binds its own. */
export function retentionInvokeSettings(record: RetentionFailureRecord): Pick<lambda.FunctionProps,
  'retryAttempts' | 'maxEventAge' | 'onFailure'> {
  return {
    retryAttempts: 0,
    maxEventAge: cdk.Duration.minutes(RETENTION_MAX_EVENT_AGE_MINUTES),
    onFailure: { bind: () => ({ destination: record.queue.queueArn }) },
  };
}
