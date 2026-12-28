/**
 * voc-retention's reach for the layout backfills (8.00.00, G113; retention-layout-backfills.ts,
 * lambda/jobs/retention/layout_backfills.py): a keys-only Scan of voc-agents in the migration policy, a PutItem held to
 * a workspace's agents registry and the marks' partition in the role's own inline policy, nothing else new; and the
 * role stays within IAM's quota of ten managed policies in both builds (G119's failure record and G113 added none).
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { IamPolicySchema, isAttachedToRole, statementActions } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction } from '../test-support/worker-function';
import { AGENT_REGISTRY_PARTITION, LAYOUT_BACKFILL_MARK_PARTITION, PLAN_META_SCAN_ATTRIBUTES } from './retention-layout-backfills';

/** IAM's default quota of managed policies attached to one role. */
const MANAGED_POLICIES_PER_ROLE = 10;

let engineering: Template;
let plain: Template;
beforeAll(() => {
  engineering = synthProcessingTemplate({ withIndexes: true });
  plain = synthProcessingTemplate({ withIndexes: true, context: { ...ENGINEERING_OFF, voicePersonas: false } });
}, SYNTH_TIMEOUT_MS * 2);

const RoleSchema = z.object({ Properties: z.object({ ManagedPolicyArns: z.array(z.unknown()).optional() }) });
const PolicyRolesSchema = z.object({ Properties: z.object({ Roles: z.array(z.object({ Ref: z.string() })).optional() }) });

const retentionRole = (template: Template): string => findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0];

/** The managed policies the role attaches: its own `ManagedPolicyArns` (the stacks' shared ones) and every policy of
 *  the template that names it in its `Roles`. */
function managedPolicyCount(template: Template, role: string): number {
  const own = RoleSchema.parse(template.findResources('AWS::IAM::Role')[role]).Properties.ManagedPolicyArns?.length ?? 0;
  const naming = Object.values(template.findResources('AWS::IAM::ManagedPolicy'))
    .filter((policy) => (PolicyRolesSchema.parse(policy).Properties.Roles ?? []).some(({ Ref }) => Ref === role));
  return own + naming.length;
}

/** Each statement of the role on voc-agents with `action`, with the logical id of the policy that holds it. */
function agentsStatements(template: Template, action: string): { policy: string; statement: unknown }[] {
  const role = retentionRole(template);
  return [...Object.entries(template.findResources('AWS::IAM::Policy')),
    ...Object.entries(template.findResources('AWS::IAM::ManagedPolicy'))]
    .map(([policy, resource]) => ({ policy, document: IamPolicySchema.parse(resource).Properties }))
    .filter(({ document }) => isAttachedToRole(document, role))
    .flatMap(({ policy, document }) => document.PolicyDocument.Statement.map((statement) => ({ policy, statement })))
    .filter(({ statement }) => statement.Effect !== 'Deny' && statementActions(statement).includes(action)
      // (voc-agents: the fixture's `Agents` table, the app's `AgentsTable`)
      && /Agents(?:Table)?[0-9A-F]{8}/.test(JSON.stringify(statement.Resource)));
}

describe('voc-retention\'s layout backfills (G113)', () => {
  it('scans voc-agents in the migration policy for the plans\' keys and workspace alone, SPECIFIC_ATTRIBUTES', () => {
    for (const template of [engineering, plain]) {
      const scans = agentsStatements(template, 'dynamodb:Scan');
      expect(scans.map(({ policy }) => policy.startsWith('RetentionWorkerRetentionMigrationPolicy'))).toStrictEqual([true]);
      expect(JSON.stringify(scans[0]?.statement)).toContain(JSON.stringify({
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': PLAN_META_SCAN_ATTRIBUTES },
        StringEquals: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      }));
      expect(PLAN_META_SCAN_ATTRIBUTES).toStrictEqual(['pk', 'sk', 'gsi1pk', 'gsi1sk', 'workspace_id']);
    }
  });

  it('puts in voc-agents only a workspace\'s agents registry and the marks\' partition, from its own inline policy', () => {
    for (const template of [engineering, plain]) {
      const puts = agentsStatements(template, 'dynamodb:PutItem');
      expect(puts.map(({ policy }) => policy.startsWith('RetentionWorkerRetentionRoleDefaultPolicy'))).toStrictEqual([true]);
      expect(JSON.stringify(puts[0]?.statement)).toContain(JSON.stringify({
        'dynamodb:LeadingKeys': [AGENT_REGISTRY_PARTITION, LAYOUT_BACKFILL_MARK_PARTITION] }));
      expect([AGENT_REGISTRY_PARTITION, LAYOUT_BACKFILL_MARK_PARTITION]).toStrictEqual([
        'WS#ws_??????????????????????????#AGENT_REGISTRY', 'PLAN#registry_backfill']);
    }
  });

  it('keeps the role within IAM\'s quota of ten managed policies, with the engineering agents and without', () => {
    expect(managedPolicyCount(engineering, retentionRole(engineering))).toBeLessThanOrEqual(MANAGED_POLICIES_PER_ROLE);
    expect(managedPolicyCount(plain, retentionRole(plain))).toBeLessThanOrEqual(MANAGED_POLICIES_PER_ROLE);
    expect(Object.keys(engineering.findResources('AWS::IAM::ManagedPolicy'))
      .filter((id) => id.startsWith('RetentionWorkerRetentionUpkeepPolicy'))).toStrictEqual([]);
  });
});
