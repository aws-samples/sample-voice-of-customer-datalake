/**
 * voc-retention's grants for the email inbox's copies outside an item (8.00.00, G66 and G67; TENETS.md D5;
 * lambda/jobs/retention/email_copies.py, docs/email-intake.md#erasure-of-the-copies).
 *
 * - voc-watermarks: DeleteItem on the content rows and the copies rows (`EMAIL_COPY_PARTITIONS`, the deployment's and
 *   one workspace id's), in the role's own inline policy with every delete (retention-worker.ts adds them to the sender
 *   rows' statement); BatchGetItem of the copies rows only (`EMAIL_COPIES_INDEX_PARTITIONS`), in the listings policy
 *   (reads only): an erasure by email reads the address's rows of each day and month by exact key. IAM cannot tell one
 *   address's row from another's (the hash is the key's middle): every pattern reaches every address's rows; the code
 *   builds the erased address's keys only (TENETS.md tenet 6's gaps).
 * - The inbound bucket, only with `-c inboundEmailDomain` (VocIngestionStack names it deterministically,
 *   `INBOUND_EMAIL_BUCKET_BASE_NAME`, so this stack takes no reference to that one): ListBucketVersions held by
 *   `s3:prefix` to `inbound-raw/` (listings policy) and DeleteObject + DeleteObjectVersion on `inbound-raw/*` (inline),
 *   the accepted emails' originals; never `inbound/`, SES's own folder. No read: the worker never opens an original.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { grantObjectWrite } from './retention-object-writes';
import { WORKSPACE_ID_PATTERN } from './core-buckets';

/** VocIngestionStack's inbound bucket's base name (ingestion-stack.ts `uniqueDnsName`). */
export const INBOUND_EMAIL_BUCKET_BASE_NAME = 'voc-inbound-email';
/** The accepted emails' originals in it (LOCKSTEP: lambda/shared/email_intake_keys.py `INBOUND_RAW_PREFIX`). */
export const INBOUND_RAW_PREFIX = 'inbound-raw/';
/** The worker's env var naming the inbound bucket (lambda/jobs/retention/email_copies.py `INBOUND_BUCKET_ENV`). */
export const INBOUND_BUCKET_ENV = 'INBOUND_EMAIL_BUCKET';

/** The copies rows' kinds (`copies#…`, `rawcopies#…`). */
const INDEX_KINDS = ['copies', 'rawcopies'] as const;
/** Each kind's row pattern, the deployment's and one workspace id's. */
const rowPatterns = (kinds: readonly string[]) => kinds.flatMap((kind) => [`email_intake#${kind}#*`,
  `WS#${WORKSPACE_ID_PATTERN}#email_intake#${kind}#*`]);
/** The copies rows (lambda/shared/email_intake_keys.py `copies_tail`, `raw_copies_tail`), the BatchGetItem's only. */
const EMAIL_COPIES_INDEX_PARTITIONS = rowPatterns(INDEX_KINDS);
/** The rows the worker deletes beside the sender rows: the content rows (`content_tail`) and the copies rows. */
export const EMAIL_COPY_PARTITIONS = rowPatterns(['content', ...INDEX_KINDS]);

/** The reads (`listings`) and the inbound bucket's delete (the module docstring); the watermarks' delete is the
 *  worker's inline sender rows' statement. Returns the worker's environment for it. */
export function grantEmailCopies(role: iam.Role, listings: iam.ManagedPolicy, watermarksTable: dynamodb.ITable,
  inboundBucketName: string | undefined): Record<string, string> {
  listings.addStatements(new iam.PolicyStatement({
    sid: 'ReadEmailCopiesRows',
    actions: ['dynamodb:BatchGetItem'],
    resources: [watermarksTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': EMAIL_COPIES_INDEX_PARTITIONS } },
  }));
  if (inboundBucketName === undefined) return {};
  const bucketArn = cdk.Arn.format({ service: 's3', region: '', account: '', resource: inboundBucketName },
    cdk.Stack.of(role));
  const originals = `${bucketArn}/${INBOUND_RAW_PREFIX}*`;
  listings.addStatements(new iam.PolicyStatement({
    sid: 'ListEmailOriginals',
    actions: ['s3:ListBucketVersions'],
    resources: [bucketArn],
    conditions: { StringLike: { 's3:prefix': [`${INBOUND_RAW_PREFIX}*`] } },
  }));
  // (No sid: the inline policy's margin under CDK's split, as the quarantine's delete.)
  grantObjectWrite(role, new iam.PolicyStatement({ actions: ['s3:DeleteObject', 's3:DeleteObjectVersion'],
    resources: [originals] }));
  const reason = 'An erasure deletes every version of an email original it reaches (its item, or the copies rows of '
    + 'the erased address): the originals\' folder inbound-raw/ of the inbox bucket only';
  acknowledgeNag(role, [{ id: 'AwsSolutions-IAM5', reason, findings: [resourceFinding(originals)] }]);
  return Object.fromEntries([[INBOUND_BUCKET_ENV, inboundBucketName]]);
}
