/**
 * 7.170.00 — an erasure by email reaches the prioritization board's ballots (docs/source-policies.md "Retention and
 * erasure", docs/prioritization.md "Storage"), against the dev mock (mock-dimensions.js `BALLOT_ACCOUNTS`: a verified
 * account with two ballots, and an account holding its address unverified):
 *
 * 1. Administration → Privacy & access → Source policies → "Erase one person's feedback": an erasure by email of the
 *    verified account's address runs through the worker's phases (the mock walks one a poll, `board_ballots` among
 *    them) and its row reads "Completed" with "Prioritization ballots erased: 2", no follow-up.
 * 2. An erasure by email of the unverified account's address erases nothing: its row reads "Completed: check the
 *    account in Users", and its follow-up says the account holds the address unverified and what to do.
 * 3. (7.582.00) An erasure by email of an account that started an ended engineering run, walked in the same phase:
 *    its row reads "Completed" with how many versions of the run's files it deleted, and no follow-up.
 *
 * MOCK ONLY: on a deployment the erasure deletes a person's data for good. The mock keeps its jobs
 * for its process, so each run's rows are found by the address's hash.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --project=admin --reporter=line tests/erasure-board-ballots.spec.ts
 */
import { createHash } from 'node:crypto'
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, isApi, roleOf, settle, site } from '../lib/fixtures'
import { dialogNamed } from '../lib/dialogs'

const POLICIES = '/admin/access/policies'
const VERIFIED = 'avery.reviewer@example.com'
const UNVERIFIED = 'unverified.reviewer@example.com'
/** (7.582.00) The mock's account that started an ended engineering run (mock-dimensions.js `BALLOT_ACCOUNTS`). */
const ENGINEER = 'devon.engineer@example.com'
const BASIS = 'Erasure request under Art. 17 (e2e)'
/** The mock walks one phase a poll, every 2 s. */
const JOB_DONE_MS = 45_000

const panel = (page: Page) => page.getByRole('region', { name: "Erase one person's feedback" })

/** The newest job row of an erasure of `address` (the row shows the first 12 characters of the value's hash; the list
 *  is newest first, and a rerun against the same mock process leaves the earlier run's rows too). */
function jobRow(page: Page, address: string): Locator {
  const prefix = createHash('sha256').update(address).digest('hex').slice(0, 12)
  return panel(page).getByRole('listitem').filter({ hasText: prefix }).first()
}

async function eraseByEmail(page: Page, address: string): Promise<void> {
  await page.goto(site(POLICIES), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const region = panel(page)
  await expect(region).toBeVisible()
  await region.getByLabel('Match on').selectOption('email')
  await region.getByLabel('Value').fill(address)
  await region.getByLabel('Legal basis').fill(BASIS)
  await region.getByRole('button', { name: 'Erase' }).click()
  const dialog = dialogNamed(page, "Erase this person's feedback?")
  await expect(dialog).toBeVisible()
  const started = page.waitForResponse((r) => isApi(r, 'POST', /\/settings\/erasure$/))
  await dialog.getByRole('button', { name: 'Erase' }).click()
  expect((await started).status(), 'POST /settings/erasure').toBe(202)
}

test.describe('erasure by email: the prioritization ballots', () => {
  test.skip(!MOCK, "starts erasure jobs, which delete a person's data on a deployment: dev mock only")
  test.describe.configure({ mode: 'serial' })

  test("the verified account's ballots are erased and the row says how many", async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'Administration is the admin\'s')
    await assertStep(page, role, 'erasure-board-ballots-01-erased', async () => {
      await eraseByEmail(page, VERIFIED)
      const row = jobRow(page, VERIFIED)
      await expect(row.getByText('Prioritization ballots erased: 2')).toBeVisible({ timeout: JOB_DONE_MS })
      await expect(row.getByText('Completed', { exact: true })).toBeVisible()
      await expect(row.getByText('This erasure needs a follow-up')).toHaveCount(0)
    })
  })

  test('an account holding the address unverified is not erased, and the row says what to do', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'Administration is the admin\'s')
    await assertStep(page, role, 'erasure-board-ballots-02-unverified', async () => {
      await eraseByEmail(page, UNVERIFIED)
      const row = jobRow(page, UNVERIFIED)
      await expect(row.getByText('Completed: check the account in Users')).toBeVisible({ timeout: JOB_DONE_MS })
      await expect(row.getByText(/^1 account holds this address unverified, so its prioritization ballots were not erased/))
        .toContainText('then submit this erasure again with the same address and legal basis')
      await expect(row.getByText(/Prioritization ballots erased/)).toHaveCount(0)
    })
  })

  test("an engineering run's files are deleted and the row says how many (7.582.00)", async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'Administration is the admin\'s')
    await assertStep(page, role, 'erasure-board-ballots-03-engineering-files', async () => {
      await eraseByEmail(page, ENGINEER)
      const row = jobRow(page, ENGINEER)
      await expect(row.getByText(
        'Engineering run files deleted, every version of each (a run that named the person): 12'))
        .toBeVisible({ timeout: JOB_DONE_MS })
      await expect(row.getByText('Completed', { exact: true })).toBeVisible()
      await expect(row.getByText('This erasure needs a follow-up')).toHaveCount(0)
    })
  })
})
