/**
 * @fileoverview The setup guide's rules (7.50.00, docs/autonomous-agents.md "Setup guide"): what the deployment has set
 * up, read from the answers of the routes that already serve it (the agents, the repository connections, the GitHub
 * Apps, each automation's readiness, the deployment's GitHub Issues source as its connections drive it: 7.50.02,
 * api/issuesSourceApi.ts), and what a person chose (api/engineeringSetupApi.ts: a step skipped for now, the
 * guide finished, the first visit's choice). Pure, so every rule is tested on its own (setupGuideRules.test.ts).
 *
 * The order is the owner's recommendation (understand → tenets → triage → bug → feature, after the prerequisites):
 * each step builds on what the one before leaves (a repository the agents understand, tenets they judge by, issues
 * triaged before they are fixed or built). It is never a lock: any step can be skipped for now, and a step skipped
 * says what skipping costs. What gates Enable is the readiness a run truly needs (the server's readiness checks, item
 * B of 7.50.00), never this order.
 *
 * @module pages/Agents/SetupGuide/setupGuideRules
 */
import { isCiAttested } from '../../../api/engineeringConnectionsApi'
import { SETUP_STEP_IDS } from '../../../api/engineeringSetupApi'
import { usableConnections } from '../engineeringAgentRules'
import type { Agent } from '../../../api/agentsApi'
import type { EngineeringConnection } from '../../../api/engineeringConnectionsApi'
import type { ConnectionIssues, IssuesSourceView } from '../../../api/issuesSourceApi'
import type { ReadinessCheck, ReadinessSubject } from '../../../api/engineeringReadinessApi'
import type { SetupProgress, SetupStepId } from '../../../api/engineeringSetupApi'

/** The guide's steps, in the order it recommends them. */
export const GUIDE_STEPS: readonly SetupStepId[] = SETUP_STEP_IDS

/**
 * The review steps (Understand the repository, Tenets): each a draft to review whenever its run has made one. Each is
 * found done once any connection has its pack approved or its tenets accepted (`GuideFacts.reviews`, the KB-1 P3), and
 * shows `review` until then; both count. (Until 7.149.00 they said "Arrives in 7.52", long after both shipped.)
 */
const REVIEW_STEPS: ReadonlySet<SetupStepId> = new Set<SetupStepId>(['understand', 'tenets'])

/** The steps that each set up one of the seeded engineering automations. */
export const AUTOMATION_STEPS = ['triage', 'bug_fixer', 'feature_builder'] as const
export type AutomationStep = (typeof AUTOMATION_STEPS)[number]

export const isAutomationStep = (step: SetupStepId): step is AutomationStep =>
  AUTOMATION_STEPS.some((automation) => automation === step)

/**
 * The seeded automations (lambda/shared/agent_seed.py; the Issue triage seed is 7.50.00's): the automation each agent
 * names as its `seed` (8.00.00, `GET /agents`), and its seeded name. The guide finds each by its seed first, so a
 * renamed one is found too; then by its name (an agent an administrator made by hand under that name); then a Bug
 * fixer or Feature builder by what it works on.
 */
const SEEDS: Readonly<Record<AutomationStep, string>> = {
  triage: 'issue-triage', bug_fixer: 'bug-fixer', feature_builder: 'feature-builder',
}
const SEEDED_NAMES: Readonly<Record<AutomationStep, string>> = {
  triage: 'issue triage', bug_fixer: 'bug fixer', feature_builder: 'feature builder',
}

/**
 * The checks of an automation's readiness that the prerequisites step covers: the repository's connection through
 * the deployment's GitHub App, its CI attestation and branch protection, and the GitHub Issues source with its label.
 */
const PREREQUISITE_CHECKS: ReadonlySet<string> = new Set([
  'connection', 'app_installation', 'write_token', 'fork', 'upstream_pr', 'ci_attestation', 'ci_protection',
  'issues_source', 'issue_label',
])

export type Automations = Readonly<Record<AutomationStep, Agent | null>>

/** What the guide read of the deployment. */
export interface GuideFacts {
  readonly agents: readonly Agent[]
  readonly connections: readonly EngineeringConnection[]
  /** How many GitHub Apps the deployment has made (Agents → Connections → Connect GitHub). */
  readonly apps: number
  /**
   * The deployment's GitHub Issues source as its connections drive it (7.50.02: its issues and labels follow a
   * connection, read automatically); null while it is not known (not read yet, refused, or unreadable).
   */
  readonly issues: IssuesSourceView | null
  /** Each automation's readiness checks, once read (an automation not found, or not read yet, has none). */
  readonly readiness: Readonly<Partial<Record<AutomationStep, readonly ReadinessCheck[]>>>
  /**
   * The review steps' outcomes (the KB-1 P3): `understand` whether any connection has an approved knowledge pack,
   * `tenets` whether any has an accepted tenets version; null (or absent) until read, which never reads as done.
   */
  readonly reviews?: Readonly<{ understand: boolean | null; tenets: boolean | null }>
}

/** The most connections whose reviews the guide reads (its button reads them on every Agents page). */
export const MAX_REVIEW_READS = 10

/**
 * A review step's outcome (`GuideFacts.reviews`) from the reads of the first `MAX_REVIEW_READS` connections: true once
 * one says so (`found`); false once every connection was read (`connections`, its count; undefined until known) and
 * every read answered (`answered`); else null, not known: a pending or failed read, or connections past the cap.
 */
export function reviewOutcome(found: boolean, connections: number | undefined, answered: boolean): boolean | null {
  if (found) return true
  return connections !== undefined && connections <= MAX_REVIEW_READS && answered ? false : null
}

/** Where a step stands: done (found set up, or the guide finished), skipped for now, to do, or a review step. */
export type StepStatus = 'done' | 'skipped' | 'todo' | 'review'

const nameOf = (agent: Agent): string => agent.name.trim().toLowerCase()

/** The automation `step` sets up among `pool`: the agent seeded as it, else one of its seeded name, else null. */
function seededAs(pool: readonly Agent[], step: AutomationStep): Agent | null {
  return pool.find((agent) => agent.seed === SEEDS[step])
    ?? pool.find((agent) => nameOf(agent) === SEEDED_NAMES[step]) ?? null
}

/** The seeded engineering automations among `agents` (active engineering agents only), each or null; never one agent
 *  for two steps. */
export function findAutomations(agents: readonly Agent[]): Automations {
  const engineering = agents.filter((agent) => agent.engineering !== null && agent.status === 'active')
  const triage = seededAs(engineering, 'triage')
  const afterTriage = engineering.filter((agent) => agent !== triage)
  const working = (pool: readonly Agent[], type: 'bug' | 'feature_request') =>
    pool.find((agent) => agent.engineering?.feedback_type === type) ?? null
  const bugFixer = seededAs(afterTriage, 'bug_fixer') ?? working(afterTriage, 'bug')
  const afterBugFixer = afterTriage.filter((agent) => agent !== bugFixer)
  return {
    triage,
    bug_fixer: bugFixer,
    feature_builder: seededAs(afterBugFixer, 'feature_builder') ?? working(afterBugFixer, 'feature_request'),
  }
}

/** A GitHub connection made through a GitHub App (the 7.45 two clicks, or an App's ids pasted). */
export const throughApp = (connection: EngineeringConnection): boolean =>
  connection.host === 'github' && (connection.credential.kind === 'app' || connection.credential.kind === 'app_reference')

/**
 * What the guide asks an automation's readiness of (7.50.01): the automation as stored once it names a connection,
 * else, while the deployment has one connection it could use, the automation as if set up on it (the readiness
 * preview), so its App installation, CI attestation and Issues source are answered for that connection; else as
 * stored (its checks then say it has no connection).
 */
export function guideSubject(agent: Agent, connections: readonly EngineeringConnection[]): ReadinessSubject {
  const usable = usableConnections(agent, connections)
  const only = (agent.engineering?.connection ?? null) === null && usable.length === 1 ? usable[0] : undefined
  return only === undefined ? { automation: agent.agent_id } : { automation: agent.agent_id, connection: only.connection_id }
}

/** The checks of one readiness that the prerequisites step covers (PREREQUISITE_CHECKS), in their order. */
export const prerequisiteChecksOf = (checks: readonly ReadinessCheck[]): ReadinessCheck[] =>
  checks.filter((check) => PREREQUISITE_CHECKS.has(check.id))

const STATUS_RANK: Readonly<Record<ReadinessCheck['status'], number>> = { fail: 3, unknown: 2, warn: 1, pass: 0 }

/**
 * The prerequisite checks of every readiness read so far, one per check id: the worst answer any automation got (a
 * fail over an unknown over a warning over a pass), the first one read among equals.
 */
export function prerequisiteChecks(facts: Pick<GuideFacts, 'readiness'>): ReadinessCheck[] {
  const worst = new Map<string, ReadinessCheck>()
  for (const check of prerequisiteChecksOf(AUTOMATION_STEPS.flatMap((step) => facts.readiness[step] ?? []))) {
    const kept = worst.get(check.id)
    if (kept === undefined || STATUS_RANK[check.status] > STATUS_RANK[kept.status]) worst.set(check.id, check)
  }
  return [...worst.values()]
}

/** The deployment's GitHub connections made through a GitHub App whose CI is attested (the deployment's fact). */
export const attestedConnections = (facts: Pick<GuideFacts, 'connections'>): EngineeringConnection[] =>
  facts.connections.filter((connection) => throughApp(connection) && isCiAttested(connection))

/** Where an automatic tick stands: done, not yet, or not known (its read did not answer). */
export type AutoTick = 'met' | 'notMet' | 'unknown'

/** The connections whose issues the deployment's GitHub Issues source reads now. */
export const readingConnections = (issues: IssuesSourceView): ConnectionIssues[] =>
  issues.connections.filter((connection) => connection.reading)

/** "Issues: read automatically from N repositories": done once the source reads a connected repository. */
export function issuesTick(issues: IssuesSourceView | null): AutoTick {
  if (issues === null) return 'unknown'
  return readingConnections(issues).length > 0 ? 'met' : 'notMet'
}

/**
 * "Label voc-agent: created": done once every repository the source reads has the label (created by the automation,
 * or already there); not yet while one could not be made, or nothing is read; not known while a label is not said.
 */
export function labelTick(issues: IssuesSourceView | null): AutoTick {
  if (issues === null) return 'unknown'
  const reading = readingConnections(issues)
  if (reading.length === 0 || reading.some((connection) => connection.label === 'failed')) return 'notMet'
  return reading.every((connection) => connection.label === 'created' || connection.label === 'present') ? 'met' : 'unknown'
}

/** Whether the source is known to read nothing of the deployment's (deployed here, and no connection read). */
const knownUnread = (issues: IssuesSourceView | null): boolean => issues !== null && issues.deployed && issuesTick(issues) === 'notMet'

/**
 * The prerequisites are met once GitHub is connected through an App, a connection's CI is attested, the deployment's
 * GitHub Issues source is not known to read none of the connected repositories, and no prerequisite check of a
 * readiness read fails (a check the server cannot make here, `unknown`, such as the host's branch rules, does not hold
 * them).
 */
export function prerequisitesMet(facts: GuideFacts): boolean {
  const connected = facts.apps > 0 && facts.connections.some(throughApp)
  const attested = attestedConnections(facts).length > 0
  return connected && attested && !knownUnread(facts.issues)
    && prerequisiteChecks(facts).every((check) => check.status !== 'fail')
}

/** An automation is set up once it is enabled (Enable needs its set-up and the readiness a run needs). */
const automationDone = (agent: Agent | null): boolean => agent?.enabled === true

function detected(step: SetupStepId, facts: GuideFacts): boolean {
  if (step === 'prerequisites') return prerequisitesMet(facts)
  if (step === 'understand' || step === 'tenets') return facts.reviews?.[step] === true
  return isAutomationStep(step) && automationDone(findAutomations(facts.agents)[step])
}

/**
 * A step's status: done when the deployment has it set up (whatever was chosen: a step skipped and then done is done),
 * else as chosen (skipped; the last step done once the guide is finished), else to do, or a review step for the
 * review steps.
 */
export function stepStatus(step: SetupStepId, facts: GuideFacts, progress: Pick<SetupProgress, 'steps'>): StepStatus {
  if (detected(step, facts)) return 'done'
  const chosen = progress.steps[step]
  if (chosen === 'skipped') return 'skipped'
  if (step === 'ready' && chosen === 'done') return 'done'
  return REVIEW_STEPS.has(step) ? 'review' : 'todo'
}

export type StepStatuses = Readonly<Record<SetupStepId, StepStatus>>

export function stepStatuses(facts: GuideFacts, progress: Pick<SetupProgress, 'steps'>): StepStatuses {
  return {
    prerequisites: stepStatus('prerequisites', facts, progress),
    understand: stepStatus('understand', facts, progress),
    tenets: stepStatus('tenets', facts, progress),
    triage: stepStatus('triage', facts, progress),
    bug_fixer: stepStatus('bug_fixer', facts, progress),
    feature_builder: stepStatus('feature_builder', facts, progress),
    ready: stepStatus('ready', facts, progress),
  }
}

/** The step the guide recommends next: the first, in order, neither done nor skipped (the last one once all are). */
export function recommendedGuideStep(statuses: StepStatuses): SetupStepId {
  return GUIDE_STEPS.find((step) => statuses[step] === 'todo' || statuses[step] === 'review') ?? 'ready'
}

/** The first step after `step`, in order, still open (to do, or a review step); the last one when none is. */
export function nextOpenStep(step: SetupStepId, statuses: StepStatuses): SetupStepId {
  return GUIDE_STEPS.slice(GUIDE_STEPS.indexOf(step) + 1)
    .find((next) => statuses[next] === 'todo' || statuses[next] === 'review') ?? 'ready'
}

/** The steps before `step`, in order, that are not done: what the recommended order would have had first. */
export function notDoneBefore(step: SetupStepId, statuses: StepStatuses): SetupStepId[] {
  return GUIDE_STEPS.slice(0, GUIDE_STEPS.indexOf(step)).filter((before) => statuses[before] !== 'done')
}

/** Whether a step can be skipped for now: any step not done (the last one is finished, never skipped). */
export const canSkip = (step: SetupStepId, status: StepStatus): boolean =>
  step !== 'ready' && (status === 'todo' || status === 'review')

/** Nothing is set up yet: no GitHub connection and no engineering automation enabled. */
export function nothingSetUp(facts: Pick<GuideFacts, 'agents' | 'connections'>): boolean {
  const enabled = facts.agents.some((agent) => agent.engineering !== null && agent.status === 'active' && agent.enabled)
  return !enabled && !facts.connections.some((connection) => connection.host === 'github')
}

/** The Agents list offers "Help me set up" or "Skip" on a first visit: no choice made yet, and nothing set up. */
export function offersIntro(progress: Pick<SetupProgress, 'intro'>, facts: Pick<GuideFacts, 'agents' | 'connections'>): boolean {
  return progress.intro === 'unseen' && nothingSetUp(facts)
}

/** The automation "Run on an issue now" starts: the Issue triage automation when enabled, else the Bug fixer. */
export function issueRunner(automations: Automations): Agent | null {
  return [automations.triage, automations.bug_fixer].find((agent) => agent?.enabled === true) ?? null
}

/** How many steps are done, out of every step but the last (the review steps too, since they can be found done). */
export function progressCount(statuses: StepStatuses): { done: number; total: number } {
  const counted = GUIDE_STEPS.filter((step) => step !== 'ready')
  return { done: counted.filter((step) => statuses[step] === 'done').length, total: counted.length }
}
