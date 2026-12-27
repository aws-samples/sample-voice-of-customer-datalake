/**
 * @fileoverview An erasure job's participants part, resolved by an admin (8.00.00; api/erasureResolutionApi.ts,
 * lambda/shared/erasure_resolution.py, docs/source-policies.md).
 *
 * A completed erasure by email whose participants part the worker could not finish (`participants_complete: false`,
 * after its own retry passes) shows a "Resolve with a reason" control: the admin states why (a ticket, what was mended
 * by hand), never the person's name or address, and the server records it for good before the job says so. A
 * resolved job shows who resolved it, when and why, and asks for no participants rerun (erasureOutcome.ts).
 *
 * @module components/SourcesManager/erasureResolution
 */
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { HeaderScope } from '../../api/baseUrl'
import { MAX_RESOLUTION_REASON_CHARS, resolveErasureParticipants } from '../../api/erasureResolutionApi'
import { erasureJobsKey } from '../../api/sourceProfilesApi'
import type { ErasureJob } from '../../api/sourceProfilesApi'
import { errorReason } from './useErasureJobs'

/** The scope a job's request is sent in: its own workspace's, or the deployment's. */
function jobScope(job: ErasureJob): HeaderScope {
  return job.workspace_id === undefined ? 'deployment' : { workspaceId: job.workspace_id }
}

/** Whether the job's participants part is left for an admin to resolve: completed, not complete, not resolved. */
export function participantsResolvable(job: ErasureJob): boolean {
  return job.status === 'completed' && job.participants_complete === false && job.participants_resolution === undefined
}

function ResolutionForm({ job, onClose }: Readonly<{ job: ErasureJob; onClose: () => void }>) {
  const { t } = useTranslation('components', { keyPrefix: 'erasure.resolution' })
  const queryClient = useQueryClient()
  const [reason, setReason] = useState('')
  const reasonId = useId()
  const hintId = useId()
  const resolve = useMutation({
    mutationFn: (text: string) => resolveErasureParticipants(job.job_id, text, jobScope(job)),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: erasureJobsKey() })
      onClose()
    },
  })
  const trimmed = reason.trim()
  return (
    <form className="basis-full space-y-2" onSubmit={(event) => { event.preventDefault(); resolve.mutate(trimmed) }}>
      <label htmlFor={reasonId} className="block text-xs font-medium text-text">{t('reasonLabel')}</label>
      <input id={reasonId} type="text" className="input w-full" value={reason} maxLength={MAX_RESOLUTION_REASON_CHARS}
        aria-describedby={hintId} onChange={(event) => { setReason(event.target.value) }} />
      <p id={hintId} className="text-xs text-muted">{t('reasonHint')}</p>
      {resolve.isError && (
        <p role="alert" className="text-xs text-danger">{t('failed', { reason: errorReason(resolve.error) })}</p>
      )}
      <div className="flex gap-2">
        <button type="submit" className="btn btn-primary" disabled={trimmed === '' || resolve.isPending}>
          {t('submit')}
        </button>
        <button type="button" className="btn btn-secondary" onClick={onClose}>{t('cancel')}</button>
      </div>
    </form>
  )
}

/** The resolution of a job's participants part: who, when and why once resolved; the control while it may be. */
export function ParticipantsResolution({ job }: Readonly<{ job: ErasureJob }>) {
  const { t } = useTranslation('components', { keyPrefix: 'erasure.resolution' })
  const [open, setOpen] = useState(false)
  const resolution = job.participants_resolution
  if (resolution !== undefined) {
    return <span className="basis-full text-text">{t('resolved', { at: resolution.at, reason: resolution.reason })}</span>
  }
  if (!participantsResolvable(job)) return null
  if (open) return <ResolutionForm job={job} onClose={() => { setOpen(false) }} />
  return (
    <div className="basis-full">
      <button type="button" className="btn btn-secondary" onClick={() => { setOpen(true) }}>{t('open')}</button>
    </div>
  )
}
