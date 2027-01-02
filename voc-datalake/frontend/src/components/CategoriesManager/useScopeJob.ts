/**
 * @fileoverview A job of the editor's scope (workspace/configScope.ts) read the one way the Categories editor's jobs
 * are: cached under the scope's own key (`scopedKey` of the job's root key), polled while the job is still moving,
 * and re-read at once when its notice says it ended (docs/realtime.md). The reprocess job (useReprocessJob.ts) and
 * the counters' rebuild (useAggregatesRebuild.ts), which share one lock, are read here.
 *
 * @module components/CategoriesManager/useScopeJob
 */
import { useQuery } from '@tanstack/react-query'
import type { RequestScope } from '../../api/baseUrl'
import { realtimePollInterval, useRealtimeJobRefresh } from '../../realtime/jobRefresh'
import { scopedKey, useConfigScope } from '../../workspace/configScope'

interface ScopeJob<T> {
  /** The notice's `job_type`. */
  readonly jobType: string
  /** The job's root query key (each scope's read is cached under `scopedKey(rootKey, scope)`). */
  readonly rootKey: readonly unknown[]
  readonly read: (scope: RequestScope) => Promise<T>
  /** Whether what was read is a job still moving (polled every `pollMs`, slower while push is live). */
  readonly moving: (data: T) => boolean
  readonly pollMs: number
}

/** The read of the editor's scope's job (the module comment). */
export function useScopeJob<T>({ jobType, rootKey, read, moving, pollMs }: ScopeJob<T>) {
  const scope = useConfigScope()
  useRealtimeJobRefresh({ jobType }, [rootKey])
  return useQuery({
    queryKey: scopedKey(rootKey, scope),
    queryFn: () => read(scope),
    refetchInterval: (query) => {
      const data = query.state.data
      return data !== undefined && moving(data) ? realtimePollInterval(pollMs) : false
    },
  })
}
