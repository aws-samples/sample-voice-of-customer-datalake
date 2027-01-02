/**
 * (7.615.00, slice D2b-2) The runtime role's grants for a Kiro key's models listing, out of
 * engineering-runtime.test.ts by concern: its one create-only result row in voc-agents (`KIRO_LISTING#*`, PutItem
 * alone), (8.00.00) a GetItem there for a launch's listed Fable, nothing else, and the hard cap's Deny on
 * `SETTINGS#engineering` as it was (the listing's lock is the Agents API's). (8.00.00) With a role on Kiro, the
 * runtime's role may invoke the inbox router by its name, which tells the listing's starter it ended
 * (lambda/engineering/bus/notices.py); a native deployment grants it nothing.
 */
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import type { Template } from 'aws-cdk-lib/assertions';

import { engineeringOnStack, policyText, runtimeStack } from '../test-support/engineering-runtime-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const StatementsSchema = z.array(z.looseObject({ Sid: z.string().optional(), Resource: z.unknown() }));
const PoliciesSchema = z.array(z.looseObject({
  Type: z.string(),
  Properties: z.looseObject({
    Roles: z.unknown().optional(),
    PolicyDocument: z.looseObject({ Statement: z.unknown().optional() }).optional(),
  }).optional(),
}));
const AGENTS_TABLE = /"Agents[0-9A-F]{8}"/;

/** Every statement of `template`'s policies, inline or managed, that name the role `roleId`. */
function roleStatementsOf(template: Template, roleId: RegExp): Record<string, unknown>[] {
  const policies = PoliciesSchema.parse(Object.values(template.toJSON().Resources ?? {}));
  return policies.filter((resource) => /^AWS::IAM::(Managed)?Policy$/.test(resource.Type)
    && roleId.test(JSON.stringify(resource.Properties?.Roles ?? [])))
    .flatMap((resource) => StatementsSchema.parse(resource.Properties?.PolicyDocument?.Statement ?? []));
}

describe('a Kiro key\'s models listing, on the runtime\'s role', { timeout: SYNTH_TIMEOUT_MS }, () => {
  const on = engineeringOnStack();

  /** Every statement of the policies, inline or managed, that name the supervisor's role. */
  function supervisorStatements(): Record<string, unknown>[] {
    return roleStatementsOf(on.template, /EngineeringSupervisorRole/);
  }

  const statement = (sid: string) => supervisorStatements().find((found) => found.Sid === sid);

  it('writes a Kiro models listing\'s one row create-only: PutItem on KIRO_LISTING#* alone (7.615.00, D2b-2)', () => {
    expect(statement('KiroListingRows')).toMatchObject({
      Effect: 'Allow', Action: 'dynamodb:PutItem',
      Condition: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['KIRO_LISTING#*'] } },
    });
    expect(JSON.stringify(statement('KiroListingRows')?.Resource)).toMatch(AGENTS_TABLE);
    // (the listing's lock stays the Agents API's: the runtime writes nothing under SETTINGS#engineering)
    expect(JSON.stringify(statement('DenyHardCapWrites'))).toMatch(/SETTINGS#engineering/);
    expect(policyText(on.template, 'EngineeringDeliveryRole')).not.toMatch(/KIRO_LISTING/);
  });

  it('holds nothing else on KIRO_LISTING#*: no update or delete; (8.00.00) a GetItem for a launch\'s listed Fable', () => {
    const onListings = supervisorStatements().filter((found) => /KIRO_LISTING/.test(JSON.stringify(found.Condition ?? {})));
    expect(onListings.map((found) => [found.Sid, found.Effect, found.Action])).toStrictEqual([
      ['KiroListingRows', 'Allow', 'dynamodb:PutItem'], ['KiroListingReads', 'Allow', 'dynamodb:GetItem']]);
    expect(JSON.stringify(statement('KiroListingReads')?.Resource)).toMatch(AGENTS_TABLE);
    expect(statement('DenyHardCapWrites')).toMatchObject({
      Effect: 'Deny', Action: ['dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem', 'dynamodb:BatchWriteItem'],
    });
    // (create-only is the put's own attribute_not_exists, which IAM cannot hold: test_kiro_models_run.py pins it)
  });
});

describe('a Kiro listing\'s end, told by the inbox router (8.00.00)', { timeout: SYNTH_TIMEOUT_MS }, () => {
  const told = (template: Template, roleId: RegExp) => roleStatementsOf(template, roleId)
    .filter((found) => found.Sid === 'TellAKiroListingsEnd');

  it('lets the runtime\'s role, and only it, invoke the router by its name where a role runs on Kiro', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true', engineeringHarness: 'kiro:fixer' });
    const [grant, ...more] = told(template, /EngineeringSupervisorRole/);
    expect([grant?.Effect, grant?.Action, more]).toStrictEqual(['Allow', 'lambda:InvokeFunction', []]);
    expect(JSON.stringify(grant?.Resource)).toMatch(/:function:voc-engineering-router"\]\]\}$/);
    expect(told(template, /EngineeringDeliveryRole|EngineeringStartRole/)).toStrictEqual([]);
  });

  it('grants nothing for it on a native deployment (no listing runs there)', () => {
    const { template } = runtimeStack({ engineeringAgents: 'true' });
    expect(JSON.stringify(template.toJSON())).not.toMatch(/TellAKiroListingsEnd/);
  });
});
