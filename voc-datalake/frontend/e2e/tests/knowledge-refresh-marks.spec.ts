/**
 * What a refresh kept and dropped, on the knowledge review an approver reads (7.210.00), against the dev mock
 * (mock-engineering-knowledge.js: storefront's root pack v1 approved, v2 a refresh's draft whose documents carry the
 * marks in the words the runtime's reduce writes them):
 *
 * 1. `/agents/setup/understand`, the repository's v2, Test strategy (kept): "Kept from version 1 (built from commit
 *    …)", and a kept citation marked "(not found at this refresh's commit)" (only a kept document's are checked).
 * 2. Its Conventions (learned again): the "Dropped since version 1: not found again by this refresh" section with
 *    v1's claim.
 *
 * SCOPE: this pins that the review screen shows the marks (the shared document component renders the version's
 * Markdown as it is), not how they are made: the mock serves fixed documents and never runs the reduce, whose marks
 * are pinned on moto (lambda/engineering/knowledge/test/test_reduce_marks.py, test_understand_marks.py, and the
 * runtime's test_engineering_understand_marks.py).
 *
 * MOCK ONLY, and the guide needs the engineering module: Vite runs with VITE_ENABLE_ENGINEERING=true (scripts/mock-e2e.sh,
 * the e2e README's mock commands); without it the spec FAILS ("engineering mock not enabled"), never skips.
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

async function openDraft(page: Page): Promise<void> {
  await page.goto(site('/agents/setup/understand'), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const nav = page.getByRole('navigation', { name: 'Setup steps' })
  const off = page.getByText('The setup guide is for administrators of a deployment where the engineering agents are on.')
  await expect(nav.or(off).first()).toBeVisible()
  expect(await off.isVisible(), 'engineering mock not enabled: start Vite with VITE_ENABLE_ENGINEERING=true').toBe(false)
  // (the repository's pack is the first: its v2, the refresh's draft, read on its own)
  await page.getByRole('combobox', { name: 'Version' }).first().selectOption('2')
  await page.getByRole('group', { name: 'Show' }).getByRole('button', { name: 'Read' }).click()
}

/**
 * The repository's document switcher (the first: the page reviews each package's pack in turn): its segments on a wide
 * screen, its select on a narrow one (the same choice).
 */
async function showDocument(page: Page, label: string): Promise<void> {
  const segments = page.getByRole('group', { name: 'Document' }).first()
  if (await segments.isVisible()) await segments.getByRole('button', { name: label }).click()
  else await page.getByLabel('Document', { exact: true }).first().selectOption({ label })
}

test.describe('the knowledge review: what a refresh kept and dropped', () => {
  test.skip(!MOCK, 'the review reads the deployment\'s own packs: dev mock only')

  test('a kept document names the version and commit it came from, and a citation gone', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the review is the admin\'s')
    await openDraft(page)
    await assertStep(page, role, 'knowledge-refresh-marks-01-kept', async () => {
      await showDocument(page, 'Test strategy')
      await expect(page.getByText(/^Kept from version 1 \(built from commit aaaaaaaaaaaa\): this refresh learned nothing new/))
        .toBeVisible()
      // (the switcher says which document is shown: its segment, and only it, pressed; checked in the browser after
      // a screenshot where Architecture looked pressed while another document showed)
      // (on a narrow screen the switcher is a select, which shows its choice and has no pressed state to check)
      const segments = page.getByRole('group', { name: 'Document' }).first()
      if (await segments.isVisible()) {
        await expect(segments.getByRole('button', { name: 'Test strategy' })).toHaveAttribute('aria-pressed', 'true')
        await expect(segments.locator('[aria-pressed="true"]')).toHaveCount(1)
      }
      await expect(page.getByText(/\(not found at this refresh's commit\)/)).toBeVisible()
    })
  })

  test('a document learned again shows what it dropped', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the review is the admin\'s')
    await openDraft(page)
    await assertStep(page, role, 'knowledge-refresh-marks-02-dropped', async () => {
      await showDocument(page, 'Conventions')
      await expect(page.getByRole('heading', { name: 'Dropped since version 1: not found again by this refresh' }))
        .toBeVisible()
      await expect(page.getByText('Errors are typed results.')).toBeVisible()
      // (a learned-again document's citations are not checked: none is marked here)
      await expect(page.getByText(/\(not found at this refresh's commit\)/)).toHaveCount(0)
    })
  })
})
