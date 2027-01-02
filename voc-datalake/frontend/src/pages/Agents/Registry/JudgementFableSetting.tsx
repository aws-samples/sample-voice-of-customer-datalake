/**
 * @fileoverview Agents → Registry: **Use Fable for the judgement seats** (7.616.00; the owner's 2026-12-18 answer):
 * a deployment administrator's switch, off by default. On, the six judgement seats run Fable 5.2 natively where the
 * account's data retention allows it, and on Kiro the listed Fable model once the key's list names one; each seat says
 * what turning it on does here, or why it can't apply. A role's own model choice still wins. Saving says the server's
 * words on a failure.
 * @module pages/Agents/Registry/JudgementFableSetting
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Scale } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { engineeringJudgementApi, judgementKeys } from '../../../api/engineeringJudgementApi'
import type { JudgementFable } from '../../../api/engineeringJudgementApi'
import { engineeringRegistryKeys } from '../../../api/engineeringRegistryApi'
import LoadFailed from '../../../components/LoadFailed/LoadFailed'
import SwitchField from '../../../components/SwitchField/SwitchField'
import { serverReason } from '../../../lib/errors'
import { formatDateTime } from '../../../utils/dateUtils'

function SeatLine({ seat, shown }: Readonly<{ seat: string; shown: JudgementFable['seats'][string] }>) {
  const { t } = useTranslation('agents')
  const runs = shown.model === 'fable' ? 'registry.judgementFable.seatNative' : 'registry.judgementFable.seatKiro'
  const said = shown.applies
    ? t(runs, { model: shown.model ?? '' })
    : t('registry.judgementFable.seatKeeps', { reason: shown.reason ?? '' })
  return (
    <li className="flex flex-wrap gap-x-2 text-xs">
      <span className="font-mono text-text">{seat}</span>
      <span className="text-muted">{said}</span>
    </li>
  )
}

function Setting({ state }: Readonly<{ state: JudgementFable }>) {
  const { t, i18n } = useTranslation('agents')
  const queryClient = useQueryClient()
  const save = useMutation({
    mutationFn: engineeringJudgementApi.set,
    onSuccess: (next: JudgementFable) => {
      queryClient.setQueryData(judgementKeys.state(), next)
      void queryClient.invalidateQueries({ queryKey: engineeringRegistryKeys.all() })
    },
  })
  return (
    <>
      <SwitchField checked={state.on} disabled={save.isPending} onChange={(on) => save.mutate(on)}
        label={t('registry.judgementFable.label')} />
      {state.by !== null && state.at !== null ? (
        <p className="text-xs text-muted">
          {t(state.on ? 'registry.judgementFable.turnedOn' : 'registry.judgementFable.turnedOff',
            { who: state.by, when: formatDateTime(state.at, i18n.language) })}
        </p>
      ) : null}
      <ul className="space-y-1" aria-label={t('registry.judgementFable.seats')}>
        {Object.entries(state.seats).map(([seat, shown]) => <SeatLine key={seat} seat={seat} shown={shown} />)}
      </ul>
      {save.isError ? (
        <p role="alert" className="text-xs text-danger">{serverReason(save.error) ?? t('registry.judgementFable.failed')}</p>
      ) : null}
    </>
  )
}

export function JudgementFableSetting() {
  const { t } = useTranslation('agents')
  const read = useQuery({ queryKey: judgementKeys.state(), queryFn: engineeringJudgementApi.state })
  return (
    <section className="card space-y-2" aria-labelledby="judgement-fable-title">
      <h2 id="judgement-fable-title" className="flex items-center gap-1.5 text-sm font-semibold text-text">
        <Scale size={14} aria-hidden="true" className="text-muted" />{t('registry.judgementFable.title')}
      </h2>
      <p className="max-w-prose text-xs text-muted">{t('registry.judgementFable.description')}</p>
      {read.isError ? (
        <LoadFailed message={t('registry.judgementFable.unread')} onRetry={() => { void read.refetch() }}
          retrying={read.isFetching} />
      ) : null}
      {read.data ? <Setting state={read.data} /> : null}
    </section>
  )
}
