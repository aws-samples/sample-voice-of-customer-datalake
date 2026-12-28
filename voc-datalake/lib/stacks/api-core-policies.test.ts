/**
 * VocApiStack's roles' customer-managed policies in VocCoreStack (8.00.00, api-core-policies.ts): VocApiStack holds
 * none of the engineering policies it held before (its resource ceiling, api-engagement-budget.test.ts), the Agents
 * API's and the workspaces API's moved statements are in VocCoreStack's policies and not inline (the 70% size check,
 * api-stack-mcp.test.ts), each role attaches them by importing their ARNs, and no role passes IAM's quota of 10
 * managed policies.
 */
import * as cdk from 'aws-cdk-lib';
import * as kms from 'aws-cdk-lib/aws-kms';
import type { Template } from 'aws-cdk-lib/assertions';
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { apiTemplate, apiTemplateEngineeringOff, policyStatementsOf } from '../test-support/api-stack-template';
import { corePolicyIdsOf, corePolicyStatementsOf, coreTemplateOf } from '../test-support/core-held-policies';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { HISTORY_POLICY_ID_PREFIX } from '../utils/history-row-guard';
import { AGENTS_ENGINEERING_POLICY_ID } from './api-assistant-lambdas';
import { coreStackOf } from './api-core-policies';
import { WORKSPACE_JOBS_POLICY_ID } from './api-workspace-export';

/** IAM's default quota of managed policies attached to one role. */
const MANAGED_POLICIES_PER_ROLE = 10;

/** The statements each VocCoreStack policy holds for the two roles, by Sid. */
const AGENTS_CORE_SIDS = ['BoardPersonActions', 'EngineeringReadinessIssuesSource', 'EngineeringReadinessModels',
  'EngineeringReadinessProbe', 'EngineeringReadinessProbeKey', 'EngineeringReadinessQuota', 'EngineeringReportsKey',
  'EngineeringRunListings', 'EngineeringRunObjects', 'FableRetentionRecordRead', 'GitHubAppTokens', 'KnowledgePackEdits',
  'KnowledgePackObjects', 'PrdProjectCheck', 'StartEngineeringRuns'];
// (8.00.00, G204: `KnowledgePackEdits`, a person's knowledge pack edit as a new version, api-engineering-curation.ts.
// The board's, the start function's and the App tokens' invokes by name and the PRD check's read of VocCoreStack's
// projects table too: the inline policy was past its 70% size check again with the K wave's engineering writes.)
const WORKSPACES_CORE_SIDS = ['QueryWorkspaceErasureLock', 'QueryWorkspaceExportJobs', 'SignWorkspaceExportDownloads',
  'StartWorkspaceDelete', 'StartWorkspaceExport'];

const sidsOf = (statements: readonly { Sid?: string }[]): string[] =>
  statements.flatMap((statement) => (statement.Sid === undefined ? [] : [statement.Sid])).sort(byCodeUnit);

const PolicySidsSchema = z.object({ Properties: z.object({ PolicyDocument: z.object({
  Statement: z.array(z.object({ Sid: z.string().optional() }).loose()) }) }) });

/** The Sids of the inline default policy of the role whose logical id starts with `role`. */
function inlineSids(template: Template, role: string): string[] {
  const [entry] = Object.entries(template.findResources('AWS::IAM::Policy')).filter(([id]) => id.startsWith(`${role}DefaultPolicy`));
  expect(entry, `no default policy for ${role}`).toBeDefined();
  return entry === undefined ? [] : sidsOf(PolicySidsSchema.parse(entry[1]).Properties.PolicyDocument.Statement);
}

const RoleSchema = z.object({ Properties: z.object({ ManagedPolicyArns: z.array(z.unknown()).optional() }) });
const PolicyRolesSchema = z.object({ Properties: z.object({ Roles: z.array(z.object({ Ref: z.string() })).optional() }) });

/** How many managed policies each role of `template` attaches: its own `ManagedPolicyArns` and the stack's policies that
 *  name it in their `Roles`. */
function managedPoliciesPerRole(template: Template): Map<string, number> {
  const counts = new Map<string, number>();
  for (const [id, role] of Object.entries(template.findResources('AWS::IAM::Role'))) {
    counts.set(id, RoleSchema.parse(role).Properties.ManagedPolicyArns?.length ?? 0);
  }
  for (const policy of Object.values(template.findResources('AWS::IAM::ManagedPolicy'))) {
    for (const { Ref } of PolicyRolesSchema.parse(policy).Properties.Roles ?? []) counts.set(Ref, (counts.get(Ref) ?? 0) + 1);
  }
  return counts;
}

describe('VocApiStack roles\' policies in VocCoreStack', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('leaves VocApiStack none of the engineering managed policies it held, and no overflow policy', () => {
    const ids = Object.keys(apiTemplate().findResources('AWS::IAM::ManagedPolicy'));
    expect(ids.filter((id) => /^(AgentsLambdaRoleOverflowPolicy|DenyKiroListingWritesPolicy|AgentsApiKiroKeyWrites|FableRetentionRecordPolicy|AgentsApiEngineeringPolicy|WorkspacesApiJobsPolicy)/.test(id)))
      .toStrictEqual([]);
  });

  it('attaches the Agents API role to its three VocCoreStack policies, by importing their ARNs', () => {
    expect(corePolicyIdsOf(apiTemplate(), 'AgentsLambdaRole').map((id) => id.replace(/[0-9A-F]{8}$/, '')).sort(byCodeUnit))
      .toStrictEqual(['AgentsApiEngineeringPolicy', 'AgentsApiKiroKeyWrites', 'DenyKiroListingWritesPolicy']);
  });

  it('holds the run workspace\'s reads and the readiness checks in VocCoreStack, none of them inline', () => {
    const core = sidsOf(corePolicyStatementsOf(apiTemplate(), 'AgentsLambdaRole', [AGENTS_ENGINEERING_POLICY_ID]));
    expect(core).toStrictEqual(AGENTS_CORE_SIDS);
    expect(inlineSids(apiTemplate(), 'AgentsLambdaRole').filter((sid) => AGENTS_CORE_SIDS.includes(sid))).toStrictEqual([]);
  });

  it('holds the workspaces API\'s job starts, job reads and download signing in VocCoreStack, none of them inline', () => {
    // (8.00.00, G136) And, as a writer of voc-aggregates that writes no plugin config history, the history guard's
    // no-writes policy (lib/utils/history-row-guard.ts), attached by the aspects after the role's own.
    expect(corePolicyIdsOf(apiTemplate(), 'WorkspacesLambdaRole').map((id) => id.replace(/[0-9A-F]{8}$/, '')))
      .toStrictEqual([WORKSPACE_JOBS_POLICY_ID, `${HISTORY_POLICY_ID_PREFIX}NoWrites`]);
    expect(sidsOf(corePolicyStatementsOf(apiTemplate(), 'WorkspacesLambdaRole'))).toStrictEqual(WORKSPACES_CORE_SIDS);
    expect(inlineSids(apiTemplate(), 'WorkspacesLambdaRole').filter((sid) => WORKSPACES_CORE_SIDS.includes(sid)))
      .toStrictEqual([]);
  });

  it('gives VocCoreStack\'s policies no write of a table the audit-row guard covers (so no Deny of their own)', () => {
    const core = coreTemplateOf(apiTemplate());
    const documents = Object.entries(core.findResources('AWS::IAM::ManagedPolicy'))
      .filter(([id]) => id.startsWith(AGENTS_ENGINEERING_POLICY_ID) || id.startsWith(WORKSPACE_JOBS_POLICY_ID))
      .map(([, policy]) => JSON.stringify(policy));
    expect(documents).toHaveLength(2);
    expect(documents.filter((document) => /dynamodb:(PutItem|UpdateItem|DeleteItem|BatchWriteItem)|DenyAuditRow/.test(document)))
      .toStrictEqual([]);
  });

  it('keeps every role of VocApiStack within IAM\'s quota of managed policies, the Agents API\'s at three', () => {
    const counts = managedPoliciesPerRole(apiTemplate());
    expect([...counts].filter(([, count]) => count > MANAGED_POLICIES_PER_ROLE)).toStrictEqual([]);
    expect([...counts].filter(([id]) => id.startsWith('AgentsLambdaRole')).map(([, count]) => count)).toStrictEqual([3]);
  });

  it('attaches the Agents API role to none of them without the engineering agents, the workspaces API still to its own', () => {
    const off = apiTemplateEngineeringOff();
    expect(corePolicyIdsOf(off, 'AgentsLambdaRole')).toStrictEqual([]);
    expect(policyStatementsOf(off, 'AgentsLambdaRole').length).toBeGreaterThan(0);
    expect(corePolicyIdsOf(off, 'WorkspacesLambdaRole').map((id) => id.replace(/[0-9A-F]{8}$/, '')))
      .toStrictEqual([WORKSPACE_JOBS_POLICY_ID, `${HISTORY_POLICY_ID_PREFIX}NoWrites`]);
  });

  it('refuses a KMS key of VocApiStack\'s own: the policies would land in VocApiStack', () => {
    const stack = new cdk.Stack(new cdk.App(), 'Alone');
    expect(() => coreStackOf({ stack, props: { kmsKey: new kms.Key(stack, 'Key') } })).toThrow(/VocCoreStack/);
  });

  it('finds VocCoreStack from a key of another stack', () => {
    const app = new cdk.App();
    const core = new cdk.Stack(app, 'Core');
    expect(coreStackOf({ stack: new cdk.Stack(app, 'Api'), props: { kmsKey: new kms.Key(core, 'Key') } })).toBe(core);
  });
});
