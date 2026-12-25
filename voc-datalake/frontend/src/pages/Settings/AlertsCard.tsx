/**
 * @fileoverview Administration → System → Logs → Alerts (admin-only): turn the operational
 * CloudWatch alarms on or off, and manage who gets their email.
 *
 * No alarm exists until an admin turns alerting on (each one is billed every
 * hour it exists); turning it off deletes them. Recipients are SNS email
 * subscriptions: AWS mails each one a confirmation link, and the row reads
 * "pending confirmation" until it is clicked. Server side: `/logs/alerts*`,
 * `lambda/shared/ops_alerts*.py`.
 *
 * @module pages/Settings/AlertsCard
 */
import { useState } from 'react'
import type { SyntheticEvent } from 'react'
import { useTranslation } from 'react-i18next'
import { formatDecimal } from '../../utils/numberFormat'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Bell, Loader2, Mail, Plus, Trash2 } from 'lucide-react'
import { alertsApi, alertsKey } from '../../api/alertsApi'
import type { AlertRecipient, AlertsStatus } from '../../api/alertsApi'
import { messageKeyForStatus } from '../../api/apiErrorStatus'
import SwitchField from '../../components/SwitchField/SwitchField'
import { Tooltip } from '../../components/Tooltip/Tooltip'
import { useIsAdmin, useIsPlatformAdmin } from '../../store/authStore'
import { formatDateTime } from '../../utils/dateUtils'
import { ReadOnlyNotice, SettingsLoading, SettingsNotice } from './SettingsNotice'

/** CloudWatch's standard-resolution price per alarm metric per month (us-east-1). */
const USD_PER_ALARM_METRIC_MONTH = 0.1
/** MAX_EMAIL_LENGTH in shared/ops_alerts.py. */
const MAX_EMAIL_LENGTH = 254

const ERROR_KEYS = [
  { status: 400, messageKey: 'logs.alerts.errors.invalid' },
  { status: 404, messageKey: 'logs.alerts.errors.notFound' },
  { status: 409, messageKey: 'logs.alerts.errors.pending' },
  // A platform-admin membership revoked since the token was issued: the server checks it live.
  { status: 403, messageKey: 'logs.alerts.platformAdminOnly' },
] as const
const GENERIC_ERROR = { messageKey: 'logs.alerts.errors.failed' } as const

export default function AlertsCard() {
  const isAdmin = useIsAdmin()
  if (!isAdmin) return null
  return <AlertsCardBody />
}

function AlertsCardBody() {
  const { t } = useTranslation('settings')
  const { data, isLoading, isError } = useQuery({ queryKey: alertsKey(), queryFn: alertsApi.get })
  // The alarms watch the deployment's own Lambdas: a platform admin's to change, an administrator's to view.
  const canEdit = useIsPlatformAdmin()

  return (
    <section className="card" aria-labelledby="alerts-card-title">
      <div className="flex flex-wrap items-center gap-2 mb-3">
        <Bell className="text-accent" size={16} aria-hidden="true" />
        <h3 id="alerts-card-title" className="min-w-0 break-words hyphens-auto text-base font-semibold tracking-tight text-text-strong">
          {t('logs.alerts.title')}
        </h3>
        {data?.configured === true && (
          <span className={data.enabled ? 'badge badge-ok' : 'badge badge-muted'}>
            {data.enabled ? t('logs.alerts.on') : t('logs.alerts.off')}
          </span>
        )}
      </div>
      <AlertsCardContent status={data} isLoading={isLoading} isError={isError} canEdit={canEdit} />
    </section>
  )
}

interface AlertsCardContentProps {
  readonly status: AlertsStatus | undefined
  readonly isLoading: boolean
  readonly isError: boolean
  readonly canEdit: boolean
}

function AlertsCardContent({ status, isLoading, isError, canEdit }: AlertsCardContentProps) {
  const { t } = useTranslation('settings')
  if (isLoading) return <SettingsLoading text={t('logs.alerts.loading')} />
  if (isError || status === undefined) return <SettingsNotice text={t('logs.alerts.errors.load')} />
  if (!status.configured) return <SettingsNotice text={t('logs.alerts.notConfigured')} />
  return (
    <div className="space-y-4">
      <p className="text-sm text-muted">{t('logs.alerts.description')}</p>
      {canEdit ? null : <ReadOnlyNotice text={t('logs.alerts.platformAdminOnly')} />}
      <AlertingSwitch status={status} canEdit={canEdit} />
      <RecipientsPanel status={status} canEdit={canEdit} />
    </div>
  )
}

function useRefreshAlerts() {
  const queryClient = useQueryClient()
  return () => queryClient.invalidateQueries({ queryKey: alertsKey() })
}

function AlertingSwitch({ status, canEdit }: { readonly status: AlertsStatus; readonly canEdit: boolean }) {
  const { t, i18n } = useTranslation('settings')
  const refresh = useRefreshAlerts()
  const toggle = useMutation({ mutationFn: (enabled: boolean) => alertsApi.setEnabled(enabled), onSettled: refresh })
  const cost = formatDecimal(status.billed_metric_count * USD_PER_ALARM_METRIC_MONTH, i18n.language, 2)
  const hasConfirmed = status.subscribers.some((recipient) => recipient.status === 'confirmed')

  return (
    <div className="space-y-2">
      <SwitchField
        checked={status.enabled}
        disabled={!canEdit || toggle.isPending}
        onChange={(enabled) => toggle.mutate(enabled)}
        label={t('logs.alerts.switchLabel')}
        hint={t('logs.alerts.costHint', { alarms: status.expected_alarm_count, cost })}
      />
      {status.enabled && <p className="text-xs text-warn">{t('logs.alerts.offDeletesAlarms')}</p>}
      <MissingAlarms status={status} canEdit={canEdit} busy={toggle.isPending} onAdd={() => toggle.mutate(true)} />
      {status.updated_at !== undefined && (
        <p className="text-xs text-muted">
          {t('logs.alerts.updated', { when: formatDateTime(status.updated_at, i18n.language), who: status.updated_by ?? '' })}
        </p>
      )}
      {status.enabled && !hasConfirmed && <SettingsNotice text={t('logs.alerts.nobodyListening')} />}
      {toggle.isError && <ErrorLine error={toggle.error} />}
    </div>
  )
}

/** Alerting on with fewer alarms present than the set it makes (an upgrade's new alarms come only with a save): said,
 *  with a platform admin's way to add them (saving alerting on again creates every alarm, idempotently). */
function MissingAlarms({ status, canEdit, busy, onAdd }: {
  readonly status: AlertsStatus; readonly canEdit: boolean; readonly busy: boolean; readonly onAdd: () => void
}) {
  const { t } = useTranslation('settings')
  if (!status.enabled || status.alarms.length >= status.expected_alarm_count) return null
  return (
    <div className="flex flex-wrap items-center gap-2">
      <p className="text-xs text-warn">
        {t('logs.alerts.alarmsShort', { present: status.alarms.length, expected: status.expected_alarm_count })}
      </p>
      {canEdit && (
        <button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={onAdd}>
          {t('logs.alerts.addMissing')}
        </button>
      )}
    </div>
  )
}

function ErrorLine({ error }: { readonly error: unknown }) {
  const { t } = useTranslation('settings')
  return <p role="alert" className="text-sm text-danger">{t(messageKeyForStatus(error, ERROR_KEYS, GENERIC_ERROR))}</p>
}

function RecipientsPanel({ status, canEdit }: { readonly status: AlertsStatus; readonly canEdit: boolean }) {
  const { t } = useTranslation('settings')
  const refresh = useRefreshAlerts()
  const remove = useMutation({ mutationFn: (email: string) => alertsApi.removeRecipient(email), onSettled: refresh })

  return (
    <div className="space-y-2">
      <h4 className="text-sm font-medium text-text">{t('logs.alerts.recipients')}</h4>
      {status.subscribers.length === 0 ? (
        <p className="text-sm text-muted">{t('logs.alerts.noRecipients')}</p>
      ) : (
        <ul className="divide-y divide-border rounded-lg border border-border">
          {status.subscribers.map((recipient) => (
            <RecipientRow
              key={recipient.email}
              recipient={recipient}
              removing={remove.isPending && remove.variables === recipient.email}
              onRemove={canEdit ? () => remove.mutate(recipient.email) : undefined}
            />
          ))}
        </ul>
      )}
      {remove.isError && <ErrorLine error={remove.error} />}
      {canEdit ? <AddRecipientForm atCap={status.subscribers.length >= status.max_subscribers} max={status.max_subscribers} /> : null}
    </div>
  )
}

interface RecipientRowProps {
  readonly recipient: AlertRecipient
  readonly removing: boolean
  /** Absent for someone who may only view the recipients: no remove button. */
  readonly onRemove: (() => void) | undefined
}

function RecipientRow({ recipient, removing, onRemove }: RecipientRowProps) {
  const { t } = useTranslation('settings')
  const confirmed = recipient.status === 'confirmed'
  return (
    <li className="flex flex-wrap items-center gap-2 px-3 py-2">
      <Mail size={14} className="text-muted flex-shrink-0" aria-hidden="true" />
      <span className="text-sm font-mono text-text break-all flex-1 min-w-0">{recipient.email}</span>
      <span className={confirmed ? 'badge badge-ok' : 'badge badge-warn'}>
        {confirmed ? t('logs.alerts.confirmed') : t('logs.alerts.pending')}
      </span>
      {onRemove === undefined ? null : (
        <Tooltip kind="label" content={t('logs.alerts.remove', { email: recipient.email })}>
          <button
            type="button"
            className="btn btn-ghost btn-sm"
            disabled={removing}
            onClick={onRemove}
            aria-label={t('logs.alerts.remove', { email: recipient.email })}
          >
            {removing ? <Loader2 size={14} className="animate-spin" aria-hidden="true" /> : <Trash2 size={14} aria-hidden="true" />}
          </button>
        </Tooltip>
      )}
    </li>
  )
}

function AddRecipientForm({ atCap, max }: { readonly atCap: boolean; readonly max: number }) {
  const { t } = useTranslation('settings')
  const refresh = useRefreshAlerts()
  const [email, setEmail] = useState('')
  const add = useMutation({
    mutationFn: (address: string) => alertsApi.addRecipient(address),
    onSuccess: () => setEmail(''),
    onSettled: refresh,
  })

  const submit = (event: SyntheticEvent) => {
    event.preventDefault()
    const trimmed = email.trim()
    if (trimmed !== '') add.mutate(trimmed)
  }

  return (
    <form onSubmit={submit} className="space-y-1">
      <div className="flex items-center gap-2">
        <label htmlFor="alerts-add-email" className="sr-only">{t('logs.alerts.emailLabel')}</label>
        <input
          id="alerts-add-email"
          type="email"
          className="input flex-1"
          value={email}
          maxLength={MAX_EMAIL_LENGTH}
          disabled={atCap || add.isPending}
          placeholder={t('logs.alerts.emailPlaceholder')}
          onChange={(event) => setEmail(event.target.value)}
        />
        <button type="submit" className="btn btn-secondary btn-sm flex items-center gap-1.5" disabled={atCap || add.isPending || email.trim() === ''}>
          {add.isPending ? <Loader2 size={14} className="animate-spin" aria-hidden="true" /> : <Plus size={14} aria-hidden="true" />}
          {t('logs.alerts.add')}
        </button>
      </div>
      <p className="text-xs text-muted">{atCap ? t('logs.alerts.atCap', { max }) : t('logs.alerts.confirmHint')}</p>
      {add.isError && <ErrorLine error={add.error} />}
    </form>
  )
}
