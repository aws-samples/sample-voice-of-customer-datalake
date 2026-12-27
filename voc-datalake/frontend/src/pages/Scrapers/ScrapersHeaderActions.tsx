/**
 * @fileoverview The Data sources page's header actions: New source, and beside it Refresh, or (for a person who may
 * import) a "More" menu holding Import a file (a link to the import wizard, so it opens in a new tab too) and Refresh,
 * so the row keeps two buttons (docs/kiro-design-system.md rule 10).
 *
 * New source is open to everyone, unlike the empty-state button: it is the entrance to the app-source tiles too, and
 * those stay usable for a non-admin (reading an app's configs is not gated); the admin-only tiles inside the selector
 * are disabled with their reason. The import wizard (7.67.00) is admin-only, like every import route (in a workspace,
 * its admins).
 *
 * @module pages/Scrapers/ScrapersHeaderActions
 */
import { useTranslation } from 'react-i18next'
import { ChevronDown, FileUp, Plus, RefreshCw } from 'lucide-react'
import { RowActionsMenu } from '../../components/RowActionsMenu/RowActionsMenu'
import { useCanImport } from './ImportWizard/useCanImport'

export default function ScrapersHeaderActions({ onRefresh, onShowTemplates }: Readonly<{
  onRefresh: () => void
  onShowTemplates: () => void
}>) {
  const { t } = useTranslation('scrapers')
  const canImport = useCanImport()
  return (
    <div className="flex gap-2">
      {canImport ? (
        <RowActionsMenu label={t('common:actions.more')} className="btn btn-secondary justify-center flex-1 sm:flex-none"
          face={<>{t('common:actions.moreFace')}<ChevronDown size={16} aria-hidden="true" /></>}
          entries={[
            { kind: 'link', id: 'import', label: t('importWizard.open'), icon: FileUp, to: '/scrapers/import' },
            { kind: 'action', id: 'refresh', label: t('refresh'), icon: RefreshCw, onSelect: onRefresh },
          ]} />
      ) : (
        <button type="button" onClick={onRefresh} className="btn btn-secondary justify-center flex-1 sm:flex-none">
          <RefreshCw size={16} aria-hidden="true" /> {t('refresh')}
        </button>
      )}
      <button type="button" onClick={onShowTemplates} className="btn btn-primary justify-center flex-1 sm:flex-none">
        <Plus size={16} aria-hidden="true" /> {t('newSource')}
      </button>
    </div>
  )
}
