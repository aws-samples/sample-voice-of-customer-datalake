/**
 * @fileoverview Lift a person's refusal to the engineering agents' memory (8.00.00; api/agentMemoryLiftApi.ts,
 * lambda/shared/erasure_lift.py, docs/source-policies.md "The engineering agents").
 *
 * An erasure by email refuses the person to the agents' memory for good (its tombstone is kept: TENETS.md D4). When
 * the person may be remembered again, an admin of the refusal's scope lifts it here: the address and a reason (a
 * ticket or the person's request, never their name or address), recorded for good before the lift. Inside a
 * workspace its admins lift its own refusal; outside one the deployment's admins lift the deployment's. Shown only on a
 * deployment with the engineering agents (runtimeConfig `isEngineeringAvailable`).
 *
 * @module components/SourcesManager/AgentMemoryLift
 */
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useMutation } from '@tanstack/react-query'
import { MAX_LIFT_REASON_CHARS, liftAgentMemoryRefusal } from '../../api/agentMemoryLiftApi'
import { isEngineeringAvailable } from '../../runtimeConfig'
import { errorReason } from './useErasureJobs'

export default function AgentMemoryLift() {
  const { t } = useTranslation('components', { keyPrefix: 'erasure.agentMemoryLift' })
  const [email, setEmail] = useState('')
  const [reason, setReason] = useState('')
  const titleId = useId()
  const emailId = useId()
  const reasonId = useId()
  const hintId = useId()
  const lift = useMutation({
    mutationFn: () => liftAgentMemoryRefusal(email.trim(), reason.trim()),
    onSuccess: () => {
      setEmail('')
      setReason('')
    },
  })
  if (!isEngineeringAvailable()) return null
  return (
    <form className="space-y-2 border-t border-border pt-3" aria-labelledby={titleId}
      onSubmit={(event) => { event.preventDefault(); lift.mutate() }}>
      <h4 id={titleId} className="text-sm font-medium text-text">{t('title')}</h4>
      <p className="text-xs text-muted">{t('description')}</p>
      <label htmlFor={emailId} className="block text-xs font-medium text-text">{t('emailLabel')}</label>
      <input id={emailId} type="email" autoComplete="off" className="input w-full" value={email}
        onChange={(event) => { setEmail(event.target.value) }} />
      <label htmlFor={reasonId} className="block text-xs font-medium text-text">{t('reasonLabel')}</label>
      <input id={reasonId} type="text" className="input w-full" value={reason} maxLength={MAX_LIFT_REASON_CHARS}
        aria-describedby={hintId} onChange={(event) => { setReason(event.target.value) }} />
      <p id={hintId} className="text-xs text-muted">{t('reasonHint')}</p>
      {lift.isError && <p role="alert" className="text-xs text-danger">{t('failed', { reason: errorReason(lift.error) })}</p>}
      {lift.isSuccess && <p role="status" className="text-xs text-text">{t('lifted')}</p>}
      <button type="submit" className="btn btn-secondary"
        disabled={email.trim() === '' || reason.trim() === '' || lift.isPending}>
        {t('submit')}
      </button>
    </form>
  )
}
