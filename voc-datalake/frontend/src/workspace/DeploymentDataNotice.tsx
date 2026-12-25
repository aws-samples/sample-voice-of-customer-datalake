/**
 * @fileoverview The note on every page that shows or writes the deployment's data while another workspace is picked
 * (docs/multi-workspace.md, the flip 3h-S12).
 *
 * Until workspaces are switched on, a workspace other than default still shows and writes the deployment's projects,
 * people, agents and home brief: what a person makes there is the deployment's, not the workspace's. The server says
 * so per workspace (`GET /me/workspaces/current` `deployment_shared`, lambda/api/workspaces_handler.py), so the rule
 * lives there once; this note renders nothing outside a workspace, until the server answers, or when it says no.
 *
 * With the projects' switch on (`projects_shared: false` beside `deployment_shared: true`, sharedUntilSwitched.ts
 * `useProjectsSplit`) the projects are the workspace's own: the note names the other shared stores only, and the
 * projects' own pages (`projects`) carry none (7.614.00).
 *
 * @module workspace/DeploymentDataNotice
 */
import { useTranslation } from 'react-i18next'
import { Info } from 'lucide-react'
import Notice from '../components/Notice/Notice'
import { useCurrentWorkspace } from './currentWorkspace'
import { useDeploymentShared, useProjectsSplit } from './sharedUntilSwitched'

interface DeploymentDataNoticeProps {
  /** On a page that shows the projects alone (Projects, a project's detail): no note once they are the workspace's. */
  readonly projects?: boolean
}

export default function DeploymentDataNotice({ projects = false }: DeploymentDataNoticeProps) {
  const { t } = useTranslation()
  const workspace = useCurrentWorkspace()
  const shared = useDeploymentShared()
  const split = useProjectsSplit()
  if (workspace === null || !shared || (split && projects)) return null
  return (
    <Notice
      variant="banner"
      tone="warn"
      role="note"
      icon={Info}
      text={split
        ? t('workspaces.deploymentSharedNoProjects', { name: workspace.name })
        : t('workspaces.deploymentShared', { name: workspace.name })}
    />
  )
}
