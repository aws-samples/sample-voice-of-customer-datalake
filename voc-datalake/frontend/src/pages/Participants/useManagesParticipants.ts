/**
 * @fileoverview Who reads and changes the participants (people, lists, asks), as the engagement API decides it
 * (8.00.00, docs/participants.md): inside a workspace its admins, a platform admin who entered it included (the role
 * the server applies there, `GET /me/workspaces/current`; the deployment's `admins` group grants nothing inside a
 * workspace); outside one the deployment's `admins`, as before. The server refuses everyone else (403); this only
 * decides what the app offers: the page, and its item in the sidebar.
 *
 * @module pages/Participants/useManagesParticipants
 */
import { useIsAdmin } from '../../store/authStore'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { useServerRole } from '../../workspace/useMyWorkspaces'

export function useManagesParticipants(): boolean {
  const isAdmin = useIsAdmin()
  const workspace = useCurrentWorkspace()
  const role = useServerRole(workspace)
  return workspace === null ? isAdmin : role === 'admin'
}
