/**
 * voc-retention's grants for an erasure by email's deletion of the engineering runs' objects (7.582.00, the owner's
 * "Build it first"; TENETS.md D5; lambda/jobs/retention/engineering_objects.py), with -c engineeringAgents=true only:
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

/** The prefixes of one engineering scope the erasure lists and deletes in (engineering_objects.py `run_prefix`,
 *  `reports_prefix`; a child's seeds are under its own run prefix). */
export function engineeringObjectPrefixes(scope: string): string[] {
  return [`ws/${scope}/runs/*`, `ws/${scope}/reports/*`];
}

/** The worker's variable naming the bucket (engineering_objects.py `BUCKET_ENV`), with it only. */
export function engineeringObjectEnvironment(bucket: s3.IBucket | undefined): Record<string, string> {
  return bucket ? { ENGINEERING_WORKSPACE_BUCKET: bucket.bucketName } : {};
}

/**
 * The deletion's two statements on voc-eng-workspace, with the bucket only (none without the engineering agents), for
 * each literal scope of `scopes` (lib/utils/migration-default.ts `erasureScopesOf`: `default`, and the default
 * workspace's id only as -c migrationDefault or -c engineeringWorkspace names it; never an any-id pattern, tenet 6):
 * ListBucketVersions only with a `prefix` under those, in `reads` (the worker's listings policy, a read), and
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
      + 'agents, commits and attempts) are known only from the listing: each literal scope\'s runs and reports prefixes '
      + 'only, never an any-id pattern, and no Put or Get',
    findings: prefixes.map((prefix) => resourceFinding(bucket.arnForObjects(prefix))),
  }]);
}

/** What voc-retention reaches of the engineering agents (retention-worker.ts `RetentionWorkerProps.engineering`): with
 *  -c engineeringAgents=true and the table only, the bucket too when the core stack made it (7.582.00). */
export function retentionEngineeringOf(scope: Construct, props: {
  engineeringTable?: dynamodb.ITable; agentsTable: dynamodb.ITable; engineeringWorkspaceBucket?: s3.IBucket;
}): { engineeringTable: dynamodb.ITable; agentsTable: dynamodb.ITable; workspaceBucket?: s3.IBucket } | undefined {
  if (!engineeringAgentsEnabled(scope) || !props.engineeringTable) return undefined;
  return { engineeringTable: props.engineeringTable, agentsTable: props.agentsTable,
    workspaceBucket: props.engineeringWorkspaceBucket };
}
