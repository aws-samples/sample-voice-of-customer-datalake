/**
 * The app user pool's password policy (8.00.00, security finding L3; lib/utils/app-password-policy.ts): at least
 * 15 characters with every character class, with MFA off (the default) and with `-c requireMfa=true`, and every
 * password the repository makes or checks for that pool keeps up with it: the SPA's own check, the admin bootstrap's
 * generated temporary password and the production e2e users' passwords.
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';
import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import { itemAt } from '../test-support/guards';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { REQUIRE_MFA_CONTEXT_KEY } from '../utils/require-mfa';

const APP_POOL = { UserPoolName: Match.objectLike({ 'Fn::Join': ['', Match.arrayWith(['voc-user-pool-'])] }) };
const REPO = join(__dirname, '..', '..');

const PolicySchema = z.object({
  MinimumLength: z.number(),
  RequireLowercase: z.boolean(),
  RequireUppercase: z.boolean(),
  RequireNumbers: z.boolean(),
  RequireSymbols: z.boolean(),
});
const PoolSchema = z.object({ Policies: z.object({ PasswordPolicy: PolicySchema }) });

/** The app pool's synthesized password policy. */
function appPoolPolicy(template: Template): z.infer<typeof PolicySchema> {
  const pools = Object.values(template.findResources('AWS::Cognito::UserPool', { Properties: APP_POOL }));
  expect(pools).toHaveLength(1);
  return PoolSchema.parse(itemAt(pools, 0).Properties).Policies.PasswordPolicy;
}

/** The one integer `pattern` captures in `relativePath` (repository-relative to voc-datalake/). */
function capturedNumber(relativePath: string, pattern: RegExp): number {
  const match = pattern.exec(readFileSync(join(REPO, relativePath), 'utf8'));
  expect(match, `${relativePath} no longer matches ${String(pattern)}`).not.toBeNull();
  return Number(match?.[1]);
}

const EXPECTED_POLICY = {
  MinimumLength: 15, RequireLowercase: true, RequireUppercase: true, RequireNumbers: true, RequireSymbols: true,
};

describe('app user pool password policy', () => {
  // The default synth's policy; the lockstep cases compare against its length, never against the constant.
  let policy: z.infer<typeof PolicySchema>;
  let minimum = 0;
  beforeAll(() => {
    policy = appPoolPolicy(synthCoreTemplate());
    minimum = policy.MinimumLength;
  }, SYNTH_TIMEOUT_MS);

  it('asks for 15 characters with every character class while MFA is off (the default)', () => {
    // A literal on purpose: importing APP_PASSWORD_MIN_LENGTH would let a lowered constant pass.
    expect(policy).toStrictEqual(EXPECTED_POLICY);
  });

  it('keeps the same rule with -c requireMfa=true', () => {
    expect(appPoolPolicy(synthCoreTemplate({ [REQUIRE_MFA_CONTEXT_KEY]: 'true' }))).toStrictEqual(EXPECTED_POLICY);
  }, SYNTH_TIMEOUT_MS);

  it('is the length the SPA checks before it sends a new password', () => {
    expect(capturedNumber('frontend/src/services/passwordPolicy.ts', /APP_PASSWORD_MIN_LENGTH = (\d+)/)).toBe(minimum);
  });

  it('is met by the admin bootstrap\'s generated temporary password', () => {
    // generate_password() draws one character of each class, then fills up to PASSWORD_LENGTH.
    const length = capturedNumber('lambda/custom_resources/admin_bootstrap.py', /^PASSWORD_LENGTH = (\d+)$/m);
    expect(length).toBeGreaterThanOrEqual(minimum);
  });

  it('is met by the production e2e users\' passwords (e2e-users.sh)', () => {
    // "Aa1!" (one of each class) and then `range(N)` random letters and digits.
    const random = capturedNumber('frontend/e2e/scripts/e2e-users.sh', /print\("Aa1!" \+ "".join\(secrets\.choice\(a\) for _ in range\((\d+)\)\)\)/);
    expect('Aa1!'.length + random).toBeGreaterThanOrEqual(minimum);
  });
});
