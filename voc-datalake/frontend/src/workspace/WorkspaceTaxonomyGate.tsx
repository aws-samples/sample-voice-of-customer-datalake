/**
 * @fileoverview Administration's deployment-level editors of the categories, the dimensions and the source profiles
 * (8.00.00), where their rows classify nothing:
 *
 * - on a deployment born on workspaces (a workspace is required, workspacesRequired.ts, and the deployment never
 *   moved into default), every review is a workspace's and each workspace reads only its own rows
 *   (docs/multi-workspace.md, "No fallback"), so the editor is replaced by a line saying so and a link to the current
 *   workspace's settings, where its admins edit its own;
 * - once the deployment moved into default, the move's notice (MovedToDefaultNotice.tsx), as before;
 * - otherwise (a deployment before its migration), the editor itself, as before.
 *
 * The server decides every save either way; this only keeps an administrator from editing rows nothing reads.
 * @module workspace/WorkspaceTaxonomyGate
 */
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import MovedToDefaultNotice, { MovedNotice } from './MovedToDefaultNotice'
import { useBornOnWorkspaces } from './bornOnWorkspaces'
import { useDeploymentMoved } from './workspacesRequired'

/** Where a born deployment's workspace keeps these settings (inside the workspace's base path). */
const WORKSPACE_SETTINGS_PATH = '/workspace-settings'

/** The line and the link to the current workspace's settings, on a deployment born on workspaces. */
export function PerWorkspaceNotice() {
  const { t } = useTranslation('common')
  return (
    <MovedNotice text={t('workspaces.perWorkspaceSettings')} testId="per-workspace-settings">
      <Link className="btn btn-secondary btn-sm" to={WORKSPACE_SETTINGS_PATH}>{t('workspaces.openWorkspaceSettings')}</Link>
    </MovedNotice>
  )
}

/** The deployment-level editor (`children`), or what replaces it where its rows classify nothing (above). */
export default function WorkspaceTaxonomyGate({ children }: Readonly<{ children: ReactNode }>) {
  const moved = useDeploymentMoved()
  const born = useBornOnWorkspaces()
  if (moved) return <MovedToDefaultNotice path={WORKSPACE_SETTINGS_PATH} />
  if (born) return <PerWorkspaceNotice />
  return <>{children}</>
}
