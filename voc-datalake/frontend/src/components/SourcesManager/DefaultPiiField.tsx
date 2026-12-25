/**
 * @fileoverview Sources without a profile (7.122.00): the scope's default PII policy, one radio per policy with its
 * hint, above the profiles and saved with them. While no default is saved the field says why it reads as it does: a
 * deployment created before 7.122.00 keeps personal data until an admin chooses (new deployments redact by default),
 * a workspace redacts.
 *
 * @module components/SourcesManager/DefaultPiiField
 */
import { useId } from 'react'
import { useTranslation } from 'react-i18next'
import { Info } from 'lucide-react'
import { PII_POLICIES } from '../../api/sourceProfilesApi'
import type { PiiPolicy } from '../../api/types'
import { PII_COPY } from './piiPolicy'

/** Whose legacy default the field shows while none is saved; null once one is. */
export type LegacyDefault = 'deployment' | 'workspace' | null

export default function DefaultPiiField({ value, legacy, onChange }: Readonly<{
  value: PiiPolicy; legacy: LegacyDefault; onChange: (pii: PiiPolicy) => void
}>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourcesManager' })
  const { t: tAll } = useTranslation()
  const name = useId()
  return (
    <fieldset className="rounded-lg border border-border p-3 sm:p-4 space-y-2">
      <legend className="px-1 text-sm font-semibold tracking-tight text-text-strong">{t('defaultPii.legend')}</legend>
      <p className="text-xs text-muted">{t('defaultPii.description')}</p>
      {legacy !== null && (
        <p role="note" className="flex items-start gap-2 rounded-lg border border-info/30 bg-info-subtle p-3 text-[13px] text-text">
          <Info size={16} className="mt-0.5 shrink-0 text-info" aria-hidden="true" />
          {t(legacy === 'deployment' ? 'defaultPii.legacyDeployment' : 'defaultPii.legacyWorkspace')}
        </p>
      )}
      <div className="space-y-2">
        {PII_POLICIES.map((policy) => (
          <div key={policy} className="flex items-start gap-2">
            <input id={`${name}-${policy}`} type="radio" className="mt-1" name={name} value={policy} checked={value === policy}
              aria-describedby={`${name}-${policy}-hint`} onChange={() => onChange(policy)} />
            <div>
              <label htmlFor={`${name}-${policy}`} className="block text-sm text-text">{tAll(PII_COPY[policy].labelKey)}</label>
              <p id={`${name}-${policy}-hint`} className="text-xs text-muted">{tAll(PII_COPY[policy].hintKey)}</p>
            </div>
          </div>
        ))}
      </div>
    </fieldset>
  )
}
