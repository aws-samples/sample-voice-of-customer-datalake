/**
 * @fileoverview Who reads and changes the participants (people, lists, asks), as the engagement API decides it
 * (8.00.00, docs/participants.md): inside a workspace its admins, a platform admin who entered it included (the role
 * the server applies there, `GET /me/workspaces/current`; the deployment's `admins` group grants nothing inside a
 * workspace); outside one the deployment's `admins`, as before. The server refuses everyone else (403); this only
 * decides what the app offers: the page, and its item in the sidebar. The scope's admin, workspace/useScopeAdmin.ts.
 *
 * @module pages/Participants/useManagesParticipants
 */
import { useScopeAdmin, useScopeAdminState } from '../../workspace/useScopeAdmin'

export function useManagesParticipants(): boolean {
  return useScopeAdmin()
}

/** The same, `null` while a workspace's role is still being read (the page waits instead of refusing first). */
export function useManagesParticipantsState(): boolean | null {
  return useScopeAdminState()
}
