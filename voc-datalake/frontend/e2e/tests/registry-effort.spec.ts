/**
 * 7.607.00 (the engineering model plan, part A): a role's card in Agents → Registry says the effort its skill runs at
 * beside its model, and nothing for a role whose card names none, against the dev mock (mock-engineering-registry.js
 * reads the shipped bundle: the coordinator's card names `high`, the builder's names none).
 *
 * Reads only. The Registry needs the engineering module: Vite runs with VITE_ENABLE_ENGINEERING=true (the e2e README's
 * mock commands); without it the spec FAILS ("engineering mock not enabled"), never skips.
 */
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

async function roleCards(page: Page): Promise<Locator> {
  await page.goto(site('/agents/registry'), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const roles = page.getByRole('region', { name: 'Roles' })
  const off = page.getByText('The Registry is for administrators, where the engineering agents are on.')
  await expect(roles.or(off).first()).toBeVisible()
  expect(await off.isVisible(), 'engineering mock not enabled: start Vite with VITE_ENABLE_ENGINEERING=true').toBe(false)
  return roles
}

function card(roles: Locator, title: string): Locator {
  return roles.getByRole('listitem').filter({ has: roles.page().getByRole('link', { name: `Open ${title}` }) })
}

test.describe('the Registry: a role card says its effort', () => {
  test.skip(!MOCK, "the dev mock's shipped bundle: mock only")

  test("a card naming an effort says it beside its model; one naming none says nothing", async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', "the Registry is an administrator's")
    const roles = await roleCards(page)
    await assertStep(page, role, 'registry-effort-01-line', async () => {
      await expect(card(roles, 'Run coordinator')).toContainText('high effort')
      await expect(card(roles, 'Feature builder')).not.toContainText('effort')
    })
  })
})
