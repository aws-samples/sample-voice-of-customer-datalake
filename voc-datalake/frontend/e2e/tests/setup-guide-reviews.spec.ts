/**
 * The setup guide's review steps and who decided them (the KB-1 P3), against the dev mock (mock-engineering-knowledge.js:
 * storefront's pack v1 approved and its tenets v1 accepted, both by the mock's admin, whose name the routes answer
 * beside the sub as "Demo Admin": read at answer time, never stored):
 *
 * 1. `/agents/setup`: Understand the repository and Tenets show Done, the count is "x of 6 steps done" (both review
 *    steps counted), and nothing says "Arrives in".
 * 2. `/agents/setup/tenets`: v1, the accepted version, reads "Decided by Demo Admin", never the sub.
 * 3. `/agents/setup/understand`: the pack's v1 reads "Approved by Demo Admin", never the sub.
 *
 * MOCK ONLY: a deployment's guide depends on its own repositories and approvals, and its approvers' names on its pool.
 * The guide needs the engineering module, so Vite runs with VITE_ENABLE_ENGINEERING=true (scripts/dev-with-mock.mjs and
 * the e2e README's mock commands set it); without it the guide says it is not available and the spec FAILS ("engineering
 * mock not enabled"), never skips, so the mock run cannot pass without running it.
 *
 *   cd voc-datalake/frontend && PORT=<MP> node mock-server.js &
 *   VITE_ENABLE_ENGINEERING=true VITE_API_ENDPOINT=http://localhost:<MP> npx vite --port <VP> --strictPort &
 *   cd e2e && E2E_MOCK=1 E2E_SITE=http://localhost:<VP> E2E_API=http://localhost:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/setup-guide-reviews.spec.ts
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

/** The mock admin's sub (mock-engineering-knowledge.js), which the screens must not show once a name is known. */
const ADMIN_SUB = 'admin-demo'
const NAME = 'Demo Admin'

/**
 * Opens a page of the guide. Fails, never skips, when the guide is not available (Vite started without
 * VITE_ENABLE_ENGINEERING=true): a spec that skipped there would pin nothing in the mock run.
 */
async function openGuide(page: Page, pathname: string): Promise<void> {
  await page.goto(site(pathname), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const nav = page.getByRole('navigation', { name: 'Setup steps' })
  const off = page.getByText('The setup guide is for administrators of a deployment where the engineering agents are on.')
  await expect(nav.or(off).first()).toBeVisible()
  expect(await off.isVisible(), 'engineering mock not enabled: start Vite with VITE_ENABLE_ENGINEERING=true').toBe(false)
}

test.describe('the setup guide: review steps done, and who decided them', () => {
  test.skip(!MOCK, 'the guide reads the deployment\'s own repositories and approvers: dev mock only')

  test('Understand and Tenets are done and counted', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the guide is the admin\'s')
    await openGuide(page, '/agents/setup')
    await assertStep(page, role, 'setup-guide-reviews-01-done', async () => {
      const links = page.getByRole('navigation', { name: 'Setup steps' }).getByRole('link')
      await expect(links.filter({ hasText: 'Understand the repository' })).toContainText('Done')
      await expect(links.filter({ hasText: /^\d+\. Tenets/ })).toContainText('Done')
      // (the count is every step shown Done but the last, Ready to go, which is never counted: the review steps too)
      const done = await links.filter({ hasText: 'Done' }).filter({ hasNotText: 'Ready to go' }).count()
      expect(done).toBeGreaterThanOrEqual(2)
      await expect(page.getByText(`${String(done)} of 6 steps done`, { exact: true })).toBeVisible()
      await expect(page.getByText(/Arrives in/)).toHaveCount(0)
    })
  })

  test('the Tenets step names who decided', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the guide is the admin\'s')
    await openGuide(page, '/agents/setup/tenets')
    await assertStep(page, role, 'setup-guide-reviews-02-tenets', async () => {
      // (the step's one Version select: the tenets review's, its accepted v1)
      await page.getByRole('combobox', { name: 'Version' }).selectOption({ label: 'v1 · Accepted' })
      await expect(page.getByText(new RegExp(`^Decided by ${NAME}, `))).toBeVisible()
      await expect(page.getByText(new RegExp(`Decided by ${ADMIN_SUB}`))).toHaveCount(0)
    })
  })

  test('the pack\'s line names who approved', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the guide is the admin\'s')
    await openGuide(page, '/agents/setup/understand')
    await assertStep(page, role, 'setup-guide-reviews-03-pack', async () => {
      const root = page.getByRole('combobox', { name: 'Version' }).first()
      await root.selectOption('1')
      await expect(page.getByText(new RegExp(`^Approved by ${NAME}, `)).first()).toBeVisible()
      await expect(page.getByText(new RegExp(`Approved by ${ADMIN_SUB}`))).toHaveCount(0)
    })
  })
})
