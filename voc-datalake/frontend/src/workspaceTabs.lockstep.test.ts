/**
 * The every-tab workspace walk's list (e2e/lib/workspaceTabs.json, read by e2e/tests/workspace-tabs.spec.ts) held to
 * the router (the owner's workspace-bounds proof, 12-12): every child route of `/` in routes.tsx is a tab the walk
 * opens or a route named as not one, with its reason, exactly once, and every listed route is the router's. A new
 * route fails here until it is added, so the walk cannot miss a tab the app grew.
 *
 * The table is read as data (pages are lazy, nothing renders), as routes.paramNames.test.ts does.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { z } from 'zod'
import { sortedStrings } from '@test/stringLists'
import { routes } from './routes'

const ListedSchema = z.object({ path: z.string(), why: z.string().optional(), mock: z.string().optional() })
/** A tab as the walk reads it: one missing its name, its address or its reads would be dropped there unwalked. */
const TabSchema = ListedSchema.extend({ name: z.string().min(1), open: z.string(), reads: z.array(z.string()).min(1) })
const TabListSchema = z.object({ tabs: z.array(TabSchema), notTabs: z.array(ListedSchema) })

const LIST = TabListSchema.parse(JSON.parse(readFileSync(join(__dirname, '../e2e/lib/workspaceTabs.json'), 'utf8')))

/** The app's routes inside the signed-in layout: `/`'s children, the index as ''. */
function appRoutes(): string[] {
  const app = routes.find((route) => route.path === '/')
  return (app?.children ?? []).map((route) => (route.index === true ? '' : route.path ?? ''))
}

const listed = [...LIST.tabs, ...LIST.notTabs].map((entry) => entry.path)

describe("the every-tab walk's list, held to the router", () => {
  it("names every child route of '/', as a tab or as not one", () => {
    expect(sortedStrings(appRoutes().filter((path) => !listed.includes(path)))).toStrictEqual([])
  })

  it("names only the router's routes", () => {
    const known = new Set(appRoutes())
    expect(listed.filter((path) => !known.has(path))).toStrictEqual([])
  })

  it('names each route once', () => {
    expect(listed.filter((path, index) => listed.indexOf(path) !== index)).toStrictEqual([])
  })

  it('gives every route not walked its reason, and every tab the mock skips its reason', () => {
    const unexplained = [...LIST.notTabs, ...LIST.tabs.filter((tab) => tab.mock === 'shared')]
      .filter((entry) => (entry.why ?? '').trim() === '').map((entry) => entry.path)
    expect(unexplained).toStrictEqual([])
  })

  it("marks every tab's mock as scoped or shared", () => {
    expect(LIST.tabs.filter((tab) => tab.mock !== 'scoped' && tab.mock !== 'shared').map((tab) => tab.path)).toStrictEqual([])
  })
})
