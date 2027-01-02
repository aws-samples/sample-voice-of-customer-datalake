/**
 * @fileoverview Settings › Daily responses (8.00.00, docs/feedback-forms.md "Each form's own daily cap"): how many
 * responses the saved form takes in a UTC day before it answers "try again tomorrow", and, for an admin, a way to raise
 * it up to the server's highest or put it back to the default. The change is immediate (`POST …/daily-limit`), apart
 * from the draft and its Save: a cap is an admin's decision on spend, not part of the form's content. The server
 * decides who may and the range; an older server that sends no cap shows nothing here.
 *
 * Who may is the import's rule, the same gate on the server (`_require_admin_acting_as_themselves`): the workspace's
 * admins inside one, else the deployment's.
 *
 * @module pages/FeedbackForms/tabs/settings/DailyLimitSection
 */
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { setFormDailyLimit } from '../../../../api/formDailyLimitApi'
import { formatCount } from '../../../../utils/numberFormat'
import { useCanImport } from '../../../Scrapers/ImportWizard/useCanImport'
import { useDraft } from '../../builder/formDraftContext'
import type { DailyLimit } from '../../model/formsV2'

type Status = 'idle' | 'saving' | 'saved' | 'failed'

/** The typed value as a cap the server takes, or null when it is not a whole number in range. */
function typedLimit(text: string, cap: DailyLimit): number | null {
  if (!/^\d+$/u.test(text.trim())) return null
  const value = Number(text.trim())
  return value >= cap.default && value <= cap.highest ? value : null
}

function LimitEditor({ formId, cap, onSaved }: Readonly<{ formId: string; cap: DailyLimit; onSaved: (next: DailyLimit) => void }>) {
  const { t, i18n } = useTranslation('feedbackForms')
  const id = useId()
  const [text, setText] = useState(String(cap.limit))
  const [status, setStatus] = useState<Status>('idle')
  const value = typedLimit(text, cap)
  const save = async (limit: number | null) => {
    setStatus('saving')
    try {
      const next = await setFormDailyLimit(formId, limit)
      onSaved(next)
      setText(String(next.limit))
      setStatus('saved')
    } catch {
      setStatus('failed')
    }
  }
  const range = { min: formatCount(cap.default, i18n.language), max: formatCount(cap.highest, i18n.language) }
  return (
    <div className="space-y-2">
      <label htmlFor={id} className="block text-sm font-medium text-text">{t('settings.limits.label')}</label>
      <div className="flex flex-wrap items-center gap-2">
        <input id={id} className="input w-40 tabular-nums" inputMode="numeric" value={text} aria-describedby={`${id}-hint`}
          aria-invalid={value === null} onChange={(event) => { setText(event.target.value); setStatus('idle') }} />
        <button type="button" className="btn btn-primary" disabled={value === null || value === cap.limit || status === 'saving'}
          onClick={() => { if (value !== null) void save(value) }}>
          {t('settings.limits.save')}
        </button>
        {cap.raised && (
          <button type="button" className="btn btn-secondary" disabled={status === 'saving'} onClick={() => void save(null)}>
            {t('settings.limits.reset')}
          </button>
        )}
      </div>
      <p id={`${id}-hint`} className="text-[12px] text-muted">{t('settings.limits.range', range)}</p>
      {status === 'saved' && <p role="status" className="text-[12px] text-muted">{t('settings.limits.saved')}</p>}
      {status === 'failed' && <p role="alert" className="text-[12px] text-danger">{t('settings.limits.failed')}</p>}
    </div>
  )
}

export default function DailyLimitSection() {
  const { t, i18n } = useTranslation('feedbackForms')
  const { meta } = useDraft()
  const admin = useCanImport()
  const [changed, setChanged] = useState<DailyLimit | null>(null)
  const cap = changed ?? meta?.daily_limit
  if (meta === null || cap === undefined) return null
  const limit = formatCount(cap.limit, i18n.language)
  return (
    <div className="space-y-4">
      <p className="text-sm text-text">
        {t('settings.limits.current', { formatted: limit })}{' '}
        {cap.raised ? t('settings.limits.raised') : t('settings.limits.isDefault')}
      </p>
      <p className="text-[12px] text-muted">{t('settings.limits.hint')}</p>
      {admin
        ? <LimitEditor formId={meta.form_id} cap={cap} onSaved={setChanged} />
        : <p className="text-[12px] text-muted">{t('settings.limits.adminsOnly')}</p>}
    </div>
  )
}
