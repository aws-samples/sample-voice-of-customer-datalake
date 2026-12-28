/**
 * The app user pool's password policy (8.00.00, security finding L3): at least 15 characters, with or without
 * `-c requireMfa=true`.
 *
 * NIST SP 800-63B-4 §3.1.1.2: "Verifiers and CSPs SHALL require passwords that are used as a single-factor
 * authentication mechanism to be a minimum of 15 characters in length", and MAY allow 8 only for passwords used solely
 * as part of multi-factor authentication (https://pages.nist.gov/800-63-4/sp800-63b.html). MFA is off by default, so
 * the password is a single factor, and the bootstrapped `admin` is also a platform admin. With MFA required the
 * stronger rule stays: lowering it to 8 would make that deployment's passwords weaker than the default's, and the
 * SPA's own check (frontend/src/services/passwordPolicy.ts) would have to follow a deploy flag. The board pool
 * requires 16 (core-board-auth.ts), for passwords nobody types.
 *
 * The character classes stay as they were, as on the board pool (the 8.00.00 security patches keep them; NIST
 * 800-63B-4 would drop composition rules, an owner decision). Cognito checks the policy when a password is set or
 * changed, never at sign-in: an existing shorter password keeps working until its next change.
 *
 * Pinned against the synthesized pool, the SPA's check, the admin bootstrap's generated password and the e2e users'
 * by lib/stacks/core-auth-password.test.ts.
 */
import type * as cognito from 'aws-cdk-lib/aws-cognito';

/** The minimum length, in characters. */
const APP_PASSWORD_MIN_LENGTH = 15;

/** The app pool's `passwordPolicy`. */
export const APP_PASSWORD_POLICY: cognito.PasswordPolicy = {
  minLength: APP_PASSWORD_MIN_LENGTH,
  requireLowercase: true,
  requireUppercase: true,
  requireDigits: true,
  requireSymbols: true,
};
