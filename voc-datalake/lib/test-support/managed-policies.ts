/**
 * Test support: how many customer-managed policies each role of a template attaches, against IAM's quota.
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';

/** IAM's default quota of managed policies attached to one role. */
export const MANAGED_POLICIES_PER_ROLE = 10;

const RoleSchema = z.object({ Properties: z.object({ ManagedPolicyArns: z.array(z.unknown()).optional() }) });
const PolicyRolesSchema = z.object({ Properties: z.object({ Roles: z.array(z.object({ Ref: z.string() })).optional() }) });

/** How many managed policies each role of `template` attaches, by its logical id: its own `ManagedPolicyArns` (the
 *  stacks' shared ones) and the template's policies that name it in their `Roles`. */
export function managedPoliciesPerRole(template: Template): Map<string, number> {
  const counts = new Map<string, number>();
  for (const [id, role] of Object.entries(template.findResources('AWS::IAM::Role'))) {
    counts.set(id, RoleSchema.parse(role).Properties.ManagedPolicyArns?.length ?? 0);
  }
  for (const policy of Object.values(template.findResources('AWS::IAM::ManagedPolicy'))) {
    for (const { Ref } of PolicyRolesSchema.parse(policy).Properties.Roles ?? []) counts.set(Ref, (counts.get(Ref) ?? 0) + 1);
  }
  return counts;
}
