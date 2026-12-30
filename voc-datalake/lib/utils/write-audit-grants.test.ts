/**
 * The write audit's grants on the APIs that write it in voc-aggregates (8.00.00, G139; lib/utils/write-audit-grants.ts,
 * lambda/shared/write_audit.py): each role can put its deployment rows there, the table its middleware names is in its
 * environment, and its put is held to `AUDIT#write#*` where the role's PutItem was not already table-wide (the audit-row
 * guard then keeps it from every other `AUDIT#` partition: lib/utils/audit-row-guard.test.ts).
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';
import { apiTemplate } from '../test-support/api-stack-template';
import { corePolicyStatementsOf } from '../test-support/core-held-policies';
import { allowedWithConditions } from '../test-support/iam-statements';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { LambdaEnvironmentSchema } from '../test-support/template-resources';
import { WRITE_AUDIT_PARTITION } from './write-audit-grants';

/** The roles whose put of their write audit rows is held to `AUDIT#write#*` (their PutItem on voc-aggregates was not
 *  table-wide), by logical-id prefix. */
const PINNED_WRITERS = ['DataExplorerLambdaRole', 'FeedbackEditLambdaRole', 'MemoryLambdaRole', 'RadarLambdaRole',
  'S3ImportLambdaRole'];
/** The roles that put them through the table-wide PutItem they already held for their own rows. */
const TABLE_WRITERS = ['IntegrationsLambdaRole', 'ManualImportLambdaRole', 'ScrapersLambdaRole', 'UsersLambdaRole'];

const FunctionSchema = z.object({ Properties: z.object({
  Role: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.string()]) }),
  Environment: LambdaEnvironmentSchema.optional(),
}) });

/** The one role whose logical id starts with `prefix`, and its functions' environments. */
function roleOf(prefix: string): { roleId: string; environments: Record<string, unknown>[] } {
  const roleIds = Object.keys(apiTemplate().findResources('AWS::IAM::Role')).filter((id) => id.startsWith(prefix));
  expect(roleIds, prefix).toHaveLength(1);
  const roleId = roleIds.join('');
  const environments = Object.values(apiTemplate().findResources('AWS::Lambda::Function'))
    .map((resource) => FunctionSchema.safeParse(resource).data?.Properties)
    .filter((props) => props?.Role['Fn::GetAtt'][0] === roleId)
    .map((props) => props?.Environment?.Variables ?? {});
  return { roleId, environments };
}

const PINNED = { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [WRITE_AUDIT_PARTITION] } };

describe('the write audit in voc-aggregates (8.00.00, G139)', () => {
  beforeAll(() => { apiTemplate(); }, SYNTH_TIMEOUT_MS);

  const aggregatesPuts = (roleId: string) => allowedWithConditions(apiTemplate(), roleId)
    .filter((s) => s.actions.includes('dynamodb:PutItem') && s.resource.includes('Aggregates'));

  it.each(PINNED_WRITERS)('%s puts its rows there by a PutItem held to AUDIT#write#*', (prefix) => {
    expect(aggregatesPuts(roleOf(prefix).roleId).map((s) => [s.actions, s.condition]))
      .toContainEqual([['dynamodb:PutItem'], PINNED]);
  });

  it.each(TABLE_WRITERS)('%s puts its rows there by its table-wide PutItem', (prefix) => {
    expect(aggregatesPuts(roleOf(prefix).roleId).map((s) => s.condition)).toContain(undefined);
  });

  it('the Agents API puts its rows there by its own VocCoreStack policy, held to AUDIT#write#* (its inline policy at its size check)', () => {
    const puts = corePolicyStatementsOf(apiTemplate(), 'AgentsLambdaRole', ['AgentsApiWriteAuditPolicy']);
    expect(puts.map((s) => [s.Action, s.Condition])).toStrictEqual([['dynamodb:PutItem', PINNED]]);
    expect(JSON.stringify(puts.map((s) => s.Resource))).toContain('Aggregates');
  });

  it.each([...PINNED_WRITERS, ...TABLE_WRITERS, 'AgentsLambdaRole'])('%s: every one of its functions names the table', (prefix) => {
    const { environments } = roleOf(prefix);
    expect(environments.length).toBeGreaterThan(0);
    expect(environments.every((env) => 'AGGREGATES_TABLE' in env)).toBe(true);
  });
});
