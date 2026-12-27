/**
 * @fileoverview The approval card's buttons: Approve / Decline (with the
 * decline-reason form), the in-flight spinner, and Dismiss for an expired card.
 *
 * A plan proposal (`variant: 'plan'`) reads Approve and run / Change / Decline:
 * Change is a decline whose note asks the assistant to revise the plan, which
 * it then proposes again (a revised plan is approved again). Its Decline starts
 * the row, apart from the other two (design system rule 10).
 *
 * @module assistant/approvals/ActionBar
 */
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import clsx from 'clsx'
import { Loader2 } from 'lucide-react'
import { DeclineForm } from './CardParts'
import { EXPIRED_REASON } from '../thread/resume'

interface ActionBarProps {
  phase: 'pending' | 'declining' | 'executing'
  expired: boolean
  canApprove: boolean
  destructive: boolean
  disabled: boolean
  onApprove: () => void
  onStartDecline: () => void
  onCancelDecline: () => void
  onDecline: (reason?: string) => void
  /** `plan`: the buttons of a plan proposal. */
  variant?: 'tool' | 'plan'
  /** The tool's own Approve label (an `assistantTools` key), e.g. "Approve and create". */
  approveLabelKey?: string
}

/** The declined outcome's reason for a plan's Change: the model revises and proposes again. */
function changeRequestReason(note: string): string {
  const asked = note === '' ? '' : ` The user's note: ${note}`
  return `The user asks to change the plan before approving it.${asked} Revise the plan and propose it again with propose_plan.`
}

function ExpiredBar({ onDecline }: Readonly<{ onDecline: (reason?: string) => void }>) {
  const { t } = useTranslation('assistantTools')
  return (
    <div className="flex justify-end">
      <button type="button" onClick={() => onDecline(EXPIRED_REASON)} className="btn btn-secondary btn-sm">
        {t('card.dismiss')}
      </button>
    </div>
  )
}

/** "Running…" while the approved action runs. */
function ExecutingStatus({ busy }: Readonly<{ busy: boolean }>) {
  const { t } = useTranslation('assistantTools')
  if (!busy) return null
  return (
    <span role="status" className="inline-flex items-center gap-1 text-[12px] text-muted">
      <Loader2 className="h-3.5 w-3.5 animate-spin text-accent" aria-hidden="true" />
      {t('card.executing')}
    </span>
  )
}

function approveLabelKey(variant: 'tool' | 'plan', destructive: boolean): string {
  if (variant === 'plan') return 'card.approvePlan'
  return destructive ? 'card.approveDestructive' : 'card.approve'
}

export function ActionBar(props: Readonly<ActionBarProps>) {
  const { t } = useTranslation('assistantTools')
  const [mode, setMode] = useState<'decline' | 'change'>('decline')
  const { phase, expired, canApprove, destructive, disabled, variant = 'tool' } = props
  if (phase === 'declining') {
    const confirm = (reason: string) => props.onDecline(mode === 'change' ? changeRequestReason(reason) : reason)
    return <DeclineForm mode={mode} onConfirm={confirm} onCancel={props.onCancelDecline} disabled={disabled} />
  }
  if (expired && phase === 'pending') return <ExpiredBar onDecline={props.onDecline} />
  const busy = phase === 'executing'
  const startDecline = (next: 'decline' | 'change') => {
    setMode(next)
    props.onStartDecline()
  }
  const off = busy || disabled
  const decline = (
    <button type="button" onClick={() => startDecline('decline')} disabled={off} className="btn btn-secondary btn-sm">
      {t('card.decline')}
    </button>
  )
  const plan = variant === 'plan'
  return (
    // A plan's Decline starts the row, apart from Change and Approve and run at its end: two buttons a group
    // (docs/kiro-design-system.md rule 10).
    <div className="flex flex-wrap items-center justify-end gap-2">
      <span className="mr-auto inline-flex flex-wrap items-center gap-2">
        <ExecutingStatus busy={busy} />
        {plan ? decline : null}
      </span>
      {plan ? (
        <button type="button" onClick={() => startDecline('change')} disabled={off} className="btn btn-secondary btn-sm">
          {t('card.change')}
        </button>
      ) : decline}
      <button
        type="button"
        onClick={props.onApprove}
        disabled={!canApprove}
        className={clsx('btn btn-sm', destructive ? 'btn-danger-solid' : 'btn-primary')}
      >
        {t(props.approveLabelKey ?? approveLabelKey(variant, destructive))}
      </button>
    </div>
  )
}
