/**
 * @fileoverview The reprocess job queries shared by the Categories reprocess panel and
 * the Dimensions "Classify review types" card: both read and start the ONE job the
 * backend allows at a time per scope (`/settings/categories/reprocess`).
 *
 * Whose job (workspace/configScope.ts, since 7.13.00): the enclosing editor's scope. On a workspace's settings page
 * (`'workspace'`) the calls name the workspace, so they start, poll and cancel that workspace's own job; in
 * Administration (`'deployment'`) they never do, so the panel stays the deployment's, from any address. Each scope's
 * latest job is cached under its own key (`scopedKey`), which still starts with the shared root.
 *
 * @module components/CategoriesManager/useReprocessJob
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { RequestScope } from '../../api/baseUrl'
import { isTerminalJob, latestReprocessJobKey, reprocessApi, reprocessSourcesKey } from '../../api/reprocessApi'
import type { ReprocessJob, ReprocessRequest } from '../../api/reprocessApi'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { scopedKey, useConfigScope } from '../../workspace/configScope'
import { useScopeJob } from './useScopeJob'

/** How often a running job is re-read (slower while push is live: its end arrives as a notice). */
const POLL_INTERVAL_MS = 2_000

/** The notice's `job_type` for a reprocess job (lambda/shared/reprocess_jobs.py JOB_TYPE). */
const REPROCESS_JOB_TYPE = 'category_reprocess'

/** The latest job of the editor's scope, polled while it is still moving, and re-read at once when it ends
 *  (docs/realtime.md). */
export function useLatestJob() {
  return useScopeJob({
    jobType: REPROCESS_JOB_TYPE, rootKey: latestReprocessJobKey(), read: reprocessApi.getLatest, pollMs: POLL_INTERVAL_MS,
    moving: (job) => job != null && !isTerminalJob(job),
  })
}

/** The sources a slice may name, the scope's own (`GET /settings/categories/reprocess` → `sources`, 8.00.00): read
 *  under the reprocess route's gate, so a platform admin who entered a workspace gets them too. `null` data: the server
 *  could not read them. Keyed by the scope and the current workspace, so a list read in one workspace never answers
 *  for the next one the page enters. */
export function useReprocessSources(scope: RequestScope) {
  const workspaceId = useCurrentWorkspace()?.id ?? null
  return useQuery({
    queryKey: [...reprocessSourcesKey(), scope, workspaceId],
    queryFn: () => reprocessApi.getSources(scope),
  })
}

/** Start and cancel in the editor's scope; both store the answered job so the progress shows at once. */
export function useReprocessMutations(onStarted: () => void) {
  const scope = useConfigScope()
  const queryClient = useQueryClient()
  const store = (job: ReprocessJob | null) => {
    if (job !== null) queryClient.setQueryData(scopedKey(latestReprocessJobKey(), scope), job)
    void queryClient.invalidateQueries({ queryKey: latestReprocessJobKey() })
  }
  const start = useMutation({
    mutationFn: (request: ReprocessRequest) => reprocessApi.start(request, scope),
    onSuccess: (job) => { store(job); onStarted() },
  })
  const cancel = useMutation({
    mutationFn: (jobId: string) => reprocessApi.cancel(jobId, scope),
    onSuccess: store,
  })
  return { start, cancel }
}
