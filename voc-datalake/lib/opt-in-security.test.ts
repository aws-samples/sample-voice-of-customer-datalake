/**
 * The paid security opt-ins (TENETS.md tenet 7: off by default, chosen per deployment):
 *
 * - AWS WAF (lib/utils/waf.ts, `-c enableWaf=true`): a CLOUDFRONT-scope web ACL in VocWebSearchStack (us-east-1)
 *   on the SPA distribution (cdk-nag CFR2), and a REGIONAL one on the API stage (APIG3);
 * - the Cognito Plus plan (lib/utils/cognito-plus.ts, `-c cognitoPlus=true`): threat protection in audit mode on
 *   both user pools (COG8);
 * - `-c performanceTier=true` turns on both.
 *
 * Every synth here runs cdk-nag (an unacknowledged finding fails it), so a synth that succeeds with the rule's
 * acknowledgement withdrawn proves the rule passes. The fixed-cost side (exactly which billed resources each flag
 * adds) is lib/fixed-cost-guard.test.ts.
 */
import { Match, Template } from 'aws-cdk-lib/assertions';
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS, type SynthResult } from './test-support/synth-app';
import { byCodeUnit } from './utils/compare';
import { WAF_RATE_LIMIT_PER_5_MIN } from './utils/waf';
import { API_COUNTED_CRS_RULES, CLOUDFRONT_COUNTED_CRS_RULES } from './utils/waf-crs-scope';

const SHAPES = {
  default: synthApp(),
  performanceTier: synthApp({ performanceTier: 'true' }),
  cognitoPlus: synthApp({ cognitoPlus: 'true' }),
  tierWithoutPlus: synthApp({ performanceTier: 'true', cognitoPlus: 'false' }),
  tierWithoutWaf: synthApp({ performanceTier: 'true', enableWaf: 'false' }),
  wafOutsideUsEast1: synthApp({ enableWaf: 'true' }, 'eu-west-1'),
  wafEu: synthApp({ enableWaf: 'true', inferenceScope: 'eu' }, 'eu-west-1'),
} as const;
afterAll(cleanupAssemblyDirs);

const templateOf = (result: SynthResult, stack: string) => Template.fromJSON(result.template(stack));
const core = (result: SynthResult) => templateOf(result, 'VocCoreStack');

const MANAGED_GROUPS = ['AWSManagedRulesAmazonIpReputationList', 'AWSManagedRulesKnownBadInputsRuleSet', 'AWSManagedRulesCommonRuleSet'];

const WebAclRulesSchema = z.array(z.object({
  Name: z.string(),
  Priority: z.number(),
  Action: z.unknown().optional(),
  Statement: z.object({
    RateBasedStatement: z.object({ Limit: z.number(), AggregateKeyType: z.string(), EvaluationWindowSec: z.number() }).optional(),
    ManagedRuleGroupStatement: z.object({
      RuleActionOverrides: z.array(z.object({ Name: z.string(), ActionToUse: z.unknown() })).optional(),
    }).optional(),
  }),
}));

/** The rules of the one web ACL in `stack`. */
function webAclRules(result: SynthResult, stack: string): z.infer<typeof WebAclRulesSchema> {
  const acls = Object.values(templateOf(result, stack).findResources('AWS::WAFv2::WebACL'));
  expect(acls).toHaveLength(1);
  return WebAclRulesSchema.parse(acls[0]?.Properties?.Rules);
}

/** The stacks of a synth that hold any web ACL, sorted (the synth's own stack order is not a contract). */
const stacksWithWebAcl = (result: SynthResult): string[] => result.stackNames
  .filter((stack) => Object.keys(templateOf(result, stack).findResources('AWS::WAFv2::WebACL')).length > 0)
  .sort(byCodeUnit);

/** A pool's base name (`ctx.uniqueName(...)` in core-auth.ts / core-board-auth.ts) -> the key these cases use. */
const POOL_KEYS = [['voc-user-pool', 'VocUserPool'], ['voc-board-user-pool', 'VocBoardUserPool']] as const;

/** Which pool this is, by its UserPoolName (a logical id's hash suffix is not a stable key). */
function poolKey(userPoolName: unknown): string {
  const rendered = String(JSON.stringify(userPoolName));
  const match = POOL_KEYS.find(([baseName]) => rendered.includes(baseName));
  if (match === undefined) throw new Error(`Unknown user pool name ${rendered}`);
  return match[1];
}

/** Each pool's [UserPoolTier, threat-protection mode] by pool. */
function poolPlans(result: SynthResult): Record<string, [unknown, unknown]> {
  const pools = core(result).findResources('AWS::Cognito::UserPool');
  return Object.fromEntries(Object.values(pools).map((pool) => [
    poolKey(pool.Properties?.UserPoolName),
    [pool.Properties?.UserPoolTier, pool.Properties?.UserPoolAddOns?.AdvancedSecurityMode],
  ]));
}

describe('the default synth', () => {
  it('has no web ACL anywhere and no WebACLId on the SPA distribution', () => {
    expect(stacksWithWebAcl(SHAPES.default)).toStrictEqual([]);
    const [distribution] = Object.values(core(SHAPES.default).findResources('AWS::CloudFront::Distribution'));
    expect(distribution?.Properties?.DistributionConfig?.WebACLId).toBeUndefined();
  });

  it('keeps both user pools on Essentials, threat protection off', () => {
    expect(poolPlans(SHAPES.default)).toStrictEqual({
      VocUserPool: ['ESSENTIALS', undefined], VocBoardUserPool: ['ESSENTIALS', undefined],
    });
  });
});

describe('-c performanceTier=true', () => {
  const tier = SHAPES.performanceTier;

  it('puts both user pools on Plus with threat protection in audit mode (it never blocks a sign-in)', () => {
    expect(poolPlans(tier)).toStrictEqual({ VocUserPool: ['PLUS', 'AUDIT'], VocBoardUserPool: ['PLUS', 'AUDIT'] });
  });

  it('creates the CLOUDFRONT-scope web ACL in VocWebSearchStack, and the SPA distribution uses it', () => {
    expect(stacksWithWebAcl(tier)).toStrictEqual(['VocApiStack', 'VocWebSearchStack']);
    const cloudFrontAcls = templateOf(tier, 'VocWebSearchStack').findResources('AWS::WAFv2::WebACL', {
      Properties: { Scope: 'CLOUDFRONT', DefaultAction: { Allow: {} } },
    });
    expect(Object.keys(cloudFrontAcls)).toStrictEqual(['FrontendWebAcl']);
    // Same region: a plain CloudFormation export, read by Core with Fn::ImportValue.
    const distributions = core(tier).findResources('AWS::CloudFront::Distribution', {
      Properties: { DistributionConfig: Match.objectLike({ WebACLId: { 'Fn::ImportValue': Match.stringLikeRegexp('FrontendWebAcl') } }) },
    });
    expect(Object.keys(distributions)).toHaveLength(1);
  });

  it('associates a REGIONAL web ACL with the API v1 stage', () => {
    const api = templateOf(tier, 'VocApiStack');
    expect(Object.keys(api.findResources('AWS::WAFv2::WebACL', { Properties: { Scope: 'REGIONAL' } }))).toStrictEqual(['ApiWebAcl']);
    const associations = api.findResources('AWS::WAFv2::WebACLAssociation', {
      Properties: {
        ResourceArn: { 'Fn::Join': ['', Match.arrayWith([Match.stringLikeRegexp('/stages/$'), { Ref: Match.stringLikeRegexp('^VocAnalyticsApiDeploymentStagev1') }])] },
        WebACLArn: { 'Fn::GetAtt': ['ApiWebAcl', 'Arn'] },
      },
    });
    expect(Object.keys(associations)).toStrictEqual(['ApiWebAclAssociation']);
  });

  it.each([
    ['VocWebSearchStack', WAF_RATE_LIMIT_PER_5_MIN.cloudFront, [...CLOUDFRONT_COUNTED_CRS_RULES], 'BlockQueryRfiOutsideOAuthConsent'],
    ['VocApiStack', WAF_RATE_LIMIT_PER_5_MIN.api, [...API_COUNTED_CRS_RULES], 'BlockCountedCrsOnPublicRoutes'],
  ] as const)('%s web ACL: IP reputation, a per-IP rate limit, Known bad inputs, the CRS and its scope rule', (stack, limit, counted, scopeRule) => {
    const rules = webAclRules(tier, stack);
    expect(rules.map((rule) => [rule.Priority, rule.Name])).toStrictEqual([
      [0, MANAGED_GROUPS[0]], [1, 'RateLimitPerIp'], [2, MANAGED_GROUPS[1]], [3, MANAGED_GROUPS[2]], [4, scopeRule],
    ]);
    expect(rules[1]?.Statement.RateBasedStatement).toMatchObject({ Limit: limit, AggregateKeyType: 'IP', EvaluationWindowSec: 300 });
    const crs = rules[3]?.Statement.ManagedRuleGroupStatement;
    expect((crs?.RuleActionOverrides ?? []).map((override) => [override.Name, override.ActionToUse]))
      .toStrictEqual(counted.map((name) => [name, { Count: {} }]));
    expect(rules[4]?.Action).toStrictEqual({ Block: {} });
  });
});

describe('WAF logging (lib/utils/waf-logging.ts)', () => {
  const LoggingSchema = z.object({
    ResourceArn: z.unknown(),
    LogDestinationConfigs: z.array(z.unknown()).length(1),
    RedactedFields: z.array(z.union([
      z.strictObject({ SingleHeader: z.strictObject({ Name: z.string() }) }),
      z.strictObject({ UriPath: z.strictObject({}) }),
      z.strictObject({ QueryString: z.strictObject({}) }),
    ])),
  });
  const wafLogGroups = (result: SynthResult, stack: string) => Object.values(templateOf(result, stack)
    .findResources('AWS::Logs::LogGroup'))
    // (a log group CDK names itself carries no LogGroupName, and JSON.stringify(undefined) is no string: read it as null)
    .filter((group) => JSON.stringify(group.Properties?.LogGroupName ?? null).includes('aws-waf-logs-'));

  it('is absent from the default synth: no logging configuration and no aws-waf-logs- group in any stack', () => {
    for (const stack of SHAPES.default.stackNames) {
      expect(Object.keys(templateOf(SHAPES.default, stack).findResources('AWS::WAFv2::LoggingConfiguration'))).toStrictEqual([]);
      expect(wafLogGroups(SHAPES.default, stack)).toStrictEqual([]);
    }
  });

  const WAF_ACLS = [
    ['VocWebSearchStack', 'FrontendWebAcl', 'voc-frontend-waf'],
    ['VocApiStack', 'ApiWebAcl', 'voc-api-waf'],
  ] as const;
  /** The stack holding each ACL's log group: the CloudFront ACL's beside it, the API ACL's in VocCoreStack (8.00.00,
   *  off VocApiStack's resource budget; same account and region, waf-logging.ts `logWebAcl`). */
  const WAF_LOG_GROUP_STACK: Readonly<Record<(typeof WAF_ACLS)[number][0], string>> = {
    VocWebSearchStack: 'VocWebSearchStack', VocApiStack: 'VocCoreStack',
  };
  const wafLogging = (stack: string, acl: string) => {
    const configs = templateOf(SHAPES.performanceTier, stack).findResources('AWS::WAFv2::LoggingConfiguration');
    return { names: Object.keys(configs), logging: LoggingSchema.parse(configs[`${acl}Logging`]?.Properties) };
  };

  it.each(WAF_ACLS)('%s logs %s alone, its credentials and bearer ids redacted', (stack, acl) => {
    const { names, logging } = wafLogging(stack, acl);
    expect(names).toStrictEqual([`${acl}Logging`]);
    expect(logging.ResourceArn).toStrictEqual({ 'Fn::GetAtt': [acl, 'Arn'] });
    // The ballot's session id, a review link's id, an OAuth code and the email tokens ride the path, the query or
    // (the SPA's same-origin requests) the Referer: none of them reaches a WAF log (api-access-log.ts, DATA-3).
    expect(logging.RedactedFields).toStrictEqual([
      { SingleHeader: { Name: 'authorization' } }, { SingleHeader: { Name: 'cookie' } },
      { SingleHeader: { Name: 'referer' } }, { UriPath: {} }, { QueryString: {} },
    ]);
  });

  it.each(WAF_ACLS)('%s sends %s to its aws-waf-logs- group by the ARN WAF takes', (stack, acl, baseName) => {
    // The group's ARN without `:*` (WAF refuses the CloudFormation `Arn` form) and in the ACL's own region.
    const destination = JSON.stringify(wafLogging(stack, acl).logging.LogDestinationConfigs[0]);
    expect(destination).toContain(`:log-group:aws-waf-logs-${baseName}-`);
    expect(destination).not.toContain(':*');
  });

  it.each(WAF_ACLS)('%s keeps one aws-waf-logs- group (for %s) for a month', (stack, _acl, baseName) => {
    const groups = wafLogGroups(SHAPES.performanceTier, WAF_LOG_GROUP_STACK[stack]);
    expect(groups).toHaveLength(1);
    // The operational retention (lib/utils/log-retention.ts LOG_RETENTION, one month), never kept forever.
    expect(groups[0]?.Properties?.RetentionInDays).toBe(30);
    expect(JSON.stringify(groups[0]?.Properties?.LogGroupName)).toContain(`aws-waf-logs-${baseName}-`);
  });

  it('is off with the WAF: -c performanceTier=true -c enableWaf=false logs nothing', () => {
    for (const stack of SHAPES.tierWithoutWaf.stackNames) {
      expect(Object.keys(templateOf(SHAPES.tierWithoutWaf, stack).findResources('AWS::WAFv2::LoggingConfiguration'))).toStrictEqual([]);
    }
  });

  it('keeps the CloudFront ACL\'s log group in us-east-1 with the app elsewhere (VocWebSearchStack)', () => {
    expect(wafLogGroups(SHAPES.wafOutsideUsEast1, 'VocWebSearchStack')).toHaveLength(1);
    // VocCoreStack, in the app's region, holds the API ACL's group alone.
    expect(wafLogGroups(SHAPES.wafOutsideUsEast1, 'VocCoreStack')
      .map((group) => JSON.stringify(group.Properties?.LogGroupName))).toStrictEqual([
      expect.stringContaining('aws-waf-logs-voc-api-waf-'),
    ]);
  });

  it('holds no aws-waf-logs- group in VocApiStack: the API ACL\'s is VocCoreStack\'s', () => {
    expect(wafLogGroups(SHAPES.performanceTier, 'VocApiStack')).toStrictEqual([]);
  });

  it('keeps no request record outside the EU under -c inferenceScope=eu: the API ACL logs, the CloudFront one not', () => {
    const configs = (stack: string) => Object.keys(templateOf(SHAPES.wafEu, stack)
      .findResources('AWS::WAFv2::LoggingConfiguration'));
    expect(stacksWithWebAcl(SHAPES.wafEu)).toStrictEqual(['VocApiStack', 'VocWebSearchStack']);
    expect([configs('VocApiStack'), configs('VocWebSearchStack')]).toStrictEqual([['ApiWebAclLogging'], []]);
    expect(wafLogGroups(SHAPES.wafEu, 'VocWebSearchStack')).toStrictEqual([]);
  });
});

describe('-c performanceTier=true -c cognitoPlus=false', () => {
  it('leaves the pools on Essentials while the tier still adds the web ACLs (an own flag set to false wins)', () => {
    expect(poolPlans(SHAPES.tierWithoutPlus)).toStrictEqual({
      VocUserPool: ['ESSENTIALS', undefined], VocBoardUserPool: ['ESSENTIALS', undefined],
    });
    expect(stacksWithWebAcl(SHAPES.tierWithoutPlus)).toStrictEqual(['VocApiStack', 'VocWebSearchStack']);
  });
});

describe('-c performanceTier=true -c enableWaf=false', () => {
  it('adds no web ACL while the tier still moves the pools to Plus', () => {
    expect(stacksWithWebAcl(SHAPES.tierWithoutWaf)).toStrictEqual([]);
    expect(poolPlans(SHAPES.tierWithoutWaf)).toStrictEqual({ VocUserPool: ['PLUS', 'AUDIT'], VocBoardUserPool: ['PLUS', 'AUDIT'] });
  });
});

describe('the MCP OAuth loopback callback (RFC 8252) with WAF on', () => {
  it('only counts the query-argument RFI rule on both ACLs, so /oauth/authorize?redirect_uri=http://127.0.0.1:… passes', () => {
    for (const stack of ['VocApiStack', 'VocWebSearchStack']) {
      const crs = webAclRules(SHAPES.performanceTier, stack)[3]?.Statement.ManagedRuleGroupStatement;
      expect((crs?.RuleActionOverrides ?? []).map((override) => override.Name)).toContain('GenericRFI_QUERYARGUMENTS');
    }
  });
});

describe('-c cognitoPlus=true alone', () => {
  it('moves both pools to Plus and adds no web ACL', () => {
    expect(poolPlans(SHAPES.cognitoPlus)).toStrictEqual({ VocUserPool: ['PLUS', 'AUDIT'], VocBoardUserPool: ['PLUS', 'AUDIT'] });
    expect(stacksWithWebAcl(SHAPES.cognitoPlus)).toStrictEqual([]);
  });
});

describe('-c enableWaf=true with the app outside us-east-1', () => {
  const eu = SHAPES.wafOutsideUsEast1;

  it('keeps the CLOUDFRONT web ACL in us-east-1 and reads its ARN into Core through the cross-region reader', () => {
    expect(eu.stackNames).toContain('VocWebSearchStack');
    expect(stacksWithWebAcl(eu)).toStrictEqual(['VocApiStack', 'VocWebSearchStack']);
    expect(Object.keys(core(eu).findResources('Custom::CrossRegionExportReader'))).toHaveLength(1);
    const [distribution] = Object.values(core(eu).findResources('AWS::CloudFront::Distribution'));
    expect(JSON.stringify(distribution?.Properties?.DistributionConfig?.WebACLId)).toMatch(/ExportsReader/);
  });

  it('leaves the Cognito pools on Essentials (enableWaf is not cognitoPlus)', () => {
    expect(poolPlans(eu)).toStrictEqual({ VocUserPool: ['ESSENTIALS', undefined], VocBoardUserPool: ['ESSENTIALS', undefined] });
  });
});

describe('flag parsing', () => {
  it.each(['enableWaf', 'cognitoPlus'])('refuses a typo in -c %s, even with the performance tier on', (key) => {
    expect(() => synthApp({ [key]: 'ture', performanceTier: 'true' })).toThrow(new RegExp(`Unrecognized ${key} context value`));
  }, SYNTH_TIMEOUT_MS);
});
