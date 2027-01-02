/**
 * The Agents API's grants for a person's curation of the engineering agents (8.00.00, G204), with the engineering
 * agents only, beside its other engineering grants (api-assistant-lambdas.ts `engineeringReads`):
 *
 * - `AgentMemoryDecisions` (in the role's engineering writes' VocCoreStack policy since 8.00.00, stream A3:
 *   api-assistant-lambdas.ts `AGENTS_ENGINEERING_WRITES_POLICY_ID`): PutItem and UpdateItem
 *   on the agent memory's partitions only (`WS#<ws>#AMEM#*`, by `dynamodb:LeadingKeys`), what
 *   lambda/engineering/agent_memory/store.py's transactions use for an administrator's write, approval, edit, forget and
 *   restore (a create-only version or log row, the memory's row held to its revision) and the administrator's own
 *   `REF#` row in their person partition (an erasure finds every partition naming them). No delete: the retention pass
 *   (agent_memory/retention.py) forgets, and only voc-retention deletes a person's memories, on their erasure.
 * - `KnowledgePackEdits` (in the role's customer-managed policy in VocCoreStack, api-core-policies.ts): PutObject on a
 *   knowledge pack version's objects only (`ws/<ws>/knowledge/<connection>/<package>/v<n>/<name>`), a person's edit
 *   published as a new draft (lambda/engineering/knowledge/store.py `publish`, create-only: the bucket refuses a put
 *   without If-None-Match), its data key through S3 by the readiness probe's `EngineeringReadinessProbeKey`. The version
 *   counter and the draft's row are the knowledge decisions' grant (`KnowledgeDecisions`, the repositories' partitions).
 * - The cross-run Learn pass's setting (engineering-cross-run.ts `crossRunLearnEnv`): a hand start is refused while it
 *   is off. A run's caps raised and a Learn pass started go through voc-engineering-start (its own role writes the
 *   run's rows and invokes the runtime), so they add no grant here.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type { Construct } from 'constructs';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { engineeringKeysOf, engineeringObjectArns } from './core-buckets';
import { crossRunLearnEnv } from './engineering-cross-run';

/** The agent memory's partitions under each scope a grant names (agent_memory/model.py `Scope.partition`). */
export function agentMemoryPartitions(scope: Construct): string[] {
  return engineeringKeysOf(scope, (keys) => `WS#${keys.workspace}#AMEM#*`);
}

export function grantEngineeringCuration(role: iam.Role, writes: iam.ManagedPolicy, policy: iam.ManagedPolicy,
  table: dynamodb.ITable, bucket: s3.IBucket): Record<string, string> {
  writes.addStatements(new iam.PolicyStatement({
    sid: 'AgentMemoryDecisions',
    actions: ['dynamodb:PutItem', 'dynamodb:UpdateItem'],
    resources: [table.tableArn],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': agentMemoryPartitions(role) },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  }));
  const versions = engineeringObjectArns(policy, bucket, (keys) => keys.packVersions);
  policy.addStatements(new iam.PolicyStatement({ sid: 'KnowledgePackEdits', actions: ['s3:PutObject'], resources: versions }));
  acknowledgeNag(policy, [{
    id: 'AwsSolutions-IAM5',
    reason: 'Create-only writes of a knowledge pack version\'s objects (their keys name the connection, package and '
      + 'version, known only at run time), a person\'s edit published as a new draft',
    findings: versions.map(resourceFinding),
  }]);
  return crossRunLearnEnv(role);
}
