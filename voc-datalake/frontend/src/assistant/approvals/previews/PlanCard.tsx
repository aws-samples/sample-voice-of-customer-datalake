/**
 * @fileoverview The `propose_plan` approval preview (docs/assistant-plan-mode.md
 * → "UI"): the goal, the steps in order with their page (pack) and kind, each
 * write as a fixed field table built from its declared arguments (placeholders
 * spelled out), "will ask again" on the tools that always get a card at run
 * time, and the limits. Approving the card approves every write as shown.
 *
 * The plan is re-checked here (as the executor does before it posts) so a
 * problem is visible before anyone approves; the server checks it a third time.
 *
 * @module assistant/approvals/previews/PlanCard
 */
import { useTranslation } from 'react-i18next'
import { Brain, Hourglass, PenLine, RotateCcw } from 'lucide-react'
import { useIsAdmin } from '../../../store/authStore'
import { NEVER_PREAPPROVABLE_TOOLS, PLAN_LIMITS } from '@stream/assistant/plan/schema'
import { validatePlan } from '@stream/assistant/plan/validate'
import { packsAllowedFor } from '../../plan/packsAllowed'
import { FieldTable } from './FieldDiff'
import { planArgRows } from './planRows'
import type { PlanStep, VocPlan } from '@stream/assistant/plan/schema'
import type { StepNumberOf } from './planRows'
import { IconBadge } from '../../../components/IconBadge/IconBadge'

const KIND_ICONS = { write: PenLine, wait: Hourglass, think: Brain } as const
const NEVER_PREAPPROVABLE: ReadonlySet<string> = new Set(NEVER_PREAPPROVABLE_TOOLS)

type Translate = (key: string, options?: Record<string, unknown>) => string

/** The step's own label: the tool's card title for a write, the wait kind, or "Analysis". */
function stepAction(step: PlanStep, t: Translate): string {
  if (step.kind === 'write') return t(`tools.${step.write.tool}.title`, { defaultValue: step.write.tool })
  if (step.kind === 'wait') return t(`preview.plan.waitFor.${step.wait.for}`)
  return t('preview.plan.think')
}

type ThinkStep = Extract<PlanStep, { kind: 'think' }>
const CHOICE_TEXT_FIELDS = ['feature_idea', 'custom_instructions'] as const

/** A choosing step's approved options, each in full: the exact texts the step may pick from. */
function ChoiceList({ candidates }: Readonly<{ candidates: NonNullable<ThinkStep['think']['choose_from']> }>) {
  const { t } = useTranslation('assistantTools')
  return (
    <div className="space-y-1">
      <p className="text-[12px] text-muted">{t('preview.plan.chooseFrom')}</p>
      <ul className="space-y-1" aria-label={t('preview.plan.choiceList')}>
        {candidates.map((candidate) => (
          <li key={candidate.id} data-choice={candidate.id} className="rounded-md border border-border bg-bg p-1.5">
            <span className="font-mono text-[12px] text-text-strong">{candidate.id}</span>
            {CHOICE_TEXT_FIELDS.map((field) => (candidate[field] === undefined ? null : (
              <div key={field} className="text-[12px]">
                <span className="text-muted">{t(`preview.plan.choiceFields.${field}`)}</span>
                <p className="whitespace-pre-wrap text-text">{candidate[field]}</p>
              </div>
            )))}
          </li>
        ))}
      </ul>
    </div>
  )
}

function ThinkBody({ step }: Readonly<{ step: ThinkStep }>) {
  const brief = <p className="whitespace-pre-wrap text-[13px] text-text">{step.think.brief}</p>
  const candidates = step.think.choose_from
  if (candidates === undefined) return brief
  return <div className="space-y-1.5">{brief}<ChoiceList candidates={candidates} /></div>
}

function StepBody({ step, numberOf }: Readonly<{ step: PlanStep; numberOf: StepNumberOf }>) {
  const { t } = useTranslation('assistantTools')
  if (step.kind === 'think') return <ThinkBody step={step} />
  // A wait's kind is already its action line; its ids and timeout are the rows.
  const args: Record<string, unknown> = step.kind === 'write'
    ? step.write.args
    : Object.fromEntries(Object.entries(step.wait).filter(([key]) => key !== 'for'))
  const rows = planArgRows(args, numberOf, t)
  if (rows.length === 0) return <p className="text-[12px] text-muted">{t('preview.plan.noArgs')}</p>
  return <FieldTable rows={rows} label={t('preview.plan.fields', { title: step.title })} />
}

function StepItem({ step, index, numberOf }: Readonly<{ step: PlanStep; index: number; numberOf: StepNumberOf }>) {
  const { t } = useTranslation('assistantTools')
  const Icon = KIND_ICONS[step.kind]
  const asksAgain = step.kind === 'write' && NEVER_PREAPPROVABLE.has(step.write.tool)
  const after = (step.after ?? []).map((id) => numberOf(id) ?? id)
  return (
    <li className="space-y-1.5 rounded-md border border-border bg-bg-accent p-2" data-testid={`plan-step-${step.id}`}>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="font-mono text-[12px] text-muted">{index + 1}.</span>
        <span className="text-[13px] font-medium text-text-strong">{step.title}</span>
        <span className="badge badge-muted">{t(`preview.plan.packs.${step.pack}`)}</span>
        <IconBadge toneClass="badge-muted" icon={Icon}>{t(`preview.plan.kinds.${step.kind}`)}</IconBadge>
        {asksAgain && (
          <IconBadge toneClass="badge-warn" icon={RotateCcw}>{t('preview.plan.asksAgain')}</IconBadge>
        )}
      </div>
      <p className="text-[12px] text-muted">
        {stepAction(step, t)}
        {after.length > 0 && ` · ${t('preview.plan.after', { steps: after.join(', ') })}`}
      </p>
      <StepBody step={step} numberOf={numberOf} />
    </li>
  )
}

function LimitsLine({ plan }: Readonly<{ plan: VocPlan }>) {
  const { t } = useTranslation('assistantTools')
  const count = (kind: PlanStep['kind']) => plan.steps.filter((s) => s.kind === kind).length
  return (
    <p className="text-[12px] text-muted" data-testid="plan-limits">
      {t('preview.plan.limits', {
        steps: plan.steps.length, maxSteps: PLAN_LIMITS.steps,
        writes: count('write'), maxWrites: PLAN_LIMITS.writes,
        waits: count('wait'), maxWaits: PLAN_LIMITS.waits,
        thinks: count('think'), maxThinks: PLAN_LIMITS.thinks,
      })}
    </p>
  )
}

function PlanProblems({ plan }: Readonly<{ plan: VocPlan }>) {
  const { t } = useTranslation('assistantTools')
  const isAdmin = useIsAdmin()
  const checked = validatePlan(plan, { isAdmin, packsAllowed: packsAllowedFor(isAdmin) })
  if (checked.ok) return null
  return (
    <div role="alert" className="rounded-md border border-danger/30 bg-danger-subtle p-2 text-[12px] text-danger">
      <p className="font-medium">{t('preview.plan.invalid')}</p>
      <ul className="mt-1 list-disc pl-4">
        {checked.errors.map((e) => (
          <li key={`${e.step ?? ''}:${e.field ?? ''}:${e.message}`}>{[e.step, e.field, e.message].filter(Boolean).join(' · ')}</li>
        ))}
      </ul>
    </div>
  )
}

export function PlanCard({ args }: Readonly<{ args: VocPlan }>) {
  const { t } = useTranslation('assistantTools')
  const numbers = new Map(args.steps.map((step, index) => [step.id, index + 1]))
  const numberOf: StepNumberOf = (id) => numbers.get(id)
  return (
    <div className="space-y-2" data-testid="plan-card">
      <p className="text-[12px] font-medium text-muted">{t('preview.plan.goal')}</p>
      <p className="text-sm text-text-strong">{args.goal}</p>
      <PlanProblems plan={args} />
      <ol className="space-y-2" aria-label={t('preview.plan.steps')}>
        {args.steps.map((step, index) => <StepItem key={step.id} step={step} index={index} numberOf={numberOf} />)}
      </ol>
      <LimitsLine plan={args} />
      <p className="rounded-md border border-info/30 bg-info-subtle p-2 text-[12px] text-info">{t('preview.plan.runsInBackground')}</p>
    </div>
  )
}
