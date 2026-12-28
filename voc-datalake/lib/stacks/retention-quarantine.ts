/**
 * voc-retention's grants for the quarantine (8.00.00, G210; TENETS.md D5; lambda/jobs/retention/quarantine.py): the
 * redacted messages a plugin ingestor kept before it dropped them (lambda/shared/quarantine.py), which every run that
 * deletes reviews reaches in its `quarantine` phase.
 *
 * Two places only, the deployment's `quarantine/` and one workspace id's `ws/{id}/quarantine/` (QUARANTINE_PLACES;
 * never `ws/*`): ListBucketVersions held by `s3:prefix` to them (the phase lists versions, so a message behind a
 * delete marker is reached too) and GetObject + GetObjectVersion there (an erasure by author, CSV row or email reads
 * each message of its sources), in the worker's listings policy (reads only); DeleteObject and DeleteObjectVersion
 * there, in the role's own inline policy, as every delete of the worker's. IAM cannot hold the delete to the messages
 * a run matches (any key of the place matches): only the code does (tenet 6's row). In every build: a deployment has a
 * quarantine whatever its flags. Granted by retention-worker.ts `createRetentionWorker`.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as s3 from 'aws-cdk-lib/aws-s3';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { grantObjectWrite } from './retention-object-writes';
import { QUARANTINE_PREFIX, WORKSPACE_QUARANTINE_PREFIX } from './core-buckets';

/** The two places a quarantined message is (quarantine.py `quarantine_root`; one workspace id, never `ws/*`). */
export const QUARANTINE_PLACES = [QUARANTINE_PREFIX, WORKSPACE_QUARANTINE_PREFIX] as const;

/** The listing, the reads and the deletes (the module docstring). */
export function grantQuarantineErasure(role: iam.Role, listings: iam.ManagedPolicy, bucket: s3.IBucket): void {
  const objects = QUARANTINE_PLACES.map((place) => bucket.arnForObjects(`${place}*`));
  listings.addStatements(new iam.PolicyStatement({
    sid: 'ListQuarantine',
    actions: ['s3:ListBucketVersions'],
    resources: [bucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': QUARANTINE_PLACES.map((place) => `${place}*`) } },
  }), new iam.PolicyStatement({ sid: 'ReadQuarantine', actions: ['s3:GetObject', 's3:GetObjectVersion'],
    resources: objects }));
  // (No sid: the role's inline policy keeps its margin under CDK's split, as the voice scratch's delete.)
  grantObjectWrite(role, new iam.PolicyStatement({ actions: ['s3:DeleteObject', 's3:DeleteObjectVersion'], resources: objects }));
  const reason = 'A retention window or an erasure deletes every version of a quarantined message it reaches; the '
    + 'message is known only from the listing: the deployment\'s quarantine/ and one workspace id\'s, never another prefix';
  acknowledgeNag(role, [{ id: 'AwsSolutions-IAM5', reason, findings: objects.map(resourceFinding) }]);
  acknowledgeNag(listings, [{ id: 'AwsSolutions-IAM5', reason, findings: objects.map(resourceFinding) }]);
}
