/**
 * @fileoverview The import dialogs' one sentence on the personal-data policy their reviews take (7.614.00): the CSV
 * upload's chosen source, or Manual import, the source every JSON upload and paste is imported under
 * (lambda/api/manual_import_handler.py `upload_profile`), named so the admin knows which profile to check.
 *
 * @module pages/Scrapers/ImportPolicyNote
 */
import { useTranslation } from 'react-i18next'
import { MANUAL_IMPORT_SOURCE } from '../../api/sourceProfilesApi'
import { useDisplayLabels } from '../../hooks/useDisplayLabels'

interface ImportPolicyNoteProps {
  /** The source the reviews are imported under (a CSV upload's choice); Manual import by default. */
  readonly source?: string
  readonly id?: string
  readonly className?: string
}

export default function ImportPolicyNote({ source = MANUAL_IMPORT_SOURCE, id, className }: ImportPolicyNoteProps) {
  const { t } = useTranslation('scrapers')
  const labels = useDisplayLabels()
  return <p id={id} className={className}>{t('importPolicyNote', { source: labels.source(source) })}</p>
}
