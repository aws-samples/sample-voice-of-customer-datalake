/**
 * Participants are the deployment's administrators' to read (the owner's privacy fix, 12-02:
 * lambda/shared/participants_access.py). A non-administrator opening `/participants/lists|people|asks`
 * reads why, in an alert, and never an empty list ("No lists yet", "No people yet", "No ask sent yet"): a refused
 * read is not "no participants".
 *
 * MOCK: the mock's app user is its admin, so the page shows its tabs; this spec marks their participants API calls
 * with `x-mock-board-viewer: user` (the mock's non-admin user, as the boards' mock reads it), which the mock refuses
 * as the API does: the tabs' own refusal, which the page shows the same way. Production: e2e-user, the
 * deployment's non-administrator, whose page is the notice alone (Participants.tsx).
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:5481 E2E_API=http://127.0.0.1:3481 \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/participants-readers.spec.ts
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK, apiUrl } from '../lib/env'
import { roleOf, site } from '../lib/fixtures'

const ADMIN_ONLY = 'only an administrator can see people, lists and asks'
const EMPTY = { lists: 'No lists yet', people: 'No people yet', asks: 'No ask sent yet' } as const

/** On the mock, the page's participants API calls go as the mock's non-admin user. */
async function asNonAdmin(page: Page): Promise<void> {
  const api = new URL(apiUrl()).origin
  await page.route((url) => url.origin === api && url.pathname.startsWith('/participants/'), async (route) => {
    await route.continue({ headers: { ...route.request().headers(), 'x-mock-board-viewer': 'user' } })
  })
}

/** The tab shows the refusal's reason in an alert, and neither its empty state nor a retry. */
async function readsWhy(page: Page, tab: keyof typeof EMPTY): Promise<void> {
  if (MOCK) await asNonAdmin(page)
  await page.goto(site(`/participants/${tab}`), { waitUntil: 'domcontentloaded' })
  await expect(page.getByRole('heading', { name: 'Participants', level: 1 })).toBeVisible()
  await expect(page.getByRole('alert').filter({ hasText: ADMIN_ONLY })).toBeVisible()
  await expect(page.getByText(EMPTY[tab])).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Try again' })).toHaveCount(0)
}

test.describe('participants readers', () => {
  test.beforeEach(({}, testInfo) => {
    test.skip(roleOf(testInfo) !== (MOCK ? 'admin' : 'user'),
      MOCK ? 'the mock acts as its non-admin user by a header' : "e2e-user is the deployment's non-administrator")
  })

  test('a non-administrator reads why on the lists, not an empty list', async ({ page }) => {
    await readsWhy(page, 'lists')
  })

  test('a non-administrator reads why on the people, not an empty list', async ({ page }) => {
    await readsWhy(page, 'people')
  })

  test('a non-administrator reads why on the asks, not an empty list', async ({ page }) => {
    await readsWhy(page, 'asks')
  })
})
