/**
 * Prototype drafts on the SPA's distribution (lib/stacks/core-cdn.ts; docs/prototype-builder.md, part 2):
 * `/prototypes/*\/drafts/*` is its own behaviour, matched BEFORE `/prototypes/*` (which matches a draft
 * too, and would give it the live policy), read through the same origin, key group and cache as a live
 * prototype, with the narrower draft policy (PROTOTYPE_DRAFT_CSP: no allow-popups, no connect-src) and
 * no CSP function that could widen it.
 */
import { describe, expect, it } from 'vitest';
import { z } from 'zod';

import { CacheBehaviorSchema, synthCoreTemplate } from '../test-support/core-stack-fixture';
import { itemAt, recordAt } from '../test-support/guards';
import { PROTOTYPE_DRAFT_CSP } from '../utils/prototype-csp';

const DRAFTS = '/prototypes/*/drafts/*';
const LIVE = '/prototypes/*';

const BehaviorSchema = CacheBehaviorSchema.extend({
  CachePolicyId: z.unknown().optional(),
  ResponseHeadersPolicyId: z.unknown().optional(),
  AllowedMethods: z.array(z.string()).optional(),
  FunctionAssociations: z.array(z.unknown()).optional(),
});

function behaviors() {
  const distribution = itemAt(Object.values(synthCoreTemplate().findResources('AWS::CloudFront::Distribution')), 0);
  return z.array(BehaviorSchema).parse(recordAt(distribution, 'Properties', 'DistributionConfig')?.CacheBehaviors);
}

function behaviorAt(pattern: string) {
  const found = behaviors().find((behavior) => behavior.PathPattern === pattern);
  if (found === undefined) throw new Error(`no ${pattern} behaviour`);
  return found;
}

describe('the prototype drafts behaviour', () => {
  it('is matched before /prototypes/*', () => {
    const patterns = behaviors().map((behavior) => behavior.PathPattern);
    expect(patterns).toContain(DRAFTS);
    expect(patterns.indexOf(LIVE)).toBeGreaterThan(patterns.indexOf(DRAFTS));
  });

  it('reads through the same origin, key group, cache and methods as a live prototype', () => {
    const draft = behaviorAt(DRAFTS);
    const live = behaviorAt(LIVE);
    const access = (behavior: z.infer<typeof BehaviorSchema>) => ({
      origin: behavior.TargetOriginId, keyGroups: behavior.TrustedKeyGroups, cache: behavior.CachePolicyId,
      methods: behavior.AllowedMethods,
    });
    expect(draft.TrustedKeyGroups).toHaveLength(1);
    expect(access(draft)).toStrictEqual(access(live));
  });

  it('carries the draft policy, overriding the origin, and no CSP function', () => {
    const draft = behaviorAt(DRAFTS);
    const policyRef = z.object({ Ref: z.string() }).parse(draft.ResponseHeadersPolicyId);
    const policy = synthCoreTemplate().findResources('AWS::CloudFront::ResponseHeadersPolicy')[policyRef.Ref];
    expect(recordAt(policy, 'Properties', 'ResponseHeadersPolicyConfig', 'SecurityHeadersConfig',
      'ContentSecurityPolicy')).toStrictEqual({ ContentSecurityPolicy: PROTOTYPE_DRAFT_CSP, Override: true });
    expect(draft.FunctionAssociations ?? []).toStrictEqual([]);
    expect(policyRef).not.toStrictEqual(behaviorAt(LIVE).ResponseHeadersPolicyId);
  });
});

// 3h-S7: a workspace's prototypes, `/ws/<one id>/prototypes/*`, and their drafts, each exactly as the deployment's.
describe("a workspace's prototype and draft behaviours", () => {
  // Exactly one workspace id per pattern (WORKSPACE_ID_PATTERN), never `*`.
  const WS_DRAFTS = `/ws/ws_${'?'.repeat(26)}/prototypes/*/drafts/*`;
  const WS_LIVE = `/ws/ws_${'?'.repeat(26)}/prototypes/*`;
  const served = (behavior: z.infer<typeof BehaviorSchema>) => ({
    origin: behavior.TargetOriginId, keyGroups: behavior.TrustedKeyGroups, cache: behavior.CachePolicyId,
    methods: behavior.AllowedMethods, headers: behavior.ResponseHeadersPolicyId,
    functions: behavior.FunctionAssociations ?? [],
  });

  it("serves a workspace's draft as a draft, matched before its live prototypes", () => {
    const patterns = behaviors().map((behavior) => behavior.PathPattern);
    expect(patterns.indexOf(WS_LIVE)).toBeGreaterThan(patterns.indexOf(WS_DRAFTS));
    expect(served(behaviorAt(WS_DRAFTS))).toStrictEqual(served(behaviorAt(DRAFTS)));
  });

  it("serves a workspace's prototype as the deployment's, its CSP function included, and no other folder", () => {
    expect(served(behaviorAt(WS_LIVE))).toStrictEqual(served(behaviorAt(LIVE)));
    // (beside a workspace's avatars, 3h-S6's own behaviour, and its company logo, core-cdn-logo.ts; core-stack.test.ts)
    expect(behaviors().map((behavior) => behavior.PathPattern).filter((pattern) => pattern.startsWith('/ws/')))
      .toStrictEqual([`/ws/ws_${'?'.repeat(26)}/avatars/*`,
        `/ws/ws_${'?'.repeat(26)}/company-context/design/logo_????????????.*`, WS_DRAFTS, WS_LIVE]);
  });
});
