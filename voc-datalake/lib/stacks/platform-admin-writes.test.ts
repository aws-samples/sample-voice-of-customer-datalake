/**
 * The writes of what every workspace shares are a platform admin's, checked live (docs/multi-workspace.md,
 * "Per-workspace configuration"; lambda/shared/platform_admin_gate.py): `PUT /settings/appearance` on the settings
 * API and the alert writes on the logs API. Each Lambda reads the caller's groups and account in its user pool, so
 * each has `USER_POOL_ID` and Cognito's two reads, and no Cognito write.
 *
 * The settings API's resolved-problems routes act in the caller's workspace (lambda/shared/request_workspace.py), so it
 * also reads voc-workspaces' `WS#*` rows and writes a platform admin's entry audit row in `AUDIT#WS#*` only
 * (lib/utils/workspace-resolution-grants.ts: the stack's one managed policy for it, not the role's own), and nothing
 * else there.
 */
import { describe, it, expect, beforeAll } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { actionsWithPrefix, apiTemplateAllPlugins, policyStatementsOf, serviceEnvironment } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { corePolicyStatementsOf } from '../test-support/core-held-policies';
import {
  DEFAULT_GUARD_READ_CONDITION, IamPolicySchema, MIGRATION_FREEZE_READ_CONDITION, MIGRATION_MARK_READ_CONDITION,
  statementActions,
} from '../test-support/iam-statements';
import { WORKSPACE_AUDIT_PARTITION, WORKSPACE_RESOLUTION_POLICY_ID } from '../utils/workspace-resolution-grants';

const holder: { api?: Template } = {};
const api = (): Template => holder.api ?? (holder.api = apiTemplateAllPlugins());

beforeAll(() => {
  api();
}, SYNTH_TIMEOUT_MS);

const LIVE_CHECK = ['cognito-idp:AdminGetUser', 'cognito-idp:AdminListGroupsForUser'];
const sorted = (actions: string[]): string[] => [...actions].sort((a, b) => a.localeCompare(b));

describe.each([
  ['voc-settings-api', 'SettingsLambdaRole'],
  ['voc-logs-api', 'LogsLambdaRole'],
  ['voc-memory-api', 'MemoryLambdaRole'],
])('%s runs the live platform-admin check', (service, role) => {
  it('names its user pool', () => {
    expect(serviceEnvironment(api(), service).USER_POOL_ID).toBeDefined();
  });

  it("may read the caller's groups and account in Cognito, and change nothing there", () => {
    expect(sorted(actionsWithPrefix(policyStatementsOf(api(), role), 'cognito-idp:'))).toStrictEqual(LIVE_CHECK);
  });
});

describe('voc-settings-api resolves the workspace of a request', () => {
  /** The stack's workspace-resolution policies (one expected), by logical id. */
  const resolutionEntries = () => Object.entries(api().findResources('AWS::IAM::ManagedPolicy'))
    .filter(([id]) => id.startsWith(WORKSPACE_RESOLUTION_POLICY_ID));
  const resolution = () => resolutionEntries().map(([, resource]) => IamPolicySchema.parse(resource).Properties);
  /** The managed policies the settings role attaches (`ManagedPolicyArns`), serialized. */
  const settingsRoleAttaches = (): string => JSON.stringify(Object.entries(api().findResources('AWS::IAM::Role'))
    .find(([id]) => id.startsWith('SettingsLambdaRole'))?.[1]);

  it('names the workspaces table', () => {
    // The same table token the users API's environment carries (lib/stacks/api-engagement-lambdas.ts).
    const table = serviceEnvironment(api(), 'voc-users-api').WORKSPACES_TABLE;
    expect(table).toBeDefined();
    expect(serviceEnvironment(api(), 'voc-settings-api').WORKSPACES_TABLE).toStrictEqual(table);
  });

  it('is attached to the memory role too, which writes nothing in voc-workspaces itself', () => {
    const ids = resolutionEntries().map(([id]) => id);
    const memoryRole = JSON.stringify(Object.entries(api().findResources('AWS::IAM::Role'))
      .find(([id]) => id.startsWith('MemoryLambdaRole'))?.[1]);
    expect(memoryRole).toContain(JSON.stringify({ Ref: ids[0] }));
    const ownWrites = policyStatementsOf(api(), 'MemoryLambdaRole')
      .filter((statement) => statement.resource.includes('Workspaces'));
    expect(ownWrites).toStrictEqual([]);
  });

  it('holds the one workspace-resolution policy, attached to its role', () => {
    const ids = resolutionEntries().map(([id]) => id);
    expect(ids).toHaveLength(1);
    expect(settingsRoleAttaches()).toContain(JSON.stringify({ Ref: ids[0] }));
  });

  it('reads the membership and workspace rows and only appends an entry audit row there', () => {
    const allows = resolution().flatMap((policy) => policy.PolicyDocument.Statement)
      .filter((statement) => (statement.Effect ?? 'Allow') === 'Allow')
      .map((statement) => ({ actions: statementActions(statement), condition: statement.Condition }));
    expect(allows).toStrictEqual([
      // The membership reads, held to the resolver's projections (8.00.00 review, 7d75e223a: never a member's email
      // or name; lambda/shared/workspace.py MEMBER_READ_ATTRIBUTES and META_READ_ATTRIBUTES).
      { actions: ['dynamodb:GetItem'], condition: {
        'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'role', 'status', 'name', 'slug'] },
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['WS#*'] },
        Null: { 'dynamodb:Attributes': 'false' },
        StringEqualsIfExists: { 'dynamodb:Select': 'SPECIFIC_ATTRIBUTES' },
      } },
      // The audit read-back compares the whole row, on its own statement.
      { actions: ['dynamodb:GetItem'],
        condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_AUDIT_PARTITION] } } },
      { actions: ['dynamodb:PutItem'],
        condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WORKSPACE_AUDIT_PARTITION] } } },
      // M3's freeze row, its keys only (M3-2, 7.551.00): every API attaching this policy refuses a deployment write
      // while it stands. A read, so the audit row above stays the only write.
      { actions: ['dynamodb:GetItem'], condition: MIGRATION_FREEZE_READ_CONDITION },
      // And the cut-over's mark (its keys and migrated_to), read while the freeze stands: a write naming the marked
      // workspace is refused too.
      { actions: ['dynamodb:GetItem'], condition: MIGRATION_MARK_READ_CONDITION },
      // And the default slug's guard (M3-2: default's writes refused from the freeze on, mark or no mark).
      { actions: ['dynamodb:GetItem'], condition: DEFAULT_GUARD_READ_CONDITION },
    ]);
  });

  it('writes nothing in voc-workspaces from its own policy, and reads only the workspaces\' listing there', () => {
    // (8.00.00, review retention-06 #1) PUT /settings/retention-windows asks whether any workspace exists: one Query
    // of the listing partition, in the role's VocCoreStack policy (the inline policy is at its 70% size check).
    const own = policyStatementsOf(api(), 'SettingsLambdaRole')
      .filter((s) => s.resource.includes('Workspaces') && s.actions.some((a) => a.startsWith('dynamodb:')));
    expect(own).toStrictEqual([]);
    const listing = corePolicyStatementsOf(api(), 'SettingsLambdaRole', ['SettingsApiCorePolicy'])
      .filter((statement) => statement.Sid === 'QueryWorkspaceListing');
    expect(listing.map((statement) => [statementActions(statement), statement.Condition])).toStrictEqual([[
      ['dynamodb:Query'], { 'ForAllValues:StringEquals': { 'dynamodb:LeadingKeys': ['WORKSPACES'] } }]]);
  });
});
