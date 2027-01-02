/**
 * voc-retention's Lambda function itself (split from retention-worker.ts, whose `createRetentionWorker` builds its role
 * and policies and calls this): its runtime, its invocation settings, its environment (every table and bucket the
 * erasure reaches, by name) and its log group. The grants stay in retention-worker.ts and its modules.
 */
import * as cdk from 'aws-cdk-lib';
import type * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as logs from 'aws-cdk-lib/aws-logs';
import type { Construct } from 'constructs';

import { RETENTION_FUNCTION_BASE_NAME } from '../utils/function-names';
import { LOG_RETENTION } from '../utils/log-retention';
import { migrationDefaultEnvironment } from '../utils/migration-default';
import { RETENTION_HANDLER } from './retention-bundle';
import { engineeringObjectEnvironment } from './retention-engineering-objects';
import { createRetentionFailureRecord, retentionInvokeSettings } from './retention-invoke';
import { voiceScratchErasureEnvironment } from './retention-voice-scratch';
import type { RetentionWorkerProps } from './retention-worker';

/** The worker's timeout, Lambda's 15-minute cap (its hand-over runs before it; the rewrite queue's visibility derives
 *  from it, retention-rewrite-queue.ts). */
export const RETENTION_TIMEOUT = cdk.Duration.minutes(15);

/** What `createRetentionWorker` made before the function: its names, role, code and the policies it reads. */
export interface RetentionFunctionParts {
  functionName: string;
  /** The users API, by name: the erased person's accounts (lambda/jobs/retention/accounts.py). */
  usersFunctionName: string;
  role: iam.IRole;
  /** The migration policy, which also takes the failure record's send (retention-invoke.ts). */
  migration: iam.ManagedPolicy;
  code: lambda.Code;
  /** (8.00.00, G66) The email inbox's originals, with the email inbox only (retention-email-copies.ts). */
  emailCopiesEnvironment: Record<string, string>;
  /** (8.00.00, M3b) The Silver pass's entity pass and primary language (retention-silver-pii.ts). */
  silverPiiEnvironment: Record<string, string>;
}

export function createRetentionFunction(worker: Construct, props: RetentionWorkerProps,
  parts: RetentionFunctionParts): lambda.Function {
  const {
    functionName, usersFunctionName, role, migration, code, emailCopiesEnvironment, silverPiiEnvironment,
  } = parts;
  return new lambda.Function(worker, 'Retention', {
    functionName,
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: RETENTION_HANDLER,
    code,
    role,
    timeout: RETENTION_TIMEOUT,
    memorySize: 512,
    // No hidden re-drive, no event older than 40 minutes, a failure record of an invocation that died or an event
    // dropped late, its send in the migration policy (8.00.00, G80, G119: retention-invoke.ts).
    ...retentionInvokeSettings(createRetentionFailureRecord(worker, migration, props.uniqueName, props.kmsKey)),
    environment: {
      FEEDBACK_TABLE: props.feedbackTable.tableName,
      AGGREGATES_TABLE: props.aggregatesTable.tableName,
      // (8.00.00, W7b) the person's own conversations and personal memories (person_own_data.py)
      CONVERSATIONS_TABLE: props.conversationsTable.tableName, MEMORY_TABLE: props.memoryTable.tableName,
      // (8.00.00, G75) the persona jobs' results the lineage passes rewrite (lineage_jobs.py)
      JOBS_TABLE: props.jobsTable.tableName,
      RAW_DATA_BUCKET: props.rawDataBucket.bucketName,
      RADAR_TABLE: props.radarTable.tableName,
      PROJECTS_TABLE: props.projectsTable.tableName,
      FEATURE_REQUESTS_TABLE: props.featureRequestsTable.tableName,
      WORKSPACES_TABLE: props.workspacesTable.tableName,
      PARTICIPANTS_TABLE: props.participantsTable.tableName,
      // 7.170.00: in every build (the prioritization ballots' person; before it, with the engineering agents only).
      USER_POOL_ID: props.userPool.userPoolId,
      // VBF-2 part b: in every build (the engineering phases still need ENGINEERING_TABLE too).
      AGENTS_TABLE: props.agentsTable.tableName,
      // The email inbox's sender rows an erasure by email deletes (lambda/jobs/retention/email_senders.py).
      EMAIL_SENDERS_TABLE: props.watermarksTable.tableName,
      ...emailCopiesEnvironment,   // (8.00.00, G66) the inbox's originals, with the email inbox only
      ...(props.engineering ? { ENGINEERING_TABLE: props.engineering.engineeringTable.tableName } : {}),
      // (7.582.00) its runs' objects; (8.00.00, G124) the transcripts' lifetime (-c engineeringTranscriptDays)
      ...engineeringObjectEnvironment(props.engineering?.workspaceBucket, worker),
      ...voiceScratchErasureEnvironment(worker),   // (12-13) the voice sessions' scratch, with the voice personas
      ...migrationDefaultEnvironment(worker, props.engineering !== undefined),
      // (8.00.00, G120 and G79) the users API, by name: the erased person's accounts (accounts.py)
      USERS_FUNCTION: usersFunctionName,
      ...silverPiiEnvironment,   // (8.00.00, M3b) the Silver pass's entity pass and primary language
      // No RETENTION_FUNCTION: the worker re-invokes itself via context.function_name.
      POWERTOOLS_SERVICE_NAME: RETENTION_FUNCTION_BASE_NAME,
      LOG_LEVEL: 'INFO',
    },
    layers: [props.layer],
    logGroup: new logs.LogGroup(worker, 'RetentionLogs', {
      logGroupName: `/aws/lambda/${functionName}`,
      retention: LOG_RETENTION,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
    }),
  });
}
