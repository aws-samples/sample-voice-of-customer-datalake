/**
 * @fileoverview The editable copy of the source profiles and its checks.
 *
 * Retention is edited as text (an empty field = keep forever) and parsed on
 * save, so a half-typed number never turns into a stored one. A retention
 * period needs its legal basis before the draft can be saved.
 *
 * @module components/SourcesManager/sourceDraft
 */
import {
  MANUAL_IMPORT_SOURCE, MAX_RETENTION_DAYS, MAX_SOURCE_PROFILES, MIN_RETENTION_DAYS, SOURCE_ID_RE, defaultSourceProfile,
} from '../../api/sourceProfilesApi'
import { SCRAPER_CONFIGS_PLUGIN } from '../../plugins/capabilities'
import { sourceKey } from '@stream/tools/source-key'
import { isLegalBasis } from '../../utils/legalBasis'
import { DEFAULT_RETENTION_DAYS } from './piiPolicy'
import type { SourceProfile } from '../../api/sourceProfilesApi'
import type { PiiPolicy } from '../../api/types'

export interface DraftProfile {
  profile: SourceProfile
  keepForever: boolean
  /** The days as typed; read only when `keepForever` is off. */
  retentionText: string
  tagsValid: boolean
}

export function toDraft(profiles: readonly SourceProfile[]): DraftProfile[] {
  return profiles.map((profile) => ({
    profile,
    keepForever: profile.retention_days === null,
    retentionText: profile.retention_days === null ? String(DEFAULT_RETENTION_DAYS) : String(profile.retention_days),
    tagsValid: true,
  }))
}

/** The stored retention of a draft row: null for keep-forever, NaN when the typed days are unusable. */
function parseRetention({ keepForever, retentionText }: Pick<DraftProfile, 'keepForever' | 'retentionText'>): number | null {
  if (keepForever) return null
  const days = retentionText.trim() === '' ? Number.NaN : Number(retentionText)
  return Number.isInteger(days) && days >= MIN_RETENTION_DAYS && days <= MAX_RETENTION_DAYS ? days : Number.NaN
}

/** A Radar row's brand and domains as stored (trimmed, blanks dropped); an ordinary row is unchanged. */
function wireRadar({ radar_brand: brand, radar_domains: domains, ...profile }: SourceProfile): SourceProfile {
  if (brand === undefined) return profile
  return { ...profile, radar_brand: brand.trim(), radar_domains: (domains ?? []).map((d) => d.trim()).filter((d) => d !== '') }
}

export function toWire(draft: readonly DraftProfile[]): SourceProfile[] {
  return draft.map((row) => wireRadar({
    ...row.profile,
    label: row.profile.label.trim() === '' ? row.profile.id : row.profile.label.trim(),
    retention_days: parseRetention(row),
    // A kept-forever source states no basis; a period's basis is sent trimmed (the server requires it).
    retention_legal_basis: row.keepForever ? null : (row.profile.retention_legal_basis ?? '').trim(),
  }))
}

/**
 * The scraper list's plugin's id (its manifest's `capabilities.scraperConfigs`, `@stream/plugin-capabilities`: never a
 * spelled id) is never an item's source: each scraper's reviews carry the SCRAPER'S NAME as `source_platform`
 * (docs/source-policies.md).
 */
const WEB_SCRAPER_PLUGIN_ID = SCRAPER_CONFIGS_PLUGIN

/**
 * Source ids items really carry: every enabled plugin except the web scraper,
 * `feedback_form`, `manual_import`, and each scraper name's key in the id format
 * (`Shop Reviews` → `shop_reviews`, `@stream/tools/source-key`: the profile its
 * reviews bind to, 8.00.00); a name with no key cannot be profiled.
 */
export function knownSourceIds(pluginIds: readonly string[], scraperNames: readonly string[] = []): string[] {
  const plugins = pluginIds.filter((id) => id !== WEB_SCRAPER_PLUGIN_ID)
  const scrapers = scraperNames.flatMap((name) => sourceKey(name) ?? [])
  return [...new Set([...plugins, ...scrapers, 'feedback_form', MANUAL_IMPORT_SOURCE])]
}

/** The id a new profile is saved under for what was typed: the name's key when it is outside the id format
 *  (`Shop Reviews` → `shop_reviews`), so a scraper's own name can be typed; the text as it is when it has none. */
export function newProfileId(typed: string): string {
  return sourceKey(typed) ?? typed
}

/** A new profile's draft row, at `pii` (the page passes the new-profile default, api/sourceProfilesApi.ts `newProfilePii`). */
export function newProfile(id: string, pii: PiiPolicy = 'redact'): DraftProfile {
  return { profile: defaultSourceProfile(id, id, pii), keepForever: true, retentionText: String(DEFAULT_RETENTION_DAYS), tagsValid: true }
}

export interface ProfileProblem {
  messageKey: string
  params: Record<string, string | number>
}

const PROBLEMS = {
  tooMany: { messageKey: 'components:sourcesManager.problems.tooMany' },
  retention: { messageKey: 'components:sourcesManager.problems.retention' },
  retentionBasis: { messageKey: 'components:sourcesManager.problems.retentionBasis' },
  tags: { messageKey: 'components:sourcesManager.problems.tags' },
  idFormat: { messageKey: 'components:sourcesManager.problems.idFormat' },
  idDuplicate: { messageKey: 'components:sourcesManager.problems.idDuplicate' },
  idReserved: { messageKey: 'components:sourcesManager.problems.idReserved' },
  idReservedRecords: { messageKey: 'components:sourcesManager.problems.idReservedRecords' },
  radarBrand: { messageKey: 'components:sourcesManager.problems.radarBrand' },
} as const

/** The first thing stopping a save, or null. */
export function draftProblem(draft: readonly DraftProfile[]): ProfileProblem | null {
  if (draft.length > MAX_SOURCE_PROFILES) return { messageKey: PROBLEMS.tooMany.messageKey, params: { max: MAX_SOURCE_PROFILES } }
  const badRetention = draft.find((d) => Number.isNaN(parseRetention(d)))
  if (badRetention !== undefined) {
    return { messageKey: PROBLEMS.retention.messageKey, params: { name: badRetention.profile.label, min: MIN_RETENTION_DAYS, max: MAX_RETENTION_DAYS } }
  }
  const noBasis = draft.find((d) => !d.keepForever && !isLegalBasis(d.profile.retention_legal_basis ?? ''))
  if (noBasis !== undefined) return { messageKey: PROBLEMS.retentionBasis.messageKey, params: { name: noBasis.profile.label } }
  const badTags = draft.find((d) => !d.tagsValid)
  if (badTags !== undefined) return { messageKey: PROBLEMS.tags.messageKey, params: { name: badTags.profile.label } }
  const unnamedBrand = draft.find((d) => d.profile.radar_brand?.trim() === '')
  return unnamedBrand === undefined ? null : { messageKey: PROBLEMS.radarBrand.messageKey, params: { name: unnamedBrand.profile.label } }
}

/**
 * The ids a new profile cannot take: their raw folders hold whole-file uploads (the API refuses them too,
 * lambda/shared/source_profiles.py `RESERVED_SOURCE_IDS`; a profile already saved under one may stay).
 */
const RESERVED_SOURCE_IDS: ReadonlySet<string> = new Set(['csv_upload', 'json_upload'])
/**
 * The ids the erasure, retention and delete jobs file their own records under (lambda/shared/source_profiles.py
 * `RECORD_SOURCE_IDS`, which the API refuses; a profile already saved under one may stay). `feature_requests` and
 * `feedback_form` are not here: they are an app's own source, whose profile an admin saves.
 */
const RECORD_SOURCE_IDS: ReadonlySet<string> = new Set([
  'asks', 'participant', 'memory', 'agent_memory_person', 'workspace_projects', 'deployment_projects',
  'workspace_members', 'prioritization', 'unknown',
])

/** Why a new id cannot be added (a translation key), or null. */
export function newIdProblem(id: string, draft: readonly DraftProfile[]): string | null {
  if (!SOURCE_ID_RE.test(id)) return PROBLEMS.idFormat.messageKey
  if (draft.some((d) => d.profile.id === id)) return PROBLEMS.idDuplicate.messageKey
  if (RESERVED_SOURCE_IDS.has(id)) return PROBLEMS.idReserved.messageKey
  if (RECORD_SOURCE_IDS.has(id)) return PROBLEMS.idReservedRecords.messageKey
  return null
}
