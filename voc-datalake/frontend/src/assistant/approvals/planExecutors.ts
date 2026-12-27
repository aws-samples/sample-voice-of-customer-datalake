/**
 * @fileoverview REST executors of the plan-mode client tools: `run_source`, `set_source_enabled`,
 * `build_prototype`, `cancel_plan` and `propose_plan`
 * (docs/assistant-plan-mode.md → "Tools used by plans", deviations 2 and 4).
 *
 * `propose_plan` approves the WHOLE plan: the card has shown every step, and the
 * executor re-checks the plan (shape, limits, graph, packs, admin tools,
 * placeholders) before `POST /agents/plans`, which validates it again, and sends
 * the page context its steps run in (`env`, assistant/approvals/planEnvironment.ts). Its
 * result `{plan_id}` is what the bubble's progress view follows.
 *
 * Summaries go to the model, in English, and name ids so it can refer back.
 *
 * @module assistant/approvals/planExecutors
 */
import { api } from '../../api/client'
import { plansApi } from '../../api/plansApi'
import { projectsApi } from '../../api/projectsApi'
import { runScope } from '../../api/requestKit'
import { RunNotStartedError, startSourceRun } from '../../api/sourceRunsApi'
import { parseRunRecord } from '../../pages/Scrapers/sourceRunStatus'
import { useConfigStore } from '../../store/configStore'
import { packsAllowedFor } from '../plan/packsAllowed'
import { validatePlan } from '@stream/assistant/plan/validate'
import { keysFor, refreshAfterWrite } from './invalidation'
import { planEnvironment } from './planEnvironment'
import { startProjectJob } from './projectJobStart'
import { RelayedFailureError, StaleApprovalError, currentJobEnvironment, shownOf } from './shown'
import type { WriteToolExecutionContext } from '../types'
import type { BuildPrototypeArgs, CancelPlanArgs, ProposePlanArgs, RunSourceArgs, SetSourceEnabledArgs } from './planSchemas'

interface ExecutionResult {
  summary: string
  data?: unknown
}

/** How many plan problems a refusal names (the rest are counted). */
const MAX_REPORTED_PROBLEMS = 5

/** The run row `run_source` reads back is not there: the run may not have been recorded. */
export function runNotFoundMessage(source: string, executionId: string): string {
  return `The ${source} import was asked to start (execution ${executionId}), but its run record was not found, so it may not have been recorded. Check the source's last run on Data sources before running it again.`
}

/** The run started with an unreadable status: started (its row was written first), its progress not seen yet. */
export function runStatusUnreadMessage(source: string, executionId: string): string {
  return `Started the ${source} import (execution ${executionId}), but its run status could not be read yet; check Data sources for its progress.`
}

/**
 * The run's own row read back (`GET /sources/status?run_status&execution_id`, where it was started): `recorded`,
 * `not-found` (never run, or another run's), or `unreadable` (the read failed, answered `unknown`, or answered
 * nothing a run record can be read from). The row is written before the start answers and read strongly consistent,
 * so `not-found` means it was not recorded.
 */
async function runRecord(source: string, executionId: string): Promise<'recorded' | 'not-found' | 'unreadable'> {
  try {
    const raw = await api.getSourceRunStatus(source, { executionId }, runScope(source))
    if (raw.status === 'never_run') return 'not-found'
    const record = parseRunRecord(raw)
    if (record === null || record.status === 'unknown' || record.execution_id === undefined) return 'unreadable'
    return record.execution_id === executionId ? 'recorded' : 'not-found'
  } catch {
    return 'unreadable'
  }
}

/** The run id `POST /sources/{source}/run` answered; an answer naming none is our own sentence, safe to relay. */
async function startedRunId(source: string): Promise<string> {
  try {
    return (await startSourceRun(source)).execution_id
  } catch (error) {
    if (error instanceof RunNotStartedError) throw new RelayedFailureError(error.message)
    throw error
  }
}

/**
 * `POST /sources/{source}/run`, then the run's row read back: "Started" only for a run anyone can find. An answer
 * without a run id, or a row that is not there, is a failure the card shows; a status that cannot be read is said so.
 */
export async function runSource(args: RunSourceArgs, ctx: WriteToolExecutionContext): Promise<ExecutionResult> {
  const executionId = await startedRunId(args.source)
  refreshAfterWrite(ctx, keysFor.sourceRuns())
  const record = await runRecord(args.source, executionId)
  if (record === 'not-found') throw new RelayedFailureError(runNotFoundMessage(args.source, executionId))
  return {
    summary: record === 'recorded'
      ? `Started the ${args.source} import (execution ${executionId}); it runs in the background.`
      : runStatusUnreadMessage(args.source, executionId),
    data: { source: args.source, execution_id: executionId },
  }
}

/** `PUT /sources/{source}/enable|disable`; before the move into default, enabling also closes the deployment's
 *  tripped circuit breaker (server side); after it, it leaves it (`circuit_reset: false`). The status is read again. */
export async function setSourceEnabled(args: SetSourceEnabledArgs, ctx: WriteToolExecutionContext): Promise<ExecutionResult> {
  await (args.enabled ? api.enableSource(args.source) : api.disableSource(args.source))
  refreshAfterWrite(ctx, keysFor.sources())
  return {
    summary: `${args.enabled ? 'Enabled' : 'Disabled'} the ${args.source} schedule; ${args.enabled ? 'scheduled imports run again' : 'no scheduled imports run until it is enabled'}. Nothing already imported changed.`,
    data: { source: args.source, enabled: args.enabled },
  }
}

/** The route's body: every given argument but the path's project id (the names are the route's own). */
function withoutProjectId(args: BuildPrototypeArgs): Partial<BuildPrototypeArgs> {
  return Object.fromEntries(Object.entries(args).filter(([key]) => key !== 'project_id'))
}

export async function buildPrototype(args: BuildPrototypeArgs, ctx: WriteToolExecutionContext): Promise<ExecutionResult> {
  const jobId = await startProjectJob(ctx, args.project_id, (responseLanguage) =>
    projectsApi.buildPrototype(args.project_id, { response_language: responseLanguage, ...withoutProjectId(args) }))
  return {
    summary: `Started prototype build job ${jobId}; it runs in the background and appears in the project's Jobs.`,
    data: { job_id: jobId },
  }
}

export async function cancelPlan(args: CancelPlanArgs, ctx: WriteToolExecutionContext): Promise<ExecutionResult> {
  const plan = await plansApi.cancel(args.plan_id)
  refreshAfterWrite(ctx, keysFor.plans())
  return { summary: `Cancelled plan ${plan.plan_id}; it is now ${plan.status}. A running step finishes first.`, data: { plan_id: plan.plan_id, status: plan.status } }
}

type PlanProblem = { step?: string; field?: string; message: string }

/** `s2 write.args.source: must be …`, or just the message when it names no place. */
function describeProblem(problem: PlanProblem): string {
  const where = [problem.step, problem.field].filter((part) => part !== undefined && part !== '').join(' ')
  return where === '' ? problem.message : `${where}: ${problem.message}`
}

/** One sentence naming the plan's problems (our own validator's text, safe to relay). */
function problemsSentence(errors: readonly PlanProblem[]): string {
  const named = errors.slice(0, MAX_REPORTED_PROBLEMS).map(describeProblem)
  const more = errors.length > MAX_REPORTED_PROBLEMS ? ` (+${errors.length - MAX_REPORTED_PROBLEMS} more)` : ''
  return `The plan was not started because it is invalid: ${named.join('; ')}${more}. Fix the plan and propose it again.`
}

export async function proposePlan(args: ProposePlanArgs, ctx: WriteToolExecutionContext): Promise<ExecutionResult> {
  const isAdmin = ctx.isAdmin === true
  const checked = validatePlan(args, { isAdmin, packsAllowed: packsAllowedFor(isAdmin) })
  if (!checked.ok) throw new StaleApprovalError(problemsSentence(checked.errors))
  // The page's window, language and date basis the card was shown with: every step's write reads them (8.00.00).
  const env = planEnvironment(shownOf(ctx)?.job ?? currentJobEnvironment(), useConfigStore.getState().dateBasis)
  const created = await plansApi.create(checked.plan, ctx.conversationId, env)
  refreshAfterWrite(ctx, keysFor.plans())
  return {
    summary: `The user approved plan ${created.plan_id}; it now runs in the background, step by step, and the plan card shows each step's result as it finishes. Do not repeat its steps.`,
    data: { plan_id: created.plan_id },
  }
}
