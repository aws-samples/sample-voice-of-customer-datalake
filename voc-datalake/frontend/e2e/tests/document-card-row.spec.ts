/**
 * 7.627.00, the owner's item 7: a document card's header row (its type badge, ordinal and date) stays inside the card
 * whatever the type's length. A persona interview's row ("Persona interview", "2 of 2", the date) pushed the date past
 * the card's right edge, broken over two lines. At the list's narrowest (from 1280 px its column is 13rem) and on a
 * phone, each part of the row is inside the card and the date is on one line.
 *
 * Mock only: the project read is given two persona interviews (the mock files one only when a voice session ends).
 */
import { expect, type Locator, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { documentsPath, revealDocumentRow } from '../lib/canvas'
import { apiUrl, MOCK, RUN_PREFIX } from '../lib/env'
import { isRecord } from '../lib/guards'
import { roleOf, settle, site } from '../lib/fixtures'

const PROJECT = 'proj_1'
const PERSONA = `${RUN_PREFIX}Interview row`

/** Two interviews with one persona, the second the newer: the cards read "2 of 2" and "1 of 2". */
function interviews(): Array<Record<string, unknown>> {
  return [1, 2].map((n) => ({
    document_id: `doc_e2e_interview_${String(n)}`, document_type: 'persona_interview', synthetic: true,
    title: `Interview with ${PERSONA} ${String(n)}`, content: '# Interview', created_at: `2026-12-2${String(n)}T10:00:00Z`,
    updated_at: `2026-12-2${String(n)}T10:00:00Z`, derivation: { kind: 'persona_interview', persona_ids: ['persona_e2e'] },
  }))
}

/** Every read of the project holds the two interviews. */
async function withInterviews(page: Page): Promise<void> {
  const api = new URL(apiUrl())
  await page.route((url) => url.origin === api.origin && url.pathname === `/projects/${PROJECT}`, async (route) => {
    if (route.request().method() !== 'GET') return route.fallback()
    const response = await route.fetch()
    const body: unknown = await response.json()
    if (!isRecord(body) || !Array.isArray(body['documents'])) return route.fulfill({ response })
    await route.fulfill({ response, json: { ...body, documents: [...body['documents'], ...interviews()] } })
  })
}

/** Each of the card's header row's parts (badge, ordinal, date): how far it sits outside the card, and its lines. */
async function rowParts(card: Locator): Promise<Array<{ text: string, outside: number, lines: number }>> {
  return card.evaluate((element) => {
    const box = element.getBoundingClientRect()
    const row = element.querySelector('div')
    return [...(row?.children ?? [])].map((part) => {
      const rect = part.getBoundingClientRect()
      return {
        text: part.textContent?.trim() ?? '',
        outside: Math.max(0, box.left - rect.left, rect.right - box.right),
        lines: new Set([...part.getClientRects()].map((line) => Math.round(line.top))).size,
      }
    })
  })
}

for (const [width, height] of [[1280, 800], [390, 844]] as const) {
  test(`at ${String(width)} a persona interview card keeps its badge, ordinal and date inside the card`, async ({ page }, testInfo) => {
    test.skip(!MOCK, 'the project read is given two interviews: mock only')
    test.skip(roleOf(testInfo) !== 'admin', 'the mock has one user, an admin')
    await page.setViewportSize({ width, height })
    await withInterviews(page)
    await page.goto(site(documentsPath(PROJECT)), { waitUntil: 'domcontentloaded' })
    await settle(page, 800)
    const card = await revealDocumentRow(page, `Interview with ${PERSONA} 2`)
    const parts = await rowParts(card)
    expect(parts.map(({ text }) => text)).toEqual([expect.stringMatching(/interview/i), '2 of 2', expect.stringMatching(/\w/)])
    expect(parts.filter(({ outside }) => outside > 0.5), 'every part inside the card').toStrictEqual([])
    expect(parts.at(-1)?.lines, 'the date on one line').toBe(1)
  })
}
