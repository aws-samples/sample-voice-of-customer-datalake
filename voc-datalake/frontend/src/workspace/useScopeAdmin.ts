/**
 * @fileoverview Whether the caller administers the scope its requests act in, as the server's
 * `require_settings_admin` (lambda/shared/request_workspace.py) and the routes that mirror it decide: inside a workspace
 * its admins, a platform admin who entered it included (the role the server applies there, `GET /me/workspaces/current`;
 * the deployment's `admins` group grants nothing inside a workspace); outside one the deployment's `admins`. It only
 * decides what the app offers or asks for; the server refuses everyone else (403).
 *
 * @module workspace/useScopeAdmin
 */
import { useIsAdmin } from '../store/authStore'
import { useCurrentWorkspace } from './currentWorkspace'
import { useServerRole } from './useMyWorkspaces'

/** The same decision, `null` while a workspace's role is still being read from the server: a page that refuses a
 * non-admin waits for it, so a workspace admin is never shown (or announced) the refusal first. */
export function useScopeAdminState(): boolean | null {
  const deploymentAdmin = useIsAdmin()
  const workspace = useCurrentWorkspace()
  const role = useServerRole(workspace)
  if (workspace === null) return deploymentAdmin
  return role === null ? null : role === 'admin'
}

export function useScopeAdmin(): boolean {
  return useScopeAdminState() === true
}
