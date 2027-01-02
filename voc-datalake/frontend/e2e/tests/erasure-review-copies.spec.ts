/**
 * The erasure review list's labels (voc-mp-c, after 7.178.00): a whole file of an upload is listed as "Uploaded files
 * kept, because they also hold rows that were not erased", and any other stored copy the erasure kept (7.178.00's
 * copies under an item's raw root) apart, as one it could not tell holds only this person's rows. Each says nothing
 * was deleted. On the dev mock, against its seeded finished erasure (mock-dimensions.js `erasureJobs`), which kept one
 * of each; read only.
 */
import { expect } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'

const COPIES = "Stored copies kept, because the erasure could not tell whether they hold only this person's rows "
  + '(nothing was deleted): 1. Review them: delete every version of one that holds only this person\'s rows; a copy '
  + 'that also holds others\' rows cannot be edited in place, so delete every version and upload it again without '
  + 'this person\'s rows; then record what you did, with this job\'s ID, in the erasure request\'s own records:'
const UPLOADS = /^Uploaded files kept, because they also hold rows that were not erased \(nothing was deleted from them\): 1/

test.describe('erasure review list: uploads and stored copies', () => {
  test.skip(!MOCK, 'reads the dev mock\'s seeded erasure job')

  test('a stored copy is listed apart from uploads, saying why it was kept and that nothing was deleted', async ({ page }, testInfo) => {
    const role = roleOf(testInfo)
    test.skip(role !== 'admin', 'Administration is the admin\'s')
    await assertStep(page, role, 'erasure-review-copies-01-lists', async () => {
      await page.goto(site('/admin/access/policies'), { waitUntil: 'domcontentloaded' })
      await settle(page, 600)
      const region = page.getByRole('region', { name: "Erase one person's feedback" })
      await expect(region).toBeVisible()
      const copies = region.getByRole('list', { name: COPIES })
      await expect(copies).toBeVisible({ timeout: 15_000 })
      await expect(copies.getByRole('listitem')).toHaveText(['raw/web_reviews/2026/01/05/r-17.json'])
      const uploads = region.getByRole('list', { name: UPLOADS })
      await expect(uploads.getByRole('listitem')).toHaveText(['raw/csv_upload/2026/01/05/survey.csv'])
    })
  })
})
