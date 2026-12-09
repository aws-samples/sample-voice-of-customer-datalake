/**
 * @fileoverview What the shared board components need from the page that hosts them: the API over
 * the right session (app or board), where boards live for that audience, and — inside one board —
 * the board itself (its fields, statuses and template).
 *
 * The in-app pages (`/feature-requests`, `/feature-requests/:slug`) and the standalone ones
 * (`/board`, `/board/:slug`) render the same components; only these values differ between them.
 *
 * Their addresses are paths (7.49.00): a board `<boards>/<slug>`, one request open on it
 * `<boards>/<slug>/<requestId>`, a request whose board is looked up `<boards>/requests/<requestId>`
 * (the in-app citations and Insights know only the request), and in the app the Insights tab
 * `/feature-requests/insights`. `requests` and `insights` are reserved slugs
 * (lambda/shared/feature_boards_store.py). No `?request=<id>` link of before is read (a pre-release change).
 *
 * @module pages/FeatureRequests/boardContext
 */
import { createContext, useContext } from 'react'
import { appFeatureRequestsApi } from '../../api/featureRequestsApi'
import { SEEDED_BOARD } from '../../api/featureBoardsSchema'
import type { BoardViewer, FeatureRequestsApi } from '../../api/featureRequestsApi'
import type { FeatureBoard } from '../../api/featureBoardsSchema'
import { adminPath } from '../Settings/adminPaths'
import { APP_BOARDS_PATH } from './boardPaths'
import { pageHref } from '../../workspace/workspacePath'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { useIsAdmin } from '../../store/authStore'

export interface BoardHost {
  readonly api: FeatureRequestsApi
  /**
   * Where the boards live for this audience (`/feature-requests` in the app, `/board` standalone, `/board/<workspace>`
   * for a workspace's public boards).
   */
  readonly basePath: string
  /**
   * Partitions the query cache, so an app session and a board session never share answers, nor the deployment's
   * public boards and a workspace's (`board:<workspace>`, pages/Board/boardHost.ts).
   */
  readonly session: 'app' | 'board' | `board:${string}`
  /** The boards list to go back to, when not `basePath` (a workspace's public boards have no list of their own). */
  readonly boardsPath?: string
  /**
   * Whether new requests and +1s are closed here whatever the page's workspace (a workspace's public boards, whose
   * page is outside the app's workspace): FilingClosedNotice instead of "New request" and "+1".
   */
  readonly filingClosed?: boolean
}

/** Provided by each hosting page (`<BoardHostContext.Provider value={host}>`). */
export const BoardHostContext = createContext<BoardHost | null>(null)

export function useBoardHost(): BoardHost {
  const host = useContext(BoardHostContext)
  if (!host) throw new Error('useBoardHost needs a BoardHostProvider')
  return host
}

/** The boards list of this audience, the "Back to the boards" link's target. */
export function boardsListPath(host: Pick<BoardHost, 'basePath' | 'boardsPath'>): string {
  return host.boardsPath ?? host.basePath
}

/**
 * Whether filing (a new request, a new +1) is closed on this page: in a workspace of the app (7.455.00), or on a
 * host that says so (a workspace's public board, 7.515.00); until the owner opens it, the API answers 400 there.
 */
export function useFilingClosed(): boolean {
  const inWorkspace = useCurrentWorkspace() !== null
  const closedHere = useBoardHost().filingClosed === true
  return inWorkspace || closedHere
}

/** The page of one board for this audience (`/feature-requests/sales-feature-requests`). */
export function boardPagePath(host: Pick<BoardHost, 'basePath'>, boardRef: string): string {
  return `${host.basePath}/${encodeURIComponent(boardRef)}`
}

/** One request's detail on its board (`/feature-requests/sales-feature-requests/fr_1`). */
export function boardRequestPath(host: Pick<BoardHost, 'basePath'>, boardRef: string, requestId: string): string {
  return `${boardPagePath(host, boardRef)}/${encodeURIComponent(requestId)}`
}

/**
 * The absolute link that opens one request's detail on its board, for this audience: under this page's
 * `/workspace/<slug>` when it has one (`pageHref`, as a review's copied link), so it opens the same place.
 */
export function shareLinkFor(host: Pick<BoardHost, 'basePath'>, boardRef: string, requestId: string, origin = window.location.origin): string {
  return `${origin}${pageHref(boardRequestPath(host, boardRef, requestId))}`
}

/** Where admins create and configure boards (Administration → Privacy & access → Boards). */
export const BOARDS_ADMIN_PATH = adminPath({ tab: 'access', section: 'boards' })

/** The admin editor of one board. */
export function boardEditorPath(boardId: string): string {
  return adminPath({ tab: 'access', section: 'boards', item: boardId })
}

/** Board configuration is an app-pool admin's (the editor lives in the app's Administration). */
function isAppAdmin(viewer: BoardViewer | undefined): boolean {
  return viewer !== undefined && viewer.is_admin && viewer.pool === 'app'
}

/**
 * Whether the board admin controls show: `isAppAdmin`, and inside a workspace also the deployment's `admins` group.
 * The server makes a workspace's own admin its boards' admin (7.455.00), but those controls lead into Administration
 * (the gear, a card's Edit), whose route is still the deployment's admins' (AdminRoute): someone with one and not the
 * other would meet a dead end or a 403 there, so they show only to someone with both until the boards' administration
 * follows the workspace's role. Outside a workspace the two are one rule, as before.
 */
export function useConfiguresBoards(viewer: BoardViewer | undefined): boolean {
  const inWorkspace = useCurrentWorkspace() !== null
  const deploymentAdmin = useIsAdmin()
  return isAppAdmin(viewer) && (!inWorkspace || deploymentAdmin)
}

/**
 * The app-session host: in the app and on `/board` for a visitor signed in to the app. Its links
 * open the in-app pages, the ones an app user should share.
 */
export const APP_BOARD_HOST: BoardHost = {
  api: appFeatureRequestsApi,
  basePath: APP_BOARDS_PATH,
  session: 'app',
}

/**
 * The board being shown, provided by FeatureBoard. Outside one (a component rendered on its own in a
 * test) the seeded Sales board, the only board there was before boards.
 */
export const CurrentBoardContext = createContext<FeatureBoard>(SEEDED_BOARD)

export function useCurrentBoard(): FeatureBoard {
  return useContext(CurrentBoardContext)
}
