/**
 * @fileoverview The model check as Administration -> AI models says it (`GET /settings/model`'s `model_check`): when
 * it last ran, whether it is this release's, past its day or under way, whether it is turned off for the deployment,
 * and an administrator's Check again (`POST /settings/model/check`: 202 started, 409 one under way, 503 not started),
 * its answer said while it is true, in one live region that is always there. The page re-reads the answer while a
 * check runs (AiModelSection.tsx). The lists below it hold only the models the check passes (lambda/shared/model_pick.py).
 *
 * @module pages/Settings/ModelCheckStatus
 */
import { useEffect, useId, useRef } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Loader2, RefreshCw } from 'lucide-react'
import { api } from '../../api/client'
import { modelSettingsKey } from '../../api/queryKeys'
import { HTTP_CONFLICT, messageKeyForStatus } from '../../api/apiErrorStatus'
import { formatDateTime } from '../../utils/dateUtils'
import type { ModelCheckSummary } from '../../api/modelSettingsSchema'

/** Check again's refusals, by status (apiErrorStatus.ts); any other: not started. */
const START_REFUSALS = [{ status: HTTP_CONFLICT, messageKey: 'aiModel.check.alreadyRunning' }]
const NOT_STARTED = { messageKey: 'aiModel.check.notStarted' }

/** The summary's one line: why the lists read as they do now. */
function useSummaryLine(check: ModelCheckSummary): string {
  const { t, i18n } = useTranslation('settings')
  if (!check.enforced) return t('aiModel.check.enforcementOff')
  if (!check.read) return t('aiModel.check.unread')
  if (check.checked_at === null) return t('aiModel.check.never')
  if (check.this_release === false) return t('aiModel.check.otherRelease')
  const when = formatDateTime(new Date(check.checked_at * 1000), i18n.language)
  return check.expired === true ? t('aiModel.check.expired', { when }) : t('aiModel.check.checkedAt', { when })
}

/** What Check again's answer says while it is true: started, or one under way, only while the check runs; not
 *  started until the next try. */
function useStartedText(error: unknown, done: boolean, running: boolean): string | null {
  const { t } = useTranslation('settings')
  if (error !== null) {
    const key = messageKeyForStatus(error, START_REFUSALS, NOT_STARTED)
    const stillTrue = key === NOT_STARTED.messageKey || running
    return stillTrue ? t(key) : null
  }
  return done && running ? t('aiModel.check.started') : null
}

/** `canCheckAgain` false: the summary only (inside a workspace, for its admins outside the deployment's `admins`). */
export default function ModelCheckStatus({ check, canCheckAgain = true }: Readonly<{
  check: ModelCheckSummary; canCheckAgain?: boolean
}>) {
  const { t } = useTranslation('settings')
  const queryClient = useQueryClient()
  const start = useMutation({
    mutationFn: () => api.startModelCheck(),
    onSettled: async () => { await queryClient.invalidateQueries({ queryKey: modelSettingsKey() }) },
  })
  const statusId = useId()
  // Check again's answer is the check it started's: once that check lands, it is said no more (a later one a read
  // starts is only "under way").
  const { reset } = start
  const wasRunning = useRef(check.under_way)
  useEffect(() => {
    if (wasRunning.current && !check.under_way) reset()
    wasRunning.current = check.under_way
  }, [check.under_way, reset])
  const line = useSummaryLine(check)
  const answer = useStartedText(start.error, start.isSuccess, check.under_way)
  const underWay = check.under_way || start.isPending
  const said = answer ?? (underWay ? t('aiModel.check.underWay') : '')
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 mb-4 rounded-md border border-border p-3"
      data-testid="model-check-status">
      <div className="min-w-0">
        <p className="text-sm text-text-strong">{line}</p>
        <p id={statusId} role="status" className="text-xs text-muted mt-1 empty:mt-0">{said}</p>
      </div>
      {check.enforced && canCheckAgain && (
        <button type="button" className="btn btn-secondary btn-sm" disabled={underWay} aria-busy={start.isPending}
          aria-describedby={underWay ? statusId : undefined} onClick={() => start.mutate()}>
          {start.isPending ? <Loader2 size={14} className="animate-spin" aria-hidden="true" />
            : <RefreshCw size={14} aria-hidden="true" />}
          {t('aiModel.check.checkAgain')}
        </button>
      )}
    </div>
  )
}
