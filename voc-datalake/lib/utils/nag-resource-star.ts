/**
 * cdk-nag `AwsSolutions-IAM5[Resource::*]`, acknowledged per POLICY rather than per stack.
 *
 * Why. The Comprehend/Translate suppression used to be a stack-level `Resource::*` entry
 * on the Ingestion, Processing and API stacks. cdk-nag reports one `Resource::*` finding per policy whatever
 * the action, so that entry silenced EVERY `"*"` grant in those stacks: Step Functions log delivery, the
 * BucketDeployment invalidation, the event-source `ListStreams`, and whatever came next. This helper puts
 * the acknowledgement only on a policy whose every `"*"` action is in the reviewed list
 * (resource-star-actions.ts), and its reason names those actions, so the acknowledgement says what was
 * accepted and an unlisted `"*"` grant is reported.
 *
 * Skipped: a policy whose `Resource::*` is already acknowledged on it or an ancestor (the marketplace,
 * Service Quotas, logs diagnostics, browser and model-agreement grants keep their hand-written reasons;
 * the nearer acknowledgement would leave this one unused).
 *
 * Limits: it reads each policy document when it is called, so call it after the stack is fully built. A
 * `"*"` statement added to an already-acknowledged policy LATER (an Aspect, a grant made after this call)
 * is covered by that policy's acknowledgement and cdk-nag stays quiet about it; lib/app-template-gates.test.ts,
 * which reads the final synthesized templates, is the gate that still catches it. Inline (`iam.Policy`) and, since
 * 8.00.00, customer-managed (`iam.ManagedPolicy`) documents are read: voc-retention's listings policy holds its
 * Silver pass's Comprehend grant (lib/stacks/retention-silver-pii.ts).
 */
import type { Stack } from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import { z } from 'zod';

import { byCodeUnit } from './compare';
import { acknowledgeNag, isNagAcknowledged } from './nag-ack';
import { RESOURCE_STAR_ACTIONS, isReviewedResourceStarAction } from './resource-star-actions';

const RULE = 'AwsSolutions-IAM5';
const RESOURCE_STAR_FINDING = 'Resource::*';
const REASON_PREFIX = 'Resource::* holds only reviewed actions that cannot be scoped (lib/utils/resource-star-actions.ts): ';

/** One identity-policy statement, every key the IAM5 check reads (the template gates read it too). */
export const PolicyStatementSchema = z.object({
  Effect: z.string().optional(),
  Action: z.union([z.string(), z.array(z.string())]).optional(),
  NotAction: z.unknown().optional(),
  // (absent on a Deny with NotResource: the workspace delete's parameter Deny, workspace-delete-parameters.ts)
  Resource: z.unknown().optional(),
  NotResource: z.unknown().optional(),
  Condition: z.unknown().optional(),
});
const DocumentSchema = z.object({ Statement: z.array(PolicyStatementSchema).optional() });

const isStar = (resource: unknown) => resource === '*' || (Array.isArray(resource) && resource.includes('*'));

type Statement = z.infer<typeof PolicyStatementSchema>;

/** One statement's `"*"` actions ([] when it grants none), or null when it must surface as a finding. */
function statementStarActions(statement: Statement): string[] | null {
  if ((statement.Effect ?? 'Allow') !== 'Allow') return [];
  // An Allow with NotAction / NotResource is never "reviewed": leave the finding to cdk-nag.
  if (statement.NotAction !== undefined || statement.NotResource !== undefined) return null;
  if (!isStar(statement.Resource)) return [];
  const listed = typeof statement.Action === 'string' ? [statement.Action] : statement.Action ?? [];
  return listed.every((action) => isReviewedResourceStarAction(action, statement.Condition)) ? listed : null;
}

/** An identity policy whose document the helper reads. */
type IdentityPolicy = iam.Policy | iam.ManagedPolicy;

/** The `"*"` actions of `policy`, or null when one of them is not reviewed (the finding must surface). */
function reviewedStarActions(policy: IdentityPolicy): string[] | null {
  const statements = DocumentSchema.parse(policy.document.toJSON() ?? {}).Statement ?? [];
  const actions = new Set<string>();
  for (const statement of statements) {
    const star = statementStarActions(statement);
    if (star === null) return null;
    star.forEach((action) => actions.add(action));
  }
  return [...actions].sort(byCodeUnit);
}

/** Whether the policy's CloudFormation resource already has `Resource::*` acknowledged (on it or an ancestor). */
function alreadySuppressed(policy: IdentityPolicy): boolean {
  return isNagAcknowledged(policy.node.defaultChild ?? policy, `${RULE}[${RESOURCE_STAR_FINDING}]`);
}

/** Suppress `Resource::*` on every policy of `stack` whose `"*"` grants are all reviewed. */
export function suppressReviewedResourceStar(stack: Stack): void {
  for (const construct of stack.node.findAll()) {
    if (!(construct instanceof iam.Policy || construct instanceof iam.ManagedPolicy) || alreadySuppressed(construct)) {
      continue;
    }
    const actions = reviewedStarActions(construct);
    if (actions === null || actions.length === 0) continue;
    const reasons = [...new Set(actions.map((action) => RESOURCE_STAR_ACTIONS[action]?.reason ?? ''))];
    acknowledgeNag(construct, [{
      id: RULE,
      reason: `${REASON_PREFIX}${actions.join(', ')}. ${reasons.join(' | ')}`,
      findings: [RESOURCE_STAR_FINDING],
    }]);
  }
}
