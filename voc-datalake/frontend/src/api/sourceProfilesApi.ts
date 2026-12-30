/**
 * @fileoverview Source profiles (data-protection policy per source) and the
 * erasure jobs that remove one person's feedback.
 *
 * - `GET /settings/sources` — admins get every field; everyone else only
 *   `{id, label, restricted}` (enough to name sources in pickers). Both read
 *   through the same lenient schema, so the missing fields take their defaults.
 * - `PUT /settings/sources` (admin) — validated server-side
 *   (`shared/source_profiles.py`). No profile holds a retention window since 7.133.00.
 * - `GET`/`PUT /settings/retention-windows` (the deployment's admins) — every source's retention window and its
 *   legal basis, the platform's retention defaults (`shared/retention_defaults.py`), which every workspace's items
 *   take too. Before the move into default, the Sources editor shows them on the deployment's profiles
 *   (`withWindows`) and saves them first (`windowsOf`), then the profiles; once moved, Administration's
 *   RetentionWindowsEditor saves only the windows.
 * - `POST /settings/erasure` (admin) → 202 `{job}`; `GET` → `{jobs, sources, person_sources}`,
 *   jobs newest first; `sources` null when the server could not read them (never a shortened list); `person_sources`
 *   the sources a person's erasure within a source may name (7.613.00).
 *   Every erasure states its `legal_basis` (required since 6.00.00, ≤ 300 characters); so does a retention window
 *   (`retention_legal_basis`, required by `PUT /settings/retention-windows` with every window, 7.133.00). The erased value is only ever hashed server-side; this
 *   client never stores it either (the form clears it once the job is accepted).
 *   `field: 'source'` erases a whole source: `value` and `confirm` both carry
 *   the source id (the server refuses a mismatch), and `sources` lists the ids
 *   it accepts (docs/source-policies.md → Delete all data from a source).
 *
 * @module api/sourceProfilesApi
 */
import { post, put } from './requestKit'
import { z } from 'zod'
import { fetchApi } from './client'
import type { HeaderScope, RequestScope } from './baseUrl'
import { StringMapSchema, TagsSchema } from './dimensionsSchema'
import { ErasureResolutionSchema } from './erasureResolutionApi'
import { toOptionalFiniteNumber } from './lenientFields'
import { parsedList } from './schemaList'
import type { PiiPolicy } from './types'

export const PII_POLICIES = ['allow', 'redact', 'summary_only'] as const satisfies readonly PiiPolicy[]
export const MAX_SOURCE_PROFILES = 50
/** The platform's cap on retention windows (lambda/shared/retention_defaults.py `MAX_WINDOWS`). */
export const MAX_RETENTION_WINDOWS = 50
export const MIN_RETENTION_DAYS = 30
export const MAX_RETENTION_DAYS = 3650
export const SOURCE_ID_RE = /^[a-z0-9][a-z0-9_-]{0,47}$/
/** The profile id CSV and JSON uploads use when the uploader picks none. */
export const MANUAL_IMPORT_SOURCE = 'manual_import'

export interface SourceProfile {
  id: string
  label: string
  pii: PiiPolicy
  /** null = keep forever. */
  retention_days: number | null
  /** Why items are deleted after `retention_days`; null on a profile saved before 6.00.00 (it keeps running). */
  retention_legal_basis: string | null
  restricted: boolean
  dimension_defaults: Record<string, string>
  tags: string[]
  /** (8.00.00) The enrichment model's name and address pass for languages Comprehend does not read; absent = off. */
  pii_llm?: boolean
  /** Radar source (docs/radar.md): the OTHER brand it tracks; absent on an ordinary source. */
  radar_brand?: string
  /** The tracked brand's own website domains (release search, official links). */
  radar_domains?: string[]
}

/** The Radar fields of a profile, present only when it names a brand. */
function radarFields(brand: string | undefined, domains: string[]): Pick<SourceProfile, 'radar_brand' | 'radar_domains'> {
  return brand === undefined ? {} : { radar_brand: brand, radar_domains: domains }
}

/** A positive whole number of days, else null (= keep forever). */
const retentionField = z.unknown().optional().transform((value): number | null => {
  const days = toOptionalFiniteNumber(value)
  return days !== undefined && Number.isInteger(days) && days > 0 ? days : null
})

const SourceProfileSchema = z.object({
  id: z.string().trim().min(1),
  label: z.string().catch(''),
  pii: z.enum(PII_POLICIES).catch('allow'),
  retention_days: retentionField,
  retention_legal_basis: z.string().trim().min(1).nullable().optional().catch(null).transform((basis) => basis ?? null),
  restricted: z.boolean().catch(false),
  dimension_defaults: StringMapSchema,
  tags: TagsSchema,
  pii_llm: z.literal(true).optional().catch(undefined),
  radar_brand: z.string().trim().min(1).optional().catch(undefined),
  radar_domains: z.array(z.string()).catch([]).optional(),
}).transform(({ radar_brand: brand, radar_domains: domains, pii_llm: modelPass, ...profile }): SourceProfile => ({
  ...profile,
  label: profile.label === '' ? profile.id : profile.label,
  ...(modelPass === true ? { pii_llm: true } : {}),
  ...radarFields(brand, domains ?? []),
}))

const SourcesEnvelopeSchema = z.object({ sources: parsedList(SourceProfileSchema) }).catch({ sources: [] })

export function normalizeSourceProfiles(raw: unknown): SourceProfile[] {
  return SourcesEnvelopeSchema.parse(raw).sources
}

/**
 * A scope's whole source settings as its editors read them (`GET /settings/sources`, 7.122.00): the profiles and
 * the policy of the sources without one.
 */
export interface SourceSettings {
  sources: SourceProfile[]
  /** What a source without a profile gets now: the stored default, else the scope's legacy one (a deployment made
   *  before 7.122.00 `allow`, a workspace `redact`). Null when the answer carries none: everyone but the scope's
   *  editors gets only `{id, label, restricted}`, so nothing about the policies is readable. */
  defaultPii: PiiPolicy | null
  /** Whether the default was saved (by an admin, or a new deployment's creation); false while it is the legacy one. */
  defaultPiiSaved: boolean
  /** The policy a form response gets in this scope (`feedback_form_pii`: the forms source's own profile, else the
   *  scope's default), in every reader's answer, so the form builder's notice reaches everyone who builds a form.
   *  Null when the answer names none (a stored default nobody can read). */
  formsPii: PiiPolicy | null
  /** (8.00.00) The row's version as its editors read it (`etag`), which a save sends back as `base_etag`: a save
   *  made since then is a 409, never replaced by this page's whole list. Absent for everyone else. */
  etag?: string
}

const SourceSettingsSchema = z.object({
  sources: parsedList(SourceProfileSchema),
  default_pii: z.enum(PII_POLICIES).nullable().optional().catch(null),
  default_pii_saved: z.boolean().catch(false),
  feedback_form_pii: z.enum(PII_POLICIES).nullable().optional().catch(null),
  etag: z.string().max(64).optional().catch(undefined),
}).catch({ sources: [], default_pii: null, default_pii_saved: false, feedback_form_pii: null })
  .transform(({ sources, default_pii: pii, default_pii_saved: saved, feedback_form_pii: forms, etag }): SourceSettings => {
    const defaultPii = pii ?? null
    // (a saved flag without a policy says nothing)
    return {
      sources, defaultPii, defaultPiiSaved: defaultPii !== null && saved, formsPii: forms ?? null,
      ...(etag === undefined ? {} : { etag }),
    }
  })

export function normalizeSourceSettings(raw: unknown): SourceSettings {
  return SourceSettingsSchema.parse(raw)
}

/**
 * What a new profile starts at: the scope's saved default, else `redact` (the server's rule for a profile sent
 * without `pii`: lambda/api/settings_handler.py `put_sources_route`, `new_pii=saved or PII_REDACT`), so a source
 * profiled from 7.122.00 on is redacted unless the admin chooses otherwise, old deployments included.
 */
export function newProfilePii({ defaultPii, defaultPiiSaved }: Pick<SourceSettings, 'defaultPii' | 'defaultPiiSaved'>): PiiPolicy {
  return defaultPiiSaved && defaultPii !== null ? defaultPii : 'redact'
}

/**
 * A `PUT /settings/sources` body: `default_pii` only when the admin changed it on this page (absent keeps the stored
 * value), with `default_pii_read`, the default the page read (null: none saved), so the server answers 409 when
 * another admin has saved another since, instead of this page's choice going over theirs.
 */
export interface SourceSettingsWire {
  sources: SourceProfile[]
  default_pii?: PiiPolicy
  default_pii_read?: PiiPolicy | null
  /** (8.00.00) The `etag` the page read: another save since is a 409. */
  base_etag?: string
}

// ── Retention windows (7.133.00) ────────────────────────────────────────────

/** One source's retention window and its legal basis, the platform's (`PLATFORM#retention`). */
export interface RetentionWindow {
  id: string
  retention_days: number
  /** null on a window set before 6.00.00 (it keeps running). */
  retention_legal_basis: string | null
}

/** Strict, unlike the profiles: a window read wrong would be saved back as "keep forever", so an answer that does not
 *  parse throws (the editor then shows the windows as unavailable) rather than dropping an entry. */
const RetentionWindowSchema = z.object({
  id: z.string().regex(SOURCE_ID_RE),
  retention_days: z.number().int().min(MIN_RETENTION_DAYS).max(MAX_RETENTION_DAYS),
  retention_legal_basis: z.string().trim().min(1).nullable().optional().transform((basis) => basis ?? null),
})

const WindowsEnvelopeSchema = z.object({ windows: z.array(RetentionWindowSchema) })

/** The windows `GET`/`PUT /settings/retention-windows` answer; throws on an answer that is not one. */
function normalizeRetentionWindows(raw: unknown): RetentionWindow[] {
  return WindowsEnvelopeSchema.parse(raw).windows
}

/** Whether a windows answer says the upgrade step has finished (`state` `stripped`): only then may a window change. */
function windowsSettled(raw: unknown): boolean {
  return z.object({ state: z.literal('stripped') }).safeParse(raw).success
}

/** Each profile with its source's window from `windows` (none: kept forever): the Sources editor's view. */
export function withWindows(profiles: readonly SourceProfile[], windows: readonly RetentionWindow[]): SourceProfile[] {
  const byId = new Map(windows.map((window) => [window.id, window]))
  return profiles.map((profile) => {
    const window = byId.get(profile.id)
    return { ...profile, retention_days: window?.retention_days ?? null, retention_legal_basis: window?.retention_legal_basis ?? null }
  })
}

/** The windows the profiles set, for `PUT /settings/retention-windows`. */
export function windowsOf(profiles: readonly SourceProfile[]): RetentionWindow[] {
  return profiles.flatMap((profile) => profile.retention_days === null ? [] : [{
    id: profile.id, retention_days: profile.retention_days, retention_legal_basis: profile.retention_legal_basis,
  }])
}

/** The profiles as `PUT /settings/sources` takes them: no window (the server refuses one in a profile). */
function withoutWindows(profiles: readonly SourceProfile[]): SourceProfile[] {
  return profiles.map((profile) => ({ ...profile, retention_days: null, retention_legal_basis: null }))
}

/** A fresh profile with the contract defaults (keep forever, open), at `pii` (default `redact`, {@link newProfilePii}). */
export function defaultSourceProfile(id: string, label = id, pii: PiiPolicy = 'redact'): SourceProfile {
  return {
    id, label, pii, retention_days: null, retention_legal_basis: null, restricted: false,
    dimension_defaults: {}, tags: [],
  }
}

// ── Erasure ─────────────────────────────────────────────────────────────────

/** The person fields of the erasure form. */
// (8.00.00, G85) and a room vote's ballot id (the vote page shows it): the boards' anonymous ballots, never a source.
export const ERASURE_FIELDS = ['author', 'source_id', 'csv_row_id', 'email', 'ballot_id'] as const
export type ErasureField = typeof ERASURE_FIELDS[number]
/** A job's field: a person field, or `source` for a whole-source erasure. */
const SOURCE_ERASURE_FIELD = 'source'
const JOB_FIELDS = [...ERASURE_FIELDS, SOURCE_ERASURE_FIELD] as const
export type ErasureJobField = typeof JOB_FIELDS[number]
/** The worker's phases in order (lambda/jobs/retention/handler.py). */
const ERASURE_PHASES = [
  'registries', 'items', 'form_tests', 'exports', 'radar', 'boards', 'members', 'raw', 'lineage', 'workspace_projects',
  'workspace_lineage', 'participants', 'email_senders', 'agent_memory', 'board_ballots', 'engineering_lineage',
  'room_ballots',
] as const

const ERASURE_STATUSES = ['queued', 'running', 'completed', 'failed'] as const

const count = z.number().int().nonnegative().catch(0)
const optionalText = z.string().min(1).optional().catch(undefined)

const optionalFlag = z.boolean().optional().catch(undefined)

/** A list of keys a job kept (keys only, never content): at most the first 200, `more` when the job holds others
 *  (it keeps no count past them). `files_needing_review`: whole-file uploads that hold erased rows and others, S3
 *  import originals folders (a key ending in `/`), product documents and library items that hold the address, and
 *  (since 7.104.00) a project's product description and proposals that do, by their routes, (since 7.171.00) a
 *  board's scoring setup by its route, and (since 7.178.00) other stored copies an item points at but does not own;
 *  `files_not_checked` (since 7.97.00): the documents an erasure by email could not judge. */
const KeptKeysSchema = z.object({
  count,
  keys: z.array(z.unknown()).catch([]).transform((keys) => keys.filter((key): key is string => typeof key === 'string')),
  more: z.boolean().catch(false),
}).optional().catch(undefined)

/** The review registries check of a run (7.93.00, lambda/jobs/retention/registries.py `RESULTS`). */
const REVIEW_REGISTRIES = ['complete', 'not_backfilled', 'incomplete'] as const
/** Why a run owes its lineage marks (7.97.00, lambda/jobs/retention/registries.py `owed_code`). */
export const LINEAGE_OWED_REASONS = ['not_backfilled', 'incomplete', 'failed_before_marks', 'owe_failed'] as const

/** The counters on a job row only once above 0 (lambda/shared/retention.py `ERASURE_OPTIONAL_COUNTERS`), each absent
 *  reading as 0, beside those the job schema names on its own: boards, members, workspace items, and the two the
 *  panel reads as follow-ups rather than counts (`participant_guards_malformed`, the operator's before any rerun;
 *  `participant_index_rows_kept`, which needs only the rerun). */
const OutcomeCountersSchema = z.object({
  participants_erased: count,
  participants_not_erased: count,
  deleted_export_objects: count,
  project_rows_deidentified: count,
  /** 7.98.00 (3g-pin): the prototype pins whose replies named the address, now "Team member". */
  pin_replies_deidentified: count,
  form_test_responses_deleted: count,
  product_docs_not_checked: count,
  agent_memory_people_erased: count,
  agent_memory_people_refused: count,
  agent_memory_accounts_not_erased: count,
  /** 7.170.00: the prioritization ballots an erasure by email deleted (lambda/jobs/retention/board_ballots.py), and
   *  the accounts that held the address unverified (a follow-up, not a count). */
  board_ballots_erased: count,
  board_ballots_accounts_not_erased: count,
  /** The asks whose sender's address an erasure by email removed (their emails' Reply-To; the deployment's job). */
  ask_senders_cleared: count,
  /** VBF-2: the Radar settings' `updated_by` and the latest scans' `requested_by` an erasure by email took the
   *  person off (lambda/jobs/retention/person_fields.py). */
  radar_people_fields_cleared: count,
  /** VBF-2 part b: the agents' and workflows' fields naming who created, saved, paused, archived or started them. */
  agent_people_fields_cleared: count,
  /** VBF-2 part b2: the agents that ran as the person, turned off and left without an owner. */
  agents_turned_off: count,
  /** 7.473.00: the email inbox's per-sender counter rows of the address an erasure by email deleted (the rows that
   *  existed; lambda/jobs/retention/email_senders.py). */
  email_sender_rows_deleted: count,
  /** 7.498.00 (VBF-2): the personas whose copy no longer names the person as who copied it. */
  persona_copiers_cleared: count,
  /** 7.499.00 (TENETS.md D5): the engineering runs' records that name the erased marker instead of the person, and the
   *  runs naming the person left as they were because they were still under way (7.500.00: only those;
   *  lambda/jobs/retention/engineering_actors.py). */
  engineering_actors_cleared: count,
  engineering_runs_under_way: count,
  /** (7.582.00's landing review) The ended runs that name the person left as they were because a child run they
   *  restarted is still under way and reads their seeds (lambda/jobs/retention/engineering_actors.py), and those
   *  children's ids (`engineering_runs_holding`: the runs to wait for). */
  engineering_runs_held_by_child: count,
  /** 7.582.00 (TENETS.md D5): the versions of those runs' files in the engineering bucket that held data, deleted
   *  (lambda/jobs/retention/engineering_objects.py). */
  engineering_objects_erased: count,
  /** The owner's "Fix it first" (12-13, TENETS.md D5): the voice sessions whose scratch (evidence and transcript parts,
   *  every version) the erasure deleted, their evidence citing what it erased (lambda/jobs/retention/voice_scratch.py). */
  voice_sessions_erased: count,
  /** 8.00.00 (G120, G79): the person's accounts the users API deleted (the app pool's and the board pool's), and the
   *  app accounts its rules kept (the last administrator, platform admin or workspace admin;
   *  lambda/jobs/retention/accounts.py). */
  accounts_deleted: count,
  accounts_refused: count,
  /** 8.00.00 (G104): the +1 delete records whose address-derived id the erasure replaced
   *  (lambda/jobs/retention/support_audit_ids.py). */
  audit_ids_replaced: count,
  engineering_rows_marked: count,
  project_ids_malformed: count,
  unscoped_rows_skipped: count,
  /** 8.00.00 (G90): the rows whose free text the erasure took the address out of (lambda/shared/erasure_redact.py). */
  free_text_redacted: count,
  /** 8.00.00 (G95): the kept Silver versions that alone held the erased value (lambda/jobs/retention/silver_history.py). */
  silver_versions_erased: count,
})
/** Those counters, in the order the panel lists them. */
export const ERASURE_OUTCOME_COUNTERS = OutcomeCountersSchema.keyof().options
export type ErasureOutcomeCounter = typeof ERASURE_OUTCOME_COUNTERS[number]
/** The one code a running job's `waiting_for` names today: it waits for the migration lock
 *  (lambda/jobs/retention/runs.py `WAITING_FOR_MIGRATION`); the schema and the panel's note read this one name. */
export const WAITING_FOR_MIGRATION = 'migration_lock'

const ErasureJobSchema = z.object({
  job_id: z.string().min(1),
  // Unknown reads as failed, like reprocess jobs: never poll forever.
  status: z.enum(ERASURE_STATUSES).catch('failed'),
  field: z.enum(JOB_FIELDS).catch('author'),
  source: optionalText,
  value_hash: z.string().catch(''),
  /** Absent on a job started before 6.00.00. */
  legal_basis: optionalText,
  deleted_items: count,
  deleted_objects: count,
  /** Other brands' reviews (voc-radar) the job deleted. */
  deleted_radar_items: count,
  /** Personas / documents whose cited reviews or board requests were erased, now marked. */
  artifacts_marked: count,
  /** Board requests and +1s an erasure by email de-identified; absent (0) when it touched none. */
  board_items_deidentified: count,
  /** Workspace membership rows whose email and name an erasure by email removed; absent (0) when it touched none. */
  member_rows_deidentified: count,
  /** Of `deleted_items`, the workspaces' items (an erasure of a person and a retention window reach them); absent (0)
   * when it deleted none. */
  deleted_workspace_items: count,
  /** The workspace an erasure in one workspace ran in (its job row, since 7.09.00); absent on the deployment's. */
  workspace_id: optionalText,
  files_needing_review: KeptKeysSchema,
  files_not_checked: KeptKeysSchema,
  engineering_runs_holding: KeptKeysSchema,
  /** An erasure by email without a source, the deployment's (7.48.00): whether it walked the deployment's projects. */
  deployment_projects_walked: optionalFlag,
  /** The same walk begun under 7.98.00, so it reached every prototype pin's replies (3g-pin). */
  pins_walked: optionalFlag,
  /** An erasure by email without a source (7.72.00): whether it looked in voc-participants, and erased everyone there
   *  (nobody refused, no index row kept, no malformed row skipped). */
  participants_walked: optionalFlag,
  participants_complete: optionalFlag,
  /** 8.00.00: an admin's resolution of a participants part the worker could not finish (api/erasureResolutionApi.ts). */
  participants_resolution: ErasureResolutionSchema.optional().catch(undefined),
  participant_guards_malformed: count,
  participant_index_rows_kept: count,
  /** With the engineering agents (7.84.00): whether the run walked their memory and left no account unverified. */
  agent_memory_walked: optionalFlag,
  agent_memory_complete: optionalFlag,
  /** 7.170.00: whether an erasure by email without a source walked the prioritization boards' ballots and left no
   *  account unverified (`board_ballots_complete`, the field its rerun rule reads); absent when the phase did not
   *  apply (no user pool, an older job). */
  board_ballots_walked: optionalFlag,
  board_ballots_complete: optionalFlag,
  /** 7.526.00: whether that walk ended with no engineering run under way naming the person
   *  (`engineering_runs_under_way` 0; the field its own rerun rule reads); absent when the phase did not apply. */
  engineering_runs_complete: optionalFlag,
  /** 7.93.00: the run's review registries check, whether it owes its lineage marks (with why and what happens next,
   *  the server's text) and whether it replayed what an earlier run owed. */
  review_registries: z.enum(REVIEW_REGISTRIES).optional().catch(undefined),
  lineage_owed: optionalFlag,
  incomplete_reason: optionalText,
  lineage_owed_replayed: optionalFlag,
  /** 7.97.00: why the marks are owed as a code the panel translates (registries.py `owed_code`), and the run's
   *  mode (which later run makes them); absent on an older row, which keeps `incomplete_reason`'s words. */
  lineage_owed_reason: z.enum(LINEAGE_OWED_REASONS).optional().catch(undefined),
  lineage_owed_mode: z.enum(['retention', 'erase']).optional().catch(undefined),
  ...OutcomeCountersSchema.shape,
  started_by: z.string().catch(''),
  created_at: z.string().catch(''),
  /** 8.00.00 (FX5): when the worker claimed it; absent while queued and on an older server. */
  started_at: optionalText,
  finished_at: optionalText,
  error: optionalText,
  /** The worker's phase (lambda/jobs/retention/handler.py `_phases`): the registries check, reviews, a form's test
   * responses, exports, Radar reviews, (by email) board requests, memberships, projects, participants, the agents'
   * memory and the prioritization ballots, (whole source) the raw folder, then the lineage marks. */
  phase: z.enum(ERASURE_PHASES).optional().catch(undefined),
  /** 7.332.00: a running job waiting for the migration into the default workspace to finish a step
   *  (lambda/jobs/retention/runs.py `note_waiting`); any other value reads as not waiting. */
  waiting_for: z.enum([WAITING_FOR_MIGRATION]).optional().catch(undefined),
  /** 8.00.00 (FX5): while its exports phase waits for an export that was running to end, until when
   *  (lambda/jobs/retention/runs.py `note_exports_wait`). */
  waiting_until: optionalText,
  /** (8.00.00) The server's report of the row (lambda/shared/erasure_outcome.py), read by
   *  components/SourcesManager/erasureServerReport.ts `reportOf`; absent from an older server. */
  report: z.unknown().optional(),
})

export type ErasureJob = z.infer<typeof ErasureJobSchema>

export function isLiveErasure(job: Pick<ErasureJob, 'status'>): boolean {
  return job.status === 'queued' || job.status === 'running'
}

const JobsEnvelopeSchema = z.object({ jobs: parsedList(ErasureJobSchema) }).catch({ jobs: [] })
const JobEnvelopeSchema = z.object({ job: z.unknown() }).catch({ job: undefined })
const SourcesListSchema = z.object({
  sources: z.array(z.unknown()).catch([]).transform((ids) => ids.filter((id): id is string => typeof id === 'string' && SOURCE_ID_RE.test(id))),
}).catch({ sources: [] })

const PersonSourcesListSchema = z.object({
  person_sources: z.array(z.unknown()).catch([]).transform((ids) => ids.filter((id): id is string => typeof id === 'string' && SOURCE_ID_RE.test(id))),
}).catch({ person_sources: [] })

/** The source ids a whole-source erasure may name (`GET /settings/erasure` → `sources`). */
export function normalizeErasableSources(raw: unknown): string[] {
  return SourcesListSchema.parse(raw).sources
}

/** The source ids a person's erasure by source id or CSV row id may name, the scope's own in every workspace
 *  (`GET /settings/erasure` → `person_sources`, 7.613.00: its profiles and its counted sources). */
function normalizePersonErasureSources(raw: unknown): string[] {
  return PersonSourcesListSchema.parse(raw).person_sources
}

export function normalizeErasureJobs(raw: unknown): ErasureJob[] {
  return JobsEnvelopeSchema.parse(raw).jobs
}

export function normalizeErasureJob(raw: unknown): ErasureJob | null {
  const parsed = ErasureJobSchema.safeParse(JobEnvelopeSchema.parse(raw).job)
  return parsed.success ? parsed.data : null
}

/** `GET /settings/erasure`: the newest jobs, the source ids a whole-source erasure may name, and those a person's
 *  erasure within a source may name. */
export interface ErasureList {
  jobs: ErasureJob[]
  sources: string[]
  /** `sources` could not be read (the route answers `null`, 7.613.00): never read as "no sources". */
  sourcesUnread: boolean
  personSources: string[]
  /** (8.00.00) The cursor of the next, older page (`GET /settings/erasure?cursor=`), null at the last. */
  nextCursor: string | null
}

const SourcesUnreadSchema = z.object({ sources: z.null() })

/** (8.00.00) The page after the listed one (`next_cursor`: its last job's id), or null at the last page. */
const NextCursorSchema = z.object({ next_cursor: z.string().regex(/^er_[0-9a-f]{12}$/) })

export function normalizeErasureList(raw: unknown): ErasureList {
  const next = NextCursorSchema.safeParse(raw)
  return { jobs: normalizeErasureJobs(raw), sources: normalizeErasableSources(raw),
    sourcesUnread: SourcesUnreadSchema.safeParse(raw).success, personSources: normalizePersonErasureSources(raw),
    nextCursor: next.success ? next.data.next_cursor : null }
}

/**
 * Whether a job that `before` showed live has since ended (completed or failed): its
 * deletions have moved the feedback counts, so every feedback view should refresh.
 */
export function erasureEnded(before: readonly ErasureJob[], after: readonly ErasureJob[]): boolean {
  const wasLive = new Set(before.filter(isLiveErasure).map((job) => job.job_id))
  return after.some((job) => wasLive.has(job.job_id) && !isLiveErasure(job))
}

export interface ErasureRequest {
  field: ErasureField
  value: string
  source?: string
  /** Why this erasure is lawful (an erasure request, a contract); never the person's name or email. */
  legal_basis: string
}

export interface SourceErasureRequest {
  source: string
  /** What the person typed; the server refuses it unless it equals `source`. */
  confirm: string
  legalBasis: string
}

export const sourceProfilesKey = () => ['source-profiles'] as const
/** The whole answer (profiles, default policy, the forms' policy). Its workspace-scope key starts with the profiles'
 *  (an invalidation of `['source-profiles']` reaches it); the deployment-scope keys end in `'deployment'`
 *  (configScope.ts `scopedKey`), so a save sets each it changes itself (SourcesManager's `onSaved`). */
export const sourceSettingsKey = () => ['source-profiles', 'settings'] as const
export const retentionWindowsKey = () => ['retention-windows'] as const
export const erasureJobsKey = () => ['erasure-jobs'] as const

/** `GET /settings/sources` in `scope`: the current workspace's (no scope given, as before), the deployment's, or a named
 *  workspace's (default's, for the whole-source erasure's labels once moved, 7.606.00). */
const readSources = (scope: HeaderScope): Promise<unknown> => (scope === 'workspace'
  ? fetchApi<unknown>('/settings/sources')
  : fetchApi<unknown>('/settings/sources', { method: 'GET' }, scope))

export const sourceProfilesApi = {
  /** `scope` (workspace/configScope.ts): the workspace's profiles (default), the deployment's, or a named workspace's
   *  (`{workspaceId}`). No profile carries a window since 7.133.00 (`retention_days` null): the windows are
   *  `getWindows`'. */
  getProfiles: async (scope: HeaderScope = 'workspace'): Promise<SourceProfile[]> =>
    normalizeSourceProfiles(await readSources(scope)),

  /** The profiles with the scope's default policy (`defaultPii` null for a reader who is not the scope's editor). */
  getSourceSettings: async (scope: RequestScope = 'workspace'): Promise<SourceSettings> =>
    normalizeSourceSettings(await readSources(scope)),

  /** Replace the profiles, and the default policy when `wire` names one; answers the settings as saved. The profiles
   *  go without their windows (a profile sets none since 7.133.00: `saveWindows` does). */
  saveSourceSettings: async (wire: SourceSettingsWire, scope: RequestScope = 'workspace'): Promise<SourceSettings> => {
    const body = { ...wire, sources: withoutWindows(wire.sources) }
    return normalizeSourceSettings(await (scope === 'deployment'
      ? fetchApi<unknown>('/settings/sources', put(body), 'deployment')
      : fetchApi<unknown>('/settings/sources', put(body))))
  },

  /** The platform's retention windows (`GET /settings/retention-windows`, the deployment's admins, never with
   *  `X-Workspace-Id`). A 503 until the 7.133.00 upgrade step has written them; while it moves them (`state` not
   *  `stripped`, when the server refuses any change) this rejects too, so the editor shows them as unavailable rather
   *  than editable. */
  getWindows: async (): Promise<RetentionWindow[]> => {
    const raw = await fetchApi<unknown>('/settings/retention-windows', { method: 'GET' }, 'deployment')
    if (!windowsSettled(raw)) throw new Error('The retention windows are moving to the platform')
    return normalizeRetentionWindows(raw)
  },

  /** Replaces every window (`PUT /settings/retention-windows`); each window states its legal basis. */
  saveWindows: async (windows: RetentionWindow[]): Promise<RetentionWindow[]> =>
    normalizeRetentionWindows(await fetchApi<unknown>('/settings/retention-windows', put({ windows }), 'deployment')),

  /** One person's erasure. `'workspace'` (the default) names the current workspace, and outside one sends no
   *  `X-Workspace-Id`: the deployment's. `'deployment'` never names one: once the deployment has moved into default,
   *  the erasure by email, which reaches every workspace (components/SourcesManager/erasureScope.ts
   *  `personErasureScope`). */
  startErasure: async ({ source, ...request }: ErasureRequest, scope: RequestScope = 'workspace'): Promise<ErasureJob | null> =>
    normalizeErasureJob(await fetchApi<unknown>('/settings/erasure', post(source === undefined || source === ''
      ? request
      : { ...request, source }), scope)),

  /** The deployment's by default (no `X-Workspace-Id`): another workspace refuses a whole-source erasure (400), since
   *  the sources it may name, its lock and its sweep of `raw/<source>/` are the deployment's. Once the deployment has
   *  moved into default the deployment refuses it too (409 `moved_into_default`), so it is sent naming default
   *  (`{workspaceId}`, 7.606.00, (e4)'s follow-up), where the server erases default's own source (7.475.00). */
  startSourceErasure: async ({ source, confirm, legalBasis }: SourceErasureRequest,
    scope: HeaderScope = 'deployment'): Promise<ErasureJob | null> =>
    normalizeErasureJob(await fetchApi<unknown>('/settings/erasure', post({
      field: SOURCE_ERASURE_FIELD, value: source, confirm, legal_basis: legalBasis,
    }), scope)),

  /** The jobs and the whole-source picker's sources, in `scope`: the current workspace's jobs (no sources) by default;
   *  the deployment's jobs and sources with `'deployment'` (before the move the whole-source panel's; once moved also
   *  the deployment-wide erasures by email); a named workspace's with `{workspaceId}` (once moved, default's jobs and
   *  sources for the whole-source panel). */
  listErasure: async (scope: HeaderScope = 'workspace'): Promise<ErasureList> =>
    normalizeErasureList(await fetchApi<unknown>('/settings/erasure', { method: 'GET' }, scope)),
  /** (8.00.00) The page of `scope`'s jobs older than `cursor` (the last job id of the page before). */
  listOlderErasure: async (scope: HeaderScope, cursor: string): Promise<ErasureList> =>
    normalizeErasureList(await fetchApi<unknown>(`/settings/erasure?${new URLSearchParams({ cursor }).toString()}`,
      { method: 'GET' }, scope)),
}
