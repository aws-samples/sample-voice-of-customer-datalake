/**
 * 7.617.00, the owner's priority-0 bug: on a desktop the prototype's live preview was a 938×214 px strip (a 1512×772
 * window), so a phone prototype was cut off top and bottom and its walkthrough and tester pins could not be used.
 * At 1440 and 1024 wide (a laptop's 772 px tall window) the frame is at least 600 px tall with the pins panel open
 * beside it, and the page is the one scroll area (no frame that scrolls inside a clipped pane); below `lg` (768, 390,
 * 360) the frame keeps at least half the window's height, as before. The pins panel is reached by the keyboard.
 *
 * Mock only: it builds a prototype through the mock's job.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/prototype-frame-height.spec.ts
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall, stringField } from '../lib/api'
import { revealDocumentRow } from '../lib/canvas'
import { MOCK, RUN_PREFIX } from '../lib/env'
import { isRecord } from '../lib/guards'
import { roleOf, settle, site } from '../lib/fixtures'

const PROJECT = 'proj_1'
const MAX_JOB_POLLS = 5
/** The owner's window: 1512×772, a laptop's. */
const LAPTOP_HEIGHT = 772

/** Builds a prototype through the mock's job; returns the document's title. */
async function build(width: number): Promise<string> {
  const title = `${RUN_PREFIX}Frame height ${String(width)} ${String(Date.now())}`
  const started = await apiCall('admin', 'POST', `/projects/${PROJECT}/build-prototype`, { title })
  const jobId = stringField(isRecord(started.body) ? started.body : undefined, 'job_id') ?? ''
  for (let poll = 0; poll < MAX_JOB_POLLS; poll += 1) {
    const job = await apiCall('admin', 'GET', `/projects/${PROJECT}/jobs/${jobId}`)
    const record = isRecord(job.body) && isRecord(job.body['job']) ? job.body['job'] : job.body
    const result = isRecord(record) && isRecord(record['result']) ? record['result'] : undefined
    // (the document's own title: the series' versioned name)
    if (stringField(result, 'document_id') !== undefined) return stringField(result, 'title') ?? title
  }
  throw new Error('the mock build-prototype job produced no document')
}

/** The prototype's frame at `width`, opened from the Documents tab: its height and the window's. */
async function frameAt(page: Page, width: number, height: number): Promise<{ frame: number, window: number }> {
  await page.setViewportSize({ width, height })
  const title = await build(width)
  await page.goto(site(`/projects/${PROJECT}/documents`), { waitUntil: 'domcontentloaded' })
  await settle(page, 800)
  await (await revealDocumentRow(page, title)).click()
  await expect(page.getByRole('heading', { name: title, level: 2 })).toBeVisible()
  const frame = page.locator(`iframe[title="${title}"]`)
  await expect(frame).toBeVisible()
  await settle(page, 600)
  return { frame: (await frame.boundingBox())?.height ?? 0, window: height }
}

test.describe('a prototype\'s live preview is tall enough to use', () => {
  test.skip(!MOCK, 'builds a prototype: mock only')

  test('at 1440 on a laptop\'s height the frame is at least 600 px tall', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
    expect((await frameAt(page, 1440, LAPTOP_HEIGHT)).frame).toBeGreaterThanOrEqual(600)
  })

  test('at 1024 on a laptop\'s height the frame is at least 600 px tall', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
    expect((await frameAt(page, 1024, LAPTOP_HEIGHT)).frame).toBeGreaterThanOrEqual(600)
  })

  test('at 768 the frame keeps at least half the window\'s height', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
    const shown = await frameAt(page, 768, 1024)
    expect(shown.frame).toBeGreaterThanOrEqual(shown.window / 2 - 1)
  })

  test('at 390 the frame keeps at least half the window\'s height', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
    const shown = await frameAt(page, 390, 844)
    expect(shown.frame).toBeGreaterThanOrEqual(shown.window / 2 - 1)
  })

  test('at 360 the frame keeps at least half the window\'s height', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
    const shown = await frameAt(page, 360, 780)
    expect(shown.frame).toBeGreaterThanOrEqual(shown.window / 2 - 1)
  })
})
