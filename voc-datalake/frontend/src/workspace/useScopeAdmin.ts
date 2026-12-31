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

export function useScopeAdmin(): boolean {
  const deploymentAdmin = useIsAdmin()
  const workspace = useCurrentWorkspace()
  const role = useServerRole(workspace)
  return workspace === null ? deploymentAdmin : role === 'admin'
}
