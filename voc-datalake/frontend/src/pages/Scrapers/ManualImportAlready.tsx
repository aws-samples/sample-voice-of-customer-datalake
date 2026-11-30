/**
 * @fileoverview A paste confirmed once already (7.184.00, pasteImportedAlready.ts): the dialog says so as information,
 * never as a failure: how many reviews that import queued and when, and that pasting the reviews again imports a new
 * copy.
 *
 * @module pages/Scrapers/ManualImportAlready
 */
import { Info } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { formatDateTime } from '../../utils/dateUtils'
import type { AlreadyImported } from './pasteImportedAlready'

export default function AlreadyImportedNotice({ already }: Readonly<{ already: AlreadyImported }>) {
  const { t, i18n } = useTranslation('scrapers')
  const when = already.at === null ? null : formatDateTime(already.at, i18n.language, '')
  return (
    <p role="status" className="p-3 rounded-lg border border-info/30 bg-info-subtle text-sm text-text flex items-start gap-2">
      <Info size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
      <span>
        {already.imported === null || when === null
          ? t('manualImport.alreadyImported')
          : t('manualImport.alreadyImportedCount', { count: already.imported, when })}
        {' '}{t('manualImport.importAgain')}
      </span>
    </p>
  )
}
