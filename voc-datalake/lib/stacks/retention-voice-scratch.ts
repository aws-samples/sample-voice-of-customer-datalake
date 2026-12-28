/**
 * voc-retention's grants for an erasure's reach into the voice sessions' scratch (the owner's "Fix it first",
 * 2026-12-13; TENETS.md D5; lambda/jobs/retention/voice_scratch.py), with the voice personas only: the lineage
 * passes list each scope's voice scratch, read each session's evidence, and delete every version of a session whose
 * evidence cites what the erasure erased.
 *
 * Two places only, the deployment's `scratch/voice/` and one workspace id's `ws/{id}/scratch/voice/` (voice_scratch.py
 * `place`): ListBucket and ListBucketVersions held by `s3:prefix` to them and GetObject of a session's `evidence.json`
 * there, in the worker's listings policy (reads only); DeleteObject and DeleteObjectVersion there, in the role's own
 * inline policy, as every delete of the worker's. IAM cannot hold the delete to the sessions that cite an erased
 * review (any session id of the place matches): only the code does (tenet 6's row). Granted by retention-worker.ts
 * `createRetentionWorker`, each place held to the Python's by lib/stacks/retention-voice-scratch.test.ts.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type { Construct } from 'constructs';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { grantObjectWrite } from './retention-object-writes';
import { VOICE_SCRATCH_PREFIX, voicePersonasEnabled } from '../utils/voice-personas';
import { WORKSPACE_DATA_PREFIX, WORKSPACE_ID_PATTERN } from './core-buckets';

/** The two places a voice session's scratch is (voice_scratch.py `place`; one workspace id, never `ws/*`). */
export const VOICE_SCRATCH_PLACES = [VOICE_SCRATCH_PREFIX,
  `${WORKSPACE_DATA_PREFIX}${WORKSPACE_ID_PATTERN}/scratch/voice/`] as const;

/** The worker's switch (voice_scratch.py `ENABLED_ENV`), with the flag only. */
export function voiceScratchErasureEnvironment(scope: Construct): Record<string, string> {
  return voicePersonasEnabled(scope) ? { VOICE_SCRATCH_ERASURE: '1' } : {};
}

/** The listings, the evidence read and the deletes (the module docstring); nothing without the voice personas. */
export function grantVoiceScratchErasure(scope: Construct, role: iam.Role, listings: iam.ManagedPolicy,
  bucket: s3.IBucket): void {
  if (!voicePersonasEnabled(scope)) return;
  const objects = VOICE_SCRATCH_PLACES.map((place) => bucket.arnForObjects(`${place}*`));
  const evidence = VOICE_SCRATCH_PLACES.map((place) => bucket.arnForObjects(`${place}*/evidence.json`));
  listings.addStatements(new iam.PolicyStatement({
    sid: 'ListVoiceScratch',
    actions: ['s3:ListBucket', 's3:ListBucketVersions'],
    resources: [bucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': VOICE_SCRATCH_PLACES.map((place) => `${place}*`) } },
  }), new iam.PolicyStatement({ sid: 'ReadVoiceScratchEvidence', actions: ['s3:GetObject'], resources: evidence }));
  // (No sid: the role's inline policy keeps its margin under CDK's split, as part A's delete.)
  grantObjectWrite(role, new iam.PolicyStatement({ actions: ['s3:DeleteObject', 's3:DeleteObjectVersion'], resources: objects }));
  const reason = 'An erasure deletes every version of a voice session whose evidence cites what it erased; the '
    + 'session id is known only from the listing: the deployment\'s scratch/voice/ and one workspace id\'s, never '
    + 'another prefix';
  acknowledgeNag(role, [{ id: 'AwsSolutions-IAM5', reason, findings: objects.map(resourceFinding) }]);
  acknowledgeNag(listings, [{ id: 'AwsSolutions-IAM5', reason, findings: evidence.map(resourceFinding) }]);
}
