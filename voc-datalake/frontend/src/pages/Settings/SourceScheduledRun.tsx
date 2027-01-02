/**
 * @fileoverview "Last scheduled run here" on a Settings source card, in a workspace's scope (8.00.00).
 * @module pages/Settings/SourceScheduledRun
 *
 * Inside a workspace `GET /sources/status` names each plugin's newest scheduled run there (`scheduled_run`,
 * integrations_handler.py `_scheduled_runs`: the `WS#{ws}#SCHEDULED_RUN#{plugin}` row the ingestor writes, kept a
 * day). A workspace's admins read no system log, so this is where a failing storefront or fetch shows: the run's
 * status, when it started and finished, the items it found and its errors, as the API gives them (exception types and
 * one short line per app or page, never an exception's text; every member reads them). Nothing outside the
 * workspace's scope (useSourceSchedule.ts passes no run there).
 */
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { AlertCircle, CheckCircle2, Clock, Loader2, XCircle } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import clsx from 'clsx'
import { formatTimestamp } from './logsFormat'
import type { SourceScheduledRun as ScheduledRun } from '../../api/sourcesStatusSchema'

/** The errors listed in full; the rest are counted. */
const ERRORS_SHOWN = 3

type Outcome = 'running' | 'completed' | 'completedWithErrors' | 'failed' | 'handedOff' | 'other'

function scheduledRunOutcome(run: ScheduledRun): Outcome {
  switch (run.status) {
    case 'running': return 'running'
    case 'completed': return run.errors.length > 0 ? 'completedWithErrors' : 'completed'
    case 'error': return 'failed'
    // (an app reviews part that handed over: the next part writes its own row)
    case 'handed_off': return 'handedOff'
    default: return 'other'
  }
}

/** Each outcome's colour and icon. */
const LOOK: Readonly<Record<Outcome, { tone: string; Icon: LucideIcon; spin?: boolean }>> = {
  running: { tone: 'text-info', Icon: Loader2, spin: true },
  completed: { tone: 'text-ok', Icon: CheckCircle2 },
  completedWithErrors: { tone: 'text-warn', Icon: AlertCircle },
  failed: { tone: 'text-danger', Icon: XCircle },
  handedOff: { tone: 'text-muted', Icon: Clock },
  other: { tone: 'text-muted', Icon: Clock },
}

function OutcomeLabel({ run }: Readonly<{ run: ScheduledRun }>) {
  const { t } = useTranslation('settings')
  const outcome = scheduledRunOutcome(run)
  const { tone, Icon, spin } = LOOK[outcome]
  return (
    <span className={clsx('inline-flex items-center gap-1', tone)}>
      <Icon size={14} aria-hidden="true" className={clsx('flex-shrink-0', spin === true && 'animate-spin')} />
      {outcome === 'other'
        ? t('sourceCard.scheduledRun.other', { status: run.status })
        : t(`sourceCard.scheduledRun.${outcome}`)}
    </span>
  )
}

function Frame({ children }: Readonly<{ children: ReactNode }>) {
  return <div className="mx-3 sm:mx-4 mb-3 rounded-md border border-border p-3 text-sm space-y-1">{children}</div>
}

/** When it started and finished, and what it found. */
function RunFacts({ run }: Readonly<{ run: ScheduledRun }>) {
  const { t, i18n } = useTranslation('settings')
  const when = (iso: string) => formatTimestamp(iso, t, i18n.language)
  const facts: string[] = []
  if (run.started_at !== null) facts.push(t('sourceCard.scheduledRun.started', { time: when(run.started_at) }))
  if (run.completed_at !== null) facts.push(t('sourceCard.scheduledRun.finished', { time: when(run.completed_at) }))
  facts.push(t('sourceCard.scheduledRun.itemsFound', { n: run.items_found }))
  return <p className="text-muted">{facts.join(' · ')}</p>
}

function RunErrors({ errors }: Readonly<{ errors: readonly string[] }>) {
  const { t } = useTranslation('settings')
  if (errors.length === 0) return null
  const more = errors.length - ERRORS_SHOWN
  return (
    <>
      <ul aria-label={t('sourceCard.scheduledRun.errorsLabel')} className="space-y-0.5 text-text">
        {errors.slice(0, ERRORS_SHOWN).map((error, index) => (
          <li key={`${index}:${error}`} className="break-words [overflow-wrap:anywhere]">{error}</li>
        ))}
      </ul>
      {more > 0 && <p className="text-muted">{t('sourceCard.scheduledRun.moreErrors', { n: more })}</p>}
    </>
  )
}

export default function SourceScheduledRun({ run }: Readonly<{ run: ScheduledRun | undefined }>) {
  const { t } = useTranslation('settings')
  if (run === undefined) return null
  if (run.status === 'never_run' || run.status === 'unknown') {
    return (
      <Frame>
        <p className="text-muted">
          {run.status === 'never_run' ? t('sourceCard.scheduledRun.neverRun') : t('sourceCard.scheduledRun.unknown')}
        </p>
      </Frame>
    )
  }
  return (
    <Frame>
      <p className="flex flex-wrap items-center gap-x-2 gap-y-1">
        <span className="font-medium text-text-strong">{t('sourceCard.scheduledRun.title')}</span>
        <OutcomeLabel run={run} />
      </p>
      <RunFacts run={run} />
      <RunErrors errors={run.errors} />
    </Frame>
  )
}
