/**
 * @fileoverview "Needs attention" (7.54.00's home, 7.59.00 inside the tabs): what an administrator should look at,
 * from the reads the sections make anyway (same query keys), each only where its route lets this viewer:
 *
 * - the sources a breaker paused (`GET /sources/status`) → Sources → Source settings;
 * - the enabled people with no way of working saved (`GET /users`) → Privacy & access → Users, only on a deployment
 *   that runs the engineering agents (`isEngineeringAvailable`, the deployment's own feature, whether or not the
 *   Agents menu is shown: their runs can be asked for over MCP too). A way of working that is not set changes only the
 *   engineering agents' dial (they push nothing for that person; documents, the assistant and plans work AI-driven
 *   either way, lambda/shared/ai_mode.py), so elsewhere it would ask for something that changes nothing;
 * - the AI models this account cannot call (`GET /settings/model/capacity`) → AI models;
 * - (7.60.00) the fine-grained tokens to replace, expiring within 14 days, expired, not set or of an unknown expiry
 *   (`GET /agents/engineering/connections`, while the Engineering agents tab is shown) → Agents → Connections, which
 *   lists them (7.66.00). No tab lists them, so they badge no tab (7.71.00): General's strip alone says so;
 * - (8.00.00) the GitLab project access tokens to rotate, within 14 days of their expiry or past it (the same read) →
 *   Agents → Connections, badging no tab either. No email is sent: this strip, the row and readiness say it.
 *
 * Shown twice, compactly: a count badge on each tab concerned (the tab row and the phone's select, Settings.tsx) and,
 * on General (the first tab), one strip that says what and links to it (AdminAttention.tsx).
 *
 * @module pages/Settings/useAdminAttention
 */
import { useTranslation } from 'react-i18next'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../api/client'
import { engineeringConnectionsApi, engineeringConnectionsKeys } from '../../api/engineeringConnectionsApi'
import type { ConnectionList } from '../../api/engineeringConnectionsApi'
import { sourcesStatusKey, usersKey } from '../../api/queryKeys'
import { readStoredAiMode } from '../../api/aiModeApi'
import { isEngineeringAvailable } from '../../runtimeConfig'
import { getEnabledPlugins } from '../../plugins'
import { usePluginCopy } from '../../plugins/pluginCopy'
import { agentsPath } from '../Agents/agentsPaths'
import { gitlabTokensToRotate, tokensToReplace } from '../Agents/connectionStatus'
import { adminPath } from './adminPaths'
import type { AdminTabId, AdminViewer } from './adminTabs'
import { isBlockedAccess, useModelCapacity } from './useModelCapacity'

/** One thing that needs attention: what to say, the action's label and the path where it is done. */
interface AttentionItem {
  readonly key: 'sources' | 'ways' | 'models' | 'tokens' | 'gitlabTokens'
  readonly text: string
  readonly action: string
  readonly to: string
}

export interface AdminAttention {
  readonly items: readonly AttentionItem[]
  /** Per tab, how many things on it need attention (absent: none). */
  readonly countOf: (tab: AdminTabId) => number
}

type EnabledPlugin = ReturnType<typeof getEnabledPlugins>[number]

/** What "Needs attention" counts, from the shared reads (the sections' own query keys). */
interface AttentionFacts {
  readonly paused: readonly EnabledPlugin[]
  readonly waysUnset: number
  readonly modelsBlocked: number
  readonly tokens: number
  /** (8.00.00) GitLab project access tokens within the rotation reminder's 14 days, or expired. */
  readonly gitlabTokens: number
}

/** The sources a circuit breaker paused, in the plugins' order (none until the status is read). */
function pausedSources(status: Awaited<ReturnType<typeof api.getSourcesStatus>> | undefined): EnabledPlugin[] {
  return status === undefined ? [] : getEnabledPlugins().filter((plugin) => status.sources[plugin.id]?.circuit.tripped === true)
}

/** The reads. `isAdmin` gates the admin-only ones (model capacity; the users too, on a deployment that runs the
 *  engineering agents, the one place a way of working not set changes anything), and `agentsShown` the connections'
 *  (the Engineering agents tab's). */
function useAttentionFacts(viewer: Pick<AdminViewer, 'isAdmin' | 'agentsShown'>, ready: boolean): AttentionFacts {
  const admin = ready && viewer.isAdmin
  const agents = admin && viewer.agentsShown
  const ways = admin && isEngineeringAvailable()
  const users = useQuery({ queryKey: usersKey(), queryFn: () => api.getUsers(), enabled: ways })
  const sources = useQuery({ queryKey: sourcesStatusKey(), queryFn: () => api.getSourcesStatus(), enabled: ready })
  const capacity = useModelCapacity(admin)
  const connections = useQuery({ queryKey: engineeringConnectionsKeys.list(), queryFn: engineeringConnectionsApi.list, enabled: agents })
  return {
    paused: pausedSources(sources.data),
    waysUnset: ways ? unsetWays(users.data) : 0,
    modelsBlocked: blockedModels(capacity.data),
    ...(agents ? tokenCounts(connections.data) : { tokens: 0, gitlabTokens: 0 }),
  }
}

/** The enabled people with no way of working saved (none until the users are read). */
function unsetWays(list: Awaited<ReturnType<typeof api.getUsers>> | undefined): number {
  return (list?.users ?? []).filter((user) => user.enabled && !readStoredAiMode(user).saved).length
}

/** The AI models this account cannot call (none until the capacity is read). */
function blockedModels(capacity: Awaited<ReturnType<typeof api.getModelCapacity>> | undefined): number {
  return (capacity?.models ?? []).filter((row) => isBlockedAccess(row.access?.status ?? 'unknown')).length
}

/** The fine-grained tokens to replace and the GitLab tokens to rotate (none until the connections are read). */
function tokenCounts(list: ConnectionList | undefined): Pick<AttentionFacts, 'tokens' | 'gitlabTokens'> {
  const connections = list?.connections ?? []
  return { tokens: tokensToReplace(connections).length, gitlabTokens: gitlabTokensToRotate(connections).length }
}

/** The attention items, in the strip's order, and each tab's count. */
export function useAdminAttention(viewer: Pick<AdminViewer, 'isAdmin' | 'agentsShown'>, apiEndpoint: string): AdminAttention {
  const { t } = useTranslation('settings')
  const copy = usePluginCopy()
  const { paused, waysUnset, modelsBlocked, tokens, gitlabTokens } = useAttentionFacts(viewer, apiEndpoint !== '')
  const list = paused.map((plugin) => copy(plugin).name).join(', ')
  // (`tab`: the tab whose badge counts it; null for one no tab lists)
  const candidates: readonly (AttentionItem & { readonly tab: AdminTabId | null; readonly count: number })[] = [
    { tab: 'sources', count: paused.length, key: 'sources', text: t('attention.sourcesPaused', { count: paused.length, list }),
      action: t('attention.reviewSources'), to: adminPath({ tab: 'sources', section: 'plugins' }) },
    { tab: 'access', count: waysUnset, key: 'ways', text: t('attention.waysUnset', { count: waysUnset }),
      action: t('attention.openUsers'), to: adminPath({ tab: 'access', section: 'users' }) },
    { tab: 'ai', count: modelsBlocked, key: 'models', text: t('attention.modelsBlocked', { count: modelsBlocked }),
      action: t('attention.openModels'), to: adminPath({ tab: 'ai' }) },
    { tab: null, count: tokens, key: 'tokens', text: t('attention.tokensToReplace', { count: tokens }),
      // (7.66.00: where a token is replaced, Agents → Connections; no Administration tab lists them, 7.71.00)
      action: t('attention.openConnections'), to: agentsPath({ view: 'connections' }) },
    // (8.00.00: the rotation reminder of a GitLab project access token, also where it is replaced)
    { tab: null, count: gitlabTokens, key: 'gitlabTokens', text: t('attention.gitlabTokensToRotate', { count: gitlabTokens }),
      action: t('attention.openConnections'), to: agentsPath({ view: 'connections' }) },
  ]
  const shown = candidates.filter((candidate) => candidate.count > 0)
  const counts = new Map(shown.flatMap((candidate) => (candidate.tab === null ? [] : [[candidate.tab, candidate.count] as const])))
  return { items: shown.map(({ tab: _tab, count: _count, ...item }) => item), countOf: (tab) => counts.get(tab) ?? 0 }
}
