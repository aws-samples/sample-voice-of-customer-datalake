/**
 * A knowledge-pack version rejected with a reason (the owner's 08:48), on the Understand step's review, against the
 * dev mock (mock-engineering-knowledge.js: storefront's `packages/api` v1, a draft of its own for this spec, so
 * rejecting it changes nothing another spec reads):
 *
 * 1. `/agents/setup/understand`, the `packages/api` card: **Reject v1** opens a reason; Reject with none asks why.
 * 2. With a reason, the version reads "Rejected by Demo Admin, …: <reason>" and offers neither Approve nor Reject.
 *
 * MOCK ONLY (it writes a rejection), and the guide needs the engineering module: Vite runs with
 * VITE_ENABLE_ENGINEERING=true (scripts/mock-e2e.sh, the e2e README's mock commands); without it the spec FAILS
 * ("engineering mock not enabled"), never skips. Serial: step 2 rejects what step 1 opened.
 */
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

const REASON = 'The architecture document misreads where the routes live.'

async function apiCard(page: Page): Promise<Locator> {
  await page.goto(site('/agents/setup/understand'), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const nav = page.getByRole('navigation', { name: 'Setup steps' })
  const off = page.getByText('The setup guide is for administrators of a deployment where the engineering agents are on.')
  await expect(nav.or(off).first()).toBeVisible()
  expect(await off.isVisible(), 'engineering mock not enabled: start Vite with VITE_ENABLE_ENGINEERING=true').toBe(false)
  // (the card is the heading's own section: the step and the review around it are sections too)
  const card = page.getByRole('heading', { level: 3, name: 'Package packages/api' }).locator('xpath=ancestor::section[1]')
  await expect(card).toBeVisible()
  return card
}

test.describe.serial('the knowledge review: reject a version with a reason', () => {
  test.skip(!MOCK, 'it writes a rejection: dev mock only')

  test('Reject asks why before it sends anything', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the review is the admin\'s')
    const card = await apiCard(page)
    await assertStep(page, role, 'knowledge-reject-01-reason', async () => {
      await card.getByRole('button', { name: 'Reject v1' }).click()
      await card.getByRole('button', { name: 'Reject', exact: true }).click()
      await expect(card.getByRole('alert')).toHaveText('Say why in a few words.')
      await expect(card.getByLabel('Why are you rejecting it?')).toHaveAttribute('aria-invalid', 'true')
    })
  })

  test('a rejected version shows who and why, and can no longer be approved', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the review is the admin\'s')
    const card = await apiCard(page)
    await assertStep(page, role, 'knowledge-reject-02-rejected', async () => {
      await card.getByRole('button', { name: 'Reject v1' }).click()
      await card.getByLabel('Why are you rejecting it?').fill(REASON)
      await card.getByRole('button', { name: 'Reject', exact: true }).click()
      // (the read again after the rejection shows the version as it now stands: Rejected, with who and why)
      await expect(card.getByText(new RegExp(`^Rejected by Demo Admin, .*: ${REASON}$`))).toBeVisible()
      await expect(card.getByRole('button', { name: /^(Approve|Reject) v1$/ })).toHaveCount(0)
    })
  })
})
