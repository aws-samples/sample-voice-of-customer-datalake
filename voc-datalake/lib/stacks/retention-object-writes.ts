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

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';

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

/** A family of objects the worker lists, reads and deletes in a few places (retention-quarantine.ts, …). */
interface PlacesErasure {
  /** The prefixes, the deployment's and one workspace id's (never `ws/*`). */
  readonly places: readonly string[];
  /** The listing's sid and actions, held by `s3:prefix` to the places. */
  readonly listSid: string;
  readonly listActions: readonly string[];
  /** The read's sid and actions, on `<place>*<readSuffix>` (the suffix `''`: every object of the place). */
  readonly readSid: string;
  readonly readActions: readonly string[];
  readonly readSuffix: string;
  /** The IAM5 acknowledgement's reason, on the role (the deletes) and on the listings (the reads). */
  readonly reason: string;
}

/**
 * The listing and the reads in the worker's listings policy (reads only), the deletes of every object and version
 * in the places in the role's object-writes policy (no sid: the role's inline policy keeps its margin under CDK's
 * split), and each one's IAM5 acknowledgement. IAM cannot hold the delete to the objects a run matches; only the
 * code does (tenet 6's row).
 */
export function grantPlacesErasure(role: iam.Role, listings: iam.ManagedPolicy, bucket: s3.IBucket,
  erasure: PlacesErasure): void {
  const objects = erasure.places.map((place) => bucket.arnForObjects(`${place}*`));
  const reads = erasure.places.map((place) => bucket.arnForObjects(`${place}*${erasure.readSuffix}`));
  listings.addStatements(new iam.PolicyStatement({
    sid: erasure.listSid,
    actions: [...erasure.listActions],
    resources: [bucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': erasure.places.map((place) => `${place}*`) } },
  }), new iam.PolicyStatement({ sid: erasure.readSid, actions: [...erasure.readActions], resources: reads }));
  grantObjectWrite(role, new iam.PolicyStatement({ actions: ['s3:DeleteObject', 's3:DeleteObjectVersion'], resources: objects }));
  acknowledgeNag(role, [{ id: 'AwsSolutions-IAM5', reason: erasure.reason, findings: objects.map(resourceFinding) }]);
  acknowledgeNag(listings, [{ id: 'AwsSolutions-IAM5', reason: erasure.reason, findings: reads.map(resourceFinding) }]);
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
 *  - the raw archive's and Silver's object and version deletes;
 *  - a workspace export's open upload aborted: an export is a derived copy (TENETS.md D5), so an erasure that reaches
 *    the workspace aborts it too (lambda/jobs/retention/exports.py), listed under its exports and aborted there only;
 *  - (8.00.00, the owner's decision of 2026-12-27) a passed pii_check recheck's window: each Silver version another
 *    change kept while the item was marked is written again, redacted, as a NEW object beside it (If-None-Match: the
 *    bucket policy's write-once rule binds it), then its old versions go with the deletes
 *    (lambda/jobs/retention/silver_redaction.py; its reads are `ReadSilverHistory`): a put on the Silver prefixes alone.
 * No sid (2026-12-29): CDK then joins each with the other object writes of the same actions (the quarantine's, the
 * voice scratch's and the email originals' deletes; the whole files' puts), one statement per action set, which grants
 * exactly what the separate statements did and keeps the role's inline policies their margin under IAM's quota.
 */
export function grantArchiveWrites(role: iam.Role, bucket: s3.IBucket, places: ArchivePlaces): void {
  grantObjectWrite(role, new iam.PolicyStatement({
    actions: ['s3:DeleteObject', 's3:DeleteObjectVersion'],
    resources: places.deletePrefixes.map((prefix) => bucket.arnForObjects(`${prefix}*`)),
  }));
  grantObjectWrite(role, new iam.PolicyStatement({
    actions: ['s3:AbortMultipartUpload'], resources: [bucket.arnForObjects(`${places.exportsPrefix}*`)],
  }));
  grantObjectWrite(role, new iam.PolicyStatement({ actions: ['s3:PutObject'], resources: [...places.silverObjects] }));
}

/**
 * (2026-12-29) The object writes wait for the role's default policy. IAM checks the sum of the role's inline policies
 * at each write, and CloudFormation writes two policies without a dependency in parallel: a release that moves
 * statements out of the default policy into this one (8.00.00) created this policy while the deployed default still held
 * them (7,913 + 2,706 characters, over the 10,240), and the update rolled back. Waiting, the default shrinks first.
 * Called once the role's grants are made (retention-worker.ts); the role's function waits for both already (an inline
 * policy attached to the role is one of the role's dependables).
 */
export function writeObjectWritesAfterDefault(role: iam.Role): void {
  const objectWrites = role.node.tryFindChild(OBJECT_WRITES_POLICY_ID);
  const defaultPolicy = role.node.tryFindChild('DefaultPolicy');
  if (objectWrites instanceof iam.Policy && defaultPolicy instanceof iam.Policy) {
    objectWrites.node.addDependency(defaultPolicy);
  }
}
