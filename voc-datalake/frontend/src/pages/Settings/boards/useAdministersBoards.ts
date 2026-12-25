/**
 * @fileoverview Who configures the feedback boards (create, edit, archive, delete), as the engagement API decides it
 * (8.00.00, lambda/shared/feature_boards_access.py `scope_in`): inside a workspace its admins, a platform admin who
 * entered it included (the role the server applies there, `GET /me/workspaces/current`; the deployment's `admins`
 * group grants nothing inside a workspace); outside one the deployment's `admins`. The server refuses everyone else
 * (403 `ADMIN_REQUIRED`); this only decides what the editors offer.
 *
 * @module pages/Settings/boards/useAdministersBoards
 */
import { useIsAdmin } from '../../../store/authStore'
import { useCurrentWorkspace } from '../../../workspace/currentWorkspace'
import { useServerRole } from '../../../workspace/useMyWorkspaces'

export function useAdministersBoards(): boolean {
  const deploymentAdmin = useIsAdmin()
  const workspace = useCurrentWorkspace()
  const role = useServerRole(workspace)
  return workspace === null ? deploymentAdmin : role === 'admin'
}
