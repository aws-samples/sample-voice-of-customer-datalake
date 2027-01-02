/**
 * `-c requireMfa=true` (lib/utils/require-mfa.ts): the app user pool requires an authenticator-app code (TOTP only:
 * no SMS role, no email codes), allows the password alone as first factor (Cognito refuses a passkey there), and the
 * SPA is told so (`PasskeyAvailable` output and config.json `features.passkey` false). Off, the pool is as before.
 * The board pool is untouched either way. Each synth runs cdk-nag (an unacknowledged finding fails it), so the synth
 * with MFA on, which withdraws the COG2 acknowledgement on the app pool, proves COG2 passes.
 */
import { Template } from 'aws-cdk-lib/assertions';
import { afterAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { buildApiStack } from './test-support/api-stack-template';
import { itemAt } from './test-support/guards';
import { trustsPrincipal } from './test-support/iam-statements';
import { cleanupAssemblyDirs, synthApp, SYNTH_TIMEOUT_MS, type SynthResult } from './test-support/synth-app';
import { REQUIRE_MFA_CONTEXT_KEY } from './utils/require-mfa';

const SHAPES = {
  default: synthApp(),
  requireMfa: synthApp({ [REQUIRE_MFA_CONTEXT_KEY]: 'true' }),
} as const;
afterAll(cleanupAssemblyDirs);

const PoolSchema = z.object({
  UserPoolName: z.unknown(),
  MfaConfiguration: z.string().optional(),
  EnabledMfas: z.array(z.string()).optional(),
  SmsConfiguration: z.unknown().optional(),
  Policies: z.object({ SignInPolicy: z.object({ AllowedFirstAuthFactors: z.array(z.string()) }).optional() }).optional(),
});

/** The app pool's or the board pool's properties, told apart by their UserPoolName. */
function pool(result: SynthResult, baseName: 'voc-user-pool' | 'voc-board-user-pool'): z.infer<typeof PoolSchema> {
  const pools = Object.values(Template.fromJSON(result.template('VocCoreStack')).findResources('AWS::Cognito::UserPool'))
    .map((resource) => PoolSchema.parse(resource.Properties))
    .filter((properties) => JSON.stringify(properties.UserPoolName).includes(`"${baseName}-`));
  expect(pools).toHaveLength(1);
  return itemAt(pools, 0);
}

/** The `PasskeyAvailable` output frontend/scripts/deploy.sh turns into `features.passkey`. */
const passkeyOutput = (result: SynthResult): unknown[] => Object.values(Template.fromJSON(result.template('VocCoreStack'))
  .findOutputs('PasskeyAvailable')).map((output) => output.Value);

/** config.json's `features.passkey`, as the CDK deploy writes it. */
const passkeyFeature = (context: Record<string, unknown>): unknown => z
  .object({ features: z.object({ passkey: z.boolean() }) })
  .parse(buildApiStack(context).runtimeConfig).features.passkey;

describe('the default synth', () => {
  it('leaves MFA off on the app pool and offers the password and a passkey', () => {
    const app = pool(SHAPES.default, 'voc-user-pool');
    expect([app.MfaConfiguration, app.EnabledMfas]).toStrictEqual([undefined, undefined]);
    expect(app.Policies?.SignInPolicy?.AllowedFirstAuthFactors).toStrictEqual(['PASSWORD', 'WEB_AUTHN']);
    expect(passkeyOutput(SHAPES.default)).toStrictEqual(['true']);
  });

  it('tells the SPA passkeys are on', { timeout: SYNTH_TIMEOUT_MS }, () => {
    expect(passkeyFeature({})).toBe(true);
  });
});

describe('-c requireMfa=true', () => {
  const app = pool(SHAPES.requireMfa, 'voc-user-pool');

  it('requires MFA on the app pool with authenticator-app codes only, and no SMS role', () => {
    expect([app.MfaConfiguration, app.EnabledMfas]).toStrictEqual(['ON', ['SOFTWARE_TOKEN_MFA']]);
    expect(app.SmsConfiguration).toBeUndefined();
    // CDK makes an SNS role Cognito assumes only for SMS: none here.
    const roles = Template.fromJSON(SHAPES.requireMfa.template('VocCoreStack')).findResources('AWS::IAM::Role');
    expect(Object.values(roles).filter((role) => trustsPrincipal(role.Properties?.AssumeRolePolicyDocument,
      'cognito-idp.amazonaws.com'))).toStrictEqual([]);
  });

  it('allows the password alone as first factor, since Cognito refuses a passkey in a pool that requires MFA', () => {
    expect(app.Policies?.SignInPolicy?.AllowedFirstAuthFactors).toStrictEqual(['PASSWORD']);
    expect(passkeyOutput(SHAPES.requireMfa)).toStrictEqual(['false']);
  });

  it('tells the SPA passkeys are off', { timeout: SYNTH_TIMEOUT_MS }, () => {
    expect(passkeyFeature({ [REQUIRE_MFA_CONTEXT_KEY]: 'true' })).toBe(false);
  });

  it('leaves the board pool as it was: MFA off, its own first factors', () => {
    expect(pool(SHAPES.requireMfa, 'voc-board-user-pool')).toStrictEqual(pool(SHAPES.default, 'voc-board-user-pool'));
    expect(pool(SHAPES.requireMfa, 'voc-board-user-pool').MfaConfiguration).toBe('OFF');
  });
});

describe('flag parsing', () => {
  it('refuses a typo in -c requireMfa', () => {
    expect(() => synthApp({ [REQUIRE_MFA_CONTEXT_KEY]: 'ture' })).toThrow(/Unrecognized requireMfa context value/);
  }, SYNTH_TIMEOUT_MS);
});
