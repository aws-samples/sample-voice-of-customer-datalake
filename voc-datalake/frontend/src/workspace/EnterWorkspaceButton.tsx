/**
 * @fileoverview Enter one of the deployment's workspaces from a list of them: the platform console's
 * (pages/Settings/PlatformWorkspacesSection.tsx) and the gate's choice for a platform admin in none of them
 * (WorkspaceChoice.tsx, 3h-S12a-2b). A full page load to `/workspace/{slug}/`, the workspace recorded for the gate
 * first (`enterWorkspace.ts`): a platform admin who is not a member enters as admin, which the server checks live and
 * audits. Its slug is always one that can be a base path: the API client's schema (`isWorkspaceSlug`,
 * platformWorkspacesApi.ts) leaves out any row, or any create answer, whose slug could not be one.
 *
 * @module workspace/EnterWorkspaceButton
 */
import { useTranslation } from 'react-i18next'
import { LogIn } from 'lucide-react'
import { enterWorkspace } from './enterWorkspace'
import type { PlatformEntry } from './platformEntry'

interface EnterWorkspaceButtonProps {
  readonly workspace: PlatformEntry & { readonly name: string }
  readonly label: string
  readonly className: string
}

export default function EnterWorkspaceButton({ workspace, label, className }: EnterWorkspaceButtonProps) {
  const { t } = useTranslation()
  return (
    <button type="button" className={className} onClick={() => enterWorkspace(workspace)}
      aria-label={t('workspaces.platform.enterWho', { name: workspace.name })}>
      <LogIn size={14} aria-hidden="true" />
      {label}
    </button>
  )
}
