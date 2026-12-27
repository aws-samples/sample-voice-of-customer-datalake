/**
 * @fileoverview The run workspace (7.51.00; docs/autonomous-agents.md "The run workspace"): one live screen for an
 * engineering run, interactive like Slack rather than cards. Its address is the run's,
 * `/agents/engineering/<run>[/a/<agent>]` (runWorkspacePaths.ts; inside a workspace `/workspace/<slug>/…`), the
 * orchestrator's session without an agent, and it replaced the run monitor at the same place (7.51.00: no redirect
 * needed). Three panes, all live (the overview polled every 5 s while the run is under way):
 *
 * 1. the sessions: the open agents' threads in time order (tabs, or a grid of 1, 2 or 4), each with the composer that
 *    steers the ORCHESTRATOR about it, an agent's Stop and ⋯ (Save, Stop now, Restart), and a Reply under an agent's
 *    own question, each shown by its own flag (7.51.02: steering and replies where the bus is named, an agent's
 *    signals where the start function is; where the bus is not, the composer is off and says why);
 * 2. the flow: the run's canvas, each step a stage with its agents as sibling lanes, a gate's pass or fail, "you are
 *    here" and a spinner on an agent at work, inert (a click opens a session, never acts); or its timeline;
 * 3. the inspector: the agent open's Changes, Files, Gate, Cost and Memory/Learn, and the run's Assertions, Board and
 *    Reports.
 *
 * Wide, the flow comes first and the inspector last; narrow, the sessions (the main task) come first. Above them the
 * header (budget used against the cap, the parent and child runs) with the run's control bar (RunControlBar.tsx:
 * Pause or Resume, the run's Stop with "Stop now, without saving", Save; Restart run once it ended), which a failed
 * read keeps (its last good state, retried with a backoff); below them people's reactions on the host. (7.51.04) At
 * the top, for an admin, the banner of a run that waits for a person, failed or was stopped (RunEndBanner.tsx): what
 * happened, which agent and step, why, the cost so far, and what to do next with the control bar it links to.
 * (7.60.00) Beside the control bar, on a run of a fine-grained token connection, its token owner's go (RunTokenGo.tsx).
 * (8.01.00) And on a run waiting for a person's go on a committing step, Give the go (RunGiveGo.tsx), in its place.
 * (7.63.00) Above it all, once, what the run's start said beside it (StartWarnings.tsx).
 *
 * @module pages/Agents/RunWorkspace/RunWorkspace
 */
import { useCallback, useId, useMemo, useState } from 'react'
import { useLocation, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { apiErrorStatus } from '../../../api/apiErrorStatus'
import LoadFailed from '../../../components/LoadFailed/LoadFailed'
import MicroFeedback from '../../../components/MicroFeedback/MicroFeedback'
import { useIsAdmin } from '../../../store/authStore'
import { useReplaceAddress } from '../../../utils/pathPlace'
import { BackToAgents } from '../BackToAgents'
import { EngineeringRunReactions } from '../EngineeringRunReactions'
import { useEngineeringOverview } from '../useEngineeringRun'
import { isStopping } from '../engineeringRunText'
import { readRunAddress, reportAsked } from './runWorkspacePaths'
import type { ReportLevel } from './runWorkspacePaths'
import { useSessionLayout } from './useSessionLayout'
import { RunHeader } from './RunHeader'
import { RunControlBar } from './RunControlBar'
import { RunGiveGo } from './RunGiveGo'
import { RunTokenGo } from './RunTokenGo'
import { FlowPane } from './FlowPane'
import { SessionsPane } from './SessionsPane'
import { Inspector } from './Inspector'
import { RunEndBanner } from './RunEndBanner'
import { RunCapsRaise } from './RunCapsRaise'
import { StartWarnings } from './StartWarnings'
import { startWarningsOf } from '../startRunRules'
import { orchestratorOf } from './agentStatus'
import { ENDED_RUN_STATUSES } from '../../../api/engineeringRunsApi'
import type { EngineeringOverview } from '../../../api/engineeringRunsApi'
import type { SessionActions } from './SessionThread'

/**
 * What an admin may do in the sessions of a run under way, each by its own flag (7.51.02): steer and reply where the
 * bus reaches the run (`steer_available`; where not, the composer is off, saying why), signal an agent where the start
 * function does (`signals_available`); nothing on an ended run, or while a Stop of the run is under way (7.50.03: no
 * agent is signalled or steered while it stops).
 */
function sessionActions(isAdmin: boolean, live: boolean, overview: EngineeringOverview): SessionActions | null {
  if (!isAdmin || !live || isStopping(overview.run)) return null
  return { steer: overview.steer_available, signals: overview.signals_available }
}

/** The run's go: a committing step's, while one waits for it (8.01.00), else a token connection's (7.60.00). */
function RunGo({ runId, run }: Readonly<{ runId: string; run: EngineeringOverview['run'] }>) {
  if (run.awaiting_go !== null) return <RunGiveGo runId={runId} step={run.awaiting_go} />
  return <RunTokenGo runId={runId} connectionId={run.connection} repository={run.repo} />
}

function Workspace({ runId, agentInPath, openReport, overview, live, readAt, refresh }: Readonly<{
  runId: string; agentInPath: string | null; openReport: ReportLevel | null; overview: EngineeringOverview; live: boolean
  readAt: number
  /** The last read of the run failed (the one shown is the last good one), and its retry. */
  refresh: { failed: boolean; retry: () => void }
}>) {
  const isAdmin = useIsAdmin()
  const controlsId = useId()
  const orchestrator = orchestratorOf(overview.agents)?.agent ?? null
  const current = agentInPath ?? orchestrator
  const agentIds = useMemo(() => new Set(overview.agents.map((agent) => agent.agent)), [overview.agents])
  const sessions = useSessionLayout(runId, current, orchestrator, agentIds)
  const shown = overview.agents.find((agent) => agent.agent === current)
  // (7.52.00) A step selected on the canvas opens its Step view in the inspector; opening a session closes it.
  const [step, setStep] = useState<string | null>(null)
  const { open } = sessions
  const openSession = useCallback((agent: string) => { setStep(null); open(agent) }, [open])
  return (
    <>
      {isAdmin && <RunEndBanner overview={overview} controlsId={controlsId} onOpen={openSession} />}
      {isAdmin && overview.run.waiting_at === 'budget' && (
        <RunCapsRaise runId={runId} spent={overview.run.cost_usd} cap={overview.run.cost_cap_usd} />
      )}
      <RunHeader overview={overview} controls={(
        // (a focusable place for the end banner's "Go to the run's controls")
        <div id={controlsId} tabIndex={-1} className="rounded-md">
          <RunControlBar runId={runId} overview={overview} live={live} isAdmin={isAdmin} refreshFailed={refresh.failed} onRetry={refresh.retry} />
          {/* (7.60.00: a run on a fine-grained token connection pushes only after its token owner's go; 8.01.00: a
              committing step waiting for its go takes it here, on any connection, the token's owner's on a token one) */}
          {isAdmin && live && <RunGo runId={runId} run={overview.run} />}
        </div>
      )} />
      <div className="grid gap-4 lg:grid-cols-2 2xl:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)_minmax(0,26rem)]">
        <div className="order-2 min-w-0 2xl:order-1">
          <FlowPane overview={overview} current={current} onOpen={openSession} step={step} onSelectStep={setStep} />
        </div>
        <div className="order-1 min-w-0 2xl:order-2">
          <SessionsPane runId={runId} agents={overview.agents} lanes={overview.lanes} current={current} orchestrator={orchestrator}
            actions={sessionActions(isAdmin, live, overview)} sessions={sessions} />
        </div>
        <div className="order-3 min-w-0 lg:col-span-2 2xl:col-span-1">
          <Inspector runId={runId} overview={overview} agent={shown} live={live} readAt={readAt} onOpen={openSession}
            step={step} onCloseStep={() => setStep(null)} openReport={openReport} />
        </div>
      </div>
      <EngineeringRunReactions runId={runId} status={overview.run.status} reactions={overview.reactions} isAdmin={isAdmin} />
      <EndedRunFeedback runId={runId} status={overview.run.status} />
    </>
  )
}

/** In-app micro-feedback (7.66.00) once the run ended (done, failed or stopped), once per run. */
function EndedRunFeedback({ runId, status }: Readonly<{ runId: string; status: string }>) {
  if (!ENDED_RUN_STATUSES.includes(status)) return null
  return <MicroFeedback action="engineering_run" instance={runId} className="mt-4" />
}

/** A run that is not there (404), or a read that failed (with a retry). */
function NotRead({ error, retry, retrying }: Readonly<{ error: unknown; retry: () => void; retrying: boolean }>) {
  const { t } = useTranslation('agents')
  if (apiErrorStatus(error) !== 404) return <LoadFailed onRetry={retry} retrying={retrying} />
  return (
    <div className="card space-y-1">
      <h1 className="text-xl font-semibold text-text-strong">{t('engineeringRun.notFound')}</h1>
      <p className="text-sm text-muted">{t('engineeringRun.notFoundHint')}</p>
    </div>
  )
}

export default function RunWorkspace() {
  const { runId = '' } = useParams()
  const location = useLocation()
  // The agent open in it is the path's own place after the run (`/a/<agent>`); a path off that form is replaced.
  const read = readRunAddress(location)
  useReplaceAddress(read?.replaceWith ?? null)
  const { data, dataUpdatedAt, error, isError, isLoading, refetch, isFetching, live, refreshFailed } = useEngineeringOverview(runId)
  return (
    <div className="space-y-4 sm:space-y-6 min-w-0">
      <BackToAgents />
      {/* (7.63.00: what the start said beside the run, from the Start dialog that opened it) */}
      <StartWarnings key={runId} warnings={startWarningsOf(location.state)} />
      {isLoading && <div className="skeleton h-40" />}
      {isError && data === undefined && <NotRead error={error} retry={() => { void refetch() }} retrying={isFetching} />}
      {data !== undefined && (
        <Workspace runId={runId} agentInPath={read?.place.agent ?? null} openReport={reportAsked(location.search)}
          overview={data} live={live} readAt={dataUpdatedAt}
          refresh={{ failed: refreshFailed, retry: () => { void refetch() } }} />
      )}
    </div>
  )
}
