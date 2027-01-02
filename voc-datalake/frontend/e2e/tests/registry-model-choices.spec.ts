/**
 * 7.607.00 (the engineering model plan, part D): a role's Model select in Agents → Registry offers each choice only on
 * the harness that runs it, against the dev mock (mock-engineering-registry.js: the builder runs on Kiro, the fixer
 * on the native harness): on Kiro the GPT 5.6 choices and (8.00.00) Fable, run as the Fable model the Kiro key lists
 * (the mock lists one once a key is stored); on the native harness neither GPT choice (7.614.00: Fable
 * there, priced by default, is shown greyed while the account's data retention holds it: fable-retention-held.spec.ts).
 *
 * Reads only (nothing is saved). The Registry needs the engineering module: Vite runs with
 * VITE_ENABLE_ENGINEERING=true (the e2e README's mock commands); without it the spec FAILS, never skips.
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

async function modelOptions(page: Page, title: string): Promise<string[]> {
  await page.goto(site('/agents/registry'), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const roles = page.getByRole('region', { name: 'Roles' })
  const off = page.getByText('The Registry is for administrators, where the engineering agents are on.')
  await expect(roles.or(off).first()).toBeVisible()
  expect(await off.isVisible(), 'engineering mock not enabled: start Vite with VITE_ENABLE_ENGINEERING=true').toBe(false)
  await roles.getByRole('link', { name: `Open ${title}` }).click()
  const select = page.getByLabel('The model this role runs on')
  await expect(select).toBeVisible()
  return select.locator('option').allTextContents()
}

test.describe('the Registry: a role\'s model choices follow its harness', () => {
  test.skip(!MOCK, "the dev mock's harnesses: mock only")

  test('a role on Kiro is offered GPT 5.6 and Fable; a native one no GPT 5.6', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "the Registry is an administrator's")
    const kiro = await modelOptions(page, 'Feature builder')
    await assertStep(page, role, 'registry-model-choices-01-kiro', async () => {
      expect(kiro).toContain('GPT 5.6 Sol (Kiro only)')
      expect(kiro).toContain('Fable 5.2')
    })
    const native = await modelOptions(page, 'Fixer')
    await assertStep(page, role, 'registry-model-choices-02-native', async () => {
      expect(native).toContain('Opus 5.5 (Kiro and native)')
      expect(native.filter((text) => /GPT 5\.6/.test(text))).toStrictEqual([])
      // (7.614.00: Fable is shown there only greyed, never offered, while the mock's recorded retention holds it back:
      // each Fable option present is disabled, or there is none)
      const fable = page.getByLabel('The model this role runs on').locator('option', { hasText: 'Fable 5.2' })
      const enabled = await fable.evaluateAll((options) => options.filter((option) => !(option as HTMLOptionElement).disabled).length)
      expect(enabled).toBe(0)
    })
  })
})
