/**
 * Test support: a VocApiStack role's statements together with those of the customer-managed policies VocCoreStack
 * holds for it (8.00.00, lib/stacks/api-core-policies.ts).
 *
 * Such a policy is made in VocCoreStack's scope (the fixture's dependency stack, `TestDeps`) and attached from the
 * role's side, so the API template shows only an import of its ARN in the role's `ManagedPolicyArns`. A suite that
 * reads a role's grants from the API template alone would go blind to them: api-stack-template.ts `rolePermissionsOf`
 * follows each import ({@link corePolicyStatementsOf}) to the dependency stack's export and reads the policy there.
 */
import type * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import { expect } from 'vitest';
import { z } from 'zod';

import {
  BOARD_WRITES_POLICY_ID, START_WRITES_POLICY_ID, SUPERVISOR_WRITES_POLICY_ID,
} from '../stacks/engineering-core-writes';
import { IamStatementSchema, isAuditRowGuardStatement } from './iam-statements';

/** The engineering roles' VocCoreStack writes policies (their logical ids start so). */
const ENGINEERING_WRITES_POLICY_IDS = [SUPERVISOR_WRITES_POLICY_ID, START_WRITES_POLICY_ID, BOARD_WRITES_POLICY_ID];

/** The dependency stack's template, by the API template synthesized beside it ({@link rememberCoreStack}). */
const coreTemplateLoaders = new WeakMap<Template, () => Template>();
/** One synth of each dependency stack, however many API templates were read beside it. */
const coreTemplates = new WeakMap<cdk.Stack, Template>();

/** Records `core` as the stack that holds `template`'s VocCoreStack policies (api-stack-template.ts synthApiTemplate). */
export function rememberCoreStack(template: Template, core: cdk.Stack): void {
  rememberCoreTemplate(template, () => {
    const synthesized = coreTemplates.get(core) ?? Template.fromStack(core);
    coreTemplates.set(core, synthesized);
    return synthesized;
  });
}

/** Records how to read the template of the stack that holds `template`'s VocCoreStack policies: a run's shared synth
 *  (synth-cache.ts) has the template itself, not the stack. */
export function rememberCoreTemplate(template: Template, load: () => Template): void {
  let loaded: Template | undefined;
  coreTemplateLoaders.set(template, () => {
    loaded ??= load();
    return loaded;
  });
}

/** The dependency stack's template (synthesized once per stack). */
export function coreTemplateOf(template: Template): Template {
  const load = coreTemplateLoaders.get(template);
  expect(load, 'no dependency stack recorded for this template: build it with synthApiTemplate').toBeDefined();
  return load === undefined ? Template.fromJSON({ Resources: {} }) : load();
}

const ImportSchema = z.object({ 'Fn::ImportValue': z.string() });
const RoleSchema = z.object({ Properties: z.object({ ManagedPolicyArns: z.array(z.unknown()).optional() }) });
const OutputSchema = z.object({ Value: z.object({ Ref: z.string() }), Export: z.object({ Name: z.string() }) });
const PolicySchema = z.object({
  Type: z.literal('AWS::IAM::ManagedPolicy'),
  Properties: z.object({ PolicyDocument: z.object({ Statement: z.array(IamStatementSchema) }) }),
});

/** The logical ids, in the dependency stack, of the customer-managed policies the role `roleFragment` (the first role
 *  whose logical id starts with it) imports. */
export function corePolicyIdsOf(template: Template, roleFragment: string): string[] {
  return policyIdsOfRole(template, roleFragment, (id) => id.startsWith(roleFragment));
}

/** {@link corePolicyIdsOf} of the first role whose logical id `picks` (`what` names it in a failure). */
function policyIdsOfRole(template: Template, what: string, picks: (id: string) => boolean): string[] {
  const role = Object.entries(template.findResources('AWS::IAM::Role')).find(([id]) => picks(id));
  expect(role, `no role found for ${what}`).toBeDefined();
  if (role === undefined) return [];
  const imports = (RoleSchema.parse(role[1]).Properties.ManagedPolicyArns ?? [])
    .flatMap((arn) => { const parsed = ImportSchema.safeParse(arn); return parsed.success ? [parsed.data['Fn::ImportValue']] : []; });
  const outputs = Object.values(coreTemplateOf(template).toJSON().Outputs ?? {})
    .flatMap((output) => { const parsed = OutputSchema.safeParse(output); return parsed.success ? [parsed.data] : []; });
  return imports.flatMap((name) => outputs.filter((output) => output.Export.Name === name).map((output) => output.Value.Ref));
}

/** The statements, audit-row Denies left out, of the VocCoreStack policies the role `roleFragment` attaches (only those
 *  whose logical ids start with one of `only`, when given). */
export function corePolicyStatementsOf(template: Template, roleFragment: string,
  only?: readonly string[]): z.infer<typeof IamStatementSchema>[] {
  return policyStatements(template, corePolicyIdsOf(template, roleFragment), only);
}

/**
 * (8.00.00, stream A5) Every statement, the guards' Denies included, of the VocCoreStack writes policy the role whose
 * logical id holds `roleFragment` attaches: the processing stack's engineering roles'
 * (lib/stacks/engineering-core-writes.ts), read as they deploy. None for a template whose dependency stack was not
 * recorded.
 */
export function coreStatementsOfRole(template: Template, roleFragment: string): z.infer<typeof IamStatementSchema>[] {
  // (a per-stack fixture that holds its tables itself records no dependency stack: its policies are its own)
  if (!coreTemplateLoaders.has(template)) return [];
  const resources = coreTemplateOf(template).toJSON().Resources ?? {};
  return policyIdsOfRole(template, roleFragment, (id) => id.includes(roleFragment))
    .filter((id) => ENGINEERING_WRITES_POLICY_IDS.some((prefix) => id.startsWith(prefix))).flatMap((id) => {
    const policy = PolicySchema.safeParse(resources[id]);
    return policy.success ? policy.data.Properties.PolicyDocument.Statement : [];
  });
}

/** The statements, audit-row Denies left out, of the dependency stack's policies `ids` (those whose ids start with one
 *  of `only`, when given). */
function policyStatements(template: Template, ids: readonly string[],
  only?: readonly string[]): z.infer<typeof IamStatementSchema>[] {
  const resources = coreTemplateOf(template).toJSON().Resources ?? {};
  return ids
    .filter((id) => only === undefined || only.some((prefix) => id.startsWith(prefix)))
    .flatMap((id) => {
      const policy = PolicySchema.safeParse(resources[id]);
      return policy.success ? policy.data.Properties.PolicyDocument.Statement : [];
    }).filter((statement) => !isAuditRowGuardStatement(statement));
}
