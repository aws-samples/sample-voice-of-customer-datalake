/**
 * @fileoverview The daily email limits on the "Participant email" card (ParticipantSettingsCard, docs/participants.md):
 * the scope's own daily send limit, and outside a workspace, for the deployment's administrators, the most one
 * workspace's limit may be (`workspace_daily_max`, 8.00.00; shared/participants_settings.py). In a workspace its limit
 * is capped at that maximum (`daily_send_max` from the API): the input's `max`, and the API's 400 for a larger one
 * shown under the field.
 * @module pages/Settings/DailyCapFields
 */
import { useTranslation } from 'react-i18next'
import { MAX_DAILY_SEND_CAP } from '../../api/participantsSchema'
import { isCapRefusal, isValidCap } from './dailyCaps'


function CapInput({ label, hint, value, max, disabled, onChange, error }: Readonly<{
  label: string; hint: string; value: number; max: number; disabled: boolean
  onChange: (value: number) => void; error?: string
}>) {
  return (
    <label className="block">
      <span className="block text-sm font-medium text-text mb-1">{label}</span>
      <input type="number" min={1} max={max} step={1} value={Number.isNaN(value) ? '' : value} disabled={disabled}
        aria-invalid={!isValidCap(value, max) || error !== undefined}
        onChange={(e) => onChange(e.target.valueAsNumber)} className="input w-full" />
      <span className="block text-xs text-muted mt-1">{hint}</span>
      {error === undefined ? null : <span role="alert" className="block text-xs text-danger mt-1">{error}</span>}
    </label>
  )
}

export interface DailyCapDraft {
  daily_send_cap: number
  /** Outside a workspace only (the deployment's row); absent in one. */
  workspace_daily_max?: number
}

/**
 * The scope's daily send limit, and the workspace maximum when `draft.workspace_daily_max` is set (the deployment's
 * row, for its administrators). `inWorkspace`: the card acts in a workspace; `capMax`: the most the scope's limit may
 * be (the deployment's workspace maximum in a workspace, 5000 outside one).
 * `refused`: the last save's error, shown under the limit when it is the API's 400 for one.
 */
export default function DailyCapFields({ draft, inWorkspace, capMax, disabled, refused, onChange }: Readonly<{
  draft: DailyCapDraft; inWorkspace: boolean; capMax: number; disabled: boolean; refused: unknown
  onChange: (next: Partial<DailyCapDraft>) => void
}>) {
  const { t } = useTranslation('participants')
  const capError = isCapRefusal(refused) ? t('settings.dailyCapRefused', { max: capMax }) : undefined
  return (
    <>
      <CapInput label={t('settings.dailyCap')} value={draft.daily_send_cap} max={capMax} disabled={disabled}
        hint={inWorkspace ? t('settings.dailyCapWorkspaceHint', { max: capMax }) : t('settings.dailyCapHint', { max: capMax })}
        onChange={(value) => onChange({ daily_send_cap: value })} error={capError} />
      {draft.workspace_daily_max === undefined ? null : (
        <CapInput label={t('settings.workspaceDailyMax')} value={draft.workspace_daily_max} max={MAX_DAILY_SEND_CAP}
          disabled={disabled} hint={t('settings.workspaceDailyMaxHint', { max: MAX_DAILY_SEND_CAP })}
          onChange={(value) => onChange({ workspace_daily_max: value })} />
      )}
    </>
  )
}
