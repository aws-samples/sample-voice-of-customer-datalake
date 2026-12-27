/**
 * Required MFA on the app user pool: `-c requireMfa=true` (docs/deployment.md, "Required MFA"). OFF by default.
 *
 * On, the app pool's `MfaConfiguration` is `ON` with authenticator-app codes (TOTP software tokens) as the only second
 * factor: no SMS (a per-message charge and an SNS role) and no email codes, so it adds no cost. Nobody is locked out:
 * Cognito answers a person with no authenticator yet, the existing users included, with an `MFA_SETUP` challenge at
 * their next sign-in, and the sign-in page walks them through it (the QR code or the key, then a code from the app);
 * after that every sign-in asks for a code. The MCP OAuth consent page signs in through the hosted UI, which runs the
 * same setup itself.
 *
 * Passkeys are off with it. Cognito refuses a `WEB_AUTHN` first factor in a pool that requires MFA unless passkeys
 * count as multi-factor (the pool's WebAuthn `FactorConfiguration` `MULTI_FACTOR_WITH_USER_VERIFICATION`) AND each
 * person turns passkey MFA on for themselves; choice-based sign-in then offers the password only
 * (https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-settings-mfa.html). So the pool allows the
 * password alone, the stack's `PasskeyAvailable` output and config.json's `features.passkey` say `false`, and the
 * SPA offers no passkey; registered passkeys stay stored and work again once the flag is off.
 *
 * Off, the pool's template is the same as before the flag existed (MFA off, passkeys offered). The board pool is
 * unchanged either way: Cognito refuses required MFA in a pool that allows `EMAIL_OTP` (core-board-auth.ts).
 * Read by the Core stack (the pool, its output) and the API stack (config.json), so the two always agree.
 */
import * as cognito from 'aws-cdk-lib/aws-cognito';
import type { IConstruct } from 'constructs';
import { booleanContextFlag } from './context-flag';

/** `-c requireMfa=true` opts in; absent or false = MFA off, passkeys offered. */
export const REQUIRE_MFA_CONTEXT_KEY = 'requireMfa';

/** Whether this deployment requires an authenticator-app code at every app sign-in. Default false. */
export function requireMfaEnabled(scope: IConstruct): boolean {
  return booleanContextFlag(scope.node.tryGetContext(REQUIRE_MFA_CONTEXT_KEY), REQUIRE_MFA_CONTEXT_KEY, false,
    'Use -c requireMfa=true or -c requireMfa=false.');
}

/**
 * The app pool's first factors and MFA: the password and a passkey with MFA off (the default, its template as
 * before), or the password alone with TOTP required.
 */
export function appPoolSignIn(scope: IConstruct): Pick<cognito.UserPoolProps, 'signInPolicy' | 'mfa' | 'mfaSecondFactor'> {
  if (!requireMfaEnabled(scope)) return { signInPolicy: { allowedFirstAuthFactors: { password: true, passkey: true } } };
  return {
    signInPolicy: { allowedFirstAuthFactors: { password: true } },
    mfa: cognito.Mfa.REQUIRED,
    // Authenticator apps only: CDK's default second factor is SMS, which needs an SNS role and bills per message.
    mfaSecondFactor: { otp: true, sms: false, email: false },
  };
}
