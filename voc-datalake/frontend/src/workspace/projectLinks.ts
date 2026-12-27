/**
 * @fileoverview Where projects can be linked to (docs/multi-workspace.md, "3h, the switch"): a Library item's project,
 * its project filter, an interview saved to the Library.
 *
 * Before the projects' switch, projects are the deployment's, so they are linked outside a workspace only (a
 * workspace's library refuses a link by its code). After it (`features.projectsPerWorkspace`), a workspace's projects are
 * its own, so they are linked inside it, and outside one the projects API answers its 409 `workspace_required`. The
 * server decides every link either way; this keeps the pages from offering one it refuses.
 *
 * @module workspace/projectLinks
 */
import { ApiError, apiErrorCode } from '../lib/errors'
import { isProjectsPerWorkspace } from '../runtimeConfig'
import { useCurrentWorkspace } from './currentWorkspace'

/** = lambda/shared/library_routes.py NOT_IN_A_WORKSPACE_CODE (projectLinks.lockstep.test.ts): the code of a
 *  workspace's library refusing a link before the projects' switch, read rather than its sentence. */
export const LINK_UNAVAILABLE_CODE = 'project_link_unavailable'
/** Whether projects can be linked: inside a workspace once projects are per workspace, outside one before. */
export function projectsLinkable(inWorkspace: boolean, perWorkspace: boolean): boolean {
  return perWorkspace ? inWorkspace : !inWorkspace
}

/**
 * Whether `error` is a workspace's library refusing a project link (its 400 before the switch). It can still come
 * while the SPA's config says the switch is on and the Lambdas' is not yet (a cached config.json, a deploy between
 * the two), so a caller saves without the link and says so: never a wrong write, only a link the server did not take.
 * The other mismatch (the 409 `workspace_required` outside a workspace) is not one: the page saving there already
 * read its project, which answers the same 409, and an unlinked save would land in the deployment's library.
 */
export function isLinkRefusedHere(error: unknown): boolean {
  return error instanceof ApiError && error.status === 400 && apiErrorCode(error) === LINK_UNAVAILABLE_CODE
}

/** {@link projectsLinkable} for the current workspace and this deployment. */
export function useProjectsLinkable(): boolean {
  return projectsLinkable(useCurrentWorkspace() !== null, isProjectsPerWorkspace())
}
