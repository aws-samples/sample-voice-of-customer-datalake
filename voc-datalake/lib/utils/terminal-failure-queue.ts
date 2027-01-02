/**
 * A terminal failure record (#253): a queue an on-failure destination writes to and nothing consumes, hence no DLQ of
 * its own. CMK-encrypted like every other queue in the app, TLS-only, 14 days (SQS's ceiling) to inspect and re-drive
 * by hand. The API async invocations' (dlq-alarms.ts `createApiAsyncFailureQueue`) and the DynamoDB streams'
 * (stream-source.ts `streamFailureQueue`).
 */
import * as cdk from 'aws-cdk-lib';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as sqs from 'aws-cdk-lib/aws-sqs';
import type { Construct } from 'constructs';

import { acknowledgeNagOnResource } from './nag-ack';

/** The queue, as construct `id` under `scope`; `destinationOf` names what writes to it, in the SQS3 acknowledgement
 *  ("a Lambda async", "a DynamoDB stream event source"). */
export function terminalFailureQueue(scope: Construct, id: string, queueName: string, key: kms.IKey,
  destinationOf: string): sqs.Queue {
  const queue = new sqs.Queue(scope, id, {
    queueName,
    encryption: sqs.QueueEncryption.KMS,
    encryptionMasterKey: key,
    retentionPeriod: cdk.Duration.days(14),
    enforceSSL: true,
    removalPolicy: cdk.RemovalPolicy.DESTROY,
  });
  acknowledgeNagOnResource(queue, [{
    id: 'AwsSolutions-SQS3',
    reason: `This queue IS the terminal failure record (${destinationOf} on-failure destination); nothing consumes it, so it has no DLQ of its own`,
  }]);
  return queue;
}
