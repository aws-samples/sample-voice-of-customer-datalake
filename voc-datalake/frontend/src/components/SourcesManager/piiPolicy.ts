/**
 * @fileoverview Copy for the PII policies, shared by the profile editor and the
 * feedback badges. A Record, so every policy the contract has gets a label.
 *
 * @module components/SourcesManager/piiPolicy
 */
import { PII_POLICIES } from '../../api/sourceProfilesApi'
import type { SourceProfile } from '../../api/sourceProfilesApi'
import type { PiiPolicy } from '../../api/types'

export const PII_COPY: Record<PiiPolicy, { labelKey: string; hintKey: string }> = {
  allow: { labelKey: 'components:sourcesManager.pii.allow', hintKey: 'components:sourcesManager.pii.allowHint' },
  redact: { labelKey: 'components:sourcesManager.pii.redact', hintKey: 'components:sourcesManager.pii.redactHint' },
  summary_only: { labelKey: 'components:sourcesManager.pii.summary_only', hintKey: 'components:sourcesManager.pii.summaryOnlyHint' },
}

export function isPiiPolicy(value: string): value is PiiPolicy {
  return PII_POLICIES.some((p) => p === value)
}

/** The profile with the enrichment model's name and address pass on (8.00.00), or without the field: the server
 *  stores it only when on (lambda/shared/source_profiles.py), so a draft switched on and off again is unchanged. */
export function withModelPass(profile: SourceProfile, on: boolean): SourceProfile {
  if (on) return { ...profile, pii_llm: true }
  const copy = { ...profile }
  delete copy.pii_llm
  return copy
}

/** What the retention field starts at when "keep forever" is unticked. */
export const DEFAULT_RETENTION_DAYS = 365
