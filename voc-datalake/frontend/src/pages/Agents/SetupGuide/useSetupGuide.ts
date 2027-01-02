/**
 * @fileoverview The setup guide's reads and its one write (7.50.00). It reads only routes that already serve the
 * deployment (the agents list, the repository connections, the GitHub Apps, each found automation's readiness, and
 * since 7.50.02 the scope's GitHub Issues source as its connections drive it, `GET /agents/engineering/issues-source`
 * in the page's scope (8.00.00: inside a workspace its `X-Workspace-Id`, that workspace's own source), and since the KB-1 P3 each connection's knowledge and tenets overviews, which say
 * whether Understand and Tenets are done) and its own progress
 * (`GET /agents/engineering/setup`), and writes only that progress (`PUT`): a step skipped or taken back, the guide
 * finished, the first visit's choice. An automation's readiness is asked of what the guide knows it would run on
 * (setupGuideRules.ts `guideSubject`: the deployment's only connection while it has none), once the connections are
 * read. Every rule on what it read is setupGuideRules.ts's.
 *
 * @module pages/Agents/SetupGuide/useSetupGuide
 */
import { useMutation, useQueries, useQuery, useQueryClient } from '@tanstack/react-query'
import { engineeringConnectionsApi, engineeringConnectionsKeys } from '../../../api/engineeringConnectionsApi'
import { engineeringKnowledgeApi, engineeringKnowledgeKeys } from '../../../api/engineeringKnowledgeApi'
import { engineeringSetupApi, engineeringSetupKeys } from '../../../api/engineeringSetupApi'
import { githubAppsApi, githubAppsKeys } from '../../../api/githubAppsApi'
import { issuesSourceApi, issuesSourceKeys } from '../../../api/issuesSourceApi'
import { apiErrorStatus } from '../../../api/apiErrorStatus'
import { useConfigStore } from '../../../store/configStore'
import { useAgentList } from '../useAgents'
import { useReadiness } from '../useReadiness'
import { MAX_REVIEW_READS, findAutomations, guideSubject, offersIntro, reviewOutcome, stepStatuses } from './setupGuideRules'
import type { Agent } from '../../../api/agentsApi'
import type { ConnectionList, EngineeringConnection } from '../../../api/engineeringConnectionsApi'
import type { ReadinessCheck } from '../../../api/engineeringReadinessApi'
import type { SetupChange, SetupProgress } from '../../../api/engineeringSetupApi'
import type { GitHubAppList } from '../../../api/githubAppsApi'
import type { IssuesSourceView } from '../../../api/issuesSourceApi'
import type { Automations, GuideFacts, StepStatuses } from './setupGuideRules'

/** The guide's progress (what a person chose), read while `enabled`. */
function useSetupProgress(enabled: boolean) {
  const configured = useConfigStore((s) => s.config.apiEndpoint) !== ''
  return useQuery({ queryKey: engineeringSetupKeys.progress(), queryFn: engineeringSetupApi.get, enabled: enabled && configured })
}

/** Save a change of the progress from the revision read; a 409 (another administrator saved meanwhile) reads it again. */
export function useSaveProgress() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (change: SetupChange) => engineeringSetupApi.save(change),
    onSuccess: (saved: SetupProgress) => { queryClient.setQueryData(engineeringSetupKeys.progress(), saved) },
    onError: (error) => {
      if (apiErrorStatus(error) === 409) void queryClient.invalidateQueries({ queryKey: engineeringSetupKeys.progress() })
    },
  })
}

export interface GuideState {
  readonly facts: GuideFacts | undefined
  readonly automations: Automations
  readonly progress: SetupProgress | undefined
  readonly statuses: StepStatuses | undefined
  readonly loading: boolean
  /** A read failed: the guide says so and offers to read again. */
  readonly failed: boolean
  readonly retry: () => void
}

/**
 * The readiness of one automation found, asked of what the guide knows it would run on (none read for an automation
 * not found, nor before the connections are read: the subject depends on them).
 */
function useAutomationReadiness(agent: Agent | null, connections: readonly EngineeringConnection[] | undefined,
  enabled: boolean): readonly ReadinessCheck[] | undefined {
  const subject = agent === null || connections === undefined ? { automation: '' } : guideSubject(agent, connections)
  return useReadiness(subject, enabled && agent !== null && connections !== undefined).data
}

/** The scope's GitHub Issues source as its connections drive it (inside a workspace its own); null until known. */
function useIssuesSource(enabled: boolean): IssuesSourceView | null {
  const read = useQuery({ queryKey: issuesSourceKeys.view(), queryFn: issuesSourceApi.get, enabled, retry: false })
  return read.data ?? null
}

/** How long a review answer read is kept before it is read again. */
const REVIEW_STALE_MS = 60_000

/**
 * Whether any connection has an approved pack (Understand) or an accepted tenets version (Tenets), read from each
 * connection's knowledge and tenets overviews (the step bodies' own queries, so the cache is shared). Null until
 * every connection's read has answered, so a pending or failed read never shows a step done; a connection's answer
 * that says yes is enough on its own. At most `MAX_REVIEW_READS` connections are read (the guide's button reads them
 * on every Agents page): past them, a step none of those says done is not known (null), never "not done".
 */
function useReviews(connections: readonly EngineeringConnection[] | undefined, enabled: boolean): GuideFacts['reviews'] {
  const ids = enabled ? (connections ?? []).slice(0, MAX_REVIEW_READS).map((connection) => connection.connection_id) : []
  const packs = useQueries({ queries: ids.map((id) => ({
    queryKey: engineeringKnowledgeKeys.knowledge(id), queryFn: () => engineeringKnowledgeApi.knowledge(id), retry: false,
    staleTime: REVIEW_STALE_MS,
  })) })
  const tenets = useQueries({ queries: ids.map((id) => ({
    queryKey: engineeringKnowledgeKeys.tenets(id), queryFn: () => engineeringKnowledgeApi.tenets(id), retry: false,
    staleTime: REVIEW_STALE_MS,
  })) })
  const understand = packs.some((read) => read.data?.packages.some((pkg) => pkg.approved_version !== null) === true)
  const accepted = tenets.some((read) => read.data !== undefined && read.data.head.accepted_version !== null)
  const known = (reads: readonly { data?: unknown }[]) => reads.every((read) => read.data !== undefined)
  return {
    understand: reviewOutcome(understand, connections?.length, known(packs)),
    tenets: reviewOutcome(accepted, connections?.length, known(tenets)),
  }
}

/** The facts, once the agents, the connections and the Apps are read (the readiness follows as it comes). */
function factsOf(agents: readonly Agent[] | undefined, connections: ConnectionList | undefined, apps: GitHubAppList | undefined,
  rest: Pick<GuideFacts, 'issues' | 'readiness' | 'reviews'>): GuideFacts | undefined {
  if (agents === undefined || connections === undefined || apps === undefined) return undefined
  return { agents, connections: connections.connections, apps: apps.apps.length, ...rest }
}

/** Everything the guide shows, read while `enabled` (an administrator, with the engineering agents on). */
export function useSetupGuide(enabled: boolean): GuideState {
  const agents = useAgentList()
  const connections = useQuery({ queryKey: engineeringConnectionsKeys.list(), queryFn: engineeringConnectionsApi.list, enabled })
  const apps = useQuery({ queryKey: githubAppsKeys.list(), queryFn: githubAppsApi.list, enabled, retry: false })
  const progress = useSetupProgress(enabled)
  const automations = findAutomations(agents.data ?? [])
  const stored = connections.data?.connections
  const readiness = {
    triage: useAutomationReadiness(automations.triage, stored, enabled),
    bug_fixer: useAutomationReadiness(automations.bug_fixer, stored, enabled),
    feature_builder: useAutomationReadiness(automations.feature_builder, stored, enabled),
  }
  // (a read that fails or is refused leaves it unknown: the guide still shows the rest)
  const issues = useIssuesSource(enabled)
  // (KB-1 P3: a review read that fails leaves its step unknown, shown as a review step; the guide still shows the rest)
  const reviews = useReviews(stored, enabled)
  const reads = [agents, connections, apps, progress]
  const facts = factsOf(agents.data, connections.data, apps.data, { issues, readiness, reviews })
  return {
    facts,
    automations,
    progress: progress.data,
    statuses: facts !== undefined && progress.data !== undefined ? stepStatuses(facts, progress.data) : undefined,
    loading: reads.some((read) => read.isLoading),
    failed: reads.some((read) => read.isError),
    retry: () => { reads.filter((read) => read.isError).forEach((read) => { void read.refetch() }) },
  }
}

/**
 * Whether the first-run prompt is offered (no choice made yet, and nothing set up), once its reads answered: the
 * Engineering group shows it in place of its blocker banner.
 */
export function useOffersSetupPrompt(agents: readonly Agent[] | undefined): SetupProgress | null {
  const progress = useSetupProgress(true)
  const connections = useQuery({ queryKey: engineeringConnectionsKeys.list(), queryFn: engineeringConnectionsApi.list })
  if (agents === undefined || progress.data === undefined || connections.data === undefined) return null
  return offersIntro(progress.data, { agents, connections: connections.data.connections }) ? progress.data : null
}
