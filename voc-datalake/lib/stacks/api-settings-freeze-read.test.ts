/**
 * The Settings API reads M3's freeze row (7.475.00): default's own whole-source erasure is refused while the row stands
 * (lambda/shared/erasure_scope.py `whole_source_in`), so the role may GetItem that one partition's
 * keys and nothing else of it, never a write there (workspace-resolution-grants.ts `migrationFreezeReadStatement`),
 * in a customer-managed policy of its own: the role's inline policy keeps no voc-workspaces statement.
 */
import { beforeAll, describe, expect, it } from 'vitest';

import { apiTemplate } from '../test-support/api-stack-template';
import { IamPolicySchema, MIGRATION_FREEZE_READ_CONDITION } from '../test-support/iam-statements';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const ROLE = 'SettingsLambdaRole';
const POLICY = 'SettingsLambdaMigrationFreezeRead';

beforeAll(() => {
  apiTemplate();
}, SYNTH_TIMEOUT_MS);

describe('Settings role: M3\'s freeze row', () => {
  it('may read its keys alone, by GetItem, and write nothing there', () => {
    // addManagedPolicy names the policy in the role's ManagedPolicyArns (a Ref), not in the policy's Roles.
    const policies = Object.entries(apiTemplate().findResources('AWS::IAM::ManagedPolicy'))
      .filter(([id]) => id.startsWith(POLICY));
    expect(policies.map(([id]) => id)).toHaveLength(1);
    const [[policyId, policy]] = policies;
    const role = JSON.stringify(Object.entries(apiTemplate().findResources('AWS::IAM::Role'))
      .find(([id]) => id.startsWith(ROLE))?.[1]);
    expect(role).toContain(JSON.stringify({ Ref: policyId }));
    const freeze = IamPolicySchema.parse(policy).Properties.PolicyDocument.Statement
      .filter((statement) => JSON.stringify(statement.Condition ?? {}).includes('MIGRATION#freeze'));
    expect(freeze.map((statement) => ({ actions: [statement.Action].flat(), condition: statement.Condition })))
      .toStrictEqual([{ actions: ['dynamodb:GetItem'], condition: MIGRATION_FREEZE_READ_CONDITION }]);
  });
});
