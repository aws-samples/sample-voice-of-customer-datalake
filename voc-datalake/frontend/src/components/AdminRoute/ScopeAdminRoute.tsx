/**
 * @fileoverview Route protection for a page whose API gates on the admins of the request's scope (8.00.00, every
 * feature per workspace; first the Data Explorer, lambda/api/data_explorer_handler.py `require_request_admin`).
 *
 * - Outside a workspace: the deployment's `admins`, as {@link AdminRoute} decides it (sign-in, the development
 *   fallback, the redirect).
 * - Inside one: its admins, the role the server applies there (`GET /me/workspaces/current`, workspace/useMyWorkspaces.ts
 *   `useServerRole`: a member admin or an entered platform admin); the deployment's `admins` group grants nothing
 *   there. Until that role is known the page loader shows; anyone else is sent to Home with the access-denied notice,
 *   as AdminRoute sends a non-admin. The workspace gate has already signed the caller in.
 *
 * The API stays the boundary: this only keeps the app from opening a page every call of which it would refuse.
 *
 * @module components/AdminRoute/ScopeAdminRoute
 */
import { Navigate } from 'react-router-dom'
import type { ReactNode } from 'react'
import PageLoader from '../PageLoader/PageLoader'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import type { CurrentWorkspace } from '../../workspace/currentWorkspace'
import { useServerRole } from '../../workspace/useMyWorkspaces'
import AdminRoute from './AdminRoute'

interface ScopeAdminRouteProps {
  /** The page, rendered once the caller administers the scope. */
  readonly children: ReactNode
}

export default function ScopeAdminRoute({ children }: ScopeAdminRouteProps) {
  const workspace = useCurrentWorkspace()
  if (workspace === null) return <AdminRoute>{children}</AdminRoute>
  return <WorkspaceAdminGate workspace={workspace}>{children}</WorkspaceAdminGate>
}

function WorkspaceAdminGate({ workspace, children }: Readonly<{ workspace: CurrentWorkspace; children: ReactNode }>) {
  const role = useServerRole(workspace)
  if (role === null) return <PageLoader />
  if (role !== 'admin') return <Navigate to="/" state={{ accessDenied: true }} replace />
  return <>{children}</>
}
