/**
 * @fileoverview The rules of a run's start, as the server checks them (`lambda/api/agents_handler.py`
 * `_start_body`; held to it by this module's lockstep test): a connection's short id, a full commit id of 40
 * hexadecimal characters, a language with an agent image, a goal on one line of at most {@link MAX_RUN_GOAL}
 * characters, and, optionally, the number of the issue the run starts from. (8.00.00) A flow that reviews a pull
 * request (its inputs take a `pull_request_ref`, or it is the PR review flow saved before 8.00.00:
 * {@link reviewsPullRequest}) names the pull request's number in place of the commit, and no issue: the server reads
 * it open through the broker and runs on its head. The form says what is wrong before anything is sent; the server
 * checks again.
 *
 * @module pages/Agents/startRunRules
 */
import { z } from 'zod'
import { ApiError, AuthError, ConfigError, serverReason } from '../../lib/errors'
import type { StartRunRequest } from '../../api/engineeringRunsApi'
import { definitionInputs } from '../../api/workflowsApi'
import type { WorkflowDefinition } from '../../api/workflowsApi'

/** The languages with an agent image (templates/orchestration/images/, `runtime/egress.py` REGISTRY_HOSTS). */
export const RUN_LANGUAGES = ['java', 'node', 'python', 'rust'] as const
export type RunLanguage = (typeof RUN_LANGUAGES)[number]
/** The longest goal (shared/engineering_agent_runs.py MAX_RUN_GOAL): longer is refused, never cut. */
export const MAX_RUN_GOAL = 500
/** A connection id's longest (runtime/interface.py MAX_ID_LENGTH). */
export const MAX_CONNECTION_ID = 63
const CONNECTION = new RegExp(`^[A-Za-z0-9-]{1,${String(MAX_CONNECTION_ID)}}$`)
const COMMIT = /^[0-9a-f]{40}$/
/** The largest issue number the server takes (`lambda/engineering/run_links.py` MAX_NUMBER). */
export const MAX_ISSUE_NUMBER = 2_147_483_647
const WHOLE = /^[1-9]\d{0,9}$/

export interface StartRunForm {
  connection: string
  commit: string
  language: RunLanguage
  goal: string
  /** The issue the run starts from, as typed ('' or left out for none). */
  issue?: string
  /** (8.00.00) The pull request a review run reviews, as typed (a review flow's alone). */
  pullRequest?: string
}

/** What is wrong with a field, as its message key under `startRun.invalid`. */
type StartRunIssue = 'connection' | 'commit' | 'goalEmpty' | 'goalLong' | 'issue' | 'pullRequest'
export type StartRunIssues = Partial<Record<'connection' | 'commit' | 'goal' | 'issue' | 'pullRequest', StartRunIssue>>

/** (8.00.00) The input type of a flow that reviews a pull request (engineering_agent_runs.py PULL_REQUEST_INPUT). */
export const PULL_REQUEST_INPUT = 'pull_request_ref'
/** (8.00.00) The PR review flow's compatibility rule (`lambda/shared/review_flows.py` PR_PAGES_REVIEW): its map
 * source before 8.00.00 and the one role whose steps after it make a flow the PR review flow. */
const PR_PAGES = 'pr_pages'
const REVIEW_ROLE = 'pr-reviewer'
/** The steps a map's shards stop at: its reduce, or an end of the flow (review_flows.py `_REGION_ENDS`). */
const REGION_ENDS: ReadonlySet<string> = new Set(['reduce', 'end', 'stop_at_pr'])

/** What {@link reviewsPullRequest} reads of a flow: its inputs, its steps' kinds and settings, and its arrows. */
interface ReviewFlowShape {
  inputs?: NonNullable<WorkflowDefinition['inputs']>
  nodes?: readonly { id: string; type: string; data: { params?: Record<string, unknown> } }[]
  edges?: readonly { source: string; target: string }[]
}

/** Whether every step between map `mapId` and its reduce is a PR reviewer's agent step, and there is one. */
function reviewersOnly(mapId: string, definition: ReviewFlowShape): boolean {
  const nodeOf = (id: string) => definition.nodes?.find((node) => node.id === id)
  const after = (id: string) => (definition.edges ?? []).filter((edge) => edge.source === id).map((edge) => edge.target)
  const seen = new Set<string>()
  const queue = after(mapId)
  for (const step of queue) {   // (the steps pushed below are visited too: a breadth-first walk)
    const node = nodeOf(step)
    if (seen.has(step) || node === undefined || REGION_ENDS.has(node.type)) continue
    seen.add(step)
    if (node.type !== 'agent' || node.data.params?.role !== REVIEW_ROLE) return false
    queue.push(...after(step))
  }
  return seen.size > 0
}

/**
 * Whether a flow reviews a pull request, as the server reads it (`engineering_agent_runs.py` `reviews_pull_request`,
 * held to the same answers by `src/test/reviewFlows.json`): its definition declares a pull request input, or (the
 * rule `pr_pages_review`) it holds the PR review flow's map from before 8.00.00, a map by `pr_pages` with only PR
 * reviewer steps up to its reduce (a copy saved before 7.52.00 declares no input). None: a commit's run.
 */
export function reviewsPullRequest(definition: ReviewFlowShape | null): boolean {
  if (definition === null) return false
  if (definitionInputs(definition).some((input) => input.type === PULL_REQUEST_INPUT)) return true
  return (definition.nodes ?? []).some((node) => node.type === 'map' && node.data.params?.shard_by === PR_PAGES
    && reviewersOnly(node.id, definition))
}

/** A typed issue or pull request number: a whole number from 1 to {@link MAX_ISSUE_NUMBER}, as the server takes it. */
const NumberSchema = z.string().trim().regex(WHOLE).transform(Number).pipe(z.number().max(MAX_ISSUE_NUMBER))

/** An issue's or a pull request's number as typed (trimmed), null when it is not one ({@link NumberSchema}). */
function typedNumber(text = ''): number | null {
  const parsed = NumberSchema.safeParse(text)
  return parsed.success ? parsed.data : null
}


/** An engineering agent's Run now issue as typed (7.47.00): null for none, undefined for one off the rule. */
export function typedIssue(text: string): number | null | undefined {
  if (text.trim() === '') return null
  return typedNumber(text) ?? undefined
}

/** The goal as it is sent: on one line, its spaces collapsed. */
const oneLine = (text: string): string => text.split(/\s+/).filter(Boolean).join(' ')

/** A text's length as the server counts it (Python's `len`: code points, a surrogate pair counted once). */
const codePoints = (text: string): number => text.replace(/[\uD800-\uDBFF][\uDC00-\uDFFF]/g, '_').length

/**
 * What is wrong with the form, field by field (empty when it can be sent); (8.00.00) for a flow that `reviews` a pull
 * request, its number in place of the commit, and no issue.
 */
export function startRunIssues(form: StartRunForm, reviews = false): StartRunIssues {
  const issues: StartRunIssues = {}
  if (!CONNECTION.test(form.connection.trim())) issues.connection = 'connection'
  if (reviews && typedNumber(form.pullRequest) === null) issues.pullRequest = 'pullRequest'
  if (!reviews && !COMMIT.test(form.commit.trim().toLowerCase())) issues.commit = 'commit'
  const goal = goalIssue(form.goal)
  if (goal !== undefined) issues.goal = goal
  if (!reviews && typedIssue(form.issue ?? '') === undefined) issues.issue = 'issue'
  return issues
}

/** What is wrong with the goal as it is sent: none, too long, or nothing. */
function goalIssue(text: string): 'goalEmpty' | 'goalLong' | undefined {
  const goal = oneLine(text)
  if (goal === '') return 'goalEmpty'
  return codePoints(goal) > MAX_RUN_GOAL ? 'goalLong' : undefined
}

/** A run id as the server mints it (a ULID), where its 503 names the run: "run <id> may have been started …". */
const NAMED_RUN = /\brun ([0-9A-HJKMNP-TV-Z]{26})\b/

/** What a failed start may have done: written a run it names (open it), or something nobody can tell (check). */
export type StartOutcome = { kind: 'named'; runId: string } | { kind: 'unknown' }

/**
 * What a failed start leaves, once the request was sent: never "start it again" unless the server said nothing was
 * written.
 * - A run the answer names (`run_id` in its body, else "run <id>" in a 503's message): it was written, or may have been.
 * - A 504, a 5xx with no reason of the server's own (a gateway's page, not JSON), a network failure, or an answer that
 *   is not one (not JSON, or no run in it): it may have started, and nobody can tell which run.
 * - Null: the server's own answer, which says what to do (a refusal, a bad field, "start it again"); or a sign-in that
 *   ended (nothing was started).
 */
export function startOutcomeOf(error: unknown): StartOutcome | null {
  if (error instanceof AuthError || error instanceof ConfigError) return null
  if (!(error instanceof ApiError)) return { kind: 'unknown' }   // (a network failure, an answer that is not one)
  const named = error.runId ?? (error.status === 503 ? NAMED_RUN.exec(error.message)?.[1] : undefined)
  if (named !== undefined) return { kind: 'named', runId: named }
  if (error.status === 504 || (error.status >= 500 && serverReason(error) === null)) return { kind: 'unknown' }
  return null
}

/** The request for a form with no issues: trimmed, the commit in lower case, the goal on one line, the issue's
 * number only when one was given, and (7.58.00) the run's model only when one was chosen (modelChoice.ts
 * `modelChoiceOf`: null for each role's own); (8.00.00) for a flow that `reviews` a pull request, its number in place
 * of the commit, and no issue. */
export function startRunRequest(workflowId: string, form: StartRunForm, model: string | null = null,
  reviews = false): StartRunRequest {
  const issue = reviews ? null : typedNumber(form.issue)
  const pullRequest = reviews ? typedNumber(form.pullRequest) : null
  return {
    workflow_id: workflowId, connection: form.connection.trim(),
    ...(pullRequest === null ? { commit: form.commit.trim().toLowerCase() } : { pull_request: pullRequest }),
    language: form.language, goal: oneLine(form.goal), ...(issue === null ? {} : { issue }),
    ...(model === null || model === '' ? {} : { model }),
  }
}

/**
 * (7.63.00) What the start said beside the run (`warnings`: a fine-grained token's expiry within 3 days), handed to the
 * run workspace it opens in the address's state (`startedState`), which shows it once (`startWarningsOf`).
 */
const StartedStateSchema = z.object({ startWarnings: z.array(z.string().min(1)).min(1) })

/** The run workspace's address state after a start that said `warnings`; undefined when it said none. */
export function startedState(warnings: readonly string[]): { startWarnings: readonly string[] } | undefined {
  return warnings.length > 0 ? { startWarnings: warnings } : undefined
}

/** The warnings a start handed to the address's state (`startedState`), [] for none or a state off its shape. */
export function startWarningsOf(state: unknown): readonly string[] {
  const parsed = StartedStateSchema.safeParse(state)
  return parsed.success ? parsed.data.startWarnings : []
}
