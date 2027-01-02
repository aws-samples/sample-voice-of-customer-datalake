/**
 * @fileoverview One source profile: label, PII policy, retention (with its legal
 * basis, flagged when a period saved before 6.00.00 has none), whether it is
 * restricted, the enrichment model's name and address pass for other languages (8.00.00, a redacting policy only),
 * and the dimension values and tags every review from it gets.
 * A workspace's own profile (its settings page, since 7.08.00) offers no
 * retention or Radar field: the platform's window applies to its items (7.133.00). While the platform's windows
 * cannot be loaded (`windowsUnavailable`), the deployment's profile shows why instead of its retention field.
 *
 * @module components/SourcesManager/SourceProfileEditor
 */
import { useId } from 'react'
import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { AlertTriangle, Lock } from 'lucide-react'
import LegalBasisField from '../LegalBasisField/LegalBasisField'
import { RemoveRowButton } from '../DraftSaveBar/DraftParts'
import { MAX_RETENTION_DAYS, MIN_RETENTION_DAYS, PII_POLICIES } from '../../api/sourceProfilesApi'
import DimensionValuesFields from '../DimensionFields/DimensionValuesFields'
import TagsField from '../DimensionFields/TagsField'
import SwitchField from '../SwitchField/SwitchField'
import RadarSourceField from './RadarSourceField'
import type { Dimension } from '../../api/dimensionsSchema'
import type { SourceProfile } from '../../api/sourceProfilesApi'
import { PII_COPY, isPiiPolicy, withModelPass } from './piiPolicy'
import { sourceLabel } from '../../utils/displayLabels'
import { useCurrentWorkspace } from '../../workspace/currentWorkspace'
import { useConfigScope } from '../../workspace/configScope'
import { Tooltip } from '../Tooltip/Tooltip'

interface SourceProfileEditorProps {
  profile: SourceProfile
  keepForever: boolean
  /** The days input as typed (validated by the manager). */
  retentionText: string
  dimensions: readonly Dimension[]
  onChange: (profile: SourceProfile) => void
  onRetentionChange: (change: { keepForever?: boolean; retentionText?: string }) => void
  onTagsValidityChange: (valid: boolean) => void
  onRemove: () => void
  /** The platform's windows could not be loaded: no retention field (the rest of the profile stays editable). */
  windowsUnavailable?: boolean
}

/** A retention period's legal basis (also the windows' own editor's, RetentionWindowsEditor.tsx). */
export function RetentionBasis({ profile, onChange }: Readonly<{
  profile: SourceProfile; onChange: (profile: SourceProfile) => void
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourcesManager' })
  const basis = profile.retention_legal_basis ?? ''
  // A period stored without a basis (saved before 6.00.00) still runs; saving now needs one.
  const missing = profile.retention_days !== null && profile.retention_legal_basis === null
  return (
    <div className="space-y-1">
      {missing && (
        <p role="alert" className="flex items-start gap-2 text-xs text-warn">
          <AlertTriangle size={14} aria-hidden="true" className="mt-0.5 flex-shrink-0" />{t('retentionBasisMissing')}
        </p>
      )}
      <LegalBasisField value={basis} hint={t('retentionBasisHint')}
        onChange={(value) => onChange({ ...profile, retention_legal_basis: value.trim() === '' ? null : value })} />
    </div>
  )
}

/** Keep forever, or the days (also the windows' own editor's, RetentionWindowsEditor.tsx). */
export function RetentionField({ keepForever, retentionText, onChange, children }: Readonly<{
  keepForever: boolean; retentionText: string; onChange: SourceProfileEditorProps['onRetentionChange']
  /** The period's legal basis field, shown with the days. */
  children: ReactNode
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourcesManager' })
  const id = useId()
  return (
    <div className="space-y-1">
      <label className="flex items-center gap-2 text-sm text-text">
        <input type="checkbox" checked={keepForever} onChange={(e) => onChange({ keepForever: e.target.checked })} />
        {t('keepForever')}
      </label>
      {!keepForever && (
        <div>
          <label htmlFor={id} className="block text-xs font-medium text-text mb-1">{t('retentionLabel')}</label>
          <input
            id={id}
            type="number"
            inputMode="numeric"
            min={MIN_RETENTION_DAYS}
            max={MAX_RETENTION_DAYS}
            value={retentionText}
            onChange={(e) => onChange({ retentionText: e.target.value })}
            className="input font-mono w-32"
          />
          <p className="text-xs text-muted mt-1">{t('retentionHint', { min: MIN_RETENTION_DAYS, max: MAX_RETENTION_DAYS })}</p>
        </div>
      )}
      {!keepForever && children}
    </div>
  )
}

export default function SourceProfileEditor({
  profile, keepForever, retentionText, dimensions, onChange, onRetentionChange, onTagsValidityChange, onRemove,
  windowsUnavailable = false,
}: Readonly<SourceProfileEditorProps>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourcesManager' })
  const { t: tAll } = useTranslation()
  // A workspace's own profile (its settings page), not Administration's deployment profile (workspace/configScope.ts).
  const workspace = useCurrentWorkspace()
  const inWorkspace = useConfigScope() === 'workspace' && workspace !== null
  const labelId = useId()
  const piiId = useId()
  return (
    <section className="rounded-lg border border-border p-3 sm:p-4 space-y-3" aria-label={sourceLabel(profile.id, [profile])}>
      <div className="flex items-center justify-between gap-2">
        <h4 className="text-sm font-semibold tracking-tight text-text-strong flex items-center gap-2">
          {profile.restricted && <Lock size={14} className="text-warn" aria-hidden="true" />}
          {/* The label a person reads; the stored id stays a tooltip (live finding: `radar_example_air radar_example_air`). */}
          <Tooltip kind="description" content={profile.id}>
            <span>{sourceLabel(profile.id, [profile])}</span>
          </Tooltip>
        </h4>
        <RemoveRowButton label={t('removeProfile', { name: sourceLabel(profile.id, [profile]) })} onRemove={onRemove} />
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        <div>
          <label htmlFor={labelId} className="block text-xs font-medium text-text mb-1">{t('labelLabel')}</label>
          <input id={labelId} type="text" value={profile.label} onChange={(e) => onChange({ ...profile, label: e.target.value })} className="input" />
        </div>
        <div>
          <label htmlFor={piiId} className="block text-xs font-medium text-text mb-1">{t('piiLabel')}</label>
          <select
            id={piiId}
            value={profile.pii}
            onChange={(e) => { if (isPiiPolicy(e.target.value)) onChange({ ...profile, pii: e.target.value }) }}
            className="select"
          >
            {PII_POLICIES.map((p) => <option key={p} value={p}>{tAll(PII_COPY[p].labelKey)}</option>)}
          </select>
          <p className="text-xs text-muted mt-1">{tAll(PII_COPY[profile.pii].hintKey)}</p>
        </div>
      </div>
      {/* A workspace's profile sets no retention window and no Radar brand (the server refuses both): the
          platform's window applies to its items, and a workspace names a Radar brand on its scrapers, connectors,
          review pages and uploads (its own brand list), never on a profile. */}
      {inWorkspace && <p className="text-xs text-muted">{tAll('workspaces.config.retentionDeployment')}</p>}
      {!inWorkspace && windowsUnavailable && <p className="text-xs text-muted">{t('windowsUnavailable')}</p>}
      {!inWorkspace && !windowsUnavailable && (
        <RetentionField keepForever={keepForever} retentionText={retentionText} onChange={onRetentionChange}>
          <RetentionBasis profile={profile} onChange={onChange} />
        </RetentionField>
      )}
      <SwitchField checked={profile.restricted} onChange={(restricted) => onChange({ ...profile, restricted })} label={t('restrictedLabel')} hint={t('restrictedHint')} />
      {/* (8.00.00) Only a redacting policy redacts: under `allow` the pass has nothing to do. */}
      {profile.pii !== 'allow' && (
        <SwitchField checked={profile.pii_llm === true} onChange={(on) => onChange(withModelPass(profile, on))}
          label={t('modelPassLabel')} hint={t('modelPassHint')} />
      )}
      {!inWorkspace && <RadarSourceField profile={profile} />}
      {dimensions.length > 0 && (
        <div>
          <p className="text-xs font-medium text-text mb-2">{t('defaultsTitle')}</p>
          <DimensionValuesFields
            dimensions={dimensions}
            value={profile.dimension_defaults}
            onChange={(defaults) => onChange({ ...profile, dimension_defaults: defaults })}
            emptyLabel={t('noDefault')}
          />
        </div>
      )}
      <TagsField tags={profile.tags} onChange={(tags) => onChange({ ...profile, tags })} onValidityChange={onTagsValidityChange} />
    </section>
  )
}
