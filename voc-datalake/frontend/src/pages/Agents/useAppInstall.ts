/**
 * @fileoverview A GitHub App's new install link, opened in this tab (the workspace remembered for GitHub's return,
 * githubReturn.ts): the Add repositories link of an App's group and of the add-repository chooser.
 *
 * @module pages/Agents/useAppInstall
 */
import { useMutation } from '@tanstack/react-query'
import { githubAppsApi } from '../../api/githubAppsApi'
import { leavingForGitHub } from './githubReturn'

/** Asks the server for the App's install link, then leaves for it. */
export function useAppInstall(appId: string) {
  return useMutation({
    mutationFn: () => githubAppsApi.install(appId),
    onSuccess: ({ installUrl }) => { leavingForGitHub(); window.location.assign(installUrl) },
  })
}
