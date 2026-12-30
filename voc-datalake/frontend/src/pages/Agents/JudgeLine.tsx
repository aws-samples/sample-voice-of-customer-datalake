/**
 * @fileoverview What the AI judge said at a run's gate (8.00.00, lambda/shared/gate_decider.py): its decision or
 * recommendation with its rationale and confidence, or why a person decides (no usable answer, its extra rounds
 * spent, the owner's way of working). Never silent: the Runs tab's decision card and Home's decision cards show it.
 *
 * @module pages/Agents/JudgeLine
 */
import { Scale } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import type { JudgeRecord } from '../../api/agentRunDecision'

/** The line's heading: the decision it took or recommends, else why a person decides. */
function headingKey(judge: JudgeRecord): string {
  if (judge.decision !== undefined && judge.status === 'decided') return 'decision.judge.decided'
  if (judge.decision !== undefined && judge.status === 'recommended') return 'decision.judge.recommends'
  return judge.status === 'not_asked' ? 'decision.judge.notAsked' : 'decision.judge.noAnswer'
}

export function JudgeLine({ judge }: Readonly<{ judge: JudgeRecord }>) {
  const { t } = useTranslation('agents')
  const verb = judge.decision === undefined ? '' : t(`decision.judge.verb.${judge.decision}`)
  return (
    <div role="note" aria-label={t('decision.judge.title')}
      className="rounded-md border border-border bg-card px-3 py-2 text-[12px] text-text space-y-0.5">
      <p className="flex items-center gap-1.5 font-semibold text-text-strong">
        <Scale size={14} aria-hidden="true" /> {t(headingKey(judge), { decision: verb })}
      </p>
      {judge.rationale !== undefined && judge.rationale !== '' && (
        <p className="whitespace-pre-wrap break-words">{judge.rationale}</p>
      )}
      {judge.confidence !== undefined && (
        <p className="text-muted">{t('decision.judge.confidence', { percent: Math.round(judge.confidence * 100) })}</p>
      )}
      {judge.rounds_spent && <p className="text-muted">{t('decision.judge.roundsSpent')}</p>}
    </div>
  )
}
