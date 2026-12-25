/**
 * 7.617.00: an automation's page header on a phone. At 390 and 360 wide the name keeps a line of its own width (the
 * state chip, Run now and the ⋯ menu wrap below it), never one word to a line beside them; at 1024 they stay on the
 * name's row. Against the dev mock's seeded "Delivery pain → prototype".
 *
 * MOCK ONLY: it reads the mock's seeded agent.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/agent-header-phone.spec.ts
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK } from '../lib/env'
import { settle, site } from '../lib/fixtures'

const NAME = 'Delivery pain → prototype'

/** The heading's width and line count, and whether Run now sits below it. */
async function layout(page: Page, width: number) {
  await page.setViewportSize({ width, height: 800 })
  await page.goto(site('/agents/ag_5d1e0c9a7b3f'), { waitUntil: 'domcontentloaded' })
  await settle(page, 600)
  const heading = page.getByRole('heading', { level: 1, name: NAME })
  await expect(heading).toBeVisible()
  const box = await heading.boundingBox()
  const run = await page.getByRole('button', { name: 'Run now' }).first().boundingBox()
  const lineHeight = await heading.evaluate((el) => Number.parseFloat(getComputedStyle(el).lineHeight))
  return { width: box?.width ?? 0, lines: Math.round((box?.height ?? 0) / lineHeight), below: (run?.y ?? 0) >= (box?.y ?? 0) + (box?.height ?? 0) }
}

/** On a phone: the name at least 240 px wide, on at most two lines, Run now below it. */
const onItsOwnLine = (shown: { width: number, lines: number, below: boolean }) =>
  ({ wide: shown.width >= 240, short: shown.lines <= 2, below: shown.below })

test.describe('an automation\'s header on a phone', () => {
  test.skip(!MOCK, 'reads the dev mock\'s seeded agent')

  test('at 390 the name keeps its own line and the actions wrap below it', async ({ page }) => {
    expect(onItsOwnLine(await layout(page, 390))).toStrictEqual({ wide: true, short: true, below: true })
  })

  test('at 360 the name keeps its own line and the actions wrap below it', async ({ page }) => {
    expect(onItsOwnLine(await layout(page, 360))).toStrictEqual({ wide: true, short: true, below: true })
  })

  test('at 1024 the actions stay on the name\'s row', async ({ page }) => {
    const shown = await layout(page, 1024)
    expect([shown.lines, shown.below]).toStrictEqual([1, false])
  })
})
