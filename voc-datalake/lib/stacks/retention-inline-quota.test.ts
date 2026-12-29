/**
 * voc-retention's role against IAM's inline quota as a DEPLOY meets it (2026-12-29: VocProcessingStack's update rolled
 * back, `RetentionWorker/RetentionRole/ObjectWritesPolicy` CREATE_FAILED "Maximum policy size of 10240 bytes
 * exceeded"). IAM checks the SUM of a role's inline policies (whitespace excluded, every ARN resolved) at each
 * PutRolePolicy, so two things must hold:
 *  - the sum fits, measured on the whole app as the production deployment builds it and as every feature builds it,
 *    each intrinsic resolved to the string it becomes (test-support/resolved-policy.ts), not estimated;
 *  - every update reaches it in an order whose every step fits: the role's other inline policies wait for its default
 *    policy. CloudFormation otherwise writes them in parallel, and a release that MOVES statements out of the default
 *    policy into another (8.00.00's object writes) creates the new policy while the deployed default still holds them:
 *    the 2026-12-25 install's default (7,913 characters) and the new object writes (2,706) made 10,619. With the wait,
 *    the default shrinks first. The worker's function waits for them too, so its code never runs without its writes.
 * The fixture's size checks (processing-stack-retention.test.ts) stay; this suite judges the deployed shapes.
 */
import { afterAll, beforeAll, describe, expect, it } from 'vitest';

import { ALL_FEATURES_CONTEXT } from '../test-support/all-features-context';
import { isRecord } from '../test-support/guards';
import { resolvedInlinePolicies, type InlinePolicySize } from '../test-support/resolved-policy';
import {
  cleanupAssemblyDirs, synthApp, SYNTH_ACCOUNT, SYNTH_REGION, SYNTH_TIMEOUT_MS, type SynthResult,
} from '../test-support/synth-app';

/** IAM's quota on a role's inline policies together, in characters. */
const INLINE_POLICY_LIMIT = 10240;
const STACK = 'VocProcessingStack';

/** The production deployment's context (its domain and zone replaced by placeholders of the same kind): data
 *  protection, the email inbox, workspace-native, and every default (engineering agents, voice personas, web search). */
const PRODUCTION_CONTEXT = {
  region: 'us-east-1', protectData: true, inboundEmailDomain: 'voc.example.com',
  inboundEmailHostedZoneId: 'Z0123456789ABCDEFGHIJ', workspacesNative: true,
};

/** Each deployed shape's synth. */
const shapes: [string, SynthResult][] = [];
beforeAll(() => {
  shapes.push(['production', synthApp(PRODUCTION_CONTEXT)], ['all features', synthApp(ALL_FEATURES_CONTEXT)]);
}, SYNTH_TIMEOUT_MS * 2);
afterAll(cleanupAssemblyDirs);

/** `result`'s processing template's resources. */
function resourcesOf(result: SynthResult): Record<string, unknown> {
  const resources = result.template(STACK).Resources;
  return isRecord(resources) ? resources : {};
}

/** The retention role's logical id: the role its worker's function runs as. */
function retentionRole(result: SynthResult): { role: string; worker: Record<string, unknown> } {
  for (const resource of Object.values(resourcesOf(result))) {
    if (!isRecord(resource) || resource.Type !== 'AWS::Lambda::Function' || !isRecord(resource.Properties)) continue;
    const name = JSON.stringify(resource.Properties.FunctionName ?? '');
    const role = isRecord(resource.Properties.Role) ? resource.Properties.Role['Fn::GetAtt'] : undefined;
    if (name.includes('voc-retention-') && Array.isArray(role) && typeof role[0] === 'string') {
      return { role: role[0], worker: resource };
    }
  }
  throw new Error('no voc-retention function in the processing template');
}

/** The retention role's inline policies, measured resolved. */
function inlinePolicies(result: SynthResult): InlinePolicySize[] {
  const templates = Object.fromEntries(result.stackNames.map((stack) => [stack, result.template(stack)]));
  return resolvedInlinePolicies({ templates, account: SYNTH_ACCOUNT, region: SYNTH_REGION }, STACK,
    retentionRole(result).role);
}

describe('voc-retention\'s inline policies, as a deploy writes them', () => {
  it('fit IAM\'s inline quota together in the production and all-features shapes, every ARN resolved', () => {
    for (const [shape, result] of shapes) {
      const policies = inlinePolicies(result);
      const total = policies.reduce((sum, policy) => sum + policy.size, 0);
      const parts = policies.map((policy) => [policy.logicalId, policy.size].join(' ')).join(' + ');
      const percent = (100 * total / INLINE_POLICY_LIMIT).toFixed(1);
      console.info(`${shape}: ${parts} = ${total} of ${INLINE_POLICY_LIMIT} (${percent} %)`);
      expect(policies.length, shape).toBeGreaterThanOrEqual(2);
      expect(total, `${shape}: ${total} of ${INLINE_POLICY_LIMIT}`).toBeLessThan(INLINE_POLICY_LIMIT);
    }
  });

  it('are written after the role\'s default policy, so a statement moved out of it leaves it first', () => {
    for (const [shape, result] of shapes) {
      const policies = inlinePolicies(result);
      const defaultPolicy = policies.find((policy) => /RoleDefaultPolicy[0-9A-F]{8}$/.test(policy.logicalId));
      expect(defaultPolicy, shape).toBeDefined();
      const others = policies.filter((policy) => policy !== defaultPolicy);
      expect(others.filter((policy) => !policy.dependsOn.includes(defaultPolicy?.logicalId ?? '')).map((p) => p.logicalId),
        `${shape}: inline policies CloudFormation may write beside the default policy`).toStrictEqual([]);
    }
  });

  it('are in place before the worker\'s function changes', () => {
    for (const [shape, result] of shapes) {
      const { worker } = retentionRole(result);
      const waits = [worker.DependsOn ?? []].flat();
      expect(inlinePolicies(result).filter((policy) => !waits.includes(policy.logicalId)).map((p) => p.logicalId),
        `${shape}: inline policies the function does not wait for`).toStrictEqual([]);
    }
  });
});
