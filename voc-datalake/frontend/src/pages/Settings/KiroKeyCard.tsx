/**
 * @fileoverview Administration → Engineering agents → Kiro CLI (`#kiro`, 7.615.00; the models note's section 6), and
 * since 8.00.00 a workspace's Workspace settings page for its admins (each scope has its own key, the request's
 * `X-Workspace-Id`; shared/agents_engineering_kiro_routes.py): whether the scope's Kiro API key is stored (its last four characters, who stored it and when), a password box to store
 * or replace it (`PUT /agents/engineering/kiro-key`) and Remove behind a confirm (`DELETE`), and the models the key's
 * last listing named, or why it read none, and Refresh models (slice D2b-2: a store lists them too; one listing at a
 * time, the card read again while it runs). The key is never shown back: the box is cleared once it is saved. A failure says the server's
 * words, a change that went through but whose record failed included. The model names are matched by their spelling,
 * unverified since the 3.10.2 listing of 12-14, and the card says so. (8.00.00) The administrator who asked for a
 * listing hears its end pushed (a `kiro_models` notice on their `runs` channel, from the inbox router: docs/realtime.md)
 * and the card reads its state again at once; the 15 s read stays the fallback.
 * @module pages/Settings/KiroKeyCard
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, CircleDashed, RefreshCw, Terminal } from 'lucide-react'
import { useEffect, useRef } from 'react'
import { useTranslation } from 'react-i18next'
import { engineeringKiroApi, KIRO_KEY, kiroKeys } from '../../api/engineeringKiroApi'
import type { KiroState } from '../../api/engineeringKiroApi'
import { engineeringRegistryKeys } from '../../api/engineeringRegistryApi'
import LoadFailed from '../../components/LoadFailed/LoadFailed'
import SecretKeyForm from '../../components/SecretKeyForm/SecretKeyForm'
import { serverReason } from '../../lib/errors'
import { realtimePollInterval, useRealtimeJobRefresh } from '../../realtime/jobRefresh'
import { useConfigStore } from '../../store/configStore'
import { formatDateTime } from '../../utils/dateUtils'
import { SectionHeader } from '../Company/ContextParts'

/** How often the card reads the key's state again while a listing is under way (already the pushed views' fallback). */
const LISTING_POLL_MS = 15_000
/** A listing's end notice (lambda/engineering/bus/notices.py `KIRO_MODELS_JOB_TYPE`). */
const KIRO_MODELS_JOB_TYPE = 'kiro_models'

function KeyStatus({ state }: Readonly<{ state: KiroState }>) {
  const { t } = useTranslation('settings')
  if (!state.set) {
    return <span className="badge badge-muted"><CircleDashed size={12} aria-hidden="true" />{t('kiroCard.notSet')}</span>
  }
  return (
    <span className="badge badge-ok">
      <CheckCircle2 size={12} aria-hidden="true" />{t('kiroCard.set', { last4: state.last4 ?? '' })}
    </span>
  )
}

/** Who stored or removed the key and when, and what its last listing named. */
function KeyFacts({ state }: Readonly<{ state: KiroState }>) {
  const { t, i18n } = useTranslation('settings')
  const by = state.set ? state.stored_by : state.removed_by
  const at = state.set ? state.stored_at : state.removed_at
  return (
    <div className="space-y-2 text-xs text-muted">
      {by !== null && at !== null ? (
        <p>{t(state.set ? 'kiroCard.storedBy' : 'kiroCard.removedBy', { who: by, when: formatDateTime(at, i18n.language) })}</p>
      ) : null}
      {state.models.length > 0 ? (
        <div>
          <p>{t('kiroCard.listed', { when: formatDateTime(state.listed_at, i18n.language) })}</p>
          <ul className="mt-1 flex flex-wrap gap-1" aria-label={t('kiroCard.listedLabel')}>
            {state.models.map((model) => <li key={model} className="badge badge-muted font-mono">{model}</li>)}
          </ul>
        </div>
      ) : <p>{state.unread === null ? t('kiroCard.notListed') : t('kiroCard.listingUnread', { reason: state.unread })}</p>}
      {state.set ? <RefreshModels state={state} /> : null}
      <p className="max-w-prose">{t('kiroCard.namesNote')}</p>
    </div>
  )
}

/** Refresh models (slice D2b-2): the key's models listed again by the runtime, one listing at a time; while one is
 * under way the button waits and the card says so (its state read again every 15 s, until it ends). */
function RefreshModels({ state }: Readonly<{ state: KiroState }>) {
  const { t } = useTranslation('settings')
  const queryClient = useQueryClient()
  const refresh = useMutation({
    mutationFn: engineeringKiroApi.refresh,
    onSuccess: () => { void queryClient.invalidateQueries({ queryKey: kiroKeys.state() }) },
  })
  return (
    <div className="flex flex-wrap items-center gap-2">
      <button type="button" className="btn btn-secondary btn-sm" disabled={state.under_way || refresh.isPending}
        onClick={() => refresh.mutate()}>
        <RefreshCw size={14} aria-hidden="true" className={state.under_way ? 'motion-safe:animate-spin' : undefined} />
        {t('kiroCard.refresh')}
      </button>
      <span aria-live="polite">{state.under_way ? t('kiroCard.refreshing') : null}</span>
      {refresh.isError ? (
        <p role="alert" className="text-xs text-danger">{serverReason(refresh.error) ?? t('kiroCard.refreshFailed')}</p>
      ) : null}
    </div>
  )
}

function KeyForm({ state }: Readonly<{ state: KiroState }>) {
  const { t } = useTranslation('settings')
  const queryClient = useQueryClient()
  /** Store the answer as the key's state, read it again (a store asks for the key's listing, which the GET then says
   * is under way), and read the Registry again (its roles' Kiro picks follow the listing). */
  const record = (answer: KiroState) => {
    queryClient.setQueryData(kiroKeys.state(), answer)
    void queryClient.invalidateQueries({ queryKey: kiroKeys.state() })
    void queryClient.invalidateQueries({ queryKey: engineeringRegistryKeys.all() })
  }
  return (
    <SecretKeyForm stored={state.set} pattern={KIRO_KEY} store={(value) => engineeringKiroApi.store(value)}
      remove={() => engineeringKiroApi.remove()} onSaved={record} onRemoved={record}
      failed={(which, reason) => reason ?? t(which === 'save' ? 'kiroCard.saveFailed' : 'kiroCard.removeFailed')}
      labels={{
        key: t('kiroCard.keyLabel'), placeholder: t('kiroCard.placeholder'),
        replacePlaceholder: t('kiroCard.replacePlaceholder'), save: t('kiroCard.save'), remove: t('kiroCard.remove'),
        saved: t('kiroCard.saved'), removed: t('kiroCard.removed'), invalid: t('kiroCard.invalidKey'),
        removeTitle: t('kiroCard.removeTitle'), removeMessage: t('kiroCard.removeMessage'),
      }} />
  )
}

/** Once a listing that was under way has ended, the Registry is read again, so each role's Kiro line shows the
 * pick the new listing gives (7.615.00's commit review: the role lines stayed stale). */
function useRegistryAfterListing(underWay: boolean): void {
  const queryClient = useQueryClient()
  const wasUnderWay = useRef(underWay)
  useEffect(() => {
    if (wasUnderWay.current && !underWay) void queryClient.invalidateQueries({ queryKey: engineeringRegistryKeys.all() })
    wasUnderWay.current = underWay
  }, [underWay, queryClient])
}

export default function KiroKeyCard() {
  const { t } = useTranslation('settings')
  const configured = useConfigStore((s) => s.config.apiEndpoint) !== ''
  const read = useQuery({
    queryKey: kiroKeys.state(), queryFn: engineeringKiroApi.state, enabled: configured,
    // (read again only while a listing is under way: it ends within its 15-minute cap)
    refetchInterval: (query) => (query.state.data?.under_way === true ? realtimePollInterval(LISTING_POLL_MS) : false),
  })
  const underWay = read.data?.under_way === true
  // (8.00.00) the listing's end, pushed to whoever asked for it: read at once, not on the next 15 s read
  useRealtimeJobRefresh({ jobType: KIRO_MODELS_JOB_TYPE }, [kiroKeys.state()], underWay)
  useRegistryAfterListing(underWay)
  return (
    <section className="card space-y-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <SectionHeader icon={Terminal} title={t('kiroCard.title')} description={t('kiroCard.description')} />
        {read.data ? <KeyStatus state={read.data} /> : null}
      </div>
      {read.isError ? (
        <LoadFailed message={t('kiroCard.unread')} onRetry={() => { void read.refetch() }} retrying={read.isFetching} />
      ) : null}
      {read.data ? (
        <>
          <KeyForm state={read.data} />
          <KeyFacts state={read.data} />
        </>
      ) : null}
    </section>
  )
}
