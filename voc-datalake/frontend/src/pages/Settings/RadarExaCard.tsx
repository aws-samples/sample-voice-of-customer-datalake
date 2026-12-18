/**
 * @fileoverview Administration → Sources → Radar, "Exa (second search index)" (docs/radar.md):
 * whether an Exa API key is stored, a password box to store or replace it
 * (PUT /radar/settings/exa-key) and Remove behind a confirm (DELETE). The key is never shown
 * back: the box is cleared once it is saved and the server only ever says `exa_configured`.
 * Inside a workspace the key is that workspace's own (shared/radar_exa_routes.py), and the card says so.
 * @module pages/Settings/RadarExaCard
 */
import { useQueryClient } from '@tanstack/react-query'
import { CheckCircle2, CircleDashed } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { radarApi, radarKeys } from '../../api/radarApi'
import SecretKeyForm from '../../components/SecretKeyForm/SecretKeyForm'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import type { RadarOverview } from '../../api/radarSchema'

/** radar_handler's key rule: 8-200 letters, digits, '-' or '_'. */
const EXA_KEY = /^[A-Za-z0-9_-]{8,200}$/u

function ExaStatus({ configured }: Readonly<{ configured: boolean }>) {
  const { t } = useTranslation('radar')
  return configured
    ? <span className="badge badge-ok"><CheckCircle2 size={12} aria-hidden="true" />{t('exa.configured')}</span>
    : <span className="badge badge-muted"><CircleDashed size={12} aria-hidden="true" />{t('exa.notConfigured')}</span>
}

export default function RadarExaCard({ configured }: Readonly<{ configured: boolean }>) {
  const { t } = useTranslation('radar')
  const queryClient = useQueryClient()
  const inWorkspace = useCurrentWorkspace() !== null
  /** Store the answer's `exa_configured` on the overview both this card and the Radar page read. */
  const record = (stored: boolean) => {
    queryClient.setQueryData<RadarOverview>(radarKeys.overview(), (old) =>
      (old === undefined ? old : { ...old, settings: { ...old.settings, exa_configured: stored } }))
  }
  return (
    <section aria-labelledby="radar-exa" className="rounded-lg border border-border p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id="radar-exa" className="text-sm font-semibold tracking-tight text-text-strong">{t('exa.title')}</h3>
        <ExaStatus configured={configured} />
      </div>
      <p className="text-xs text-muted max-w-prose">{t('exa.description')}</p>
      {inWorkspace ? <p className="text-xs text-muted max-w-prose">{t('exa.workspaceScope')}</p> : null}
      <SecretKeyForm stored={configured} pattern={EXA_KEY} store={(apiKey) => radarApi.saveExaKey(apiKey)}
        remove={() => radarApi.removeExaKey()} onSaved={record} onRemoved={record}
        failed={(which, reason) => `${t(which === 'save' ? 'exa.saveFailed' : 'exa.removeFailed')} ${reason ?? ''}`}
        labels={{
          key: t('exa.keyLabel'), placeholder: t('exa.placeholder'), replacePlaceholder: t('exa.replacePlaceholder'),
          save: t('exa.save'), remove: t('exa.remove'), saved: t('exa.saved'), removed: t('exa.removed'),
          invalid: t('exa.invalidKey'), removeTitle: t('exa.removeTitle'), removeMessage: t('exa.removeMessage'),
        }} />
    </section>
  )
}
