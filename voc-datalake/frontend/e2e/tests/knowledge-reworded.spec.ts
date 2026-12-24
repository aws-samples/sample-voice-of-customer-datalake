/**
 * A claim a refresh said again in other words, on the knowledge review an approver reads (7.218.00), against the dev
 * mock (mock-engineering-knowledge.js: storefront's root pack v2, a refresh's draft whose Architecture lists a likely
 * rewording beside the kept claim, in the words the runtime's reduce writes it):
 *
 * - `/agents/setup/understand`, the repository's v2, Architecture: the "Said again in other words by this refresh (not
 *   applied)" section, its line on checking and taking the new wording, the rewording, and nothing flagged.
 *
 * SCOPE: this pins that the review screen shows the section (the shared document component renders the version's
 * Markdown as it is), not how it is made: the mock serves a fixed document and never runs the reduce, whose section is
 * pinned in lambda/engineering/knowledge/test/test_reduce_paraphrase.py.
 *
 * MOCK ONLY: Vite runs with VITE_ENABLE_ENGINEERING=true (scripts/mock-e2e.sh); without it the spec FAILS ("engineering
 * mock not enabled"), never skips.
 */
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

const SECTION = 'Said again in other words by this refresh (not applied)'

test.describe('the knowledge review: a claim said again in other words', () => {
  test.skip(!MOCK, 'the review reads the deployment\'s own packs: dev mock only')

  test('is listed beside the kept claim, with how to take its wording, and nothing is flagged', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'the review is the admin\'s')
    await page.goto(site('/agents/setup/understand'), { waitUntil: 'domcontentloaded' })
    await settle(page, 600)
    const guide = page.getByRole('navigation', { name: 'Setup steps' })
    const disabled = page.getByText('The setup guide is for administrators of a deployment where the engineering agents are on.')
    await expect(guide.or(disabled).first()).toBeVisible()
    expect(await disabled.isVisible(), 'engineering mock not enabled: start Vite with VITE_ENABLE_ENGINEERING=true')
      .toBe(false)
    await assertStep(page, role, 'knowledge-reworded-01-section', async () => {
      // (the repository's pack is the first on the page: its v2, the refresh's draft, read as a document)
      await page.getByRole('combobox', { name: 'Version' }).first().selectOption('2')
      await page.getByRole('group', { name: 'Show' }).getByRole('button', { name: 'Read' }).click()
      const documents = page.getByRole('group', { name: 'Document' }).first()
      if (await documents.isVisible()) await documents.getByRole('button', { name: 'Architecture' }).click()
      else await page.getByLabel('Document', { exact: true }).first().selectOption({ label: 'Architecture' })
      await expect(page.getByRole('heading', { name: SECTION })).toBeVisible()
      await expect(page.getByText(/^Check that the two say the same\. The kept claim stands/)).toBeVisible()
      await expect(page.getByText(/src\/routes\.ts routes every page/)).toBeVisible()
      // (the kept claim: in the document, and quoted beside its rewording)
      await expect(page.getByText(/Every page lives in src\/pages\/home\.ts and is routed by/).first()).toBeVisible()
      // (a rewording is not a contradiction: no flag section on the document)
      await expect(page.getByRole('heading', { name: /^Flagged for review/ })).toHaveCount(0)
    })
  })
})
