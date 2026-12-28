/**
 * (8.00.00) voc-retention's object writes, in a second INLINE policy of its role (`<role>ObjectWritesPolicy`): every S3
 * delete, version delete, abort and put the worker holds (the raw archive's and Silver's deletes, the whole files'
 * rewrites and the redacted Silver versions, the quarantine's, the voice scratch's, the email originals', the
 * engineering runs' objects', a workspace export's open uploads).
 *
 * Why a second inline policy: the role keeps every delete and put in its own inline policies, never a managed one
 * (processing-stack-retention.test.ts), and its default policy, with every table delete and audit put beside these,
 * passed CDK's estimate (10,000 characters, an unresolved ARN counted as 150), so CDK split its last statements off
 * into an overflow managed policy of its own choosing. IAM's quota is on the role's inline policies together (10,240
 * characters once the ARNs resolve, held by processing-stack-retention.test.ts with this policy counted), and CDK
 * splits a role's default policy only: this policy keeps the writes on the role itself, in an order and a place of the
 * code's choosing. A child of the role, so the role's cdk-nag acknowledgements reach it as they reach its default
 * policy.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as s3 from 'aws-cdk-lib/aws-s3';

/** The policy's construct id, under the role. */
const OBJECT_WRITES_POLICY_ID = 'ObjectWritesPolicy';

/** `role`'s object-writes inline policy, made on first use (the module comment). */
function objectWritesOf(role: iam.Role): iam.Policy {
  const found = role.node.tryFindChild(OBJECT_WRITES_POLICY_ID);
  if (found instanceof iam.Policy) return found;
  return new iam.Policy(role, OBJECT_WRITES_POLICY_ID, { roles: [role] });
}

/** Grant `statement`, an object write of `role`'s, in its object-writes policy. */
export function grantObjectWrite(role: iam.Role, statement: iam.PolicyStatement): void {
  objectWritesOf(role).addStatements(statement);
}

/** The places of the worker's own archive writes (retention-worker.ts). */
interface ArchivePlaces {
  /** Every prefix whose objects and versions an erasure or a retention window deletes (`DELETE_PREFIXES`). */
  readonly deletePrefixes: readonly string[];
  /** A workspace's exports (`ws/{one id}/exports/`). */
  readonly exportsPrefix: string;
  /** The Silver history's objects, the deployment's and one workspace id's. */
  readonly silverObjects: readonly string[];
}

/**
 * The worker's own archive writes, beside its helpers' (retention-quarantine.ts, retention-voice-scratch.ts, …):
 *  - the raw archive's and Silver's object and version deletes (`DeleteRawArchiveObjects`);
 *  - a workspace export's open upload aborted (`AbortWorkspaceExportUploads`): an export is a derived copy (TENETS.md
 *    D5), so an erasure that reaches the workspace aborts it too (lambda/jobs/retention/exports.py), listed under its
 *    exports and aborted there only;
 *  - (8.00.00, the owner's decision of 2026-12-27) a passed pii_check recheck's window: each Silver version another
 *    change kept while the item was marked is written again, redacted, as a NEW object beside it (If-None-Match: the
 *    bucket policy's write-once rule binds it), then its old versions go with the deletes
 *    (lambda/jobs/retention/silver_redaction.py; its reads are `ReadSilverHistory`): a put on the Silver prefixes alone
 *    (`RedactSilverVersions`).
 */
export function grantArchiveWrites(role: iam.Role, bucket: s3.IBucket, places: ArchivePlaces): void {
  grantObjectWrite(role, new iam.PolicyStatement({
    sid: 'DeleteRawArchiveObjects',
    actions: ['s3:DeleteObject', 's3:DeleteObjectVersion'],
    resources: places.deletePrefixes.map((prefix) => bucket.arnForObjects(`${prefix}*`)),
  }));
  grantObjectWrite(role, new iam.PolicyStatement({
    sid: 'AbortWorkspaceExportUploads',
    actions: ['s3:AbortMultipartUpload'],
    resources: [bucket.arnForObjects(`${places.exportsPrefix}*`)],
  }));
  grantObjectWrite(role, new iam.PolicyStatement({
    sid: 'RedactSilverVersions', actions: ['s3:PutObject'], resources: [...places.silverObjects],
  }));
}
