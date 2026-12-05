/**
 * The web app's first run on a deployment born on workspaces (7.309.00, 3h-S12a-2b; docs/multi-workspace.md), against
 * the dev mock answering as one (mock-workspaces.js, `PUT /__mock/workspaces {"enabled": true, "required": true}`: the
 * projects' switch on, `GET /me/workspaces` saying `workspaces_required: true`, the caller a member of no workspace,
 * `/projects` naming none refused with the 409 `workspace_required`). Outside a workspace the gate opens no page:
 *
 * 1. A platform admin in none of the deployment's two workspaces gets "Choose a workspace or create one", the
 *    platform's list with Enter; Enter on Juniper Trail Co. is a full page load into `/workspace/juniper/`, the header
 *    naming it with the Admin role and every call of the page naming juniper.
 * 2. With no workspace at all yet (`empty`), "Create your first workspace" with the form open; the create enters the
 *    new workspace with a full page load, the caller its admin, every call naming it.
 * 3. Anyone else (`platformAdmin: false`, signed in as a member of `users` only) reads "You don't belong to a workspace
 *    yet" at every address of the app: no form, no navigation, no projects request.
 * 4. A list that does not say so (`required: "refusal"`): the Projects page asks, the 409 answers, and the gate takes
 *    the platform admin to the choice instead of a refused page.
 *
 * MOCK ONLY: no deployed stack is born on workspaces yet (7.309.00's live check is the first deploy of one made with
 * -c workspacesNative=true). Each part sets the switch afresh and turns it off afterwards, so the other mock specs keep
 * the app without workspaces. A DEV build without Cognito is a platform admin's session (store/authStore.ts, the
 * local-dev bypass), so part 3 serves `/config.json` with a fake app pool and answers Cognito's token refresh in the
 * browser with a token of the `users` group, as board.spec.ts answers its sign-up: nothing leaves the browser for AWS.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line tests/workspace-first-run.spec.ts
 */
import { expect, type Page, type Request, type Route } from '@playwright/test'
import { test } from '../lib/test'
import { apiCall } from '../lib/api'
import { apiUrl, MOCK } from '../lib/env'
import { assertStep, escapeRegExp, roleOf, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

/** common.json workspaces.* strings (English). */
const TEXT = {
  choice: 'Choose a workspace or create one',
  firstRun: 'Create your first workspace',
  noWorkspace: 'You don\'t belong to a workspace yet',
  noWorkspaceBody: 'Ask your administrator to invite you. Once they have, your workspace opens here.',
  allWorkspaces: 'All workspaces',
  createOffer: 'Create a workspace',
  acme: 'Acme Outfitters',
  juniper: 'Juniper Trail Co.',
  field: 'Field Team',
} as const

/** The workspace part 2 creates. */
const FIELD_SLUG = 'field-team'

const SKIP_REASON = 'needs the dev mock born on workspaces (no deployed stack is yet): dev mock only'

/** The switch afresh as a deployment born on workspaces, with `fields` (mock-workspaces.js `control`). */
async function bornOnWorkspaces(fields: Record<string, unknown> = {}): Promise<void> {
  const answer = await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true, required: true, ...fields })
  expect(answer.status).toBe(200)
}

async function switchOff(): Promise<void> {
  await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
}

/** The id of the platform's workspace `slug`, from the platform list (so the spec never copies an id). */
async function platformId(slug: string): Promise<string> {
  const { status, body } = await apiCall('admin', 'GET', '/platform/workspaces')
  expect(status).toBe(200)
  const rows: unknown[] = isRecord(body) && Array.isArray(body['workspaces']) ? body['workspaces'] : []
  const row = rows.find((candidate) => isRecord(candidate) && candidate['slug'] === slug)
  return isRecord(row) && typeof row['id'] === 'string' ? row['id'] : ''
}

/** Whether `request` goes to the API's `/projects` (the list or the create) naming no workspace. */
function namesNoWorkspace(request: Request): boolean {
  const url = new URL(request.url())
  return url.origin === new URL(apiUrl()).origin && url.pathname === '/projects' && request.method() !== 'OPTIONS'
    && request.headers()['x-workspace-id'] === undefined
}

/** Every projects request naming no workspace that the page sends from now on. */
function unnamedProjectRequests(page: Page): Request[] {
  const seen: Request[] = []
  page.on('request', (request) => { if (namesNoWorkspace(request)) seen.push(request) })
  return seen
}

/** The statuses of the answers to those requests, from now on. */
function unnamedProjectAnswers(page: Page): number[] {
  const seen: number[] = []
  page.on('response', (response) => { if (namesNoWorkspace(response.request())) seen.push(response.status()) })
  return seen
}

/**
 * The distinct X-Workspace-Id values of the API requests a document under `documentPath` sends from now on, as
 * workspace-admin.spec.ts reads them: the caller's list, the platform routes and the agents calls naming no workspace
 * (sent in the deployment's scope on purpose, src/api/agentsApi.ts) left out.
 */
function workspaceIdsSent(page: Page, documentPath: string): () => string[] {
  const seen: Request[] = []
  const origin = new URL(apiUrl()).origin
  page.on('request', (request) => {
    const url = new URL(request.url())
    if (url.origin !== origin || request.method() === 'OPTIONS') return
    if (url.pathname === '/me/workspaces' || url.pathname.startsWith('/platform/')) return
    const agents = url.pathname === '/agents' || url.pathname.startsWith('/agents/')
    if (agents && request.headers()['x-workspace-id'] === undefined) return
    if (new URL(request.frame().url()).pathname.startsWith(documentPath)) seen.push(request)
  })
  return () => [...new Set(seen.map((request) => request.headers()['x-workspace-id'] ?? '(none)'))]
}

const mainNavigation = (page: Page) => page.getByRole('navigation', { name: 'Main' })

/** The header's workspace menu for `name` with the Admin role (either label: with or without others to switch to). */
const workspaceMenu = (page: Page, name: string) =>
  page.getByRole('button', { name: new RegExp(`^Workspace: ${escapeRegExp(name)}, Admin\\.`) })

// ---- part 3's session: a member of `users` only, through a fake app pool ----

/** The app pool `/config.json` names in part 3: no such pool exists, Cognito is answered in the browser. */
const POOL = { userPoolId: 'us-east-1_e2eAppMock', clientId: 'e2eappmockclient', region: 'us-east-1' } as const
const COGNITO = /^https:\/\/cognito-idp\.[a-z0-9-]+\.amazonaws\.com\//
/** What Amplify sends to refresh the session a page load restores (ProtectedRoute's validation). */
const REFRESH = 'AWSCognitoIdentityProviderService.GetTokensFromRefreshToken'
/** The person signed in: in the deployment's `users` group, no administrator and no platform admin. */
const MEMBER = {
  username: 'vic-viewer', email: 'viewer@example.com', name: 'Vic Viewer', sub: 'sub-viewer-demo',
} as const
const MEMBER_GROUPS = ['users']

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Headers': '*',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
}

/** An unsigned JWT of `claims`: the app and Amplify decode a token and never verify it (the API does). */
function unsignedJwt(claims: Record<string, unknown>): string {
  const part = (value: object): string => Buffer.from(JSON.stringify(value)).toString('base64url')
  return `${part({ alg: 'none', typ: 'JWT' })}.${part(claims)}.e2e`
}

/** The member's ID and access tokens, valid for an hour from now. */
function memberTokens(): { idToken: string; accessToken: string } {
  const now = Math.floor(Date.now() / 1000)
  const common = { sub: MEMBER.sub, iat: now, exp: now + 3600, 'cognito:groups': MEMBER_GROUPS,
    iss: `https://cognito-idp.${POOL.region}.amazonaws.com/${POOL.userPoolId}` }
  return {
    idToken: unsignedJwt({ ...common, token_use: 'id', aud: POOL.clientId, 'cognito:username': MEMBER.username,
      email: MEMBER.email, name: MEMBER.name }),
    accessToken: unsignedJwt({ ...common, token_use: 'access', client_id: POOL.clientId, username: MEMBER.username }),
  }
}

/** Cognito's answer to a refresh: the member's tokens; any other call is aborted (and recorded). */
async function answerCognito(route: Route, targets: string[]): Promise<void> {
  const request = route.request()
  if (request.method() === 'OPTIONS') {
    await route.fulfill({ status: 204, headers: CORS })
    return
  }
  const target = request.headers()['x-amz-target'] ?? ''
  targets.push(target)
  if (target !== REFRESH) {
    await route.abort('blockedbyclient')
    return
  }
  const { idToken, accessToken } = memberTokens()
  const result = { IdToken: idToken, AccessToken: accessToken, ExpiresIn: 3600, TokenType: 'Bearer' }
  await route.fulfill({
    status: 200,
    headers: { ...CORS, 'Content-Type': 'application/x-amz-json-1.1' },
    body: JSON.stringify({ AuthenticationResult: result }),
  })
}

/**
 * The page signed in as MEMBER: `/config.json` names the fake pool (so the local-dev bypass is off and the groups are
 * the token's), Amplify's store and the app's `voc-auth` hold the member's session, and Cognito's refresh is answered
 * here. Returns the X-Amz-Target of every Cognito call the page makes.
 */
async function signInAsMember(page: Page): Promise<string[]> {
  const targets: string[] = []
  const context = page.context()
  const config = { apiEndpoint: apiUrl(), cognito: POOL }
  await context.route(site('/config.json'), (route) => route.fulfill({ json: config }))
  await context.route(COGNITO, (route) => answerCognito(route, targets))
  const tokens = memberTokens()
  await page.addInitScript(({ clientId, member, groups, idToken, accessToken }) => {
    const prefix = `CognitoIdentityServiceProvider.${clientId}`
    window.localStorage.setItem(`${prefix}.LastAuthUser`, member.username)
    window.localStorage.setItem(`${prefix}.${member.username}.idToken`, idToken)
    window.localStorage.setItem(`${prefix}.${member.username}.accessToken`, accessToken)
    window.localStorage.setItem(`${prefix}.${member.username}.refreshToken`, 'e2e-refresh-token')
    window.localStorage.setItem(`${prefix}.${member.username}.clockDrift`, '0')
    const user = { ...member, groups }
    const state = { user, accessToken, idToken, isAuthenticated: true }
    window.localStorage.setItem('voc-auth', JSON.stringify({ state, version: 1 }))
  }, { clientId: POOL.clientId, member: MEMBER, groups: MEMBER_GROUPS, ...tokens })
  return targets
}

test.describe('the first run: a platform admin in none of the workspaces', () => {
  test.skip(!MOCK, SKIP_REASON)
  test.describe.configure({ mode: 'serial' })
  test.beforeAll(async () => { await bornOnWorkspaces() })
  test.afterAll(switchOff)

  test('a platform admin in no workspace enters one from the deployment\'s list', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'workspace-first-run-01-enter', async () => {
      const juniperId = await platformId('juniper')
      const unnamed = unnamedProjectRequests(page)
      await page.goto(site('/projects'), { waitUntil: 'domcontentloaded' })
      await expect(page.getByRole('heading', { name: TEXT.choice, level: 1 }), 'the choice, not the app').toBeVisible()
      const list = page.getByRole('list', { name: TEXT.allWorkspaces })
      await expect(list.getByRole('button')).toHaveCount(2)
      await expect(list.getByRole('button', { name: `Enter ${TEXT.acme}` })).toBeVisible()
      await expect(page.getByRole('button', { name: TEXT.createOffer })).toHaveAttribute('aria-expanded', 'false')
      await expect(mainNavigation(page)).toHaveCount(0)
      expect(unnamed, 'no page asked for the projects outside a workspace').toHaveLength(0)
      const sent = workspaceIdsSent(page, '/workspace/juniper/')
      const enter = list.getByRole('button', { name: `Enter ${TEXT.juniper}` })
      await Promise.all([page.waitForEvent('load'), enter.click()])
      await page.waitForURL(/\/workspace\/juniper\/$/)
      await expect(workspaceMenu(page, TEXT.juniper)).toBeVisible()
      await expect(mainNavigation(page)).toBeVisible()
      // Every call the page has sent names juniper (one value), polled until the page's calls have gone out.
      await expect.poll(sent).toStrictEqual([juniperId])
    })
  })
})

test.describe('the first run: a platform admin where no workspace exists yet', () => {
  test.skip(!MOCK, SKIP_REASON)
  test.describe.configure({ mode: 'serial' })
  test.beforeAll(async () => { await bornOnWorkspaces({ empty: true }) })
  test.afterAll(switchOff)

  test('a platform admin creates the first workspace from the form and lands inside it', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'workspace-first-run-02-create-first', async () => {
      await page.goto(site('/'), { waitUntil: 'domcontentloaded' })
      const firstRun = page.getByRole('heading', { name: TEXT.firstRun, level: 1 })
      await expect(firstRun, 'the first run, not the app').toBeVisible()
      const form = page.getByRole('form', { name: TEXT.createOffer })
      await expect(form).toBeVisible()
      await expect(mainNavigation(page)).toHaveCount(0)
      await form.getByLabel('Name', { exact: true }).fill(TEXT.field)
      await form.getByLabel('Address (slug)').fill(FIELD_SLUG)
      const sent = workspaceIdsSent(page, `/workspace/${FIELD_SLUG}/`)
      await Promise.all([page.waitForEvent('load'), form.getByRole('button', { name: 'Create workspace' }).click()])
      await page.waitForURL(new RegExp(`/workspace/${FIELD_SLUG}/$`))
      await expect(workspaceMenu(page, TEXT.field)).toBeVisible()
      await expect(mainNavigation(page)).toBeVisible()
      const fieldId = await platformId(FIELD_SLUG)
      expect(fieldId).toMatch(/^ws_/)
      await expect.poll(sent).toStrictEqual([fieldId])
    })
  })
})

test.describe('the first run: anyone else, in no workspace', () => {
  test.skip(!MOCK, SKIP_REASON)
  test.describe.configure({ mode: 'serial' })
  test.beforeAll(async () => { await bornOnWorkspaces({ platformAdmin: false }) })
  test.afterAll(switchOff)

  test('a member of no workspace is told to ask for an invitation, and no page opens', async ({ page }, testInfo) => {
    const cognito = await signInAsMember(page)
    await assertStep(page, roleOf(testInfo), 'workspace-first-run-03-no-workspace', async () => {
      const unnamed = unnamedProjectRequests(page)
      for (const path of ['/projects', '/dashboard', '/admin/workspaces/all']) {
        await page.goto(site(path), { waitUntil: 'domcontentloaded' })
        const told = page.getByRole('heading', { name: TEXT.noWorkspace, level: 1 })
        await expect(told, `${path}: the no-workspace page, not the app`).toBeVisible()
        await expect(page.getByText(TEXT.noWorkspaceBody)).toBeVisible()
        await expect(mainNavigation(page), `${path}: no navigation`).toHaveCount(0)
        await expect(page.getByRole('form')).toHaveCount(0)
        // Sign out is all the page offers: no Enter, no Create a workspace, no link into the app.
        await expect(page.getByRole('main').getByRole('button')).toHaveCount(1)
        await expect(page.getByRole('main').getByRole('button', { name: 'Sign out' })).toBeVisible()
        await expect(page.getByRole('main').getByRole('link')).toHaveCount(0)
      }
      expect(unnamed, 'no page asked for the projects outside a workspace').toHaveLength(0)
      // The session was the member's (each page load refreshed it), not the local-dev bypass's platform admin.
      expect(cognito.length).toBeGreaterThan(0)
      expect(new Set(cognito)).toStrictEqual(new Set([REFRESH]))
    })
  })
})

test.describe('the first run: a 409 workspace_required on a page the app opened', () => {
  test.skip(!MOCK, SKIP_REASON)
  test.describe.configure({ mode: 'serial' })
  test.beforeAll(async () => { await bornOnWorkspaces({ required: 'refusal' }) })
  test.afterAll(switchOff)

  test('a refused projects request takes a platform admin from the page to the choice', async ({ page }, testInfo) => {
    await assertStep(page, roleOf(testInfo), 'workspace-first-run-04-refused', async () => {
      const answers = unnamedProjectAnswers(page)
      await page.goto(site('/projects'), { waitUntil: 'domcontentloaded' })
      // The list did not say a workspace is required: the page opened and asked, and the 409 is what turned the gate.
      await expect.poll(() => answers.includes(409), { message: 'the Projects page asked and was refused' }).toBe(true)
      const choice = page.getByRole('heading', { name: TEXT.choice, level: 1 })
      await expect(choice, 'the choice once the 409 says a workspace is required, not the refused page').toBeVisible()
      await expect(page.getByRole('button', { name: `Enter ${TEXT.juniper}` })).toBeVisible()
      await expect(mainNavigation(page)).toHaveCount(0)
    })
  })
})
