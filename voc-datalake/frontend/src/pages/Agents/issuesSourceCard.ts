/**
 * @fileoverview Where the GitHub Issues card of the page's scope is (8.00.00, D8): a source that signs in with a token,
 * or one whose 20 repositories are taken, is managed there by hand. Inside a workspace it is that workspace's own card
 * (Administration → Sources → Source settings in the workspace's scope, `/admin/sources/plugins/github_issues`), the
 * source its connections drive (api/issuesSourceApi.ts); outside one the deployment's (`?scope=deployment`), as since
 * 7.50.02. Never the deployment's card from inside a workspace: its connections never feed the deployment's source.
 *
 * @module pages/Agents/issuesSourceCard
 */
import { GITHUB_APP_SIGN_IN_PLUGIN } from '../../plugins/capabilities'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { adminPath, deploymentSourcePath } from '../Settings/adminPaths'

/** The GitHub Issues source: the plugin whose manifest signs in through a GitHub App (never its id, tenet 5). */
const ISSUES_SOURCE = GITHUB_APP_SIGN_IN_PLUGIN ?? ''

/** The scope's GitHub Issues card (the module's rule). */
export function useIssuesSourceCardPath(): string {
  const workspace = useCurrentWorkspace()
  return workspace === null
    ? deploymentSourcePath(ISSUES_SOURCE)
    : adminPath({ tab: 'sources', section: 'plugins', item: ISSUES_SOURCE })
}
