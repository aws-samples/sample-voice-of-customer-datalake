/**
 * @fileoverview The app user pool's minimum password length, checked before a new password goes to Cognito
 * (Login's new-password step, Account → Change password). Cognito enforces the policy itself; this check only
 * answers sooner. Equal to `APP_PASSWORD_MIN_LENGTH` in voc-datalake/lib/utils/app-password-policy.ts (pinned by
 * lib/stacks/core-auth-password.test.ts): 15 characters, NIST SP 800-63B-4's minimum for a single-factor password.
 * @module services/passwordPolicy
 */

/** The fewest characters a new password may have. */
export const APP_PASSWORD_MIN_LENGTH = 15

/** Why a new password and its confirmation may not go to Cognito yet, in this order, or null; each caller words it. */
export function newPasswordProblem(next: string, confirm: string): 'mismatch' | 'tooShort' | null {
  if (next !== confirm) return 'mismatch'
  if (next.length < APP_PASSWORD_MIN_LENGTH) return 'tooShort'
  return null
}
