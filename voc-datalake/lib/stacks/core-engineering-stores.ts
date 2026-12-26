/**
 * The engineering agents' two kept stores, taken back after the agents were off (8.00.00, docs/deployment.md
 * `engineeringAgents`, "Turning it on again").
 *
 * With `protectData` on, `-c engineeringAgents=false` leaves the `voc-engineering` table and the `voc-eng-workspace`
 * bucket in the account (kept: the runs' record, D1) and out of VocCoreStack. Turning the agents on again would create
 * them again under their fixed names, which CloudFormation refuses for a name the account already has. With
 * `-c engineeringKeptStores=true` VocCoreStack imports the two by their names instead (`Table.fromTableAttributes`,
 * `Bucket.fromBucketAttributes`, both on the stack's own key, the one they were made with), so the agents work on the
 * record they kept, and nothing is created or deleted. The flag stays on for every later deploy of that deployment
 * (off again, the stack would try to create the stores once more); without the engineering agents it does nothing.
 *
 * The bucket's policy is its own resource, which the stack dropped with the bucket: the import writes it again, TLS
 * only and create-only writes, the same two statements the bucket had (core-buckets.ts
 * `createEngineeringWorkspaceBucket`). Everything else of the two is theirs and was kept with them: the table's key,
 * point-in-time recovery and deletion protection, the bucket's encryption, versioning, access logging and lifecycle
 * rules.
 */
import * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import * as s3 from 'aws-cdk-lib/aws-s3';
import type { Construct } from 'constructs';

import { booleanContextFlag } from '../utils/context-flag';
import { engineeringWorkspaceCreateOnly } from './core-buckets';

/** `-c engineeringKeptStores`: import the kept engineering table and bucket rather than create them. */
export const KEPT_STORES_CONTEXT = 'engineeringKeptStores';

/** Whether this deployment takes its kept engineering stores back (`-c engineeringKeptStores`, off by default). */
export function engineeringKeptStores(scope: Construct): boolean {
  return booleanContextFlag(scope.node.tryGetContext(KEPT_STORES_CONTEXT), KEPT_STORES_CONTEXT, false,
    `Use -c ${KEPT_STORES_CONTEXT}=true (the kept voc-engineering table and voc-eng-workspace bucket) or false.`);
}

/** The kept `voc-engineering` table, by its name, on the stack's key. */
export function keptEngineeringTable(scope: Construct, tableName: string, kmsKey: kms.IKey): dynamodb.ITable {
  return dynamodb.Table.fromTableAttributes(scope, 'KeptEngineeringTable', { tableName, encryptionKey: kmsKey });
}

/** The kept `voc-eng-workspace` bucket, by its name, on the stack's key, with its policy written again. */
export function keptEngineeringWorkspaceBucket(scope: Construct, bucketName: string, kmsKey: kms.IKey): s3.IBucket {
  const bucket = s3.Bucket.fromBucketAttributes(scope, 'KeptEngineeringWorkspaceBucket', {
    bucketName, encryptionKey: kmsKey,
  });
  const policy = new s3.BucketPolicy(scope, 'KeptEngineeringWorkspaceBucketPolicy', { bucket });
  // TLS only, as `enforceSSL` writes it on a bucket the stack makes.
  policy.document.addStatements(new iam.PolicyStatement({
    effect: iam.Effect.DENY,
    principals: [new iam.AnyPrincipal()],
    actions: ['s3:*'],
    resources: [bucket.bucketArn, bucket.arnForObjects('*')],
    conditions: { Bool: { 'aws:SecureTransport': 'false' } },
  }), engineeringWorkspaceCreateOnly(bucket));
  return bucket;
}
