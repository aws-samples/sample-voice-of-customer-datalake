/**
 * @fileoverview The counters' rebuild of the editor's scope (8.00.00): its newest job and daily check, polled while a
 * rebuild runs and re-read at once when it ends (its notice, `aggregates_rebuild`: docs/realtime.md), and its start.
 * The scope is the editor's (workspace/configScope.ts), as the reprocess job's it shares a lock with.
 *
 * @module components/CategoriesManager/useAggregatesRebuild
 */
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { aggregatesRebuildApi, isTerminalRebuild, rebuildStateKey } from '../../api/aggregatesRebuildApi'
import type { RebuildRange } from '../../api/aggregatesRebuildApi'
import { useConfigScope } from '../../workspace/configScope'
import { useScopeJob } from './useScopeJob'

const POLL_INTERVAL_MS = 3_000
/** The notice's `job_type` (lambda/shared/aggregates_rebuild_jobs.py JOB_TYPE). */
const REBUILD_JOB_TYPE = 'aggregates_rebuild'

export function useAggregatesRebuild() {
  return useScopeJob({
    jobType: REBUILD_JOB_TYPE, rootKey: rebuildStateKey(), read: aggregatesRebuildApi.getState, pollMs: POLL_INTERVAL_MS,
    moving: (state) => state.job != null && !isTerminalRebuild(state.job),
  })
}

export function useStartRebuild(onStarted: () => void) {
  const scope = useConfigScope()
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (range: RebuildRange) => aggregatesRebuildApi.start(range, scope),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: rebuildStateKey() })
      onStarted()
    },
  })
}
