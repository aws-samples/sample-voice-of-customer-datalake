/**
 * @fileoverview One step of a running plan: number, title, page label, status;
 * its recorded outputs once done (ids; an analysis step's result as markdown), its error when it failed or
 * was skipped, and — while it needs approval — an inline approval: the tool's
 * title, why it stopped, the exact arguments it would write, Approve / Decline.
 * Approve sends back the fingerprint of exactly that write (the server refuses
 * it once the paused write has changed); without one only Decline is offered.
 * A step that failed offers its one retry on the same card (Retry / Don't retry,
 * the step's error above it, what it would run again in the table).
 *
 * @module assistant/planProgress/PlanStepRow
 */
import { useTranslation } from 'react-i18next'
import { DESTRUCTIVE_CLIENT_TOOLS } from '@stream/assistant/contract'
import MethodologyGaps from '../../components/MethodologyGaps/MethodologyGaps'
import { FieldTable } from '../approvals/previews/FieldDiff'
import { planArgRows } from '../approvals/previews/planRows'
import { PlanStepStatusBadge } from './PlanBadges'
import { StepResult } from './StepResult'
import type { TFunction } from 'i18next'
import type { PlanPending, PlanStepView } from '../../api/plansApi'
import type { StepNumberOf } from '../approvals/previews/planRows'
import type { StepDecision } from './usePlanProgress'

const DESTRUCTIVE: ReadonlySet<string> = new Set(DESTRUCTIVE_CLIENT_TOOLS)

interface StepApprovalProps {
  pending: PlanPending
  numberOf: StepNumberOf
  busy: boolean
  onApprove: (fingerprint: string) => void
  onDecline: () => void
}

/**
 * The card's words: a write that differs from the plan, or a failed step's one retry. A retry's `reason` is the step's
 * error, which the row already shows above the card: its body is the retry's own text, never `pending.reason`.
 */
function approvalCopy(pending: PlanPending, tool: string, t: TFunction) {
  if (pending.retry) {
    // Pinned: exactly the write the step tried. As planned: the plan's step again (its free fields written anew).
    const body = pending.pinned ? t('plan.retry.body') : t('plan.retry.bodyPlanned')
    const fields = pending.pinned ? t('plan.retry.fields') : t('plan.retry.fieldsPlanned')
    return { title: t('plan.retry.title'), body, fields, approve: t('plan.retry.approve'), decline: t('plan.retry.decline') }
  }
  return { title: t('plan.approval.title', { tool }), body: pending.reason, fields: t('plan.approval.fields', { tool }),
    approve: t('plan.approval.approve'), decline: t('plan.approval.decline') }
}

function StepApproval({ pending, numberOf, busy, onApprove, onDecline }: Readonly<StepApprovalProps>) {
  const { t } = useTranslation('assistant')
  const destructive = DESTRUCTIVE.has(pending.tool)
  const copy = approvalCopy(pending, t(`assistantTools:tools.${pending.tool}.title`, { defaultValue: pending.tool }), t)
  return (
    <div className="space-y-2 rounded-md border border-warn/30 bg-card p-2" data-testid="plan-step-approval">
      <p className="text-[13px] font-medium text-text-strong">{copy.title}</p>
      {copy.body !== '' && <p className="text-[12px] text-text">{copy.body}</p>}
      <FieldTable rows={planArgRows(pending.args, numberOf, t)} label={copy.fields} />
      {/* A pinned retry is a write that was sent and may have reached the API first (a timeout after its row was
          stored): a retry writes again. One as planned was never sent (a Lambda error's own text says to check). */}
      {pending.retry && pending.pinned && <p className="text-[12px] text-warn">{t('plan.retry.mayHaveWritten')}</p>}
      {destructive && <p className="text-[12px] text-danger">{t('plan.approval.destructive')}</p>}
      <div className="flex justify-end gap-2">
        <button type="button" className="btn btn-secondary btn-sm" disabled={busy} onClick={onDecline}>{copy.decline}</button>
        <button type="button" className={destructive ? 'btn btn-danger-solid btn-sm' : 'btn btn-primary btn-sm'} disabled={busy || pending.fingerprint === ''} onClick={() => onApprove(pending.fingerprint)}>
          {copy.approve}
        </button>
      </div>
    </div>
  )
}

function StepOutputs({ outputs }: Readonly<{ outputs: Record<string, string> }>) {
  const entries = Object.entries(outputs)
  if (entries.length === 0) return null
  return (
    <ul className="space-y-0.5 text-[12px] text-muted">
      {entries.map(([name, value]) => (
        <li key={name} className="break-words"><span className="font-mono">{name}</span>: <span className="text-text">{value}</span></li>
      ))}
    </ul>
  )
}

interface PlanStepRowProps {
  step: PlanStepView
  index: number
  numberOf: StepNumberOf
  busy: boolean
  onResolve: (decision: StepDecision) => void
}

export function PlanStepRow({ step, index, numberOf, busy, onResolve }: Readonly<PlanStepRowProps>) {
  const { t } = useTranslation('assistant')
  return (
    <li className="space-y-1.5 py-2" data-testid={`plan-progress-step-${step.id}`} data-status={step.status}>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="font-mono text-[12px] text-muted">{index + 1}.</span>
        <span className="min-w-0 flex-1 text-[13px] text-text-strong">{step.title}</span>
        <span className="badge badge-muted">{t(`assistantTools:preview.plan.packs.${step.pack}`)}</span>
        <PlanStepStatusBadge status={step.status} />
      </div>
      {step.status === 'done' && (step.kind === 'think' ? <StepResult outputs={step.outputs} /> : <StepOutputs outputs={step.outputs} />)}
      <MethodologyGaps block={step.methodology} testId="plan-step-methodology" className="text-[12px]" />
      {step.error !== undefined && step.error !== '' && <p className="text-[12px] text-danger">{step.error}</p>}
      {step.status === 'needs_approval' && step.pending !== undefined && (
        <StepApproval
          pending={step.pending}
          numberOf={numberOf}
          busy={busy}
          onApprove={(fingerprint) => onResolve({ stepId: step.id, action: 'approve', fingerprint })}
          onDecline={() => onResolve({ stepId: step.id, action: 'decline' })}
        />
      )}
    </li>
  )
}
