/**
 * 7.614.00 (native Fable): Fable 5.2 is priced by default and runs only where the account's Bedrock data retention reads
 * aws_review, against the dev mock (mock-engineering-registry.js records `inherit`, an account never set;
 * `PUT /__mock/fable-retention` records another). With the mode not aws_review, a native role's Model select in
 * Agents → Registry shows Fable greyed with why and the mode, and an automation's Set up drawer (Before it can run)
 * warns with the `fable_retention` check and its way out; at aws_review Fable is a normal pick.
 *
 * Changes only the mock's recorded mode, put back to `inherit` after. The Registry needs the engineering module: Vite
 * runs with VITE_ENABLE_ENGINEERING=true (the e2e README's mock commands); without it the spec FAILS, never skips.
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { apiCall } from '../lib/api'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

const FABLE = 'Fable 5.2 (native only)'
const held = (mode: string) => "Fable needs this account's Bedrock data retention set to aws_review (Agent orchestration → "
  + `Automations → Set up or Change setup… → Before it can run), or choose another model; recorded as ${mode} at the last `
  + 'deploy.'

async function recordMode(mode: string): Promise<void> {
  expect((await apiCall('admin', 'PUT', '/__mock/fable-retention', { mode })).status).toBe(200)
}

/** The Fixer's (a native role's) Model select in the Registry, opened afresh. */
async function fixerModel(page: Page) {
  await page.goto(site('/agents/registry'), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const roles = page.getByRole('region', { name: 'Roles' })
  const off = page.getByText('The Registry is for administrators, where the engineering agents are on.')
  await expect(roles.or(off).first()).toBeVisible()
  expect(await off.isVisible(), 'engineering mock not enabled: start Vite with VITE_ENABLE_ENGINEERING=true').toBe(false)
  await roles.getByRole('link', { name: 'Open Fixer' }).click()
  const select = page.getByLabel('The model this role runs on')
  await expect(select).toBeVisible()
  return select
}

test.describe('Fable 5.2 held back by the account\'s data retention', () => {
  test.skip(!MOCK, "the dev mock's recorded mode: mock only")
  test.describe.configure({ mode: 'serial' })
  test.afterEach(async () => { await recordMode('inherit') })

  test('greyed with why on a native role, and warned of in the Set up drawer, until aws_review', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "the Registry and the Set up drawer are an administrator's")
    // (the mock models inherit, default and aws_review only: another mode is refused, never recorded)
    expect((await apiCall('admin', 'PUT', '/__mock/fable-retention', { mode: 'none' }, { expect: [400] })).status).toBe(400)
    await recordMode('inherit')
    const select = await fixerModel(page)
    await assertStep(page, role, 'fable-retention-held-01-registry-greyed', async () => {
      await expect(select.locator('option', { hasText: FABLE })).toBeDisabled()
      await expect(page.getByText(held('inherit'))).toBeVisible()
    })

    await page.goto(site('/agents'), { waitUntil: 'domcontentloaded' })
    await settle(page, 600)
    await page.getByTestId('automation-ag_b0f1e2d3c4a5').getByRole('button', { name: /^Set up Bug fixer$/ }).click()
    const drawer = page.getByRole('dialog', { name: 'Set up Bug fixer' })
    const readiness = drawer.getByRole('region', { name: /Before it can run/ })
    await expect(readiness).toBeVisible()
    await readiness.locator('summary', { hasText: /warning/ }).click()
    await assertStep(page, role, 'fable-retention-held-02-setup-drawer', async () => {
      await expect(readiness.getByText('Fable 5.2 data retention')).toBeVisible()
      await expect(readiness.getByText('Fable 5.2: data retention is inherit, needs aws_review.')).toBeVisible()
      await expect(readiness.getByText(/Deploy with -c engineeringFableRetention=true \(the default\)/)).toBeVisible()
    })

    await recordMode('aws_review')
    const open = await fixerModel(page)
    await assertStep(page, role, 'fable-retention-held-03-registry-aws-review', async () => {
      await expect(open.locator('option', { hasText: FABLE })).toBeEnabled()
      await expect(page.getByText(held('aws_review'))).toHaveCount(0)
    })
  })
})
