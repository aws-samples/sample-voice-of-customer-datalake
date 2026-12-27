/**
 * @fileoverview Ada, the signed-in person of the workspace specs: in the deployment's `users` group only, so inside a
 * workspace only her role there counts. Sign her in before a test; after it, leave the workspace and sign out.
 */
import { useAuthStore } from '../store/authStore'
import { setCurrentWorkspace } from '../workspace/currentWorkspace'
import type { User } from '../store/authStore'

export const ADA: User = { username: 'ada', email: 'ada@example.com', groups: ['users'], sub: 'sub-ada' }

export function signInAda(): void {
  useAuthStore.setState({ user: ADA })
}

/** No current workspace and no one signed in, as after the test's own sign-in. */
export function leaveAndSignOut(): void {
  setCurrentWorkspace(null)
  useAuthStore.setState({ user: null })
}
