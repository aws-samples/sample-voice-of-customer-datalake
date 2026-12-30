/**
 * @fileoverview "An erasure is running (started <time>, <stage>)" (8.00.00, FX5): above the person erasure form
 * while the scope's list holds a live job, and in place of the generic error when a start is refused because one is
 * running (the 409 names it: api/runningErasure.ts). The workspace stays usable meanwhile; only another erasure of it
 * waits (docs/source-policies.md, "Workspace items").
 *
 * @module components/SourcesManager/RunningErasureNote
 */
import { useTranslation } from 'react-i18next'
import { Loader2 } from 'lucide-react'
import { runningErasureIn, runningErasureOf } from '../../api/runningErasure'
import type { ErasureStage, RunningErasure } from '../../api/runningErasure'
import type { ErasureJob } from '../../api/sourceProfilesApi'
import { formatDateTime, formatTime } from '../../utils/dateUtils'
import { ErasureStartError } from './erasureParts'
import { errorReason } from './useErasureJobs'

const STAGE_KEYS: Record<ErasureStage, string> = {
  starting: 'components:erasure.running.stage.starting',
  items: 'components:erasure.running.stage.items',
  exports: 'components:erasure.running.stage.exports',
  waiting: 'components:erasure.running.stage.waiting',
  other: 'components:erasure.running.stage.other',
}

/** The sentence, for the banner and the refused start alike. */
function useRunningErasureText(running: RunningErasure): string {
  const { t, i18n } = useTranslation()
  const time = formatDateTime(running.startedAt, i18n.language, t('components:erasure.running.unknownStart'), 'short')
  const stage = t(STAGE_KEYS[running.stage], { until: formatTime(running.waitingUntil, i18n.language) })
  return t('components:erasure.running.banner', { time, stage })
}

function RunningRefusal({ running }: Readonly<{ running: RunningErasure }>) {
  return <ErasureStartError text={useRunningErasureText(running)} />
}

/** A refused start's alert (`error` null: none): the running erasure's sentence when its 409 names one, else the
 *  generic "not started" with the server's reason. */
export function ErasureStartRefusal({ error }: Readonly<{ error: unknown }>) {
  const { t } = useTranslation('components', { keyPrefix: 'erasure' })
  if (error === null) return null
  const running = runningErasureOf(error)
  return running === null
    ? <ErasureStartError text={t('startError', { reason: errorReason(error) })} />
    : <RunningRefusal running={running} />
}

/** The banner above the form while `jobs` (one scope's, newest first) holds a live one, unless the refusal's alert
 *  (`refused`, the start's error, or null) already names that job: never the same sentence twice. */
export function RunningErasureBanner({ jobs, refused }: Readonly<{ jobs: readonly ErasureJob[]; refused: unknown }>) {
  const running = runningErasureIn(jobs)
  if (running === null || running.jobId === runningErasureOf(refused)?.jobId) return null
  return <Banner running={running} />
}

/** The banner (a polite status: it changes as the job moves). */
function Banner({ running }: Readonly<{ running: RunningErasure }>) {
  const text = useRunningErasureText(running)
  return (
    <p role="status" aria-live="polite"
      className="text-sm text-text flex items-center gap-2 bg-info-subtle border border-info/30 rounded-md px-3 py-2">
      <Loader2 size={14} className="text-info flex-shrink-0 animate-spin motion-reduce:animate-none" aria-hidden="true" />
      {text}
    </p>
  )
}
