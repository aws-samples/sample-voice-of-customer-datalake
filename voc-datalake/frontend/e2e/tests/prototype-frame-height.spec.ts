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
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall, stringField } from '../lib/api'
import { revealDocumentRow, storedDocument } from '../lib/canvas'
import { MOCK, RUN_PREFIX } from '../lib/env'
import { isRecord } from '../lib/guards'
import { roleOf, settle, site } from '../lib/fixtures'
import { serveMockPrototypeUrl } from '../lib/mock-prototype-url'

const PROJECT = 'proj_1'
const MAX_JOB_POLLS = 5
/** The owner's window: 1512×772, a laptop's. */
const LAPTOP_HEIGHT = 772

/** Builds a prototype through the mock's job; returns the document's id and title. */
async function build(width: number): Promise<{ documentId: string, title: string }> {
  const title = `${RUN_PREFIX}Frame height ${String(width)} ${String(Date.now())}`
  const started = await apiCall('admin', 'POST', `/projects/${PROJECT}/build-prototype`, { title })
  const jobId = stringField(isRecord(started.body) ? started.body : undefined, 'job_id') ?? ''
  for (let poll = 0; poll < MAX_JOB_POLLS; poll += 1) {
    const job = await apiCall('admin', 'GET', `/projects/${PROJECT}/jobs/${jobId}`)
    const record = isRecord(job.body) && isRecord(job.body['job']) ? job.body['job'] : job.body
    const result = isRecord(record) && isRecord(record['result']) ? record['result'] : undefined
    // (the document's own title: the series' versioned name)
    const documentId = stringField(result, 'document_id')
    if (documentId !== undefined) return { documentId, title: stringField(result, 'title') ?? title }
  }
  throw new Error('the mock build-prototype job produced no document')
}

/** The page's loads, at most, until the document list shows: a fresh mock's first page can come up before its list
 *  (the dev server still building the page's modules), and a load again then finds it. */
const LOADS = 3

/** The built document's row in the Documents tab, the page loaded again until its list is there (at most LOADS). */
async function listedRow(page: Page, title: string): Promise<Locator> {
  for (let load = 1; ; load += 1) {
    await page.goto(site(`/projects/${PROJECT}/documents`), { waitUntil: 'domcontentloaded' })
    await settle(page, 800)
    const listed = await page.getByRole('heading', { name: /^Prototypes, / }).or(page.getByRole('group', { name: 'Document sections', exact: true }))
      .first().waitFor({ state: 'visible', timeout: 10_000 }).then(() => true, () => false)
    if (listed || load === LOADS) return revealDocumentRow(page, title)
  }
}

/** The prototype's frame at `width`, opened from the Documents tab: its height and the window's. */
async function frameAt(page: Page, width: number, height: number): Promise<{ frame: number, window: number }> {
  await page.setViewportSize({ width, height })
  const { documentId, title } = await build(width)
  // The document itself, listed by the project read, before the page is opened (the job's done is not that).
  await expect.poll(async () => (await storedDocument(PROJECT, documentId)) !== undefined, { timeout: 10_000 }).toBe(true)
  await (await listedRow(page, title)).click()
  await expect(page.getByRole('heading', { name: title, level: 2 })).toBeVisible()
  const frame = page.locator(`iframe[title="${title}"]`)
  await expect(frame).toBeVisible()
  await settle(page, 600)
  return { frame: (await frame.boundingBox())?.height ?? 0, window: height }
}

/** How much of the prototype's frame a laptop's window shows, and where its top is. */
async function shownIn(page: Page): Promise<{ top: number, shown: number }> {
  const frame = page.locator('iframe')
  await expect(frame).toHaveCount(1)
  const box = await frame.boundingBox()
  const top = box?.y ?? LAPTOP_HEIGHT
  return { top, shown: Math.min(top + (box?.height ?? 0), LAPTOP_HEIGHT) - Math.max(top, 0) }
}

/** The page back at its top, every scrolled box with it (the page is the one scroll area). */
async function toTop(page: Page): Promise<void> {
  await page.evaluate(() => {
    for (const box of document.querySelectorAll('*')) if (box.scrollTop > 0) box.scrollTop = 0
    window.scrollTo(0, 0)
  })
  await settle(page, 300)
}

/** At 1440 × 772, the frame mostly below the window until `use` runs, then in view: its top in the window, at least
 *  600 px of it showing (7.619.00, the Mac's pass 6: the editor and the pins opened with about 290 px showing). */
async function expectBroughtIntoView(page: Page, use: () => Promise<void>): Promise<void> {
  await toTop(page)
  expect((await shownIn(page)).shown).toBeLessThan(600)   // (not vacuous: the frame starts low on the page)
  await use()
  await expect.poll(async () => (await shownIn(page)).shown, { timeout: 5_000 }).toBeGreaterThanOrEqual(600)
  expect((await shownIn(page)).top).toBeGreaterThanOrEqual(0)
}

test.describe('a prototype\'s live preview is brought into view when it is to be used (7.619.00)', () => {
  test.skip(!MOCK, 'builds a prototype: mock only')

  test('at 1440 × 772 opening the walkthrough editor brings the frame into view', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
    await frameAt(page, 1440, LAPTOP_HEIGHT)
    await expectBroughtIntoView(page, () => page.getByRole('button', { name: 'Walkthrough', exact: true }).click())
    await expect(page.getByTestId('walkthrough-editor')).toBeVisible()
  })

  test('at 1440 × 772 opening the tester pins brings the frame into view', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
    await serveMockPrototypeUrl(page)   // (Tester pins are offered for a URL-served prototype, as deployed)
    await frameAt(page, 1440, LAPTOP_HEIGHT)
    const pins = page.getByRole('button', { name: 'Tester pins', exact: true })
    // (a frame that opens the pins by itself has them open already: closed first, so the case opens them)
    if ((await pins.getAttribute('aria-pressed')) === 'true') await pins.click()
    await expectBroughtIntoView(page, () => pins.click())
    await expect(pins).toHaveAttribute('aria-pressed', 'true')
  })

  test('at 1440 × 772 Add a step brings the frame into view, where the element is picked', async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
    await frameAt(page, 1440, LAPTOP_HEIGHT)
    await page.getByRole('button', { name: 'Walkthrough', exact: true }).click()
    const add = page.getByTestId('walkthrough-editor').getByRole('button', { name: 'Add a step' })
    await expect(add).toBeEnabled()
    await expectBroughtIntoView(page, () => add.click())
  })
})

/** The served page's own length by design (7.627.00): taller than any window here. */
const DESIGNED = 2200

/** Inside the served prototype's frame: its page's height and the frame's window height. */
async function insideFrame(page: Page): Promise<{ page: number, window: number }> {
  const frame = page.frames().find((candidate) => candidate.url().includes('/e2e-prototype.html'))
  if (frame === undefined) throw new Error('no served prototype frame')
  return frame.evaluate(() => ({ page: document.documentElement.scrollHeight, window: window.innerHeight }))
}

test.describe('a prototype\'s live preview at its designed length (7.627.00, the owner\'s item 3a)', () => {
  test.skip(!MOCK, 'builds a prototype: mock only')

  for (const [width, height] of [[1440, LAPTOP_HEIGHT], [1024, LAPTOP_HEIGHT], [390, 844]] as const) {
    test(`at ${String(width)} the frame is as tall as its page: the page scrolls, never the frame`, async ({ page }, testInfo) => {
      test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
      await serveMockPrototypeUrl(page, { designedHeight: DESIGNED })
      await frameAt(page, width, height)
      const frame = page.locator('iframe')
      await expect.poll(async () => (await frame.boundingBox())?.height ?? 0, { timeout: 10_000 }).toBeGreaterThan(DESIGNED)
      const inside = await insideFrame(page)
      expect(inside.page - inside.window, 'nothing of the page is hidden in the frame').toBeLessThanOrEqual(1)
      // The viewer's page scrolls to the frame's end, and there the frame itself shows (no box above clips it).
      const end = await frame.evaluate((element) => {
        element.scrollIntoView({ block: 'end' })
        const box = element.getBoundingClientRect()
        const at = document.elementFromPoint(box.left + box.width / 2, box.bottom - 4)
        return { inWindow: box.bottom <= window.innerHeight + 1, frameShows: at === element }
      })
      expect(end, 'the frame\'s end reached by the page\'s scroll').toStrictEqual({ inWindow: true, frameShows: true })
    })
  }
})

/** What an editor's toolbar holds (7.627.00, item 3b): every action the row of links and buttons had. */
const EDITOR_TOOLS = ['Edit with the assistant', 'Feedback', 'Revise with feedback', 'Tester pins', 'Walkthrough', 'Open in new tab', 'Download .html']

test.describe('a prototype\'s actions as the document editor has its own (7.627.00, the owner\'s item 3b)', () => {
  test.skip(!MOCK, 'builds a prototype: mock only')

  for (const [width, height] of [[1440, LAPTOP_HEIGHT], [1024, LAPTOP_HEIGHT], [390, 844]] as const) {
    test(`at ${String(width)} a menu bar and a toolbar hold every action, all in the window`, async ({ page }, testInfo) => {
      test.skip(roleOf(testInfo) !== 'admin', 'the build runs as the admin editor')
      await serveMockPrototypeUrl(page)   // (a URL-served prototype: its links and Tester pins, as deployed)
      await frameAt(page, width, height)
      const toolbar = page.getByRole('toolbar', { name: 'Prototype tools', exact: true })
      await expect(toolbar.locator('[data-toolbar-item]')).toHaveCount(EDITOR_TOOLS.length)
      const shown = await toolbar.locator('[data-toolbar-item]').evaluateAll((items) => items.map((item) => {
        const box = item.getBoundingClientRect()
        return { name: item.getAttribute('aria-label'), inside: box.left >= 0 && box.right <= window.innerWidth && box.width > 0 }
      }))
      expect(shown).toStrictEqual(EDITOR_TOOLS.map((name) => ({ name, inside: true })))
      // From the keyboard the focused item's tooltip shows, beside it (never inside it: its visible content is its name).
      await toolbar.locator('[data-toolbar-item]').first().focus()
      await page.keyboard.press('ArrowRight')
      const focused = toolbar.locator('[data-toolbar-item]').nth(1)
      await expect(focused).toBeFocused()
      const tipId = ((await focused.getAttribute('aria-describedby')) ?? '').split(' ')[0] ?? ''
      await expect(page.locator(`[id="${tipId}"]`)).toBeVisible()
      expect(await focused.evaluate((item, id) => item.querySelector(`[id="${id}"]`) === null, tipId), 'the tip beside, not inside').toBe(true)
      await page.getByRole('button', { name: 'Review', exact: true }).click()
      await expect(page.getByRole('menu', { name: 'Review', exact: true }).getByRole('menuitem').or(
        page.getByRole('menu', { name: 'Review', exact: true }).getByRole('menuitemcheckbox'))).toHaveText([
        /^Edit with the assistant/, /^Feedback/, /^Revise with feedback/, /^Tester pins/, /^Walkthrough/])
      await page.keyboard.press('Escape')
      await page.getByRole('button', { name: 'Prototype', exact: true }).click()
      await expect(page.getByRole('menu', { name: 'Prototype', exact: true }).getByRole('menuitem')).toHaveText([/^Open in new tab/, /^Download \.html/])
      await page.keyboard.press('Escape')
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'no sideways scroll').toBe(true)
    })
  }
})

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
