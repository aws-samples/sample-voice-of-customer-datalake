/**
 * @fileoverview What every morning-brief hook needs: the caller (their `sub` keys the
 * self-scoped cache entries), the current workspace (its id keys them too: a person has one
 * brief per workspace, docs/briefing.md), whether an API is configured, the query client, and the
 * app's language (the brief follows it unless the reader chose one; docs/briefing.md).
 * @module pages/Home/brief/useBriefScope
 */
import { useQueryClient } from '@tanstack/react-query'
import type { QueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { useAuthStore } from '../../../store/authStore'
import { useConfigStore } from '../../../store/configStore'
import { useCurrentWorkspace } from '../../../workspace/currentWorkspace'

export interface BriefScope {
  sub: string
  /** The current workspace's id, `''` outside one (the deployment's brief). */
  workspaceId: string
  enabled: boolean
  queryClient: QueryClient
  appLanguage: string
}

export function useBriefScope(): BriefScope {
  const { i18n } = useTranslation()
  const sub = useAuthStore().user?.sub ?? ''
  const workspaceId = useCurrentWorkspace()?.id ?? ''
  const enabled = useConfigStore((s) => s.config.apiEndpoint) !== ''
  return { sub, workspaceId, enabled, queryClient: useQueryClient(), appLanguage: i18n.language }
}
