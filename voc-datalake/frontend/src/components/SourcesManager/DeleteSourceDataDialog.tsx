/**
 * @fileoverview The type-to-confirm dialog of "Delete all data from this source":
 * Delete is enabled only once the source id is typed exactly and a legal basis
 * is given. The typed text is sent as `confirm`, so the server checks it again.
 * The caller renders it only while open, so each opening starts with empty fields.
 *
 * It says plainly that the source keeps running (new data arrives while its
 * schedule is on), and warns when the caller knows the source's schedule is on.
 *
 * @module components/SourcesManager/DeleteSourceDataDialog
 */
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { AlertTriangle } from 'lucide-react'
import ConfirmModal from '../ConfirmModal/ConfirmModal'
import LegalBasisField from '../LegalBasisField/LegalBasisField'
import { isLegalBasis } from '../../utils/legalBasis'

export default function DeleteSourceDataDialog({
  source, scheduleOn, scopeNote = null, isPending, onConfirm, onCancel,
}: Readonly<{
  source: string
  /** True when the source's schedule is known to be on: new data will keep arriving. */
  scheduleOn: boolean
  /** Where it erases, as the form says it (a workspace's own, 7.615.00; default's once moved), or nothing. */
  scopeNote?: string | null
  isPending: boolean
  /** Called with what the person typed (equal to `source`) and the legal basis. */
  onConfirm: (typed: string, legalBasis: string) => void
  onCancel: () => void
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourceErasure' })
  const inputId = useId()
  const [typed, setTyped] = useState('')
  const [legalBasis, setLegalBasis] = useState('')
  return (
    <ConfirmModal isOpen variant="danger" title={t('confirmTitle', { source })} message={t('confirmMessage', { source })}
      confirmLabel={t('confirm')} isLoading={isPending} confirmDisabled={typed !== source || !isLegalBasis(legalBasis)}
      onConfirm={() => onConfirm(typed, legalBasis.trim())} onCancel={onCancel}>
      {scopeNote !== null && <p className="mt-3 text-sm text-text">{scopeNote}</p>}
      <p className="mt-3 text-sm text-muted">{t('keepsRunning')}</p>
      {scheduleOn && (
        <p role="alert" className="mt-2 flex items-start gap-2 text-sm text-warn">
          <AlertTriangle size={14} aria-hidden="true" className="mt-0.5 flex-shrink-0" />{t('scheduleOn', { source })}
        </p>
      )}
      <div className="mt-3 space-y-1">
        <label htmlFor={inputId} className="block text-sm font-medium text-text">{t('typeLabel', { source })}</label>
        <input id={inputId} className="input w-full font-mono" value={typed} autoComplete="off" spellCheck={false}
          disabled={isPending} onChange={(event) => setTyped(event.target.value)} />
      </div>
      <div className="mt-3">
        <LegalBasisField value={legalBasis} onChange={setLegalBasis} disabled={isPending} />
      </div>
    </ConfirmModal>
  )
}
