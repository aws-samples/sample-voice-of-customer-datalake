/**
 * @fileoverview (8.00.00) The run monitor's push (docs/realtime.md): the engineering inbox router tells the person who
 * started a run, on their `runs` channel, each time a new message changes it (lambda/engineering/bus/notices.py):
 * `{type: 'job', job_id: <run id>, job_type: 'engineering_run', status: <the message's type>}`.
 *
 * On such a notice (and on every reconnect) the run's overview, board, conversation and agent threads are read again,
 * at most once a {@link NOTICE_COALESCE_MS} however many messages a busy run sends at once. Their polls stay as the
 * fallback: slowed by `realtimePollInterval` ({@link runPollInterval}) only once this page has heard a notice of the
 * run, since only the run's starter is told; another administrator watching the run keeps the poll as before.
 *
 * @module pages/Agents/engineeringRunNotices
 */
import { useQueryClient, type QueryKey } from '@tanstack/react-query'
import { useEffect } from 'react'
import { engineeringRunsKeys } from '../../api/engineeringRunsApi'
import { runWorkspaceKeys } from '../../api/engineeringRunWorkspaceApi'
import { onRealtimeNotice, onRealtimeReconnect } from '../../realtime/hub'
import { isMatchingJobNotice, realtimePollInterval, type JobNoticeMatch } from '../../realtime/jobRefresh'

/** The notice's job type (lambda/engineering/bus/notices.py `ENGINEERING_RUN_JOB_TYPE`). */
const ENGINEERING_RUN_JOB_TYPE = 'engineering_run'
/** The shortest gap between two re-reads a run's notices cause (a burst is one re-read, at its end). */
const NOTICE_COALESCE_MS = 1000

/** The notices of one run. */
const runMatch = (runId: string): JobNoticeMatch => ({ jobType: ENGINEERING_RUN_JOB_TYPE, jobId: runId })

/** The runs this page has heard a notice of (the page's session: a run's starter never changes). */
const heardRuns = new Set<string>()

/** A run's poll: `ms`, slowed while push is live once this page hears the run's notices. */
export function runPollInterval(runId: string, ms: number): number {
  return heardRuns.has(runId) ? realtimePollInterval(ms) : ms
}

/** What a run's notice changes: its overview, board, conversation and every agent's thread (they cite its messages). */
function noticeKeys(runId: string): QueryKey[] {
  return [
    engineeringRunsKeys.overview(runId), engineeringRunsKeys.board(runId), engineeringRunsKeys.conversation(runId),
    runWorkspaceKeys.threads(runId),
  ]
}

/**
 * Re-read the run on its notices and on every (re)connect while `live` (the run under way), one re-read a
 * {@link NOTICE_COALESCE_MS} at most (a pending one is dropped on unmount): see the module comment.
 */
export function useEngineeringRunNotices(runId: string, live: boolean): void {
  const queryClient = useQueryClient()
  const enabled = live && runId !== ''
  useEffect(() => {
    const pending: { timer: ReturnType<typeof setTimeout> | undefined } = { timer: undefined }
    const reread = () => {
      if (pending.timer !== undefined) return
      pending.timer = setTimeout(() => {
        pending.timer = undefined
        for (const queryKey of noticeKeys(runId)) void queryClient.invalidateQueries({ queryKey })
      }, NOTICE_COALESCE_MS)
    }
    const stops = enabled
      ? [
          onRealtimeNotice((notice) => {
            if (!isMatchingJobNotice(notice, runMatch(runId))) return
            heardRuns.add(runId)
            reread()
          }),
          onRealtimeReconnect(reread),
        ]
      : []
    return () => {
      clearTimeout(pending.timer)
      for (const stop of stops) stop()
    }
  }, [enabled, queryClient, runId])
}
