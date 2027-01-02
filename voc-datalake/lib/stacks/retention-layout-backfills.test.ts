/**
 * voc-retention's reach for the layout backfills (8.00.00, G113; retention-layout-backfills.ts,
 * lambda/jobs/retention/layout_backfills.py): a keys-only Scan of voc-agents in the migration policy, a PutItem held to
 * a workspace's agents registry and the marks' partition in the role's own inline policy, nothing else new; and the
 * role stays within IAM's quota of ten managed policies in both builds (G119's failure record and G113 added none).
 */
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { ENGINEERING_OFF } from '../test-support/engineering-template';
import { IamPolicySchema, isAttachedToRole, statementActions } from '../test-support/iam-statements';
import { MANAGED_POLICIES_PER_ROLE, managedPoliciesPerRole } from '../test-support/managed-policies';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { findWorkerFunction } from '../test-support/worker-function';
import {
  AGENT_REGISTRY_PARTITION, DEPLOYMENT_PLANS_REGISTRY_PARTITION, LAYOUT_BACKFILL_MARK_PARTITION, PLAN_META_SCAN_ATTRIBUTES,
} from './retention-layout-backfills';

let engineering: Template;
let plain: Template;
beforeAll(() => {
  engineering = synthProcessingTemplate({ withIndexes: true });
  plain = synthProcessingTemplate({ withIndexes: true, context: { ...ENGINEERING_OFF, voicePersonas: false } });
}, SYNTH_TIMEOUT_MS * 2);

const retentionRole = (template: Template): string => findWorkerFunction(template, 'voc-retention-').Role['Fn::GetAtt'][0];

/** The managed policies the role attaches ({@link managedPoliciesPerRole}); a role the template lacks counts as
 *  over every quota. */
const managedPolicyCount = (template: Template, role: string): number =>
  managedPoliciesPerRole(template).get(role) ?? Number.POSITIVE_INFINITY;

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

  it('puts in voc-agents only a workspace\'s agents registry, the deployment\'s plans registry and the marks\' partition (and a plan\'s journal event), from its own inline policy', () => {
    for (const template of [engineering, plain]) {
      // (8.00.00, review retention-04 #2) beside a declined plan step's journal event, on a plan's own partitions
      // (retention-plan-steps.test.ts)
      const puts = agentsStatements(template, 'dynamodb:PutItem');
      expect(puts.map(({ policy }) => policy.startsWith('RetentionWorkerRetentionRoleDefaultPolicy')))
        .toStrictEqual([true, true]);
      const leading = puts.map(({ statement }) => JSON.stringify(statement));
      expect(leading.filter((text) => text.includes(JSON.stringify({
        'dynamodb:LeadingKeys': [AGENT_REGISTRY_PARTITION, DEPLOYMENT_PLANS_REGISTRY_PARTITION,
          LAYOUT_BACKFILL_MARK_PARTITION] })))).toHaveLength(1);
      expect(leading.filter((text) => text.includes(JSON.stringify({
        'dynamodb:LeadingKeys': ['PLAN#*', 'WS#ws_??????????????????????????#PLAN#*'] })))).toHaveLength(1);
      expect([AGENT_REGISTRY_PARTITION, DEPLOYMENT_PLANS_REGISTRY_PARTITION, LAYOUT_BACKFILL_MARK_PARTITION])
        .toStrictEqual(['WS#ws_??????????????????????????#AGENT_REGISTRY', 'PLAN#deployment_registry',
          'PLAN#registry_backfill']);
    }
  });

  it('keeps the role within IAM\'s quota of ten managed policies, with the engineering agents and without', () => {
    expect(managedPolicyCount(engineering, retentionRole(engineering))).toBeLessThanOrEqual(MANAGED_POLICIES_PER_ROLE);
    expect(managedPolicyCount(plain, retentionRole(plain))).toBeLessThanOrEqual(MANAGED_POLICIES_PER_ROLE);
    expect(Object.keys(engineering.findResources('AWS::IAM::ManagedPolicy'))
      .filter((id) => id.startsWith('RetentionWorkerRetentionUpkeepPolicy'))).toStrictEqual([]);
  });
});
