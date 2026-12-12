/**
 * @fileoverview Where the deployment's settings went once it moved into its default workspace (the route split,
 * slice E): a line saying so and a link to default's own editor of them. Shown in place of a Deployment-scope editor the
 * move took away (its writes naming no workspace answer the move's 409 then), so an administrator finds where it went
 * instead of an editor that cannot save, an empty page or a silent switch. The link is a full page load, as every
 * move between workspaces is (the router's base path is the current workspace's).
 * @module workspace/MovedToDefaultNotice
 */
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Info } from 'lucide-react'
import Notice from '../components/Notice/Notice'
import { DEFAULT_WORKSPACE_SLUG, workspaceUrl } from './workspacePath'
import { useDeploymentMoved } from './workspacesRequired'

/**
 * The notice; `path` is the page that holds these settings in default: never the Administration page the notice
 * itself is on, which shows the same notice there too, but default's own editor (its workspace settings, its
 * General tab), or a page whose Deployment scope the notice replaces once its query is dropped (Data sources).
 */
export default function MovedToDefaultNotice({ path }: Readonly<{ path: string }>) {
  const { t } = useTranslation('common')
  return (
    <MovedNotice text={t('workspaces.movedSettings')} testId="moved-to-default">
      <a className="btn btn-secondary btn-sm" href={workspaceUrl(DEFAULT_WORKSPACE_SLUG, path)}>{t('workspaces.openInDefault')}</a>
    </MovedNotice>
  )
}

/** The move's line and the one action that goes where the moved settings are (this notice's link, or Users' link to
 *  the workspace's Members, components/UserAdmin/UserAdmin.tsx): one shape for every place the move sends elsewhere. */
export function MovedNotice({ text, testId, children }: Readonly<{ text: string; testId?: string; children: ReactNode }>) {
  return (
    <div className="space-y-2" data-testid={testId}>
      <Notice variant="banner" tone="warn" role="note" icon={Info} text={text} />
      {children}
    </div>
  )
}

/** A Deployment-scope editor whose writes moved into default: itself before the move, after it the notice linking
 *  to `to`, default's own editor of these settings. */
export function DeploymentScoped({ to, children }: Readonly<{ to: string, children: ReactNode }>) {
  return useDeploymentMoved() ? <MovedToDefaultNotice path={to} /> : children
}
