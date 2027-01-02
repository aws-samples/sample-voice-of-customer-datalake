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
import { MANAGED_POLICIES_PER_ROLE, managedPoliciesPerRole } from '../test-support/managed-policies';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { HISTORY_POLICY_ID_PREFIX } from '../utils/history-row-guard';
import { AGENTS_ENGINEERING_POLICY_ID, AGENTS_ENGINEERING_WRITES_POLICY_ID, AGENTS_WRITE_AUDIT_POLICY_ID } from './api-assistant-lambdas';
import { coreStackOf } from './api-core-policies';
import { WORKSPACE_JOBS_POLICY_ID } from './api-workspace-export';

/** The statements each VocCoreStack policy holds for the two roles, by Sid. */
const AGENTS_CORE_SIDS = ['ApproverNames', 'BoardPersonActions', 'EngineeringReadinessIssuesSource',
  'EngineeringReadinessModels',
  'EngineeringReadinessProbe', 'EngineeringReadinessProbeKey', 'EngineeringReadinessQuota', 'EngineeringReportsKey',
  'EngineeringRunListings', 'EngineeringRunObjects', 'FableRetentionRecordRead', 'GitHubAppTokens', 'KnowledgePackEdits',
  'KnowledgePackObjects', 'PrdProjectCheck', 'SpeakOnTheEngineeringBus', 'StartEngineeringRuns'];
// (8.00.00, decision #14: `ApproverNames`, the run views' table reads and, with the github_issues plugin,
// `EngineeringIssuesConfig` (api-engineering-issues-sync.test.ts), once voc-agents joined the audit-row guard and its
// Denies took the inline policy past its 70% size check again.)
// (8.00.00, G204: `KnowledgePackEdits`, a person's knowledge pack edit as a new version, api-engineering-curation.ts.
// The board's, the start function's and the App tokens' invokes by name and the PRD check's read of VocCoreStack's
// projects table too: the inline policy was past its 70% size check again with the K wave's engineering writes. And
// the engineering bus's PutEvents, a deterministic name, once the review scoped the engineering writes to one workspace id.)
/** (8.00.00, stream A3) The Agents API's writes of voc-engineering, in a VocCoreStack policy of their own (the
 *  audit-row Denies the guard puts in it, as the writer of the skills' and cards' history partitions, are pinned over
 *  the whole app by lib/utils/audit-row-guard.test.ts). */
const ENGINEERING_WRITE_SIDS = ['AgentMemoryDecisions', 'BenchmarkCaseWrites', 'KnowledgeDecisions', 'RunRequests',
  'SkillAndCardHistory', 'SkillDecisions'];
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

describe('VocApiStack roles\' policies in VocCoreStack', { timeout: SYNTH_TIMEOUT_MS }, () => {
  it('leaves VocApiStack none of the engineering managed policies it held, and no overflow policy', () => {
    const ids = Object.keys(apiTemplate().findResources('AWS::IAM::ManagedPolicy'));
    expect(ids.filter((id) => /^(AgentsLambdaRoleOverflowPolicy|DenyKiroListingWritesPolicy|AgentsApiKiroKeyWrites|FableRetentionRecordPolicy|AgentsApiEngineeringPolicy|WorkspacesApiJobsPolicy)/.test(id)))
      .toStrictEqual([]);
  });

  it('attaches the Agents API role to its five VocCoreStack policies, by importing their ARNs', () => {
    // (8.00.00, G139) AgentsApiWriteAuditPolicy: its write audit put (lib/utils/write-audit-grants.test.ts); (stream
    // A3) AgentsApiEngineeringWritesPolicy: every write of voc-engineering, below.
    expect(corePolicyIdsOf(apiTemplate(), 'AgentsLambdaRole').map((id) => id.replace(/[0-9A-F]{8}$/, '')).sort(byCodeUnit))
      .toStrictEqual(['AgentsApiEngineeringPolicy', 'AgentsApiEngineeringWritesPolicy', 'AgentsApiKiroKeyWrites',
        'AgentsApiWriteAuditPolicy', 'DenyKiroListingWritesPolicy']);
  });

  it('holds every voc-engineering write of the Agents API in its engineering writes policy, none inline (8.00.00, '
    + 'stream A3)', () => {
    const writes = sidsOf(corePolicyStatementsOf(apiTemplate(), 'AgentsLambdaRole', [AGENTS_ENGINEERING_WRITES_POLICY_ID]));
    expect(writes).toStrictEqual(ENGINEERING_WRITE_SIDS);
    expect(inlineSids(apiTemplate(), 'AgentsLambdaRole').filter((sid) => ENGINEERING_WRITE_SIDS.includes(sid)))
      .toStrictEqual([]);
    const inline = JSON.stringify(Object.entries(apiTemplate().findResources('AWS::IAM::Policy'))
      .filter(([id]) => id.startsWith('AgentsLambdaRoleDefaultPolicy')));
    expect(inline).not.toMatch(/EngineeringTable/);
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

  it('keeps every role of VocApiStack within IAM\'s quota of managed policies, the Agents API\'s at five', () => {
    const counts = managedPoliciesPerRole(apiTemplate());
    expect([...counts].filter(([, count]) => count > MANAGED_POLICIES_PER_ROLE)).toStrictEqual([]);
    expect([...counts].filter(([id]) => id.startsWith('AgentsLambdaRole')).map(([, count]) => count)).toStrictEqual([5]);
  });

  it('attaches the Agents API role to its write audit policy alone without the engineering agents, the workspaces API still to its own', () => {
    const off = apiTemplateEngineeringOff();
    expect(corePolicyIdsOf(off, 'AgentsLambdaRole').map((id) => id.replace(/[0-9A-F]{8}$/, '')))
      .toStrictEqual([AGENTS_WRITE_AUDIT_POLICY_ID]);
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
