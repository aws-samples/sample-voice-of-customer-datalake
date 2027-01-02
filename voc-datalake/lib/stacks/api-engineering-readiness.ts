/**
 * The Agents API's readiness checks (7.50.00, `GET /agents/engineering/readiness` and Engineering Enable's 409;
 * lambda/engineering/readiness.py, readiness_aws.py), with the engineering agents only: beside the reads the
 * role already has (voc-agents, the aggregates table, voc-engineering, the GitHub Apps' token function), exactly:
 *
 * - `bedrock:GetFoundationModelAvailability` (account-level: no resource ARN), each model's access;
 * - `servicequotas:GetServiceQuota` on AgentCore's one active sessions quota (`bedrock-agentcore/L-3E5722B2`);
 * - `dynamodb:GetItem` of voc-watermarks' `github_issues#repo#*` keys only: whether the deployment-wide GitHub Issues
 *   source has read a repository (its key through DynamoDB is the role's `AgentsTablesKey`);
 * - `s3:PutObject` on the workspace bucket's `ws/<scope>/_readiness/*` only (each scope a grant names, `default` and
 *   any one workspace id: core-buckets.ts `engineeringGrantScopesOf`), with `kms:GenerateDataKey` through S3: the
 *   create-only probe (one object, ever: the bucket refuses any put without If-None-Match, which the probe checks);
 * - 7.53.00, only where a role runs on Kiro (`-c engineeringHarness`): `ssm:DescribeParameters`, which takes no resource,
 *   for the `kiro` check's one call, filtered to the Kiro key's exact name: its type and metadata, never its value (no
 *   `ssm:GetParameter`, no KMS grant);
 * - 7.616.00, only where the deployment has the Bedrock data retention resource: `ssm:GetParameter` on its record's one
 *   String parameter (`/[<prefix>-]voc/engineering-fable/retention-mode`, no key), read at request time
 *   (engineering-fable-retention.ts `grantFableRetentionRecord`).
 *
 * Since 8.00.00 all of them but the Kiro check are in the role's customer-managed policy in VocCoreStack, beside the
 * run workspace's reads (api-core-policies.ts): the role's inline policy was past the 70% size check.
 *
 * No write anywhere else, no delete, no read of a run's objects. Returns the checks' environment (7.58.00: with the
 * models' prices, `ENGINEERING_MODEL_PRICES`, which a model choice is checked against: no grant; and a Kiro credit's,
 * `ENGINEERING_KIRO_CREDIT_PRICE`, which Kiro's credits are shown at; 7.614.00: the account's Bedrock data retention
 * mode, which readiness names and a Fable choice waits on, from the record VocProcessingStack's retention resource
 * writes; since 7.616.00 by name, `ENGINEERING_FABLE_RETENTION_PARAMETER`, read at request time:
 * engineering-fable-retention.ts).
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';

import { acknowledgeNag, resourceFinding } from '../utils/nag-ack';
import { bedrockAgreementSuppressions } from '../utils/nag-suppressions';
import type { ApiStackContext } from './api-context';
import { engineeringKeysOf } from './core-buckets';
import {
  agentNetworkConfigured, buildMemoryMiB, kiroCreditPrice, maxSessions, modelPrices, runtimeLanguages,
} from './engineering-agentcore';
import { engineeringParameterPrefix } from './engineering-broker';
import { grantFableRetentionRecord } from './engineering-fable-retention';
import { engineeringHarness, kiroKeyParameterName } from './engineering-kiro';
import { AGENT_ROLES } from './engineering-runtime';

/** AgentCore Runtime's "Active Session Workloads per Account" (lambda/engineering/readiness_aws.py). */
export const AGENTCORE_SESSIONS_QUOTA = 'bedrock-agentcore/L-3E5722B2';
/** The deployment-wide GitHub Issues source's watermarks of its repositories (plugins/github_issues). */
export const ISSUES_WATERMARK_KEYS = 'github_issues#repo#*';

/**
 * `policy` is the role's customer-managed policy in VocCoreStack (8.00.00, api-core-policies.ts): every statement
 * below but the Kiro check's (inline, on `role`, with its harness only) goes there, the nag acknowledgements with them.
 * Each names VocCoreStack's workspace bucket and key or an ARN built from a deterministic name, never a resource of a
 * stack that deploys later.
 */
export function grantEngineeringReadiness(
  ctx: ApiStackContext, role: iam.Role, policy: iam.ManagedPolicy,
): Record<string, string> {
  const stack = cdk.Stack.of(role);
  // (VocCoreStack: where the policy's ARNs are built, its own resources referenced as its own)
  const core = cdk.Stack.of(policy);
  const bucket = ctx.props.engineeringWorkspaceBucket;
  if (!bucket) throw new Error('engineeringAgents needs VocCoreStack\'s voc-eng-workspace bucket');
  policy.addStatements(new iam.PolicyStatement({
    sid: 'EngineeringReadinessModels', actions: ['bedrock:GetFoundationModelAvailability'], resources: ['*'],
  }));
  acknowledgeNag(policy, bedrockAgreementSuppressions);
  policy.addStatements(new iam.PolicyStatement({
    sid: 'EngineeringReadinessQuota', actions: ['servicequotas:GetServiceQuota'],
    resources: [core.formatArn({ service: 'servicequotas', resource: AGENTCORE_SESSIONS_QUOTA })],
  }));
  const watermarks = ctx.uniqueName('voc-watermarks');
  policy.addStatements(new iam.PolicyStatement({
    sid: 'EngineeringReadinessIssuesSource', actions: ['dynamodb:GetItem'],
    resources: [core.formatArn({ service: 'dynamodb', resource: 'table', resourceName: watermarks })],
    conditions: {
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [ISSUES_WATERMARK_KEYS] },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    },
  }));
  const probeKeys = engineeringKeysOf(role, (keys) => keys.readiness);
  const probes = probeKeys.map((pattern) => bucket.arnForObjects(pattern));
  policy.addStatements(new iam.PolicyStatement({ sid: 'EngineeringReadinessProbe', actions: ['s3:PutObject'], resources: probes }));
  policy.addStatements(new iam.PolicyStatement({
    sid: 'EngineeringReadinessProbeKey', actions: ['kms:GenerateDataKey'], resources: [ctx.props.kmsKey.keyArn],
    conditions: { StringEquals: { 'kms:ViaService': `s3.${core.region}.amazonaws.com` } },
  }));
  acknowledgeNag(policy, [{
    id: 'AwsSolutions-IAM5',
    reason: `The readiness probe's one create-only object (${probeKeys.join(', ')}, beside the runs' keys): put only, never a read or a delete`,
    findings: probes.map(resourceFinding),
  }]);
  const harness = engineeringHarness(stack, AGENT_ROLES);
  if (harness.kiroRoles.length > 0) {
    role.addToPolicy(new iam.PolicyStatement({
      sid: 'EngineeringReadinessKiroKey', actions: ['ssm:DescribeParameters'], resources: ['*'],
    }));
    acknowledgeNag(role, [{
      id: 'AwsSolutions-IAM5',
      reason: 'ssm:DescribeParameters takes no resource ARN: the kiro check\'s one call filters it to the Kiro key\'s exact '
        + 'name and reads its type only, never a value (no GetParameter, no decrypt)',
      findings: ['Resource::*'],
    }]);
  }
  return {
    ENGINEERING_HARNESS: harness.value,
    ...(harness.kiroRoles.length > 0
      ? { ENGINEERING_KIRO_KEY_PARAMETER: kiroKeyParameterName(engineeringParameterPrefix(ctx.deploymentPrefix)) } : {}),
    ENGINEERING_IMAGE_LANGUAGES: runtimeLanguages(stack).join(','),
    ENGINEERING_AGENT_NETWORK: agentNetworkConfigured(stack) ? 'vpc' : 'none',
    ENGINEERING_BUILD_MEMORY_MIB: String(buildMemoryMiB(stack)),
    ENGINEERING_MAX_SESSIONS: String(maxSessions(stack)),
    ENGINEERING_WATERMARKS_TABLE: watermarks,
    // 7.58.00: the models' prices (-c engineeringModelPrices, as the runtime has them), so a role's or a run's model
    // choice is refused when it is saved unless the deployment grants and prices it (engineering/model_choices.py).
    ENGINEERING_MODEL_PRICES: JSON.stringify(modelPrices(stack)),
    // 7.58.00: a Kiro credit's price (-c engineeringKiroCreditPrice, as the runtime has it), which the run page's and
    // the model picker's Kiro credits are shown at.
    ENGINEERING_KIRO_CREDIT_PRICE: kiroCreditPrice(stack),
    // 7.614.00: the account's Bedrock data retention mode as VocProcessingStack's retention resource read it back at its
    // last run (engineering-fable-retention.ts), so readiness names it and a Fable choice is refused by name until it
    // is aws_review. 7.616.00: its record's name, ENGINEERING_FABLE_RETENTION_PARAMETER, with ssm:GetParameter on that
    // one ARN: the API reads it at request time, cached up to 60 s (never an export, which would lock it, nor a template
    // parameter, resolved only when this stack deploys), so the mode reaches it within a minute of VocProcessingStack's
    // deploy (within three after a throttle), whatever the deploy mode. Switched off,
    // ENGINEERING_FABLE_RETENTION_SWITCH=off too (readiness does not warn of the mode).
    ...grantFableRetentionRecord(policy, engineeringParameterPrefix(ctx.deploymentPrefix), AGENT_ROLES),
  };
}
