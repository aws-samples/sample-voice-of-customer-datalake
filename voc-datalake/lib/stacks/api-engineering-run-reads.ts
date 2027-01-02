/**
 * The Agents API's reads of a run's own objects for the run workspace (7.51.00; lambda/engineering/run_objects.py,
 * views_thread.py, views_inspector.py, run_overview.py), with the engineering agents only. Beside the reports it
 * already reads (api-assistant-lambdas.ts), exactly:
 *
 * - `s3:GetObject` on the agents' transcripts, patches and gate records
 *   (`ws/<scope>/runs/<run>/<agent>/commits/<sha>/{_transcripts,_patches,_gate}/…`) and the runs' manifests
 *   (`ws/<scope>/runs/<run>/_manifest/…`): an agent's thread, its changes (the patches the gate judged and the committer
 *   pushed, D51-1), its gate tab, an ended run's manifest;
 * - `s3:ListBucket` on the bucket with `s3:prefix` held to the transcripts' and patches' prefixes alone (as Learn's
 *   `LearnListsTranscripts`): an attempt's chunks and patches are found by listing them; a gate record and a manifest
 *   are read by the keys the layout spells, never listed;
 * - 7.53.00: the scheduled cross-run Learn pass's weekly records (`ws/<scope>/learn/<flow>/<week>/v1.json`,
 *   lambda/engineering/learning/cross_run.py), read (`GetObject`) and their weeks listed (`s3:prefix` held to
 *   `ws/<scope>/learn/*`) by `GET /agents/engineering/learn` (shared/agents_engineering_learn_routes.py).
 *
 * No Put, no Delete, no other run object (a checkpoint, a finding, a seed). The objects' key is the reports' own
 * `EngineeringReportsKey` (kms:Decrypt through S3 alone). The scope (`<scope>` above) is spelled out (`ws/default/…`
 * and, since 8.00.00, any one workspace id's `ws/ws_<26>/…`; with `-c engineeringWorkspace` the id's shape alone:
 * core-buckets.ts `engineeringKeysOf`): an IAM wildcard crosses `/`.
 * Since 8.00.00 in `policy`, the Agents API role's customer-managed policy in VocCoreStack (api-core-policies.ts), which
 * holds the nag acknowledgement too.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as s3 from 'aws-cdk-lib/aws-s3';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { engineeringKeysOf } from './core-buckets';

export function grantEngineeringRunReads(policy: iam.ManagedPolicy, bucket: s3.IBucket): void {
  // Under each scope a grant names (core-buckets.ts `engineeringGrantScopesOf`: `default` and any one workspace id).
  /** An agent's transcript chunks (runtime/harness/transcript.py). */
  const transcripts = engineeringKeysOf(policy, (keys) => `${keys.agentCommits}/_transcripts/*`);
  /** An agent's patches: the submitted ones and each checkpoint's (runtime/harness/tools.py snapshot). */
  const patches = engineeringKeysOf(policy, (keys) => `${keys.agentCommits}/_patches/*`);
  /** An agent's gate record (`…/_gate/attempt-<n>/record.json`, quality_gate/record.py). */
  const gates = engineeringKeysOf(policy, (keys) => `${keys.agentCommits}/_gate/*`);
  const learn = engineeringKeysOf(policy, (keys) => keys.learn);
  // A run's manifest versions (runtime/manifest.py) and the flows' weekly cross-run Learn records (7.53.00,
  // learning/cross_run.py record_key). What the role may list: an attempt's transcript chunks and its patches, and a
  // flow's recorded weeks.
  const objects = [...transcripts, ...patches, ...gates, ...engineeringKeysOf(policy, (keys) => keys.manifests), ...learn]
    .map((pattern) => bucket.arnForObjects(pattern));
  policy.addStatements(new iam.PolicyStatement({ sid: 'EngineeringRunObjects', actions: ['s3:GetObject'], resources: objects }));
  policy.addStatements(new iam.PolicyStatement({
    sid: 'EngineeringRunListings', actions: ['s3:ListBucket'], resources: [bucket.bucketArn],
    conditions: { StringLike: { 's3:prefix': [...transcripts, ...patches, ...learn] } },
  }));
  acknowledgeNag(policy, [{
    id: 'AwsSolutions-IAM5',
    reason: 'Read-only on the agents\' transcripts, patches and gate records, the runs\' manifests (one per run, agent, '
      + 'commit and attempt, known only at run time) and the flows\' weekly cross-run Learn records, and a listing held '
      + 'to the transcripts\', patches\' and those records\' prefixes',
    findings: objects.map(resourceFinding),
  }]);
}
