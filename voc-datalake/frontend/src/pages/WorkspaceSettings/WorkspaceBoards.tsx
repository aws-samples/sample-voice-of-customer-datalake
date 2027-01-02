/**
 * @fileoverview A workspace's own feedback boards (8.00.00, `/workspace-settings/boards[/<boardId>]`,
 * workspaceSettingsPaths.ts): Administration's Boards section (the list with "New board", the company domains, the
 * participant email, one board's editor) for the workspace's admins, a platform admin who entered it included. The
 * engagement API makes them the workspace's boards' admins (lambda/shared/feature_boards_access.py `scope_in`) and the
 * deployment's `admins` group grants nothing there, so the section lives here, beside the workspace's other
 * settings, rather than behind Administration's route. Anyone else is sent back to the workspace's settings page;
 * the server refuses their writes either way.
 *
 * @module pages/WorkspaceSettings/WorkspaceBoards
 */
import { Link, Navigate, useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { ArrowLeft } from 'lucide-react'
import { usePlaceNavigate } from '../../utils/pathPlace'
import { BoardsSectionAt } from '../Settings/boards/BoardsSection'
import { useCardFocus } from '../Settings/useAdminLocation'
import type { OpenItem } from '../Settings/useAdminLocation'
import { WORKSPACE_SETTINGS_PATH, boardsCardOf, workspaceBoardsPath } from './workspaceSettingsPaths'

/** The boards, or the board `boardId` names, for the workspace's admins (`isAdmin`: the role the server applies). */
export default function WorkspaceBoards({ boardId, isAdmin }: Readonly<{ boardId: string | null; isAdmin: boolean }>) {
  if (!isAdmin) return <Navigate to={WORKSPACE_SETTINGS_PATH} replace />
  return <AdminBoards boardId={boardId} />
}

function AdminBoards({ boardId }: Readonly<{ boardId: string | null }>) {
  const { t } = useTranslation()
  const { hash, search } = useLocation()
  const move = usePlaceNavigate()
  useCardFocus(boardId === null ? boardsCardOf(hash) : null)
  const openBoard: OpenItem = (board, options) => { move({ pathname: workspaceBoardsPath(board), search }, options) }
  return (
    <div className="max-w-4xl mx-auto min-w-0 w-full space-y-4 sm:space-y-6">
      <Link to={WORKSPACE_SETTINGS_PATH} className="btn btn-ghost btn-sm">
        <ArrowLeft size={14} aria-hidden="true" /> {t('workspaces.settings.title')}
      </Link>
      <BoardsSectionAt boardId={boardId} openBoard={openBoard} />
    </div>
  )
}
