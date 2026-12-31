/**
 * @fileoverview A run held at its cap (it waits at the `budget` decision point): **Raise its caps** (8.00.00, G204;
 * api/engineeringCurationApi.ts `raiseCaps`). The cost so far against its cap, then a new cost cap and, when wanted, a
 * new token cap, with the administrator's reason (required). The server raises only up, never past the deployment's
 * own caps (it says which in its refusal) nor, with the hard cap on, past what the run's flow has left this month, and
 * records who, when and why. Nothing resumes here: the run's Resume, in its controls, goes on.
 *
 * @module pages/Agents/RunWorkspace/RunCapsRaise
 */
import { useId, useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { engineeringCurationApi } from '../../../api/engineeringCurationApi'
import { engineeringRunsKeys } from '../../../api/engineeringRunsApi'
import { serverReason } from '../../../lib/errors'
import { formatDecimal } from '../../../utils/numberFormat'
import type { CapsRaise } from '../../../api/engineeringCurationApi'

/** A reason's length (shared/agents_engineering_caps_routes.py MAX_REASON). */
const MAX_REASON = 500

/** A cap field's value: undefined when left empty, null when typed but not a positive number (whole for tokens). */
function capOf(typed: string, whole: boolean): number | null | undefined {
  if (typed.trim() === '') return undefined
  const value = Number(typed)
  const fits = whole ? Number.isInteger(value) : Number.isFinite(value)
  return fits && value > 0 ? value : null
}

/** The raise the form holds: each cap given as a positive number, at least one, and a reason; null while a typed cap
 *  does not read as one (never sent without it: the run would stay held at that cap with nothing said). */
function raiseOf(cost: string, tokens: string, reason: string): CapsRaise | null {
  const costValue = capOf(cost, false)
  const tokenValue = capOf(tokens, true)
  if (costValue === null || tokenValue === null) return null
  const raise: CapsRaise = { reason: reason.trim() }
  if (costValue !== undefined) raise.max_cost_usd = costValue
  if (tokenValue !== undefined) raise.max_tokens = tokenValue
  const some = raise.max_cost_usd !== undefined || raise.max_tokens !== undefined
  return some && raise.reason !== '' ? raise : null
}

export function RunCapsRaise({ runId, spent, cap }: Readonly<{
  runId: string
  /** The run's cost so far and its cost cap, in USD, as its overview gives them (null when unsaid). */
  spent: number | null
  cap: number | null
}>) {
  const { t, i18n } = useTranslation('agents')
  const usd = (value: number | null): string => value === null ? '—' : formatDecimal(value, i18n.language, 2)
  const queryClient = useQueryClient()
  const costId = useId()
  const tokensId = useId()
  const reasonId = useId()
  const [cost, setCost] = useState('')
  const [tokens, setTokens] = useState('')
  const [reason, setReason] = useState('')
  const raise = useMutation({
    mutationFn: (body: CapsRaise) => engineeringCurationApi.raiseCaps(runId, body),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: engineeringRunsKeys.overview(runId) }),
  })
  const body = raiseOf(cost, tokens, reason)
  return (
    <form className="card space-y-2" aria-label={t('curation.caps.title')}
      onSubmit={(event) => { event.preventDefault(); if (body !== null) raise.mutate(body) }}>
      <h2 className="text-sm font-medium text-text-strong">{t('curation.caps.title')}</h2>
      {spent !== null && cap !== null && (
        <p className="text-sm text-muted">{t('curation.caps.spent', { spent: usd(spent), cap: usd(cap) })}</p>
      )}
      <div className="flex flex-wrap gap-3">
        <div>
          <label htmlFor={costId} className="block text-[12px] font-semibold text-muted">{t('curation.caps.cost')}</label>
          <input id={costId} className="input w-32" inputMode="decimal" value={cost} onChange={(event) => { setCost(event.target.value) }} />
        </div>
        <div>
          <label htmlFor={tokensId} className="block text-[12px] font-semibold text-muted">{t('curation.caps.tokens')}</label>
          <input id={tokensId} className="input w-40" inputMode="numeric" value={tokens} onChange={(event) => { setTokens(event.target.value) }} />
        </div>
      </div>
      <label htmlFor={reasonId} className="block text-[12px] font-semibold text-muted">{t('curation.caps.reason')}</label>
      <textarea id={reasonId} className="input w-full" rows={2} maxLength={MAX_REASON} value={reason}
        onChange={(event) => { setReason(event.target.value) }} />
      <p className="text-[12px] text-muted">{t('curation.caps.hint')}</p>
      <button type="submit" className="btn btn-primary btn-sm" disabled={body === null || raise.isPending}>{t('curation.caps.send')}</button>
      <p role="status" className="text-sm">
        {raise.isSuccess && t('curation.caps.raised', {
          cost: usd(raise.data.caps.max_cost_usd), ceiling: usd(raise.data.ceiling.max_cost_usd),
        })}
      </p>
      {raise.isError && (
        <p role="alert" className="text-sm text-danger">
          {t('curation.caps.refused', { reason: serverReason(raise.error) ?? t('curation.retry') })}
        </p>
      )}
    </form>
  )
}
