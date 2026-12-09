/**
 * 7.515.00, a workspace's public boards (owner decision D1 (a)): `/board/{workspace slug}/{board slug}` is that
 * workspace's board for a visitor signed in to the BOARD pool, every call naming it (`X-Board-Workspace`), reads only
 * (pages/Board/boardHost.ts `boardPlace`, lambda/shared/feature_boards_access.py `_page_scope`).
 *
 * 1. A board-session visitor opens `/board/northwind-labs/product-ideas`: the board (h1 "Product ideas") and its
 *    request, filing closed (the notice, no "New request"), every board call with `X-Board-Workspace: northwind-labs`;
 *    the request opens on its own path, filing closed in its dialog too (no "+1").
 * 2. An unknown workspace slug shows the board-not-found state, whose link goes to `/board` (a workspace has no list of
 *    its own: one segment under `/board` is always a deployment's board).
 * 3. A write with the header is the API's 400 `not_per_workspace_yet`; an unknown slug is a 404.
 *
 * MOCK ONLY: the fictional `northwind-labs` workspace is the mock's (mock-boards.js). As board.spec.ts does, the run
 * serves a `/config.json` with a fake board pool; the board session is a stored unsigned token (services/boardSession.ts
 * keys, never sent to Cognito: every Cognito call is aborted), and each API call is marked as the mock's board-pool
 * caller (`x-mock-board-viewer: board`).
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --project=admin --reporter=line tests/boards-public-workspace.spec.ts
 */
import { expect, type Browser, type BrowserContext, type Page } from '@playwright/test'
import { test } from '../lib/test'
import { MOCK, apiUrl } from '../lib/env'
import { assertStep, roleOf, settle, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'
import { anonymousContext } from '../lib/mode'
import { e2eFetch } from '../lib/trafficTag'

const WORKSPACE = 'northwind-labs'
const BOARD = { slug: 'product-ideas', name: 'Product ideas' } as const
const REQUEST = { id: 'fr_00000000000000a1', title: 'Dark mode for the reports' } as const
const VISITOR = 'sam.seller@example.com'
const BOARD_CLIENT = 'e2eboardmockclient'
const COGNITO = /^https:\/\/cognito-idp\.[a-z0-9-]+\.amazonaws\.com\//

/** featureRequests.json boards.filingNotInWorkspace, boards.notFoundTitle and boards.backToBoards (English). */
const TEXT = {
  filingClosed: "New requests and votes aren't available in a workspace yet",
  notFound: 'Board not found',
  backToBoards: 'Back to the boards',
} as const

/** The runtime config the mock run serves: the mock API, a fake app pool and a fake board pool (as board.spec.ts). */
const MOCK_CONFIG = {
  cognito: { userPoolId: 'us-east-1_e2eAppMock', clientId: 'e2eappmockclient', region: 'us-east-1' },
  board: { userPoolId: 'us-east-1_e2eBoardMock', clientId: BOARD_CLIENT },
}

/** An unsigned JWT with `claims` (the SPA only reads its claims; the mock checks no token). */
function unsignedJwt(claims: Record<string, unknown>): string {
  const part = (value: unknown) => Buffer.from(JSON.stringify(value)).toString('base64url')
  return `${part({ alg: 'none', typ: 'JWT' })}.${part(claims)}.e2e`
}

/** The board session's keys in localStorage (services/boardSession.ts), signed in as `VISITOR` for an hour. */
function boardSessionItems(): Record<string, string> {
  const exp = Math.floor(Date.now() / 1000) + 3600
  const prefix = `CognitoIdentityServiceProvider.${BOARD_CLIENT}`
  return {
    [`${prefix}.LastAuthUser`]: VISITOR,
    [`${prefix}.${VISITOR}.idToken`]: unsignedJwt({ email: VISITOR, token_use: 'id', exp }),
    [`${prefix}.${VISITOR}.accessToken`]: unsignedJwt({ token_use: 'access', exp }),
    [`${prefix}.${VISITOR}.refreshToken`]: 'e2e-refresh-token',
  }
}

/** A context signed in to the board pool on the mock, and the `X-Board-Workspace` of every board call it makes. */
async function boardVisitor(browser: Browser): Promise<{ context: BrowserContext; named: Array<string | null> }> {
  const context = await anonymousContext(browser, { width: 1440, height: 900 })
  await context.route(site('/config.json'), (route) => route.fulfill({ json: { ...MOCK_CONFIG, apiEndpoint: apiUrl() } }))
  await context.route(COGNITO, (route) => route.abort('blockedbyclient'))
  await context.route(`${apiUrl()}/**`, (route) => route.continue({ headers: { ...route.request().headers(), 'x-mock-board-viewer': 'board' } }))
  await context.addInitScript((items: Record<string, string>) => {
    for (const [key, value] of Object.entries(items)) window.localStorage.setItem(key, value)
  }, boardSessionItems())
  const named: Array<string | null> = []
  context.on('request', (request) => {
    if (request.url().startsWith(`${apiUrl()}/feature-requests`) && request.method() !== 'OPTIONS') {
      named.push(request.headers()['x-board-workspace'] ?? null)
    }
  })
  return { context, named }
}

async function visit(page: Page, pathname: string): Promise<void> {
  await page.goto(site(pathname), { waitUntil: 'domcontentloaded' })
  await settle(page, 400)
}

test.describe("a workspace's public board (/board/<workspace>/<board>)", () => {
  test.skip(!MOCK, "needs the mock's fictional northwind-labs workspace: dev mock only")

  test('a board-session visitor reads the workspace board, filing closed; an unknown workspace is not found', async ({ browser }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'a public page: one role is enough')
    const { context, named } = await boardVisitor(browser)
    try {
      const page = await context.newPage()
      await assertStep(page, 'user', 'bpw-01-board', async (r) => {
        await visit(page, `/board/${WORKSPACE}/${BOARD.slug}`)
        await expect(page.getByRole('heading', { name: BOARD.name, level: 1 })).toBeVisible()
        await expect(page.getByText(VISITOR)).toBeVisible()
        await expect(page.getByRole('button', { name: REQUEST.title })).toBeVisible()
        await expect(page.getByTestId('board-filing-closed')).toContainText(TEXT.filingClosed)
        await expect(page.getByRole('button', { name: 'New request' })).toHaveCount(0)
        expect(new URL(page.url()).pathname).toBe(`/board/${WORKSPACE}/${BOARD.slug}`)
        expect(named.length, 'the board was read').toBeGreaterThan(0)
        expect(named.every((header) => header === WORKSPACE), `X-Board-Workspace on every call: ${named.join(', ')}`).toBe(true)
        r.note(`${String(named.length)} board call(s), each naming ${WORKSPACE}`)
      })
      await assertStep(page, 'user', 'bpw-02-request', async () => {
        await page.getByRole('button', { name: REQUEST.title }).click()
        const dialog = page.getByRole('dialog', { name: REQUEST.title })
        await expect(dialog).toBeVisible()
        await expect.poll(() => new URL(page.url()).pathname).toBe(`/board/${WORKSPACE}/${BOARD.slug}/${REQUEST.id}`)
        await expect(dialog.getByTestId('board-filing-closed')).toContainText(TEXT.filingClosed)
        await expect(dialog.getByRole('button', { name: /^\+1/ })).toHaveCount(0)
        await page.keyboard.press('Escape')
        await expect(dialog).toHaveCount(0)
        await expect.poll(() => new URL(page.url()).pathname).toBe(`/board/${WORKSPACE}/${BOARD.slug}`)
      })
      await assertStep(page, 'user', 'bpw-03-unknown-workspace', async () => {
        await visit(page, `/board/no-such-workspace/${BOARD.slug}`)
        await expect(page.getByRole('heading', { name: TEXT.notFound, level: 1 })).toBeVisible()
        await expect(page.getByRole('link', { name: TEXT.backToBoards })).toHaveAttribute('href', '/board')
      })
    } finally {
      await context.close()
    }
  })

  test('the API refuses a write with the header (400 not_per_workspace_yet) and an unknown slug (404)', async ({}, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'API checks: one role is enough')
    const headers = { 'Content-Type': 'application/json', 'x-mock-board-viewer': 'board', 'X-Board-Workspace': WORKSPACE }
    const write = await e2eFetch(`${apiUrl()}/feature-requests`, {
      method: 'POST', headers, body: JSON.stringify({ board: BOARD.slug, title: 'Not filed', description: '', name: 'Sam', fields: {} }),
    }, { expect: [400] })
    const refused: unknown = await write.json()
    expect(write.status).toBe(400)
    expect(isRecord(refused) ? refused['code'] : undefined).toBe('not_per_workspace_yet')
    const unknown = await e2eFetch(`${apiUrl()}/feature-requests/boards`, { headers: { ...headers, 'X-Board-Workspace': 'no-such-workspace' } }, { expect: [404] })
    expect(unknown.status).toBe(404)
    const read = await e2eFetch(`${apiUrl()}/feature-requests/boards`, { headers })
    const listed: unknown = await read.json()
    const boards: unknown[] = isRecord(listed) && Array.isArray(listed['boards']) ? listed['boards'] : []
    const ideas = boards.find((row) => isRecord(row) && row['slug'] === BOARD.slug)
    expect(isRecord(ideas) ? ideas['share_url'] : '').toMatch(new RegExp(`/board/${WORKSPACE}/${BOARD.slug}$`))
  })
})
