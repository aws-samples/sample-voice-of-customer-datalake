/**
 * 7.455.00, the feedback boards in a workspace (B2a; lambda/shared/feature_boards_routes.py, feature_boards_access.py
 * `scope_in`): a board route acts on the request's `X-Workspace-Id`, so a workspace's boards are its own and the
 * deployment's (no header) are as before.
 *
 * 1. A board made in acme (`POST /feature-requests/boards` with acme's header) is on `/workspace/acme/feature-requests`
 *    and opens there; juniper's `/workspace/juniper/feature-requests` does not list it and its slug is not found there,
 *    and neither do the deployment's boards (`GET /feature-requests/boards` with no header, whose share links stay).
 * 2. In acme the Boards tab and the board page carry no deployment-data notice (the boards are acme's), and the board
 *    card offers its share link, acme's own public page `/board/acme/{slug}` (7.515.00); the Insights tab
 *    shows acme's own insights (7.492.00), with the admin's Enrich (its jobs name acme, 7.493.00).
 *
 * MOCK ONLY: it needs the mock's fictional workspaces (`PUT /__mock/workspaces`, on for the spec and off again
 * afterwards, as workspaces.spec.ts does); mock-boards.js keeps each place's boards by the header. It deletes the board
 * it made.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --project=admin --reporter=line tests/boards-workspace.spec.ts
 */
import { expect, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK, RUN_ID } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

/** common.json workspaces.deploymentShared's words, featureRequests.json insights.label and insights.enrich's
 * opening, boards.notFoundTitle and boards.copyBoardLink's opening (English), and the closed-filing notice's words
 * before 7.557.00 (gone: it must not come back). */
const TEXT = {
  notice: /shared across the deployment until workspaces are switched on/,
  insights: 'Board insights',
  enrich: /^Enrich/,
  filingClosed: "New requests and votes aren't available in a workspace yet",
  notFound: 'Board not found',
  copyLink: 'Copy link',
} as const
const BOARD = { name: `E2E ${RUN_ID} acme board`, slug: `e2e-${RUN_ID.toLowerCase()}-acme-board` } as const

/** Acme's id, read from `GET /me/workspaces` (never copied from the mock). */
async function acmeId(): Promise<string> {
  const { status, body } = await apiCall('admin', 'GET', '/me/workspaces')
  expect(status).toBe(200)
  const rows: unknown[] = isRecord(body) && Array.isArray(body['workspaces']) ? body['workspaces'] : []
  const acme = rows.find((row) => isRecord(row) && row['slug'] === 'acme')
  const id = isRecord(acme) ? acme['id'] : undefined
  if (typeof id !== 'string') throw new Error('the mock has no acme workspace')
  return id
}

async function visit(page: Page, pathname: string): Promise<void> {
  await page.goto(site(pathname), { waitUntil: 'domcontentloaded' })
  await settle(page, 400)
}

test.describe('feedback boards in a workspace', () => {
  test.skip(!MOCK, "needs the mock's fictional workspaces: dev mock only")
  let workspace = ''
  let boardId = ''

  test.beforeAll(async () => {
    expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true })).status).toBe(200)
    workspace = await acmeId()
    const made = await apiCall('admin', 'POST', '/feature-requests/boards',
      { name: BOARD.name, slug: BOARD.slug, template: 'blank' }, { workspace })
    expect(made.status).toBe(201)
    const board = isRecord(made.body) ? made.body['board'] : undefined
    boardId = isRecord(board) && typeof board['board_id'] === 'string' ? board['board_id'] : ''
    expect(boardId).not.toBe('')
  })

  test.afterAll(async () => {
    if (boardId !== '') await apiCall('admin', 'DELETE', `/feature-requests/boards/${boardId}`, undefined, { workspace })
    await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
  })

  test("a workspace's board is its own; the deployment's list does not show it", async ({ page }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'the board is made by an admin')
    const role = roleOf(testInfo)
    const card = page.getByTestId(`board-card-${boardId}`)
    await assertStep(page, role, 'bw-01-acme-list', async () => {
      await visit(page, '/workspace/acme/feature-requests')
      await expect(page.getByRole('heading', { name: 'Feedback boards', level: 1 })).toBeVisible()
      await expect(card).toBeVisible()
      await expect(page.getByText(TEXT.notice)).toHaveCount(0)
      // Its share link is the workspace's own public page (7.515.00: /board/acme/<slug>), never the deployment's.
      // An admin's Copy link is in the card's ⋯ menu (two buttons a row, design system rule 10).
      await card.getByRole('button', { name: `More actions for ${BOARD.name}`, exact: true }).click()
      await expect(page.getByRole('menuitem', { name: TEXT.copyLink })).toBeVisible()
      await page.keyboard.press('Escape')
    })
    await assertStep(page, role, 'bw-02-acme-board', async () => {
      await card.getByRole('link', { name: `Open ${BOARD.name}` }).click()
      await expect.poll(() => new URL(page.url()).pathname).toBe(`/workspace/acme/feature-requests/${BOARD.slug}`)
      await expect(page.getByRole('heading', { name: BOARD.name, level: 1 })).toBeVisible()
      await expect(page.getByText(TEXT.notice)).toHaveCount(0)
      // A workspace's boards take requests (7.557.00, the owner's F3): New request is there, no closed notice.
      await expect(page.getByRole('button', { name: 'New request' })).toBeVisible()
      await expect(page.getByText(TEXT.filingClosed)).toHaveCount(0)
    })
    await assertStep(page, role, 'bw-03-acme-insights', async () => {
      // acme's own insights (7.492.00), with the admin's Enrich: its jobs name acme (7.493.00).
      await visit(page, '/workspace/acme/feature-requests/insights')
      await expect(page.getByRole('region', { name: TEXT.insights })).toBeVisible()
      await expect(page.getByRole('button', { name: TEXT.enrich })).toBeVisible()
      await expect(page.getByText(TEXT.notice)).toHaveCount(0)
    })
    await assertStep(page, role, 'bw-04-juniper', async () => {
      // Another workspace's list has its own Sales board and not acme's new one, whose slug is not found there.
      await visit(page, '/workspace/juniper/feature-requests')
      await expect(page.getByTestId('board-card-brd_sales')).toBeVisible()
      await expect(card).toHaveCount(0)
      await visit(page, `/workspace/juniper/feature-requests/${BOARD.slug}`)
      await expect(page.getByRole('heading', { name: TEXT.notFound })).toBeVisible()
    })
    // The deployment's own boards (no header; with workspaces on the app opens none outside a workspace): acme's board
    // is not among them, and their share links are there.
    const { status, body } = await apiCall('admin', 'GET', '/feature-requests/boards')
    expect(status).toBe(200)
    const listed: unknown[] = isRecord(body) && Array.isArray(body['boards']) ? body['boards'] : []
    expect(listed.some((row) => isRecord(row) && row['board_id'] === boardId)).toBe(false)
    const sales = listed.find((row) => isRecord(row) && row['board_id'] === 'brd_sales')
    expect(isRecord(sales) ? sales['share_url'] : '').toMatch(/\/board\/sales-feature-requests$/)
    // acme's own board shares at acme's public page.
    const own = await apiCall('admin', 'GET', `/feature-requests/boards/${boardId}`, undefined, { workspace })
    const ownBoard = isRecord(own.body) ? own.body['board'] : undefined
    expect(isRecord(ownBoard) ? ownBoard['share_url'] : '').toMatch(new RegExp(`/board/acme/${BOARD.slug}$`))
    const theirs = await apiCall('admin', 'GET', `/feature-requests/boards/${BOARD.slug}`, undefined, { expect: [404] })
    expect(theirs.status).toBe(404)
  })
})
