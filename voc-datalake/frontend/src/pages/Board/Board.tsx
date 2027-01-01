/**
 * @fileoverview The standalone feedback boards (docs/feature-requests.md), OUTSIDE the app's
 * protected layout: `/board/login` signs in to the boards' own Cognito pool, `/board` lists the
 * boards this person may use and `/board/:slug` shows one, in a minimal shell (BoardRoutes).
 *
 * - A workspace's public boards are `/board/:workspace/:board[/:requestId]` and `/board/:workspace/requests/:requestId`
 *   (boardHost.ts `boardPlace` tells them from the deployment's by their shape): the same pages over a host whose
 *   calls name the workspace (`X-Board-Workspace`); its visitors file, +1 and edit their own there as on the
 *   deployment's boards (boardHost.ts `boardHostFor`, docs/feature-requests.md).
 * - A visitor signed in to the APP uses that session here too (and is sent to the same board in
 *   the app, `/feature-requests/...`, when the deployment has no board pool). A workspace's public board opens the
 *   app's own page of it, `/workspace/:workspace/feature-requests/...`, whose workspace gate decides.
 * - A signed-out visitor of `/board/:slug[/:requestId]` signs in at `/board/login/:slug[/:requestId]` and
 *   lands back on that board (for the emailed link, the slug kept with the pending sign-in, services/boardAuth);
 *   of a workspace's, at `/board/login/:workspace/:board[/:requestId]`, its workspace kept beside the slug.
 * - Without a board pool and without an app session, the page explains the board is not enabled.
 *
 * @module pages/Board/Board
 */
import { useEffect, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import StandaloneShell from '../../components/StandaloneShell/StandaloneShell'
import { useAuthStore } from '../../store/authStore'
import { getBoardAuth, restoreBoardSession, signOutOfBoard, useBoardSessionStore } from '../../store/boardSessionStore'
import { APP_BOARD_HOST } from '../FeatureRequests/boardContext'
import { useBoardListOf } from '../FeatureRequests/useBoardQueries'
import BoardLogin from './BoardLogin'
import BoardRoutes from './BoardRoutes'
import {
  BOARD_LOGIN_PATH, BOARD_PATH, boardHostFor, boardLandingPath, boardLoginPath, boardPlace, boardTarget, loginTarget,
  placeWorkspace, workspaceAppPath,
} from './boardHost'
import { pathOf } from '../../utils/pathPlace'
import { openAppPage } from './openAppPage'
import { withoutSignInParams } from './signInLink'
import type { ReactNode } from 'react'
import type { BoardAuth } from '../../services/boardAuth'
import type { BoardHost } from '../FeatureRequests/boardContext'

/**
 * The page's frame, titled with `brand` (the boards' own scope's, ScopedShell) or plainly without one: never the
 * browser's last-seen brand (the config store's), which may be the deployment's or another workspace's (8.00.00).
 */
function Shell({ brand = '', email, onSignOut, children }: Readonly<{
  brand?: string; email: string | null; onSignOut?: () => void; children: ReactNode
}>) {
  const { t } = useTranslation('featureRequests')
  const title = brand === '' ? t('board.title') : t('board.titleWithBrand', { brand })
  return (
    <StandaloneShell title={title} email={email} signOutLabel={t('board.signOut')} onSignOut={onSignOut}>
      {children}
    </StandaloneShell>
  )
}

/**
 * The frame of a signed-in boards view: titled with the brand `host`'s boards list answers (`brand_name`, the brand of
 * the boards' own scope: a workspace's on its public page, the deployment's otherwise), from the list's own query, the
 * cache entry BoardRoutes reads too.
 */
function ScopedShell({ host, email, onSignOut, children }: Readonly<{
  host: BoardHost; email: string | null; onSignOut?: () => void; children: ReactNode
}>) {
  const { data } = useBoardListOf(host)
  return <Shell brand={data?.brand_name ?? ''} email={email} onSignOut={onSignOut}>{children}</Shell>
}

function Notice({ title, text }: Readonly<{ title: string; text: string }>) {
  return (
    <div className="card p-6 space-y-2 max-w-lg mx-auto">
      <h1 className="text-lg font-semibold text-text-strong">{title}</h1>
      <p className="text-sm text-text">{text}</p>
    </div>
  )
}

/** The app session on `/board`: its links and navigation kept on `/board` (a visitor already here stays here). */
function AppSessionBoards({ email }: Readonly<{ email: string | null }>) {
  const host = useMemo(() => ({ ...APP_BOARD_HOST, basePath: BOARD_PATH }), [])
  return <ScopedShell host={host} email={email}><BoardRoutes host={host} /></ScopedShell>
}

/** Whether `pathname` is the sign-in page (`/board/login`, `/board/login/<slug>…`). */
function isLoginPath(pathname: string): boolean {
  return pathname === BOARD_LOGIN_PATH || pathname.startsWith(`${BOARD_LOGIN_PATH}/`)
}

/** Where a signed-in visitor of the sign-in page lands: its target's board path, the rest of the query kept. */
function landingAfterSignIn(pathname: string, search: string): string {
  return `${boardLandingPath(loginTarget(pathname))}${withoutSignInParams(search)}`
}

/** The sign-in page for a signed-out visitor: its path names the board (and request) they opened; the query stays. */
function loginAddress(pathname: string, search: string): string {
  return `${boardLoginPath(boardTarget(pathname))}${withoutSignInParams(search)}`
}

/** The sign-in page. */
function SignIn({ auth }: Readonly<{ auth: BoardAuth }>) {
  return <Shell email={null}><div className="flex justify-center"><BoardLogin auth={auth} /></div></Shell>
}

/**
 * The app's own page of a workspace's public board (`to`), opened with a full page load: the app session never calls
 * the board API with `X-Board-Workspace` (the API answers an app-pool caller 404 there); the workspace's gate decides.
 */
function OpenInApp({ to, email }: Readonly<{ to: string; email: string | null }>) {
  const { t } = useTranslation('featureRequests')
  useEffect(() => { openAppPage(to) }, [to])
  return <Shell email={email}><p role="status" className="text-sm text-muted">{t('loading')}</p></Shell>
}

/**
 * The boards of the board session at this path: the deployment's at `/board`, or a workspace's at `/board/<workspace>`
 * (its own host: its calls name the workspace, its cache is its own, its visitors file there too), both with the
 * same pages.
 */
function SessionBoards({ auth, email }: Readonly<{ auth: BoardAuth; email: string | null }>) {
  const workspace = placeWorkspace(boardPlace(useLocation().pathname))
  const host = useMemo(() => boardHostFor(auth, workspace), [auth, workspace])
  return (
    <ScopedShell host={host} email={email} onSignOut={() => signOutOfBoard(auth)}>
      {workspace === undefined ? <BoardRoutes host={host} /> : (
        // A workspace slug is a-z, 0-9 and '-' only, so it is a literal route segment as it is.
        <Routes>
          <Route path={`${workspace}/*`} element={<BoardRoutes key={workspace} host={host} />} />
        </Routes>
      )}
    </ScopedShell>
  )
}

/** The boards over the board session: sign-in when there is none, the boards when there is. */
function BoardSession({ auth }: Readonly<{ auth: BoardAuth }>) {
  const { t } = useTranslation('featureRequests')
  const { status, email, landing } = useBoardSessionStore()
  const location = useLocation()
  useEffect(() => {
    if (status === 'unknown') void restoreBoardSession(auth)
  }, [auth, status])
  if (status === 'unknown') return <Shell email={null}><p className="text-sm text-muted">{t('loading')}</p></Shell>
  return (
    <Routes>
      <Route path="login/*" element={status === 'signedIn'
        ? <Navigate to={landing ?? landingAfterSignIn(location.pathname, location.search)} replace />
        : <SignIn auth={auth} />} />
      <Route path="*" element={status === 'signedIn'
        ? <SessionBoards auth={auth} email={email} />
        : <Navigate to={loginAddress(location.pathname, location.search)} replace />} />
    </Routes>
  )
}

export default function Board() {
  const { t } = useTranslation('featureRequests')
  const appSignedIn = useAuthStore((state) => state.isAuthenticated)
  const appEmail = useAuthStore((state) => state.user?.email ?? null)
  const location = useLocation()
  const auth = getBoardAuth()
  if (appSignedIn) {
    const inApp = workspaceAppPath(boardPlace(location.pathname))
    if (inApp !== null) return <OpenInApp to={`${inApp}${location.search}`} email={appEmail} />
    // Already signed in to the app: no board sign-in to show, but the place it names. Without this, `login` reached
    // BoardRoutes as a board slug and asked the API for a board named "login" (404, seen in the 6.04 e2e logs).
    if (isLoginPath(location.pathname)) return <Navigate to={landingAfterSignIn(location.pathname, location.search)} replace />
    if (!auth) {
      // The deployment's board in the app: its slug and the request open on it (two segments at most, as before).
      const target = boardTarget(location.pathname).slice(0, 2)
      const path = target.length === 0 ? APP_BOARD_HOST.basePath : `${APP_BOARD_HOST.basePath}${pathOf(target)}`
      return <Navigate to={`${path}${location.search}`} replace />
    }
    return <AppSessionBoards email={appEmail} />
  }
  if (!auth) {
    return (
      <Shell email={null}>
        <Notice title={t('board.notEnabledTitle')} text={import.meta.env.DEV ? t('board.notEnabledDev') : t('board.notEnabled')} />
      </Shell>
    )
  }
  return <BoardSession auth={auth} />
}
