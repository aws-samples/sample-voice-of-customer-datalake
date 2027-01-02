/**
 * The dev mock's caller in the app: the mock has no sign-in, so a spec that needs the caller's own identity in the page
 * (the members page compares its `sub` to find the caller's row; Workspace settings shows a workspace's admin cards)
 * stores admin-demo as the app stores a signed-in user (`voc-auth`, store/authStore.ts): mock-server.js MOCK_CALLER.
 *
 * @module e2e/lib/mockCaller
 */
import type { Page } from '@playwright/test'

/** admin-demo as the app stores a signed-in user, before each page of `page` loads. */
export async function signInAsMockCaller(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const user = {
      username: 'admin-demo', email: 'admin@example.com', name: 'Ada Admin', groups: ['admins', 'platform-admins'],
      sub: 'sub-admin-demo',
    }
    const state = { user, accessToken: null, idToken: null, isAuthenticated: true }
    window.localStorage.setItem('voc-auth', JSON.stringify({ state, version: 1 }))
  })
}
