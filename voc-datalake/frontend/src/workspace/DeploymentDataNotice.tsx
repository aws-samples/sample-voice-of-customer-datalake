/**
 * @fileoverview The note on every page that shows or writes the deployment's data while another workspace is picked
 * (docs/multi-workspace.md, the flip 3h-S12).
 *
 * Until workspaces are switched on, a workspace other than default still shows and writes the deployment's projects,
 * people, agents and home brief: what a person makes there is the deployment's, not the workspace's. The server says
 * so per workspace (`GET /me/workspaces/current` `deployment_shared`, lambda/api/workspaces_handler.py), so the rule
 * lives there once; this note renders nothing outside a workspace, until the server answers, or when it says no.
 *
 * @module workspace/DeploymentDataNotice
 */
import { useTranslation } from 'react-i18next'
import { Info } from 'lucide-react'
import Notice from '../components/Notice/Notice'
import { useCurrentWorkspace } from './currentWorkspace'
import { useDeploymentShared } from './sharedUntilSwitched'

export default function DeploymentDataNotice() {
  const { t } = useTranslation()
  const workspace = useCurrentWorkspace()
  const shared = useDeploymentShared()
  if (workspace === null || !shared) return null
  return (
    <Notice
      variant="banner"
      tone="warn"
      role="note"
      icon={Info}
      text={t('workspaces.deploymentShared', { name: workspace.name })}
    />
  )
}
