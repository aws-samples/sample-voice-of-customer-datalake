/**
 * The every-tab walk (the owner's workspace-bounds proof, 12-12, step 2): in workspace A it opens every tab of the app,
 * makes the tab's data there, and checks that workspace B shows none of it, that A's item addresses and ids answer
 * not-found from B, and that someone outside A gets "Workspace not found" at each of A's tabs.
 *
 * Every list and read check of B has a positive control: B gets a tagged twin of A's item, made the same way, and B's
 * page must show the twin before it is asked to show none of A's. So a B that never loaded, never resolved or cannot
 * read the tab fails instead of passing. A's item address under B has only B's navigation seen first; the item API's
 * read (A's id from B, B's own id in B) is its control.
 *
 * The tabs are e2e/lib/workspaceTabs.json's, held to the router by src/workspaceTabs.lockstep.test.ts (a new route
 * fails there until it is listed). Each tab's `mock` says whether the dev mock keeps its store per workspace: on the
 * mock only the `scoped` tabs are asserted, the `shared` ones are skipped and named in the run's summary (their server
 * side is held to the API's two-workspace checks by lambda/api/test/test_workspace_tabs_covered.py); live, every tab is.
 * A tab's `knownGap` names reads in item 1's tables whose check is not in yet (NOT_BUILT, still the deployment's with
 * the slice that moves them; BY_DESIGN_SWITCHED and NOT_YET_SWITCHED, checked in its S3): named in the summary, and
 * where the tab's own item lives there (`leaksLive`), its live test is an expected failure until then.
 *
 * - **The dev mock** (its second pass, `@switched`: VITE_PROJECTS_PER_WORKSPACE=true): its two workspaces with the
 *   projects' switch on, every workspace's data its own (8.00.00's split: `ownData`, mock-own-data.js) and the caller
 *   an admin of both (`PUT /__mock/workspaces {"enabled": true, "resolve": true, "ownData": true,
 *   "adminEverywhere": true}`); A is acme, B juniper. The not-member check makes the caller juniper's member only.
 * - **Live** (`E2E_SITE`/`BASE_URL`, the two e2e users, the owner's step 3 on a fresh stack): `E2E_TABS_A` and
 *   `E2E_TABS_B` name two workspaces the e2e admin administers, and the e2e user must be a member of B and not of A.
 *   What the walk makes is left in those two workspaces, which the fresh stack's teardown removes.
 *
 *   E2E_MOCK=1 E2E_SITE=http://127.0.0.1:<VP> E2E_API=http://127.0.0.1:<MP> E2E_OUT=/tmp/e2e-mock \
 *     npx playwright test -c playwright.config.ts --reporter=line --grep @switched tests/workspace-tabs.spec.ts
 */
import { readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { expect, type Browser, type Page } from '@playwright/test'
import { prepareContext, test } from '../lib/test'
import { apiCall } from '../lib/api'
import { MOCK, storageStatePath } from '../lib/env'
import { roleOf, settle, site } from '../lib/fixtures'
import { isRecord } from '../lib/guards'

interface Create { readonly method: string; readonly path: string; readonly body: unknown }
interface KnownGap { readonly slice: string; readonly reads: readonly string[]; readonly leaksLive?: boolean }
interface Tab {
  readonly path: string; readonly name: string; readonly open: string; readonly mock: 'scoped' | 'shared'
  readonly reads: readonly string[]; readonly why?: string; readonly create?: Create; readonly id?: string
  readonly shows?: string; readonly showsAs?: 'text' | 'value'; readonly item?: string; readonly itemApi?: string
  readonly probe?: { readonly api: string; readonly finds: string }; readonly knownGap?: KnownGap
}

const HERE = path.dirname(fileURLToPath(import.meta.url))
const LIST: unknown = JSON.parse(readFileSync(path.join(HERE, '..', 'lib', 'workspaceTabs.json'), 'utf8'))
const TABS: readonly Tab[] = isRecord(LIST) && Array.isArray(LIST['tabs']) ? LIST['tabs'].filter(isTab) : []

function isTab(value: unknown): value is Tab {
  return isRecord(value) && typeof value['path'] === 'string' && typeof value['name'] === 'string'
    && typeof value['open'] === 'string' && (value['mock'] === 'scoped' || value['mock'] === 'shared') && Array.isArray(value['reads'])
}

/** common.json workspaces.notFound and the route error boundary's heading (English). */
const TEXT = { notFound: 'Workspace not found', boundary: 'Something went wrong' } as const

/** This run's tag: every name it makes carries it, so no two runs (or a live stack's own data) meet. */
const TAG = `e2e-tabs-${Date.now().toString(36)}`
const TABS_A = process.env['E2E_TABS_A'] ?? ''
const TABS_B = process.env['E2E_TABS_B'] ?? ''

interface Place { readonly id: string; readonly slug: string }
type Values = Readonly<Record<'name' | 'slug', string>>

/** A tab's run-tagged values in a workspace (`side`: a for A's item, b for B's twin): an id-safe slug and a name. */
const valuesOf = (index: number, tab: Tab, side: 'a' | 'b'): Values => {
  const slug = `${TAG}-${String(index).padStart(2, '0')}${side}`
  return { slug, name: `E2E ${tab.name} ${slug}` }
}

/** `text` with every `{name}` and `{slug}` filled. */
const filled = (text: string, values: Values): string =>
  text.replace(/\{(name|slug)\}/g, (_whole, key: string) => (key === 'name' ? values.name : values.slug))

/** A create's body with its strings filled, at any depth (a JSON round trip, the body being JSON). */
const filledBody = (body: unknown, values: Values): unknown => JSON.parse(filled(JSON.stringify(body), values))

/** The string at a dotted path of an answer (`board.slug`), or undefined. */
function atPath(value: unknown, dotted: string): string | undefined {
  const found = dotted.split('.').reduce<unknown>((at, key) => (isRecord(at) ? at[key] : undefined), value)
  return typeof found === 'string' ? found : undefined
}

/** The two workspaces: the mock's acme and juniper, or live the slugs E2E_TABS_A and E2E_TABS_B name. */
async function places(): Promise<{ a: Place; b: Place }> {
  const { body } = await apiCall('admin', 'GET', '/me/workspaces')
  const rows = isRecord(body) && Array.isArray(body['workspaces']) ? body['workspaces'] : []
  const bySlug = (slug: string): Place => {
    const row: unknown = rows.find((each: unknown) => isRecord(each) && each['slug'] === slug)
    const id = isRecord(row) && typeof row['id'] === 'string' ? row['id'] : ''
    expect(id, `the workspace ${slug} is the admin's`).not.toBe('')
    return { id, slug }
  }
  return MOCK ? { a: bySlug('acme'), b: bySlug('juniper') } : { a: bySlug(TABS_A), b: bySlug(TABS_B) }
}

/** Makes a tab's item in `place` (through the API, as the admin) and answers its id when the tab names one. */
async function make(tab: Tab, values: Values, place: Place): Promise<string | undefined> {
  if (tab.create === undefined) return undefined
  const made = await apiCall('admin', tab.create.method, filled(tab.create.path, values), filledBody(tab.create.body, values),
    { workspace: place.id })
  expect(made.status, `${tab.name}: the create in ${place.slug}`).toBeLessThan(300)
  if (tab.id === undefined) return undefined
  const id = atPath(made.body, tab.id)
  expect(id, `${tab.name}: the create in ${place.slug} answers ${tab.id}`).toBeDefined()
  return id
}

/** A tab's page in a workspace: loaded, that workspace's (not its not-found page), with no error boundary. */
async function openIn(page: Page, place: Place, address: string): Promise<void> {
  await page.goto(site(`/workspace/${place.slug}/${address}`), { waitUntil: 'domcontentloaded' })
  await expect(page.getByRole('navigation', { name: 'Main' })).toBeVisible()
  await settle(page)
  await expect(page.getByRole('heading', { name: TEXT.notFound })).toHaveCount(0)
  await expect(page.getByRole('heading', { name: TEXT.boundary })).toHaveCount(0)
  expect(new URL(page.url()).pathname.startsWith(`/workspace/${place.slug}/`), `${address} stays in ${place.slug}`).toBe(true)
}

/** How many places the tab shows a text: as text (exactly that run-tagged value), or as a field's value. */
async function shownCount(page: Page, tab: Tab, text: string): Promise<number> {
  if (tab.showsAs !== 'value') return page.getByText(text, { exact: true }).count()
  return page.locator('input, textarea').evaluateAll(
    (fields, wanted) => fields.filter((field) => (field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement)
      && field.value === wanted).length, text)
}

/** Polled until the page shows `text` (the page has read the tab's store). */
async function expectShows(page: Page, tab: Tab, text: string, what: string): Promise<void> {
  await expect.poll(() => shownCount(page, tab, text), { message: what, timeout: 15_000 }).toBeGreaterThan(0)
}

/** Whether `probe`'s read, as the admin in `place`, answers `values`' item (a 200 required: the admin reads both). */
async function probed(probe: NonNullable<Tab['probe']>, values: Values, place: Place): Promise<boolean> {
  const [method = 'GET', route = ''] = filled(probe.api, values).split(' ')
  const { status, body } = await apiCall('admin', method, route, undefined, { workspace: place.id })
  expect(status, `${probe.api} in ${place.slug}`).toBe(200)
  return JSON.stringify(body).includes(filled(probe.finds, values))
}

/** `itemApi` read as the admin in `place` for the item `id` (`{slug}` filled from `values`): its status. */
async function itemStatus(tab: Tab, id: string, values: Values, place: Place, expected: number): Promise<number> {
  const [method = 'GET', route = ''] = filled(tab.itemApi ?? '', values).replace('{id}', id).split(' ')
  return (await apiCall('admin', method, route, undefined, { workspace: place.id, expect: expected === 200 ? [] : [expected] })).status
}

/** The e2e user's page (live: a member of B only), prepared so anything it makes reaches the run's ledger. */
async function userPage(browser: Browser): Promise<{ page: Page; close: () => Promise<void> }> {
  const context = prepareContext(await browser.newContext({ storageState: storageStatePath('user') }), 'user')
  return { page: await context.newPage(), close: () => context.close() }
}

const skipped = TABS.filter((tab) => MOCK && tab.mock === 'shared')
const gaps = TABS.filter((tab) => tab.knownGap !== undefined)
/** The tabs the walk only opens in A and B (no create, probe or item read): their data's bounds are the API's cases'. */
const openedOnly = TABS.filter((tab) => tab.create === undefined && tab.probe === undefined && tab.itemApi === undefined)

test.describe('every tab keeps to its workspace @switched', () => {
  test.skip(!MOCK && (TABS_A === '' || TABS_B === '' || TABS_A === TABS_B),
    'live needs E2E_TABS_A and E2E_TABS_B, two different workspaces')
  let a: Place
  let b: Place

  test.beforeAll(async () => {
    if (MOCK) {
      expect((await apiCall('admin', 'PUT', '/__mock/workspaces', {
        enabled: true, resolve: true, ownData: true, adminEverywhere: true,
      })).status).toBe(200)
    }
    ;({ a, b } = await places())
  })

  test.afterAll(async () => {
    if (MOCK) await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: false })
    // The run's summary names what this run did not prove (voc-lead's condition 2): a green mock run is not the proof.
    if (skipped.length > 0) {
      console.log(`workspace-tabs: ${String(skipped.length)} tab(s) skipped on the dev mock (its store is one for every `
        + `workspace; asserted live, their routes held by test_workspace_tabs_covered.py): `
        + skipped.map((tab) => tab.name).join(', '))
    }
    if (openedOnly.length > 0) {
      console.log(`workspace-tabs: ${String(openedOnly.length)} tab(s) only opened, nothing made (their routes held by `
        + `test_workspace_tabs_covered.py): ${openedOnly.map((tab) => tab.name).join(', ')}`)
    }
    for (const tab of gaps) {
      console.log(`workspace-tabs: known gap, ${tab.name}: ${tab.knownGap?.reads.join(', ') ?? ''} (${tab.knownGap?.slice ?? ''})`)
    }
  })

  TABS.forEach((tab, index) => {
    test(`${tab.name}: what A makes stays in A`, async ({ page }, testInfo) => {
      test.skip(roleOf(testInfo) !== 'admin', "the walk makes each tab's data as both workspaces' admin")
      test.skip(MOCK && tab.mock === 'shared', `the dev mock's store is shared: ${tab.why ?? ''}`)
      test.fail(!MOCK && tab.knownGap?.leaksLive === true, `a known gap until ${tab.knownGap?.slice ?? ''}`)
      const inA = valuesOf(index, tab, 'a')
      const inB = valuesOf(index, tab, 'b')
      // A's item, and B's twin: B's positive control.
      const itemA = await make(tab, inA, a)
      const itemB = await make(tab, inB, b)
      const shows = tab.shows

      await openIn(page, a, tab.open)
      if (shows !== undefined) await expectShows(page, tab, filled(shows, inA), `${tab.name}: A shows its own`)

      await openIn(page, b, tab.open)
      if (shows !== undefined) {
        await expectShows(page, tab, filled(shows, inB), `${tab.name}: B shows its own (the control)`)
        expect(await shownCount(page, tab, filled(shows, inA)), `${tab.name}: B shows none of A's`).toBe(0)
      }

      if (tab.item !== undefined && itemA !== undefined && shows !== undefined) {
        await openIn(page, a, tab.item.replace('{id}', itemA))
        await expectShows(page, tab, filled(shows, inA), `${tab.name}: A's item at its address`)
        await page.goto(site(`/workspace/${b.slug}/${tab.item.replace('{id}', itemA)}`), { waitUntil: 'domcontentloaded' })
        await expect(page.getByRole('navigation', { name: 'Main' })).toBeVisible()
        await settle(page)
        expect(await shownCount(page, tab, filled(shows, inA)), `${tab.name}: A's address under B`).toBe(0)
      }

      if (tab.probe !== undefined) {
        expect(await probed(tab.probe, inA, a), `${tab.name}: A's read finds its own`).toBe(true)
        expect(await probed(tab.probe, inB, b), `${tab.name}: B's read finds its own (the control)`).toBe(true)
        expect(await probed(tab.probe, inA, b), `${tab.name}: B's read finds none of A's`).toBe(false)
      }

      if (tab.itemApi !== undefined) {
        const idA = itemA ?? inA.slug
        expect(await itemStatus(tab, idA, inA, a, 200), `${tab.name}: A's id in A`).toBe(200)
        expect(await itemStatus(tab, itemB ?? inB.slug, inB, b, 200), `${tab.name}: B's id in B (the control)`).toBe(200)
        expect(await itemStatus(tab, idA, inA, b, 404), `${tab.name}: A's id from B`).toBe(404)
      }
    })
  })

  test("someone outside A gets not-found at each of A's tabs", async ({ page, browser }, testInfo) => {
    test.skip(roleOf(testInfo) !== 'admin', 'once, as the admin project')
    // The mock: the caller a member of juniper only (the same page); live: the e2e user, who must be in B and not in A.
    let outside: { page: Page; close: () => Promise<void> } = { page, close: async () => undefined }
    if (MOCK) {
      expect((await apiCall('admin', 'PUT', '/__mock/workspaces', { enabled: true, resolve: true, member: 'juniper' })).status).toBe(200)
    } else {
      const { body } = await apiCall('user', 'GET', '/me/workspaces')
      const slugs = isRecord(body) && Array.isArray(body['workspaces'])
        ? body['workspaces'].map((row: unknown) => (isRecord(row) ? row['slug'] : undefined)) : []
      expect([slugs.includes(b.slug), slugs.includes(a.slug)], 'the e2e user is in B and not in A').toStrictEqual([true, false])
      outside = await userPage(browser)
    }
    try {
      for (const tab of TABS) {
        await outside.page.goto(site(`/workspace/${a.slug}/${tab.open}`), { waitUntil: 'domcontentloaded' })
        await expect(outside.page.getByRole('heading', { name: TEXT.notFound }), `${tab.name} in A`).toBeVisible()
      }
    } finally {
      await outside.close()
    }
  })
})
