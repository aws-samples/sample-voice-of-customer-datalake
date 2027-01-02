/**
 * VocApiStack's roles' customer-managed policies that live in VocCoreStack (8.00.00).
 *
 * VocApiStack is at its resource ceiling (api-engagement-budget.test.ts, api-stack-snapstart.test.ts), and the Agents
 * API's and the workspaces API's inline policies were past the 70% size check (api-stack-mcp.test.ts). A
 * customer-managed policy made in VocCoreStack costs VocApiStack no resource (the role names the policy's ARN, an
 * import of VocCoreStack's export) and takes its statements off the role's inline policy. The realtime publish
 * policies are the precedent (core-realtime.ts, lib/utils/realtime.ts): made in VocCoreStack, attached from the role's
 * side (`ManagedPolicyArns`), never from the policy's (`Roles`), which would make VocCoreStack reference VocApiStack.
 *
 * What may go there: statements that name VocCoreStack's own resources, or ARNs built from deterministic names
 * (lib/utils/function-names.ts, `ctx.uniqueName`). VocCoreStack deploys first, so a statement naming a resource of
 * VocProcessingStack or VocApiStack stays inline (CDK refuses the cycle at synth). Statements that write a table the
 * audit-row guard covers stay inline too (lib/utils/audit-row-guard.ts would give the policy its own Denies), but for
 * a policy the guard names a writer of its one partition, which then holds its own Denies (8.00.00, G139: the Agents
 * API's write audit put, `AgentsApiWriteAuditPolicy`; the pin form lookup policy is the precedent).
 *
 * The policy is made in VocCoreStack's scope by the VocApiStack builder that attaches it: VocCoreStack is found from a
 * VocCoreStack resource VocApiStack already takes (its KMS key), so the statements are built next to the role's other
 * grants, from the same props, and no new prop crosses the stacks. A policy is made once per id and its exports stay
 * as long as the feature that needs it is on: a statement that depends on a narrower flag joins a policy that is always
 * there with its feature, so switching that flag changes the policy's content, never an export (an export still
 * imported cannot be removed: docs/deployment.md, "Turning it off after it was on").
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as kms from 'aws-cdk-lib/aws-kms';

/** What finding VocCoreStack takes: VocApiStack itself and a VocCoreStack resource it was given (its KMS key). */
interface CoreLookup {
  readonly stack: cdk.Stack;
  readonly props: { readonly kmsKey: kms.IKey };
}

/** VocCoreStack, as the stack of the KMS key VocApiStack takes from it (the test fixture's dependency stack). */
export function coreStackOf(ctx: CoreLookup): cdk.Stack {
  const core = cdk.Stack.of(ctx.props.kmsKey);
  if (core === ctx.stack) {
    throw new Error('VocApiStack\'s KMS key is VocCoreStack\'s: a key of VocApiStack itself cannot hold the roles\' '
      + 'VocCoreStack policies');
  }
  return core;
}

/**
 * The customer-managed policy `id` in VocCoreStack (made on the first call, found on the next), attached by `role`
 * (its `ManagedPolicyArns`). `description` is the policy's own, in IAM.
 */
export function corePolicyFor(ctx: CoreLookup, role: iam.IRole, id: string,
  description: string): iam.ManagedPolicy {
  const core = coreStackOf(ctx);
  const found = core.node.tryFindChild(id);
  const policy = found instanceof iam.ManagedPolicy ? found : new iam.ManagedPolicy(core, id, { description });
  role.addManagedPolicy(policy);
  return policy;
}
