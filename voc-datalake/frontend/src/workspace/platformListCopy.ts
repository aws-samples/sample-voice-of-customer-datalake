/**
 * @fileoverview The words of a list of the deployment's workspaces read a page at a time
 * (components/CursorPagesList): the platform console's (pages/Settings/PlatformWorkspacesSection.tsx) and the gate's
 * choice for a platform admin in none of them (WorkspaceChoice.tsx, 3h-S12a-2b), so both say the same.
 *
 * @module workspace/platformListCopy
 */
import { useTranslation } from 'react-i18next'

export function usePlatformListCopy() {
  const { t } = useTranslation()
  return {
    loading: t('workspaces.platform.loading'), loadFailed: t('workspaces.platform.loadFailed'),
    more: t('workspaces.platform.more'), moreFailed: t('workspaces.moreFailed'), refreshFailed: t('workspaces.refreshFailed'),
  }
}
