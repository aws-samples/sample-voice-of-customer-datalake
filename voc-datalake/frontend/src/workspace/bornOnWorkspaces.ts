/**
 * @fileoverview Whether this deployment was born on workspaces (8.00.00): a workspace is required (workspacesRequired.ts,
 * the projects' switch on) and the deployment never moved into default, so its own deployment-wide rows of the
 * workspace kinds (categories, dimensions, source profiles) are read by nothing: every review is a workspace's.
 * @module workspace/bornOnWorkspaces
 */
import { useDeploymentMoved, useWorkspacesRequired } from './workspacesRequired'

/** Whether the deployment was born on workspaces; re-renders when either fact changes. */
export function useBornOnWorkspaces(): boolean {
  const required = useWorkspacesRequired()
  const moved = useDeploymentMoved()
  return required && !moved
}
