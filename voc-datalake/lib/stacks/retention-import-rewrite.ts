/**
 * voc-retention's rewrite role for a workspace's S3 import originals (8.00.00, G91; the owner's answer of 2026-12-28;
 * TENETS.md D5; docs/source-policies.md#whole-files).
 *
 * The worker's own role may not delete under `ws/{ws}/raw/s3_import/` (retention-worker.ts
 * `DenyWorkspaceImportOriginalDeletes`: one original holds many people's rows, and no other path of the worker may
 * remove one). An erasure by a value rewrites such a file without the erased records (lambda/jobs/retention/
 * file_rewrite.py) through this role alone: the Deny is narrowed to everyone but the rewrite path, at IAM, by giving
 * that path a principal of its own. Only the worker's role may assume it (its trust policy, and the worker's one
 * `sts:AssumeRole`, on this role alone, in its inline policy); its session reads the file (GetObject, which HeadObject
 * needs too), lists its versions (`s3:prefix` held to the place), puts the new version and its work copy beside it
 * (`If-None-Match`, the raw bucket's write-once rule, core-buckets.ts, binds these puts too) and deletes their old
 * versions, in one workspace id's import originals folder only (`ws/{one id}/raw/s3_import/`, never `ws/*`), with the
 * raw bucket key's Decrypt and GenerateDataKey. Nothing else: no table, no other prefix. IAM cannot hold the delete to
 * the files a run rewrites (any key of the folder matches): only the code does, after its tombstone. No fixed cost.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type { Construct } from 'constructs';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { WORKSPACE_RAW_LAYER_PREFIX } from './core-buckets';

/** One workspace id's S3 import originals (plugins/_shared/raw_original.py `S3_IMPORT_SOURCE`). */
export const WORKSPACE_IMPORT_ORIGINALS = `${WORKSPACE_RAW_LAYER_PREFIX}s3_import/`;
/** The worker's environment variable naming the role (LOCKSTEP: file_rewrite.py `REWRITE_ROLE_ENV`). */
export const REWRITE_ROLE_ENV = 'IMPORT_REWRITE_ROLE_ARN';

/** The rewrite role, assumable by `worker` alone, and the worker's grant to assume it (the module docstring). */
export function createImportRewriteRole(scope: Construct, worker: iam.Role, bucket: s3.IBucket,
  key: kms.IKey): iam.Role {
  const role = new iam.Role(scope, 'ImportRewriteRole', {
    description: 'The retention worker\'s rewrite of a workspace\'s S3 import original without an erased person\'s records',
    assumedBy: new iam.ArnPrincipal(worker.roleArn),
  });
  const objects = bucket.arnForObjects(`${WORKSPACE_IMPORT_ORIGINALS}*`);
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['s3:GetObject', 's3:PutObject', 's3:DeleteObjectVersion'],
    resources: [objects],
  }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['s3:ListBucketVersions'],
    resources: [bucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': `${WORKSPACE_IMPORT_ORIGINALS}*` } },
  }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['kms:Decrypt', 'kms:GenerateDataKey'],
    resources: [key.keyArn],
  }));
  // (No sid: the worker's inline policy's margin under CDK's split.)
  worker.addToPrincipalPolicy(new iam.PolicyStatement({ actions: ['sts:AssumeRole'], resources: [role.roleArn] }));
  acknowledgeNag(role, [{
    id: 'AwsSolutions-IAM5',
    reason: 'An erasure rewrites a workspace\'s S3 import original without the erased records: the import originals '
      + 'folder of one workspace id, never another prefix (the files a run reaches are picked by its code)',
    findings: [resourceFinding(objects)],
  }]);
  return role;
}
