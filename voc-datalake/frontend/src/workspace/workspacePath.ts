/**
 * @fileoverview The workspace in the address: `/workspace/{slug}/…` (docs/multi-workspace.md, decision 15).
 *
 * The router is created once, at load (App.tsx), with `/workspace/{slug}` as its `basename` when the address starts
 * with one, so every route and every `<Link to="/…">` of the app works unchanged inside a workspace. Moving to
 * another workspace is therefore a full page load (`window.location.assign`), which also drops every cached
 * answer of the one being left.
 *
 * Only a slug the platform could have made becomes a base path: the rule of `lambda/shared/workspace_ids.py`
 * (3 to 40 of `a-z`, `0-9` and `-`, not starting or ending with `-`, not a platform word; `default`, reserved for new
 * workspaces since 7.110.00, is still an address, as a workspace may already hold it). Any other `/workspace/…`
 * address is a workspace the caller cannot be in, and the gate says so.
 *
 * @module workspace/workspacePath
 */

/** The longest slug `WORKSPACE_SLUG` allows (the create form's input limit). */
export const SLUG_MAX_LENGTH = 40

/** `WORKSPACE_SLUG` in lambda/shared/workspace_ids.py, anchored (workspacePath.lockstep.test.ts holds them equal). */
export const SLUG_PATTERN = /^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$/

/** `PLATFORM_SLUGS` in lambda/shared/workspace_ids.py: no workspace holds one, so none is an address. */
const PLATFORM_SLUGS: ReadonlySet<string> = new Set(['admin', 'api', 'app', 'platform', 'www'])

/**
 * `DEFAULT_WORKSPACE_SLUG` in lambda/shared/workspace_ids.py (7.110.00): kept for the workspace a migrated
 * deployment's data moves into, so no create takes it, but a workspace may hold it (one made before 7.110.00 keeps
 * its address).
 */
export const DEFAULT_WORKSPACE_SLUG = 'default'

/**
 * `BOARD_SIGN_IN_SLUG` in lambda/shared/workspace_ids.py (8.00.00): `/board/login/…` is the board sign-in
 * (pages/Board/boardHost.ts), so a workspace slugged so has no public board page and no create takes it; one made
 * before keeps its address.
 */
const BOARD_SIGN_IN_SLUG = 'login'

/** `RESERVED_WORKSPACE_SLUGS` in lambda/shared/workspace_ids.py: no create takes one (workspacePath.lockstep.test.ts). */
export const RESERVED_WORKSPACE_SLUGS: ReadonlySet<string> = new Set([
  ...PLATFORM_SLUGS,
  DEFAULT_WORKSPACE_SLUG,
  BOARD_SIGN_IN_SLUG,
])

/** The leading `/workspace/{segment}` of a path, whatever the segment. */
const WORKSPACE_PREFIX = /^\/workspace\/([^/]*)(?=\/|$)/

/** What the address says about the workspace: none, a well-formed slug, or a `/workspace/…` no workspace can have. */
export type PathWorkspace =
  | { readonly kind: 'none' }
  | { readonly kind: 'slug'; readonly slug: string }
  | { readonly kind: 'invalid' }

/** Whether a workspace may have `slug`, so whether it is an address (`is_workspace_slug`). */
export function isWorkspaceSlug(slug: string): boolean {
  return SLUG_PATTERN.test(slug) && !PLATFORM_SLUGS.has(slug)
}

/** Whether a new workspace may take `slug` (`RESERVED_WORKSPACE_SLUGS`: `default` and `login` too). */
export function isNewWorkspaceSlug(slug: string): boolean {
  return SLUG_PATTERN.test(slug) && !RESERVED_WORKSPACE_SLUGS.has(slug)
}

/** Letters NFKD keeps whole, spelled in ASCII before it (so `Straße` → `strasse`, `Zespół` → `zespol`). */
const FOLDED_LETTERS: Readonly<Record<string, string>> = {
  ß: 'ss', ł: 'l', Ł: 'L', æ: 'ae', Æ: 'AE', ø: 'o', Ø: 'O', đ: 'd', Đ: 'D',
}

/**
 * The address the create form suggests for a workspace named `name` (`Café Field Ops` → `cafe-field-ops`), or null
 * when the name gives none a create takes ({@link isNewWorkspaceSlug}: under 3 characters, reserved, or nothing
 * ASCII). The letters of `FOLDED_LETTERS` spelled in ASCII, NFKD, then ASCII only (an accent's mark is dropped, other letters too), lower-cased; each run of anything
 * but a-z and 0-9 becomes one hyphen, none at either end; cut to {@link SLUG_MAX_LENGTH}, then trimmed again.
 */
export function suggestWorkspaceSlug(name: string): string | null {
  const slug = name.replace(/[ßłŁæÆøØđĐ]/g, (letter) => FOLDED_LETTERS[letter] ?? letter).normalize('NFKD').replace(/[^\p{ASCII}]/gu, '').toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    // One hyphen at most at each end now (each run became one).
    .replace(/^-|-$/g, '')
    .slice(0, SLUG_MAX_LENGTH)
    .replace(/-$/, '')
  return isNewWorkspaceSlug(slug) ? slug : null
}

/** Read the workspace from a pathname (`/workspace/acme/dashboard` → acme). */
export function parseWorkspacePath(pathname: string): PathWorkspace {
  const match = WORKSPACE_PREFIX.exec(pathname)
  if (match === null) return { kind: 'none' }
  const slug = match[1] ?? ''
  return isWorkspaceSlug(slug) ? { kind: 'slug', slug } : { kind: 'invalid' }
}

/** The address of `path` (an app path such as `/dashboard`, or `''`) inside the workspace `slug`. */
export function workspaceUrl(slug: string, path: string): string {
  return `/workspace/${slug}${path}`
}

/**
 * The workspace of this page load: read once, because the router's basename is fixed when App.tsx creates it.
 * Everything that compares `window.location.pathname` with an app route goes through {@link appPathname}.
 */
export const PAGE_WORKSPACE: PathWorkspace = parseWorkspacePath(window.location.pathname)

/**
 * The router's basename of this page load: `/workspace/{slug}` for a well-formed slug, else undefined (outside a
 * workspace, or a `/workspace/…` no workspace can have, which the gate answers with not-found).
 */
export const PAGE_BASENAME: string | undefined = PAGE_WORKSPACE.kind === 'slug' ? workspaceUrl(PAGE_WORKSPACE.slug, '') : undefined

/** The document address of an app path (`/projects/p1` → `/workspace/acme/projects/p1`): for a plain `href` or a copied link. */
export function pageHref(path: string): string {
  return `${PAGE_BASENAME ?? ''}${path}`
}

/**
 * `pathname` as the router sees it: without this page load's `/workspace/{slug}` (`/workspace/acme/chat` → `/chat`). For code
 * that reads `window.location.pathname` outside the router.
 */
export function appPathname(pathname: string = window.location.pathname, basename: string | undefined = PAGE_BASENAME): string {
  if (basename === undefined) return pathname
  if (pathname === basename) return '/'
  return pathname.startsWith(`${basename}/`) ? pathname.slice(basename.length) : pathname
}
