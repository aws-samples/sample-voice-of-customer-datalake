/**
 * @fileoverview A reprocess or aggregates-rebuild job's status badge, with a spinner while the job runs. The two jobs
 * share the status names and their copy (reprocessCopy.ts `STATUS`).
 *
 * @module components/CategoriesManager/JobStatusBadge
 */
import { useTranslation } from 'react-i18next'
import { Loader2 } from 'lucide-react'
import { STATUS } from './reprocessCopy'

interface JobStatusBadgeProps {
  status: keyof typeof STATUS
  running: boolean
}

export default function JobStatusBadge({ status, running }: Readonly<JobStatusBadgeProps>) {
  const { t } = useTranslation('components')
  const { tone, labelKey } = STATUS[status]
  return (
    <span className={`badge badge-${tone}`}>
      {running && <Loader2 size={12} className="animate-spin" aria-hidden="true" />}
      {t(labelKey)}
    </span>
  )
}
