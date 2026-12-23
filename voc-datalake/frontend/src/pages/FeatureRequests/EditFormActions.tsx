/**
 * @fileoverview The foot of an in-place edit form (a request, a support row): why the save failed,
 * then Cancel and Save.
 *
 * @module pages/FeatureRequests/EditFormActions
 */
import { useTranslation } from 'react-i18next'
import WriteError from './WriteError'

export default function EditFormActions({ error, saveDisabled, onCancel }: Readonly<{
  /** The save's error; null / undefined: none shown. */
  error: unknown
  saveDisabled: boolean
  onCancel: () => void
}>) {
  const { t } = useTranslation('featureRequests')
  return (
    <>
      <WriteError error={error} />
      <div className="flex justify-end gap-2">
        <button type="button" className="btn btn-secondary btn-sm" onClick={onCancel}>{t('actions.cancel')}</button>
        <button type="submit" className="btn btn-primary btn-sm" disabled={saveDisabled}>{t('actions.save')}</button>
      </div>
    </>
  )
}
