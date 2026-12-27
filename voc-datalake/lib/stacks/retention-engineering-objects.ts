/**
 * voc-retention's grants for an erasure by email's deletion of the engineering runs' objects (7.582.00, the owner's
 * "Build it first"; TENETS.md D5; lambda/jobs/retention/engineering_objects.py), with the engineering agents only:
 * every version of a reached run's objects in voc-eng-workspace (its run prefix but its manifest, its reports, its
 * ended children's seeds) is deleted before its values are cleared.
 * Granted by retention-worker.ts `createRetentionWorker` (`grantEngineeringObjects`: the listing in its listings
 * policy, the delete in the role's own), each prefix held to the Python's by
 * lambda/jobs/retention/test/test_engineering_objects_erasure.py.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type { Construct } from 'constructs';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { engineeringAgentsEnabled } from './engineering-broker';
import { engineeringTranscriptEnvironment } from './retention-engineering-transcripts';

/** (8.01.00, G124) The transcripts' daily expiry, wired by retention-worker.ts with the bucket only. */
export { scheduleEngineeringTranscripts } from './retention-engineering-transcripts';

/** The prefixes of one engineering scope the erasure lists and deletes in (engineering_objects.py `run_prefix`,
 *  `reports_prefix`; a child's seeds are under its own run prefix). */
export function engineeringObjectPrefixes(scope: string): string[] {
  return [`ws/${scope}/runs/*`, `ws/${scope}/reports/*`];
}

/** The worker's variable naming the bucket (engineering_objects.py `BUCKET_ENV`), with it only, and (8.01.00, G124)
 *  given the construct the context is read from, the transcripts' lifetime beside it
 *  (retention-engineering-transcripts.ts). */
export function engineeringObjectEnvironment(bucket: s3.IBucket | undefined,
  scope?: Construct): Record<string, string> {
  if (!bucket) return {};
  return { ENGINEERING_WORKSPACE_BUCKET: bucket.bucketName,
    ...(scope ? engineeringTranscriptEnvironment(scope, bucket) : {}) };
}

/**
 * The deletion's two statements on voc-eng-workspace, with the bucket only (none without the engineering agents), for
 * each scope of `scopes` (lib/utils/migration-default.ts `erasureScopesOf`: `default`, and since 8.00.00 per workspace
 * any one workspace id, `WORKSPACE_ID_PATTERN`, exactly one id's 26 characters, never a bare `*`, which would cross
 * `/`): ListBucketVersions only with a `prefix` under those, in `reads` (the worker's listings policy, a read), and
 * DeleteObjectVersion of objects there, in `role`'s own inline policy, as every other delete of the worker's (the
 * managed policies only read and update). No Put (the bucket is create-only), no Get, no other prefix.
 */
export function grantEngineeringObjects(role: iam.Role, reads: iam.ManagedPolicy, bucket: s3.IBucket | undefined,
  scopes: string[]): void {
  if (!bucket) return;
  const prefixes = scopes.flatMap(engineeringObjectPrefixes);
  reads.addStatements(new iam.PolicyStatement({
    sid: 'ListEngineeringRunObjectVersions',
    actions: ['s3:ListBucketVersions'],
    resources: [bucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': prefixes } },
  }));
  // (No sid: the role's inline policy keeps its margin under CDK's split.)
  role.addToPolicy(new iam.PolicyStatement({
    actions: ['s3:DeleteObjectVersion'],
    resources: prefixes.map((prefix) => bucket.arnForObjects(prefix)),
  }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'An erasure by email deletes every version of a reached engineering run\'s objects, whose keys (the run, its '
      + 'agents, commits and attempts) are known only from the listing: the runs and reports prefixes of `default` and '
      + 'of any one workspace id (26 characters, never a bare *: every workspace\'s engineering data is the erasure\'s), '
      + 'and no Put or Get',
    findings: prefixes.map((prefix) => resourceFinding(bucket.arnForObjects(prefix))),
  }]);
}

/** What voc-retention reaches of the engineering agents (retention-worker.ts `RetentionWorkerProps.engineering`): with
 *  the engineering agents and the table only, the bucket too when the core stack made it (7.582.00). */
export function retentionEngineeringOf(scope: Construct, props: {
  engineeringTable?: dynamodb.ITable; agentsTable: dynamodb.ITable; engineeringWorkspaceBucket?: s3.IBucket;
}): { engineeringTable: dynamodb.ITable; agentsTable: dynamodb.ITable; workspaceBucket?: s3.IBucket } | undefined {
  if (!engineeringAgentsEnabled(scope) || !props.engineeringTable) return undefined;
  return { engineeringTable: props.engineeringTable, agentsTable: props.agentsTable,
    workspaceBucket: props.engineeringWorkspaceBucket };
}
