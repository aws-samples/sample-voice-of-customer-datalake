/**
 * @fileoverview Who may change the automations the Agents page shows (8.00.00, every feature per workspace), as the
 * agents API decides it (lambda/shared/agents_gate.py `require_agents_admin`): in a workspace its admins, by their own
 * membership (the agents API resolves the workspace without a platform admin's entry, so an entered platform admin
 * who is not a member admin only reads, and the deployment's `admins` group grants nothing there); outside a workspace
 * the deployment's `admins`. Editors and viewers read. The server decides every write either way: this only keeps the
 * page from offering what it would refuse.
 *
 * @module pages/Agents/useAgentsAdmin
 */
import { isEngineeringAvailable } from '../../runtimeConfig'
import { useIsAdmin } from '../../store/authStore'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { useMyWorkspaces } from '../../workspace/useMyWorkspaces'

/** Whether the caller administers the agents of the page's scope (the module's rule); false until their
 *  memberships are read. */
export function useAgentsAdmin(): boolean {
  const deploymentAdmin = useIsAdmin()
  const workspace = useCurrentWorkspace()
  const memberships = useMyWorkspaces()
  if (workspace === null) return deploymentAdmin
  return memberships.data?.find((row) => row.id === workspace.id)?.role === 'admin'
}

/** Whether the caller also sees the engineering agents' tabs and actions here: an administrator of the page's scope
 *  (`useAgentsAdmin`), while the engineering agents are on. The engineering routes' gate is the same rule
 *  (lambda/shared/engineering_gate.py: in a workspace `require_agents_admin`, its admins by their own membership,
 *  whatever the deployment's `admins` group; outside one the deployment's `admins`). */
export function useEngineeringAdmin(): boolean {
  return useAgentsAdmin() && isEngineeringAvailable()
}
