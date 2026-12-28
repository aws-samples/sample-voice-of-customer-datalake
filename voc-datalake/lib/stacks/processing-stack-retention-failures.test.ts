/**
 * voc-retention's async invoke settings (8.00.00, G80 and G119; retention-invoke.ts): no event older than 40 minutes
 * is run (the export worker's figure and reason: with the 15-minute timeout a chain stays inside the erasure locks'
 * hour, STALE_AFTER in lambda/shared/source_erasure.py), no hidden retry, and an invocation that died or an event
 * dropped leaves a record in `voc-retention-failures`: CMK-encrypted, TLS only, kept one hour (an erasure's record holds
 * the erased value), its send in the role's migration policy (no new managed policy: the role holds IAM's ten with the
 * engineering agents, retention-layout-backfills.test.ts counts them), the only SQS action the role holds. Its own file,
 * so the other retention tests' registered digests stay.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import {
  RETENTION_FAILURES_QUEUE_BASE_NAME, RETENTION_FAILURE_RECORD_HOURS, RETENTION_MAX_EVENT_AGE_MINUTES,
} from './retention-invoke';
import { WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES } from './workspace-export-worker';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { IamPolicySchema, isAttachedToRole, statementActions } from '../test-support/iam-statements';
import { findWorkerFunction, workerSettings } from '../test-support/worker-function';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { itemAt } from '../test-support/guards';

let template: Template;
beforeAll(() => { template = synthProcessingTemplate({ withIndexes: true }); }, SYNTH_TIMEOUT_MS);

const QueueSchema = z.object({ Properties: z.object({
  QueueName: z.unknown(), KmsMasterKeyId: z.unknown(), MessageRetentionPeriod: z.number(),
}) });
const InvokeConfigSchema = z.object({ Properties: z.object({
  FunctionName: z.object({ Ref: z.string() }),
  DestinationConfig: z.object({ OnFailure: z.object({ Destination: z.unknown() }) }).optional(),
}) });

/** The one queue whose logical id starts with the worker's `Failures` construct. */
function failureQueue(): [string, z.infer<typeof QueueSchema>] {
  const found = Object.entries(template.findResources('AWS::SQS::Queue'))
    .filter(([id]) => id.startsWith('RetentionWorkerFailures'));
  expect(found).toHaveLength(1);
  const [id, resource] = itemAt(found, 0);
  return [id, QueueSchema.parse(resource)];
}

describe('voc-retention\'s invoke settings', () => {
  it('drops an event older than 40 minutes and never retries one (G80)', () => {
    const { sizing, invokeConfigs } = workerSettings(template, 'RetentionWorkerRetention');
    const [, timeoutSeconds] = sizing;
    expect(timeoutSeconds).toBe(900);
    expect(invokeConfigs).toStrictEqual([[0, RETENTION_MAX_EVENT_AGE_MINUTES * 60]]);
    // 40 minutes of throttling retries plus the 15-minute timeout stay inside the locks' hour, as the export's do.
    expect([RETENTION_MAX_EVENT_AGE_MINUTES, WORKSPACE_EXPORT_MAX_EVENT_AGE_MINUTES]).toStrictEqual([40, 40]);
    expect(RETENTION_MAX_EVENT_AGE_MINUTES * 60 + timeoutSeconds).toBeLessThan(60 * 60);
  });

  it('keeps a failure record one hour, encrypted with the CMK (G119)', () => {
    const [, queue] = failureQueue();
    expect(JSON.stringify(queue.Properties.QueueName)).toContain(RETENTION_FAILURES_QUEUE_BASE_NAME);
    expect({ retentionSeconds: queue.Properties.MessageRetentionPeriod, hours: RETENTION_FAILURE_RECORD_HOURS })
      .toStrictEqual({ retentionSeconds: 3600, hours: 1 });
    expect(queue.Properties.KmsMasterKeyId).toBeDefined();
  });

  it('takes a failure record behind TLS only (G119)', () => {
    const [id] = failureQueue();
    const policies = JSON.stringify(template.findResources('AWS::SQS::QueuePolicy'));
    expect(policies).toContain(`"Ref":"${id}"`);
    expect(policies).toContain('"aws:SecureTransport":"false"');
  });

  it('names that queue its on-failure destination, by ARN (G119)', () => {
    const [queueId] = failureQueue();
    const functionId = Object.keys(template.findResources('AWS::Lambda::Function'))
      .filter((logicalId) => logicalId.startsWith('RetentionWorkerRetention'));
    const destinations = Object.values(template.findResources('AWS::Lambda::EventInvokeConfig'))
      .map((resource) => InvokeConfigSchema.parse(resource).Properties)
      .filter((config) => config.FunctionName.Ref === itemAt(functionId, 0))
      .map((config) => config.DestinationConfig?.OnFailure.Destination);
    expect(destinations).toStrictEqual([{ 'Fn::GetAtt': [queueId, 'Arn'] }]);
  });

  it('sends to it from the role\'s migration policy (no new managed policy: IAM\'s ten per role), its only SQS action anywhere but G101\'s re-embedding (G119)', () => {
    const [queueId] = failureQueue();
    const role = findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0];
    const statements = [...Object.entries(template.findResources('AWS::IAM::Policy')),
      ...Object.entries(template.findResources('AWS::IAM::ManagedPolicy'))]
      .map(([logicalId, resource]) => ({ logicalId, policy: IamPolicySchema.parse(resource).Properties }))
      .filter(({ policy }) => isAttachedToRole(policy, role))
      .flatMap(({ logicalId, policy }) => policy.PolicyDocument.Statement.map((statement) => ({ logicalId, statement })))
      .filter(({ statement }) => statementActions(statement).some((action) => action.startsWith('sqs:')));
    // (8.00.00, G101) and a redacted memory's re-embedding on the memory-extract queue, the role's own policy
    // (processing-stack-retention.test.ts holds it).
    expect(statements.filter(({ statement }) => !JSON.stringify(statement.Resource).includes('MemoryExtractQueue'))
      .map(({ logicalId, statement }) => [logicalId.startsWith('RetentionWorkerRetentionMigrationPolicy'),
        statementActions(statement), statement.Resource])).toStrictEqual([
      [true, ['sqs:SendMessage'], { 'Fn::GetAtt': [queueId, 'Arn'] }]]);
  });
});
