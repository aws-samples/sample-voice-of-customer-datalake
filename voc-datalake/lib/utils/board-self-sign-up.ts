/**
 * The board pool's self sign-up deploy flag: `-c boardSelfSignUp=true` (docs/deployment.md, "Board self sign-up").
 *
 * OFF by default (7.09.00). The feature-request boards and document review links sign people in through the board's
 * own Cognito pool (lib/stacks/core-board-auth.ts). With self sign-up on, anyone may call Cognito's SignUp on that
 * pool; the PreSignUp trigger (lambda/auth/board_triggers.py) refuses every address no board audience, company
 * domain or active review link admits, so the gate is real, but a pool that accepts sign-ups at all is what
 * automated account security checks flag, and some switch it off on their own, leaving the deployment drifted from
 * its template. So a deployment opens it only on purpose: when its
 * boards or review links invite people from outside the company, who have no app account and no board account yet.
 *
 * Off, the pool is admin-create only: people signed in to the app use the boards with their app session as before,
 * and an outside person needs a board account an administrator created (`aws cognito-idp admin-create-user`), for
 * an address the same PreSignUp rules admit (the trigger checks an administrator's account too).
 * Read by the Core stack (the pool) and the API stack (the SPA's runtime config), so the two always agree.
 */
import type { IConstruct } from 'constructs';
import { booleanContextFlag } from './context-flag';

const BOARD_SELF_SIGN_UP_CONTEXT_KEY = 'boardSelfSignUp';

/** Whether this deployment lets outside people create their own board account. Default false. */
export function boardSelfSignUpEnabled(scope: IConstruct): boolean {
  return booleanContextFlag(scope.node.tryGetContext(BOARD_SELF_SIGN_UP_CONTEXT_KEY), BOARD_SELF_SIGN_UP_CONTEXT_KEY,
    false, 'Use -c boardSelfSignUp=true or -c boardSelfSignUp=false.');
}
