/**
 * @fileoverview Category access — which categories of reviews a user may see.
 *
 * Two surfaces, both normalized through lenient Zod schemas at this boundary:
 *
 * - `GET /feedback/access` (any signed-in user) — the CALLER's scope, used to
 *   hide categories they cannot see from filters and pickers. The backend is the
 *   enforcement (every metrics route filters by the same scope); the SPA only
 *   keeps its chips honest.
 * - `GET|PUT /users/{username}/category-access` (admins) — one user's stored
 *   grant: the deployment's (Administration), or, inside a workspace, that
 *   workspace's own (Members, its admins only, the member named by sub). `['*']` means every category. **No stored row also means every
 *   category**, which is how the feature ships non-breaking: nobody loses access
 *   on deploy until an admin narrows them.
 *
 * Admins always see everything, and a category's product owners see it even if
 * it is not listed — both resolved server-side, so the caller scope already says
 * `all: true` / includes owned categories.
 *
 * @module api/categoryAccessApi
 */
import { put } from './requestKit'
import { z } from 'zod'
import { fetchApi } from './client'
import type { HeaderScope } from './baseUrl'
import { nonBlankStringList } from './lenientFields'
import { UPDATED_STAMP } from './schemaList'

/** The stored wildcard for "every category". */
const ALL_CATEGORIES = '*'

/** A resolved scope: every category, or exactly the listed names. */
export interface CategoryScope {
  all: boolean
  categories: string[]
}

/**
 * A user's SOURCE grant, next to the category one (an item is visible only
 * when both admit it):
 * - `default` — no `sources` stored: every source whose profile is not restricted;
 * - `all` — `['*']`: every source, restricted ones included;
 * - `list` — exactly `sources`.
 */
export type SourceGrantMode = 'default' | 'all' | 'list'

export interface SourceGrant {
  mode: SourceGrantMode
  sources: string[]
}

const nameList = nonBlankStringList

/**
 * The caller's scope. `all` falls back to FALSE on a malformed value — the
 * narrower reading — and `categories` keeps only usable names.
 *
 * The body also carries the SOURCE rule (`sources_all`, `sources`, `source_rule:
 * 'all'|'allow'|'deny'`, `sources_denied`). They are accepted leniently and
 * read narrow (`sources_all` false on a malformed value); the SPA does not apply
 * them itself — every list and count it shows is already filtered server-side —
 * so `normalizeCallerScope` returns the category half only.
 */
const CallerScopeSchema = z.object({
  all: z.boolean().catch(false),
  categories: nameList,
  sources_all: z.boolean().catch(false),
  sources: nameList,
  source_rule: z.enum(['all', 'allow', 'deny']).optional().catch(undefined),
  sources_denied: nameList,
}).catch({ all: false, categories: [], sources_all: false, sources: [], sources_denied: [] })

/**
 * One user's stored grant. Absent `categories` (no row) and a `'*'` entry both
 * read as every category; an explicit `all: true` does too.
 */
const UserGrantSchema = z.looseObject({
  all: z.boolean().optional().catch(undefined),
  categories: z.array(z.unknown()).optional().catch(undefined),
  // null (nothing stored) and absent both read as the default rule.
  sources: z.array(z.unknown()).nullish().catch(undefined),
  ...UPDATED_STAMP,
})

export interface UserCategoryGrant extends CategoryScope {
  sourceGrant: SourceGrant
  updatedBy?: string
  updatedAt?: string
}

/** A stored `sources` list as a grant: absent / null = default, `'*'` = all, else the ids. */
function sourceGrantOf(stored: readonly unknown[] | null | undefined): SourceGrant {
  if (stored == null) return { mode: 'default', sources: [] }
  const ids = nameList.parse(stored)
  return ids.includes(ALL_CATEGORIES) ? { mode: 'all', sources: [] } : { mode: 'list', sources: ids }
}

type ParsedCallerScope = z.infer<typeof CallerScopeSchema>

function categoryScopeOf({ all, categories }: ParsedCallerScope): CategoryScope {
  const named = categories.filter((c) => c !== ALL_CATEGORIES)
  return { all: all || named.length !== categories.length, categories: named }
}

export function normalizeCallerScope(raw: unknown): CategoryScope {
  return categoryScopeOf(CallerScopeSchema.parse(raw))
}

export function normalizeUserGrant(raw: unknown): UserCategoryGrant {
  const parsed = UserGrantSchema.safeParse(raw)
  if (!parsed.success) return { all: true, categories: [], sourceGrant: sourceGrantOf(undefined) }
  const { all, categories, sources, updated_by: updatedBy, updated_at: updatedAt } = parsed.data
  const names = nameList.parse(categories ?? [])
  const isAll = all === true || categories === undefined || names.includes(ALL_CATEGORIES)
  return {
    all: isAll,
    categories: isAll ? [] : names,
    sourceGrant: sourceGrantOf(sources),
    ...(updatedBy === undefined ? {} : { updatedBy }),
    ...(updatedAt === undefined ? {} : { updatedAt }),
  }
}

/**
 * The caller's SOURCE rule, read narrow: `all` = every source (restricted ones
 * included), `allow` = exactly `sources`, `deny` = every source except
 * `denied` (the default rule hides the restricted sources this way).
 */
interface CallerSourceScope {
  rule: 'all' | 'allow' | 'deny'
  sources: string[]
  denied: string[]
}

/** The caller's whole scope (Account → My access shows it read-only). */
export interface CallerAccess {
  categories: CategoryScope
  sources: CallerSourceScope
}

/** An older backend sends no `source_rule`: derive it from the other fields, narrowest first. */
function sourceRuleOf(parsed: ParsedCallerScope): CallerSourceScope['rule'] {
  if (parsed.source_rule !== undefined) return parsed.source_rule
  if (parsed.sources_all) return 'all'
  return parsed.sources.length > 0 ? 'allow' : 'deny'
}

function normalizeCallerAccess(raw: unknown): CallerAccess {
  const parsed = CallerScopeSchema.parse(raw)
  const rule = sourceRuleOf(parsed)
  return {
    categories: categoryScopeOf(parsed),
    sources: { rule, sources: rule === 'allow' ? parsed.sources : [], denied: rule === 'deny' ? parsed.sources_denied : [] },
  }
}

/** True when `scope` lets its holder see `category`. A null scope (not loaded / route absent) admits all. */
export function scopeAdmits(scope: CategoryScope | null | undefined, category: string): boolean {
  if (scope == null || scope.all) return true
  return scope.categories.includes(category)
}

/**
 * The wire body for a grant: `['*']` for every category, else the names; with a
 * source grant, `sources` too — `null` for the default mode, which clears a
 * stored list back to the default rule. Without a source grant, `sources` is
 * omitted (= unchanged).
 */
export function grantBody(grant: CategoryScope, sourceGrant?: SourceGrant): { categories: string[]; sources?: string[] | null } {
  const categories = grant.all ? [ALL_CATEGORIES] : [...new Set(grant.categories)]
  if (sourceGrant === undefined) return { categories }
  if (sourceGrant.mode === 'default') return { categories, sources: null }
  return { categories, sources: sourceGrant.mode === 'all' ? [ALL_CATEGORIES] : [...new Set(sourceGrant.sources)] }
}

/** Query key of the caller's own scope (shared by every consumer). */
export const callerCategoryScopeKey = () => ['feedback-access'] as const
/** Query key of one user's stored grant (Administration → Privacy & access → Users). */
export const userCategoryAccessKey = (username: string) => ['user-category-access', username] as const
/** Query key of one member's grant in a workspace (Members → Category access), by the member's sub. */
export const memberCategoryAccessKey = (workspaceId: string, sub: string) =>
  ['user-category-access', 'workspace', workspaceId, sub] as const

/** Query key of the caller's whole scope (Account → My access); a separate entry, the shape differs. */
export const callerAccessKey = () => ['feedback-access', 'full'] as const

/** The one `GET /feedback/access` call site; both readers normalise its body. */
function fetchCallerAccessBody(): Promise<unknown> {
  return fetchApi<unknown>('/feedback/access')
}

export const categoryAccessApi = {
  getCallerScope: async (): Promise<CategoryScope> => normalizeCallerScope(await fetchCallerAccessBody()),

  getCallerAccess: async (): Promise<CallerAccess> => normalizeCallerAccess(await fetchCallerAccessBody()),

  // `scope`: Administration → Users edits the deployment's rows, deployment-wide requests (no `X-Workspace-Id`, the
  // default); Members edits the current workspace's own, for its admins (7.456.00, docs/multi-workspace.md "Category
  // access per workspace"), the workspace named (`{ workspaceId }`) and the member by sub (7.458.00).
  getUserGrant: async (username: string, scope: HeaderScope = 'deployment'): Promise<UserCategoryGrant> =>
    normalizeUserGrant(await fetchApi<unknown>(`/users/${encodeURIComponent(username)}/category-access`, { method: 'GET' }, scope)),

  saveUserGrant: async (username: string, grant: CategoryScope, sourceGrant?: SourceGrant, scope: HeaderScope = 'deployment'): Promise<UserCategoryGrant> =>
    normalizeUserGrant(await fetchApi<unknown>(`/users/${encodeURIComponent(username)}/category-access`, put(grantBody(grant, sourceGrant)), scope)),
}
