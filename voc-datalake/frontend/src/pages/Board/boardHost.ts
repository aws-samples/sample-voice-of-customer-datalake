/**
 * @fileoverview The board-session host of the shared feature-request components: the API over the board pool's
 * token, links to `/board`, and a sign-out when the session is refused for good; what a `/board` path names
 * (`boardPlace`: the deployment's boards, or a workspace's public boards at `/board/<workspace>/<board>`, owner
 * decision D1 (a)); and where a visitor signing in lands afterwards, carried in the sign-in page's path
 * (`/board/login/<slug>/<requestId>`, `/board/login/<workspace>/<board>/<requestId>`).
 *
 * @module pages/Board/boardHost
 */
import { boardTransport, createFeatureRequestsApi } from '../../api/featureRequestsApi'
import { AuthError } from '../../lib/errors'
import { signOutOfBoard } from '../../store/boardSessionStore'
import { isValidSlug } from '../../api/boardFields'
import { pathOf, segmentsUnder } from '../../utils/pathPlace'
import { isWorkspaceSlug, workspaceUrl } from '../../workspace/workspacePath'
import { APP_BOARDS_PATH, REQUEST_LOOKUP_SEGMENT } from '../FeatureRequests/boardPaths'
import type { FetchApi } from '../../api/requestKit'
import type { BoardAuth } from '../../services/boardAuth'
import type { BoardHost } from '../FeatureRequests/boardContext'

/** Where the standalone board lives. */
export const BOARD_PATH = '/board'
const LOGIN_SEGMENT = 'login'
export const BOARD_LOGIN_PATH = `${BOARD_PATH}/${LOGIN_SEGMENT}`

/** The header that names the workspace whose public boards a board-pool call reads (shared/request_workspace.py). */
const BOARD_WORKSPACE_HEADER = 'X-Board-Workspace'

/** A request id as the boards mint it (`fr_<hex>`), loosely: word characters and dashes. */
const REQUEST_ID = /^[\w-]{1,64}$/

/**
 * The slugs no board takes (lambda/shared/feature_boards_store.py): a path segment that is one is never a board
 * of a workspace's public page.
 */
const RESERVED_BOARD_SLUGS: ReadonlySet<string> = new Set([LOGIN_SEGMENT, 'boards', 'insights', REQUEST_LOOKUP_SEGMENT])

/** Whether `segment` is a request id, told apart from a board slug by its shape: an id holds `_`, a slug never. */
function isRequestId(segment: string | undefined): segment is string {
  return segment !== undefined && segment.includes('_') && REQUEST_ID.test(segment)
}

/** Whether `segment` can be a board's slug (well-formed, not a reserved one). */
function isBoardSlug(segment: string | undefined): segment is string {
  return segment !== undefined && isValidSlug(segment) && !RESERVED_BOARD_SLUGS.has(segment)
}

/** What a `/board` path names. `workspace` is set for a workspace's public boards, absent for the deployment's. */
export type BoardPlace =
  | { readonly kind: 'login' }
  | { readonly kind: 'chooser' }
  | { readonly kind: 'board'; readonly workspace?: string; readonly board: string; readonly requestId?: string }
  | { readonly kind: 'lookup'; readonly workspace?: string; readonly requestId: string }

/** The place `segments` (under `/board`, not the sign-in) name; see {@link boardPlace}. */
function placeOf(segments: readonly string[]): BoardPlace {
  const [first, second, third] = segments
  if (first === undefined) return { kind: 'chooser' }
  if (first === REQUEST_LOOKUP_SEGMENT && isRequestId(second)) return { kind: 'lookup', requestId: second }
  if (isWorkspaceSlug(first)) {
    if (second === REQUEST_LOOKUP_SEGMENT && third !== undefined) return { kind: 'lookup', workspace: first, requestId: third }
    if (isBoardSlug(second)) {
      return { kind: 'board', workspace: first, board: second, ...(isRequestId(third) ? { requestId: third } : {}) }
    }
  }
  // Today's deployment forms: `<board>`, `<board>/<requestId>` (FeatureBoard reads the request from the path itself),
  // and a `requests/<id>` whose id is no request id (its lookup then says it is not found, as before).
  if (first === REQUEST_LOOKUP_SEGMENT && second !== undefined) return { kind: 'lookup', requestId: second }
  return { kind: 'board', board: first, ...(second === undefined ? {} : { requestId: second }) }
}

/**
 * What the `/board` path `pathname` names, by the shape of its segments alone (never by asking the API):
 *
 * | under `/board`                  | place                                                  |
 * |---------------------------------|--------------------------------------------------------|
 * | (nothing)                       | the chooser                                            |
 * | `login…`                        | the sign-in, always                                    |
 * | `<x>`                           | the deployment's board x                               |
 * | `requests/<id>`, an id with `_` | the deployment's request lookup                        |
 * | `<x>/<id>`, an id with `_`      | the deployment's board x, request id open              |
 * | `<ws>/<board>`                  | workspace ws's board (ws a workspace slug, board a board slug, never `_`) |
 * | `<ws>/<board>/<id>`             | workspace ws's board, request id open                  |
 * | `<ws>/requests/<id>`            | workspace ws's request lookup                          |
 *
 * One segment is always a deployment board, so a workspace has no public chooser (`/board/<ws>` is the deployment's
 * board `<ws>`). No workspace create takes the slug `login` (8.00.00, `RESERVED_WORKSPACE_SLUGS`); one made before
 * keeps it and has no public page: its paths are the sign-in's. Anything else keeps its meaning of before (a deployment
 * board, the API saying when it does not exist).
 */
export function boardPlace(pathname: string): BoardPlace {
  const segments = segmentsUnder(BOARD_PATH, pathname) ?? []
  return segments[0] === LOGIN_SEGMENT ? { kind: 'login' } : placeOf(segments)
}

/** The workspace a `/board` path names (`/board/acme/sales` → `acme`), or undefined for the deployment's boards. */
export function placeWorkspace(place: BoardPlace): string | undefined {
  return place.kind === 'board' || place.kind === 'lookup' ? place.workspace : undefined
}

/** The board path's segments of `place` (`['acme', 'sales', 'fr_1']`); `[]` for the chooser and the sign-in. */
function placeSegments(place: BoardPlace): string[] {
  const ws = placeWorkspace(place)
  const workspace = ws === undefined ? [] : [ws]
  if (place.kind === 'board') return [...workspace, place.board, ...(place.requestId === undefined ? [] : [place.requestId])]
  if (place.kind === 'lookup') return [...workspace, REQUEST_LOOKUP_SEGMENT, place.requestId]
  return []
}

/** At most this many segments name a place (`<workspace>/<board>/<requestId>`). */
const TARGET_SEGMENTS = 3

/**
 * Where a visitor lands after signing in, as the board path's segments (`['<slug>']`, `['<slug>', '<requestId>']`,
 * `['requests', '<requestId>']`, `['<workspace>', '<board>']`, `['<workspace>', '<board>', '<requestId>']` or
 * `['<workspace>', 'requests', '<requestId>']`), read from the sign-in page's own path; `[]` when it names none.
 */
export function loginTarget(pathname: string): string[] {
  return (segmentsUnder(BOARD_LOGIN_PATH, pathname) ?? []).slice(0, TARGET_SEGMENTS)
}

/** The board path's segments a page of the standalone boards names (`/board/acme/sales/fr_1` → all three); `[]` on sign-in. */
export function boardTarget(pathname: string): string[] {
  const segments = segmentsUnder(BOARD_PATH, pathname) ?? []
  return segments[0] === LOGIN_SEGMENT ? [] : segments.slice(0, TARGET_SEGMENTS)
}

/** The sign-in page that lands on `target` afterwards (`['sales', 'fr_1']` → `/board/login/sales/fr_1`). */
export function boardLoginPath(target: readonly string[]): string {
  return target.length === 0 ? BOARD_LOGIN_PATH : `${BOARD_LOGIN_PATH}${pathOf(target)}`
}

/** The board slug `target` names, when a well-formed one (the slug kept with a pending sign-in, for the emailed link). */
export function targetBoard(target: readonly string[]): string | undefined {
  const place = placeOf(target)
  return place.kind === 'board' && isBoardSlug(place.board) ? place.board : undefined
}

/** The workspace `target` names, when it names a workspace's board (kept with the pending sign-in beside its board). */
export function targetWorkspace(target: readonly string[]): string | undefined {
  // A lookup's too (`<ws>/requests/<id>`): the sign-up names its workspace, so that workspace's boards admit the
  // account; the pending sign-in keeps it only beside a board (services/boardAuth.ts targetFields).
  return placeWorkspace(placeOf(target))
}

/** What a pending sign-in remembers of where it started (services/boardAuth.ts `PendingSignIn`). */
interface RememberedPlace {
  readonly board?: string
  readonly workspace?: string
}

/** The remembered board, as a place: a workspace's when a well-formed workspace slug rides along with it. */
function rememberedPlace(remembered: RememberedPlace | undefined): BoardPlace | null {
  const board = remembered?.board
  if (!isBoardSlug(board)) return null
  const workspace = remembered?.workspace
  return workspace !== undefined && isWorkspaceSlug(workspace) ? { kind: 'board', workspace, board } : { kind: 'board', board }
}

/**
 * Where a signed-in visitor lands: the place `target` names (a board, with its request open, or a request looked up;
 * a deployment's or a workspace's) or, failing that, the board `remembered` names (the board and workspace kept with
 * the pending sign-in, for the emailed link, which carries only email + code); else `/board`. Only a well-formed slug
 * and request id are followed; the board page itself says when it does not exist or is not shared.
 */
export function boardLandingPath(target: readonly string[], remembered?: RememberedPlace): string {
  const own = placeOf(target)
  if (own.kind === 'lookup') return REQUEST_ID.test(own.requestId) ? `${BOARD_PATH}${pathOf(placeSegments(own))}` : BOARD_PATH
  if (own.kind === 'board' && isBoardSlug(own.board)) {
    const { requestId, ...board } = own
    const place = requestId !== undefined && REQUEST_ID.test(requestId) ? own : board
    return `${BOARD_PATH}${pathOf(placeSegments(place))}`
  }
  const kept = rememberedPlace(remembered)
  return kept === null ? BOARD_PATH : `${BOARD_PATH}${pathOf(placeSegments(kept))}`
}

/**
 * The app's own page of a workspace's public board place (`/workspace/acme/feature-requests/sales/fr_1`), for a
 * visitor signed in to the app, whose workspace gate then decides; null for a place of the deployment's boards.
 */
export function workspaceAppPath(place: BoardPlace): string | null {
  const workspace = placeWorkspace(place)
  if (workspace === undefined) return null
  // The same segments after the workspace's: `<board>[/<requestId>]` or `requests/<requestId>`, under the app's boards.
  return workspaceUrl(workspace, `${APP_BOARDS_PATH}${pathOf(placeSegments(place).slice(1))}`)
}

/** The cache partition of a board session: the deployment's boards, or one workspace's public ones. */
function cachePartition(workspace?: string): BoardHost['session'] {
  return workspace === undefined ? 'board' : `board:${workspace}`
}

/**
 * The host of the board session: the deployment's boards at `/board`, or (`workspace`) that workspace's public boards
 * at `/board/<workspace>`, every call naming it (`X-Board-Workspace`) and its cache its own. Its visitors file, +1 and
 * edit their own there as on the deployment's boards (7.557.00, the owner's F3).
 */
export function boardHostFor(auth: BoardAuth, workspace?: string): BoardHost {
  const headers: Record<string, string> = workspace === undefined ? {} : { [BOARD_WORKSPACE_HEADER]: workspace }
  const transport = boardTransport((forceRefresh) => auth.getIdToken(forceRefresh), headers)
  const guarded: FetchApi = async <T>(endpoint: string, options?: RequestInit): Promise<T> => {
    try {
      return await transport<T>(endpoint, options)
    } catch (error) {
      // A 401 that survived a refresh: the board session is over. The shell then shows sign-in.
      if (error instanceof AuthError) signOutOfBoard(auth)
      throw error
    }
  }
  const api = createFeatureRequestsApi(guarded)
  if (workspace === undefined) return { api, basePath: BOARD_PATH, session: cachePartition() }
  return {
    api, basePath: `${BOARD_PATH}/${encodeURIComponent(workspace)}`, session: cachePartition(workspace),
    boardsPath: BOARD_PATH,
  }
}
