/**
 * @fileoverview The counters' rebuild of the editor's scope (8.00.00): its newest job and daily check, polled while a
 * rebuild runs and re-read at once when it ends (its notice, `aggregates_rebuild`: docs/realtime.md), and its start.
 * The scope is the editor's (workspace/configScope.ts), as the reprocess job's it shares a lock with.
 *
 * @module components/CategoriesManager/useAggregatesRebuild
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { aggregatesRebuildApi, isTerminalRebuild, rebuildStateKey } from '../../api/aggregatesRebuildApi'
import type { RebuildRange } from '../../api/aggregatesRebuildApi'
import { realtimePollInterval, useRealtimeJobRefresh } from '../../realtime/jobRefresh'
import { scopedKey, useConfigScope } from '../../workspace/configScope'

const POLL_INTERVAL_MS = 3_000
/** The notice's `job_type` (lambda/shared/aggregates_rebuild_jobs.py JOB_TYPE). */
const REBUILD_JOB_TYPE = 'aggregates_rebuild'

export function useAggregatesRebuild() {
  const scope = useConfigScope()
  useRealtimeJobRefresh({ jobType: REBUILD_JOB_TYPE }, [rebuildStateKey()])
  return useQuery({
    queryKey: scopedKey(rebuildStateKey(), scope),
    queryFn: () => aggregatesRebuildApi.getState(scope),
    refetchInterval: (query) => {
      const job = query.state.data?.job
      return job != null && !isTerminalRebuild(job) ? realtimePollInterval(POLL_INTERVAL_MS) : false
    },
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
