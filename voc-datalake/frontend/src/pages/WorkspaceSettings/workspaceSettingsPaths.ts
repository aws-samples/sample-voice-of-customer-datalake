/**
 * @fileoverview The workspace settings page's places (utils/pathPlace.ts): the page itself (`/workspace-settings`), the
 * workspace's feedback boards (`/workspace-settings/boards`, 8.00.00: Administration's Boards section, for the
 * workspace's admins) and one board's editor (`/workspace-settings/boards/<boardId>`); a card of the boards' page is
 * its hash (`#domains`, `#participants`), as in Administration (Settings/adminPaths.ts). Every other path under the
 * page is no place of it (the app's "Page not found").
 *
 * @module pages/WorkspaceSettings/workspaceSettingsPaths
 */
import { pathOf, segmentsUnder } from '../../utils/pathPlace'
import type { AdminCardId } from '../Settings/adminTabs'

export const WORKSPACE_SETTINGS_PATH = '/workspace-settings'

const BOARDS_SEGMENT = 'boards'

/** The cards of the boards' page a link may name (the same as Administration's Boards section). */
const BOARDS_CARDS: readonly AdminCardId[] = ['domains', 'participants']

/** Where the page is: its cards, the boards (with the board open on them, null: the list), or no place of it. */
export type WorkspaceSettingsPlace =
  | { readonly view: 'cards' }
  | { readonly view: 'boards'; readonly boardId: string | null }
  | { readonly view: 'unknown' }

/** The workspace's boards (`boardId` null) or one board's editor. */
export function workspaceBoardsPath(boardId: string | null = null): string {
  const segments = [WORKSPACE_SETTINGS_PATH.slice(1), BOARDS_SEGMENT]
  return pathOf(boardId === null ? segments : [...segments, boardId])
}

/** A card of the workspace's boards page (`#domains`). */
export function workspaceBoardsCardPath(card: AdminCardId): string {
  return `${workspaceBoardsPath()}#${card}`
}

/** The place `pathname` names under the page (`unknown` for any other path, the page's own outside it included). */
export function workspaceSettingsPlaceOf(pathname: string): WorkspaceSettingsPlace {
  const segments = segmentsUnder(WORKSPACE_SETTINGS_PATH, pathname)
  if (segments === null || segments.length > 2) return { view: 'unknown' }
  const [first, second] = segments
  if (first === undefined) return { view: 'cards' }
  if (first !== BOARDS_SEGMENT) return { view: 'unknown' }
  return { view: 'boards', boardId: second ?? null }
}

/** The boards' card a hash names (`#domains`), or null. */
export function boardsCardOf(hash: string): AdminCardId | null {
  return BOARDS_CARDS.find((card) => `#${card}` === hash) ?? null
}
