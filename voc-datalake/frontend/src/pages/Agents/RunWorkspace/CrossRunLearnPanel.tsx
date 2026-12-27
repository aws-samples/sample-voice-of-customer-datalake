/**
 * @fileoverview Agents → Runs, narrowed to one flow: its **weekly cross-run Learn** (8.00.00, G204;
 * api/engineeringCurationApi.ts `learn`, `startLearn`). The newest week's record (or the week picked): the pass's
 * outcome, the model's analysis of what recurs, the lessons and skill additions it proposed (each waits where every
 * proposal waits: a lesson on Skills → Agent memory, a skill version on the role's history) and what the pass spent.
 * Every text of it is model text, labelled so and shown as text. **Run this week's Learn now** starts this week's pass
 * at once (it runs once a week per flow; its call is booked to Learn's share of the flow's budget), refused while the
 * deployment's pass is off or when this week's has run.
 *
 * @module pages/Agents/RunWorkspace/CrossRunLearnPanel
 */
import { useId, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import ConfirmModal from '../../../components/ConfirmModal/ConfirmModal'
import { apiErrorStatus } from '../../../api/apiErrorStatus'
import { engineeringCurationApi, engineeringCurationKeys } from '../../../api/engineeringCurationApi'
import { serverReason } from '../../../lib/errors'
import { useConfigStore } from '../../../store/configStore'
import { formatDateTime } from '../../../utils/dateUtils'
import type { LearnRecord } from '../../../api/engineeringCurationApi'

function WeekRecord({ learn }: Readonly<{ learn: LearnRecord }>) {
  const { t, i18n } = useTranslation('agents')
  const { analysis, proposals, spend, written_at: writtenAt } = learn.record
  return (
    <div className="space-y-2 text-sm">
      <p className="text-[12px] text-muted">{t('curation.learn.written', { when: formatDateTime(writtenAt, i18n.language, '—'), outcome: analysis.outcome })}</p>
      <p className="rounded-md border border-warn/30 bg-warn-subtle p-2 text-[12px] text-text">{learn.label}</p>
      {analysis.convergence !== '' && <p className="whitespace-pre-wrap break-words">{analysis.convergence}</p>}
      {analysis.failures.length > 0 && (
        <ul className="list-disc space-y-1 ps-5" aria-label={t('curation.learn.failures')}>
          {analysis.failures.map((failure, index) => <li key={`${String(index)}-${failure.note}`} className="break-words">{failure.note}</li>)}
        </ul>
      )}
      <p className="font-medium text-text-strong">{t('curation.learn.proposals', { lessons: proposals.lessons.length, skills: proposals.coach.length })}</p>
      <ul className="space-y-1">
        {proposals.lessons.map((lesson, index) => (
          <li key={`lesson-${String(index)}`} className="break-words">{t('curation.learn.lesson', { role: lesson.role, statement: lesson.statement })}</li>
        ))}
        {proposals.coach.map((idea, index) => (
          <li key={`coach-${String(index)}`} className="whitespace-pre-wrap break-words">
            {t('curation.learn.skill', { role: idea.role, why: idea.why })}{'\n'}{idea.add_instructions}
          </li>
        ))}
      </ul>
      {spend.cost_usd !== '' && (
        <p className="text-[12px] text-muted">{t('curation.learn.spend', { cost: spend.cost_usd, cap: spend.cap_usd ?? '—' })}</p>
      )}
    </div>
  )
}

function StartLearn({ flow }: Readonly<{ flow: string }>) {
  const { t } = useTranslation('agents')
  const queryClient = useQueryClient()
  const [confirming, setConfirming] = useState(false)
  const start = useMutation({
    mutationFn: () => engineeringCurationApi.startLearn(flow),
    onSettled: () => { setConfirming(false) },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: engineeringCurationKeys.learn(flow, '') }),
  })
  return (
    <div className="space-y-1">
      <button type="button" className="btn btn-secondary btn-sm" disabled={start.isPending} onClick={() => { setConfirming(true) }}>
        {t('curation.learn.start')}
      </button>
      <p role="status" className="text-[13px]">
        {start.isSuccess && t('curation.learn.started', { week: start.data })}
        {start.isError && t('curation.learn.refused', { reason: serverReason(start.error) ?? t('curation.retry') })}
      </p>
      {confirming && (
        <ConfirmModal isOpen variant="info" title={t('curation.learn.confirmTitle')} message={t('curation.learn.confirmMessage')}
          confirmLabel={t('curation.learn.start')} cancelLabel={t('common.cancel')} isLoading={start.isPending}
          onConfirm={() => { start.mutate() }} onCancel={() => { setConfirming(false) }} />
      )}
    </div>
  )
}

export function CrossRunLearnPanel({ flow, name }: Readonly<{ flow: string; name: string }>) {
  const { t } = useTranslation('agents')
  const configured = useConfigStore((s) => s.config.apiEndpoint) !== ''
  const weekId = useId()
  const [week, setWeek] = useState('')
  const read = useQuery({
    queryKey: engineeringCurationKeys.learn(flow, week),
    queryFn: () => engineeringCurationApi.learn(flow, week),
    enabled: configured,
    retry: (failures, error) => apiErrorStatus(error) !== 404 && failures < 2,
  })
  const none = read.isError && apiErrorStatus(read.error) === 404
  return (
    <section className="card space-y-3" aria-labelledby={`${weekId}-title`}>
      <h3 id={`${weekId}-title`} className="text-sm font-medium text-text-strong">{t('curation.learn.title', { flow: name })}</h3>
      {read.data !== undefined && read.data.weeks.length > 1 && (
        <div>
          <label htmlFor={weekId} className="block text-[12px] font-semibold text-muted">{t('curation.learn.week')}</label>
          <select id={weekId} className="select w-auto" value={week === '' ? read.data.week : week}
            onChange={(event) => { setWeek(event.target.value) }}>
            {read.data.weeks.map((each) => <option key={each} value={each}>{each}</option>)}
          </select>
        </div>
      )}
      {read.isLoading && <div className="skeleton h-12" role="status" aria-label={t('curation.learn.loading')} />}
      {none && <p className="text-sm text-muted">{t('curation.learn.none')}</p>}
      {read.isError && !none && <p role="alert" className="text-sm text-danger">{t('curation.learn.loadFailed')}</p>}
      {read.data !== undefined && <WeekRecord learn={read.data} />}
      <StartLearn flow={flow} />
    </section>
  )
}
