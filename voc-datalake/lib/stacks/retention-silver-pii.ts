/**
 * (8.00.00, the owner's decision of 2026-12-27) What voc-retention's strict pass over a pending window's Silver
 * versions needs (lambda/jobs/retention/silver_redaction.py): each version is checked on its own text through the
 * recheck's own path (lambda/shared/pii_recheck.py `rechecked_fields`), so the worker calls what the processor calls
 * for it:
 *
 *  - Comprehend `DetectPiiEntities` (pay per use; Comprehend's detect APIs take no resource ARN, so `"*"`: the
 *    processor's statement, lib/utils/pii-redaction.ts `piiDetectionStatement`, reviewed in resource-star-actions.ts)
 *    and the entity pass turned on (`PII_COMPREHEND=1`) with the deployment's primary language (`PRIMARY_LANGUAGE`,
 *    the enrichment's texts' language);
 *  - for a source whose profile opts in (`pii_llm`), the enrichment surface's built-in model, which the worker pins
 *    (silver_redaction.py `MODEL_SURFACE`), and the e2e profile's line after it: `InvokeModel` only (Converse, no
 *    stream), in the three parts of every Claude grant (lib/utils/claude-model-grant.ts `claudeModelStatementsFor`).
 *    Not the whole allowlist: the role is at IAM's quota of ten managed policies with the engineering agents, so the
 *    shared Claude policies (two) cannot be attached, and the allowlist's eight models in the eu scope would not fit
 *    one policy's 6,144 characters.
 *
 * Both in a policy of their own, `RetentionSilverPassPolicy`, attached to the retention role alone (no other policy of
 * the role has their room; the role keeps to IAM's ten managed policies with the engineering agents, whose knowledge
 * packs' grants joined the engineering policy for it). Each managed policy's size is held under 6,144 by
 * processing-stack-retention.test.ts and, in the eu scope with every opt-in, app-inference-scope.test.ts. No fixed cost.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import type { Construct } from 'constructs';

import { claudeModelStatementsFor } from '../utils/claude-model-grant';
import { readsCustomModelRegistry } from '../utils/custom-models';
import { PII_REDACTION_ENV, piiDetectionStatement } from '../utils/pii-redaction';

/**
 * The models the pass may call: the enrichment surface's built-in model first (lambda/shared/model_config.py
 * `SURFACE_DEFAULTS['enrichment']`), then its line's fallback, the e2e profile's chain (`PROFILE_FALLBACKS`). LOCKSTEP
 * with both, pinned by retention-silver-pii.test.ts.
 */
export const SILVER_PII_MODEL_IDS: readonly string[] = [
  'global.anthropic.claude-haiku-5-5',
  'global.anthropic.claude-haiku-4-5-20251001-v1:0',
];

/** The Sid prefix of the pass's Claude statements (`SilverPiiClaudeProfiles`, …). */
export const SILVER_PII_CLAUDE_SID = 'SilverPiiClaude';

/** The pass's policy (the module docstring) and the worker's environment for it. */
export function grantSilverPiiPass(worker: Construct, role: iam.Role, primaryLanguage: string):
  { policy: iam.ManagedPolicy; environment: Record<string, string> } {
  const policy = new iam.ManagedPolicy(worker, 'RetentionSilverPassPolicy', {
    description: 'The retention worker\'s strict PII pass over a pending window\'s Silver versions: Comprehend and '
      + 'the enrichment surface\'s pinned Claude line',
    roles: [role],
  });
  policy.addStatements(piiDetectionStatement(),
    ...claudeModelStatementsFor(policy, 'invoke', SILVER_PII_MODEL_IDS, SILVER_PII_CLAUDE_SID));
  return { policy, environment: { ...PII_REDACTION_ENV, PRIMARY_LANGUAGE: primaryLanguage } };
}

/** The worker is a Bedrock caller: it reads the custom models' registry as every caller does (the model check's walk
 *  and the surface's allowed set; lib/utils/custom-models.ts), though it calls none of them. */
export function silverPiiPassFunction(fn: lambda.IFunction): void {
  readsCustomModelRegistry(fn);
}
