/**
 * @fileoverview The erasure hooks shared by the person erasure and the
 * whole-source erasure panels: an `erasure-jobs` query (`GET /settings/erasure`
 * → `{jobs, sources}`) per scope, polled every two seconds while any job is
 * queued or running, and the start mutation that refreshes them. The scopes:
 * the current workspace's (the person erasure panel, keyed by the workspace's
 * id, `null` outside one; a whole-source panel naming that same workspace by id
 * shares its query, one request; any other scope is a query of its own); the deployment's
 * (the whole-source panel before the move: its jobs and the source picker, from
 * one request; once moved, the deployment-wide erasures by email); and a named
 * workspace's (once moved, default's, for the whole-source panel: erasureScope.ts).
 *
 * When a poll shows that a job it saw live has ended, every feedback view is
 * refreshed (`invalidateFeedbackData`): the erasure moved the counts. With push
 * (docs/realtime.md) the job's end notice re-reads the list at once, and the poll
 * slows to the fallback.
 *
 * @module components/SourcesManager/useErasureJobs
 */
import { useCallback, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import type { QueryClient } from '@tanstack/react-query'
import { invalidateFeedbackData } from '../../api/invalidateFeedbackData'
import { erasureEnded, erasureJobsKey, isLiveErasure, sourceProfilesApi } from '../../api/sourceProfilesApi'
import type { ErasureJob, ErasureList } from '../../api/sourceProfilesApi'
import { realtimePollInterval, useRealtimeJobRefresh } from '../../realtime/jobRefresh'
import type { HeaderScope } from '../../api/baseUrl'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { runningErasureOf } from '../../api/runningErasure'
import { jobInScope } from './erasureOutcome'
import { scopeKeyPart } from './erasureScope'

const POLL_INTERVAL_MS = 2_000
/** The notice's `job_type` for an erasure job (lambda/jobs/retention/runs.py ERASURE_JOB_TYPE). */
const ERASURE_JOB_TYPE = 'erasure'

/** One scope's list key: it starts with the shared one, so an invalidation reaches every scope's. The current
 *  workspace's ends `'workspace'` and that workspace's id (none outside one, 7.614.00), so a list read in one workspace
 *  never answers for the next one the page enters; the deployment's ends `'deployment'`, a named workspace's its id.
 *  A named workspace that is the current one shares the current workspace's key: it is the same request (the same
 *  `X-Workspace-Id`), so the person panel and the whole-source panel read and poll it once (8.00.00, frontend-10). */
function listKey(scope: HeaderScope, current: string | null): readonly unknown[] {
  return namesCurrent(scope, current)
    ? [...erasureJobsKey(), 'workspace', current]
    : [...erasureJobsKey(), scopeKeyPart(scope)]
}

/** Whether `scope` sends the current workspace's `X-Workspace-Id`: `'workspace'`, or the current one named by id. */
function namesCurrent(scope: HeaderScope, current: string | null): boolean {
  if (scope === 'workspace') return true
  return typeof scope === 'object' && current !== null && scope.workspaceId === current
}

/** Read the list; when a job the cached list showed live has ended, refresh the feedback views. */
async function fetchErasureList(queryClient: QueryClient, scope: HeaderScope,
  key: readonly unknown[]): Promise<ErasureList> {
  // Only this query's own queryFn writes the key, so the cached value is an ErasureList or absent.
  const cached = queryClient.getQueryData<ErasureList>(key)
  const next = await sourceProfilesApi.listErasure(scope)
  if (cached !== undefined && erasureEnded(cached.jobs, next.jobs)) void invalidateFeedbackData(queryClient)
  return next
}

function useErasureList<T>(select: (list: ErasureList) => T, scope: HeaderScope, enabled = true) {
  const queryClient = useQueryClient()
  const key = listKey(scope, useCurrentWorkspace()?.id ?? null)
  useRealtimeJobRefresh({ jobType: ERASURE_JOB_TYPE }, [erasureJobsKey()])
  return useQuery({
    queryKey: key,
    queryFn: () => fetchErasureList(queryClient, scope, key),
    select,
    enabled,
    refetchInterval: (query) => ((query.state.data?.jobs ?? []).some(isLiveErasure)
      ? realtimePollInterval(POLL_INTERVAL_MS)
      : false),
  })
}

const selectSources = (list: ErasureList): string[] => list.sources
const selectNextCursor = (list: ErasureList): string | null => list.nextCursor
const selectPersonSources = (list: ErasureList): string[] => list.personSources
const selectSourcesUnread = (list: ErasureList): boolean => list.sourcesUnread

/** The workspace a scope's jobs name: none for the deployment's, the named one's id, or the current workspace's. */
function scopeWorkspaceId(scope: HeaderScope, current: string | null): string | null {
  if (scope === 'deployment') return null
  return scope === 'workspace' ? current : scope.workspaceId
}

/** The jobs of the current workspace (`'workspace'`, the default: the person erasure panel), the deployment's
 *  (`'deployment'`: the whole-source panel before the move, and the deployment-wide erasures by email once moved), or
 *  one named workspace's (`{workspaceId}`: default's whole-source erasures once moved, 7.606.00, and the current
 *  workspace's own other than default, 7.615.00). The server lists only
 *  that scope's (lambda/shared/erasure_scope.py); the list holds to it too (`jobInScope`, 7.97.00), so a job of another
 *  scope never shows, its follow-ups included. `enabled` false: not read (a scope the caller may not reach). */
export function useErasureJobs(scope: HeaderScope = 'workspace', enabled = true) {
  const current = useCurrentWorkspace()
  const workspaceId = scopeWorkspaceId(scope, current?.id ?? null)
  const selectJobs = useCallback((list: ErasureList): ErasureJob[] =>
    list.jobs.filter((job) => jobInScope(job, workspaceId)), [workspaceId])
  return useErasureList(selectJobs, scope, enabled)
}

/** (8.00.00) The cursor of the page older than `scope`'s listed jobs (null: none older), from the same query. */
export function useErasureNextCursor(scope: HeaderScope = 'workspace', enabled = true) {
  return useErasureList(selectNextCursor, scope, enabled)
}

/** (8.00.00) `scope`'s jobs older than its listed page, read a page at a time on asking (`load`, from `first`, the
 *  list's own next cursor), each with the API's report; `next` is null once the last page is read. */
export function useOlderErasureJobs(scope: HeaderScope, first: string | null) {
  const workspaceId = scopeWorkspaceId(scope, useCurrentWorkspace()?.id ?? null)
  const [read, setRead] = useState<{ jobs: ErasureJob[]; next: string | null } | null>(null)
  const page = useMutation({
    mutationFn: (cursor: string) => sourceProfilesApi.listOlderErasure(scope, cursor),
    onSuccess: (older) => setRead((shown) => {
      const seen = new Set((shown?.jobs ?? []).map((job) => job.job_id))
      const added = older.jobs.filter((job) => jobInScope(job, workspaceId) && !seen.has(job.job_id))
      return { jobs: [...(shown?.jobs ?? []), ...added], next: older.nextCursor }
    }),
  })
  const next = read === null ? first : read.next
  return {
    jobs: read?.jobs ?? [], next, isPending: page.isPending, isError: page.isError,
    load: () => { if (next !== null) page.mutate(next) },
  }
}

/** The source ids a whole-source erasure may name, from the same query as its jobs: the deployment's by default,
 *  a named workspace's own (`{workspaceId}`: default's once moved, a workspace other than default's, 7.615.00). */
export function useErasableSources(scope: HeaderScope = 'deployment', enabled = true) {
  return useErasureList(selectSources, scope, enabled)
}

/** Whether `scope`'s whole-source list could not be read (7.613.00), from the same query, with its read again. */
export function useErasableSourcesUnread(scope: HeaderScope) {
  const { data: unread = false, refetch } = useErasureList(selectSourcesUnread, scope)
  return { unread, retry: () => { void refetch() } }
}

/** The source ids a person's erasure within a source may name, the current workspace's (the deployment's outside
 *  one), from the same query as the person panel's jobs (7.613.00: in every workspace, a source with no profile too). */
export function usePersonErasureSources() {
  return useErasureList(selectPersonSources, 'workspace')
}

/**
 * Start an erasure job: `onAccepted(job)` after a 202 (`job` is null when its
 * body did not parse), `onRefused()` after a failure; an accepted job
 * refreshes the shared job list, and so does a start refused because another
 * erasure runs (8.00.00, FX5: the list then shows it, and is polled while it runs).
 */
export function useStartErasure<T>(start: (input: T) => Promise<ErasureJob | null>,
  { onAccepted, onRefused }: { onAccepted: (job: ErasureJob | null) => void; onRefused: () => void }) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: start,
    onSuccess: (job) => {
      onAccepted(job)
      void queryClient.invalidateQueries({ queryKey: erasureJobsKey() })
    },
    onError: (error) => {
      onRefused()
      if (runningErasureOf(error) !== null) void queryClient.invalidateQueries({ queryKey: erasureJobsKey() })
    },
  })
}

/** The error's message for the "not started" alert ('' when it carries none). */
export function errorReason(error: unknown): string {
  return error instanceof Error ? error.message : ''
}
