/**
 * 7.627.00, the owner's item 6 ("we should unify all to the same behaviour"): every section's New in the Documents
 * tab is the same menu, listing that section's ways to start. It opens in a portal above the page and the app's
 * sidebar, fully inside the viewport (the PRD and PR/FAQ menus opened leftward, under the sidebar). At 1280 and 1920
 * each New opens its menu, its box is inside the window, and at its corners and its middle the menu itself is what
 * shows (nothing covers it). Prototypes' build keeps its "needs a PRD or PR/FAQ" reason when it is unavailable.
 *
 * Mock only: the mock project's documents tab (reads only; nothing is chosen).
 */
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { documentsPath } from '../lib/canvas'
import { MOCK } from '../lib/env'
import { roleOf, settle, site } from '../lib/fixtures'

const PROJECT = 'proj_1'
const SECTIONS = [
  { name: 'New PRD', choices: ['Blank', 'With the wizard'] },
  { name: 'New PR/FAQ', choices: ['Blank', 'With the wizard'] },
  { name: 'New prototype', choices: ['Build a prototype'] },
  { name: 'New Document', choices: ['Blank'] },
] as const

/** The menu's box inside the window, and what the page shows at its corners (inset 4 px) and middle: the menu? */
async function shownWhole(page: Page, menu: Locator): Promise<{ inside: boolean, covered: number }> {
  return menu.evaluate((element) => {
    const box = element.getBoundingClientRect()
    const inside = box.left >= 0 && box.top >= 0 && box.right <= window.innerWidth && box.bottom <= window.innerHeight
    const points = [[box.left + 4, box.top + 4], [box.right - 4, box.top + 4], [box.left + 4, box.bottom - 4],
      [box.right - 4, box.bottom - 4], [box.left + box.width / 2, box.top + box.height / 2]]
    const covered = points.filter(([x = 0, y = 0]) => !element.contains(document.elementFromPoint(x, y))).length
    return { inside, covered }
  })
}

for (const [width, height] of [[1280, 800], [1920, 1080]] as const) {
  test(`at ${String(width)} every section's New opens the one menu, whole and above the page and the sidebar`, async ({ page }, testInfo) => {
    test.skip(!MOCK, 'the mock project\'s documents tab: mock only')
    test.skip(roleOf(testInfo) !== 'admin', 'the mock has one user, an admin')
    await page.setViewportSize({ width, height })
    await page.goto(site(documentsPath(PROJECT)), { waitUntil: 'domcontentloaded' })
    await settle(page, 800)
    for (const section of SECTIONS) {
      const button = page.getByRole('button', { name: section.name, exact: true })
      await expect(button).toHaveAttribute('aria-haspopup', 'menu')
      await button.click()
      const menu = page.getByRole('menu', { name: section.name, exact: true })
      await expect(menu).toBeVisible()
      await expect(menu.getByRole('menuitem')).toHaveText([...section.choices].map((choice) => new RegExp(`^${choice}`)))
      expect(await shownWhole(page, menu), `${section.name}: inside the window, nothing over it`).toStrictEqual({ inside: true, covered: 0 })
      await page.keyboard.press('Escape')
      await expect(menu).toHaveCount(0)
      await expect(button).toBeFocused()
    }
  })
}
