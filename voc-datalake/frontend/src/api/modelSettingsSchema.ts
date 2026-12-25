/**
 * @fileoverview Wire boundary for the web search surface's parts of `GET /settings/model` (7.42.00,
 * lambda/api/settings_handler.py): `web_search_models`, the OpenAI GPT models that only `web_reviews_search` may
 * pick, and each surface's `allowlist`, the list it picks from (`claude` = `available_models`, `web_search` =
 * `web_search_models`).
 *
 * Lenient: an older API sends neither, so the list reads as empty and every surface as `claude`; a malformed row
 * costs only itself.
 *
 * 7.65.00 adds `custom_models`, the deployment's own models (`-c customModels`, docs/deployment.md "Bring your own
 * model"): each names the picker surfaces it may serve, where its inference runs and its price. Lenient the same way:
 * absent on an older API (no custom model), a malformed row dropped on its own.
 *
 * The model check's parts (S4a): each offered row's `not_confirmed`, the rows the check fails
 * (`unavailable_models`, `unavailable_web_search_models`), the check's summary (`model_check`) and each pick's fall
 * (`fallback`, `model_id_fallback`, `deployment_default_fallback`). Lenient the same way: absent on an older API,
 * nothing to say. Beside them each surface's `built_in_default` (S4e), the model tuned for it, a catalogue id.
 *
 * @module api/modelSettingsSchema
 */
import { z } from 'zod'
import { parseEach } from './lenientFields'

const ModelRowSchema = z.object({
  key: z.string(),
  id: z.string(),
  label: z.string(),
  description: z.string().catch(''),
})

export type ModelRow = z.infer<typeof ModelRowSchema>

/** The list a surface picks from. */
export type SurfaceAllowlist = 'claude' | 'web_search'

/** The valid rows of `web_search_models`; anything else is an empty list. */
export function normalizeWebSearchModels(raw: unknown): ModelRow[] {
  return parseEach(ModelRowSchema, raw)
}

/** An offered row as the page reads it: whether the check kept it only on a transient read (`not_confirmed`, S4a;
 *  absent on an older API: false). */
const OfferedModelRowSchema = ModelRowSchema.extend({ not_confirmed: z.boolean().catch(false) })

export type OfferedModelRow = z.infer<typeof OfferedModelRowSchema>

/** The valid rows of an offered list, each with its `not_confirmed`. */
export function normalizeOfferedModels(raw: unknown): OfferedModelRow[] {
  return parseEach(OfferedModelRowSchema, raw)
}

const ModelCheckSummarySchema = z.object({
  read: z.boolean().catch(true),
  enforced: z.boolean().catch(true),
  this_release: z.boolean().nullable().catch(null),
  checked_at: z.number().nullable().catch(null),
  expired: z.boolean().nullable().catch(null),
  under_way: z.boolean().catch(false),
})

/** `model_check`: the model check as the page says it (lambda/api/settings_handler.py `_check_summary`). */
export type ModelCheckSummary = z.infer<typeof ModelCheckSummarySchema>

/** The model check's parts of the answer as a reader takes them: each absent on an older API (the client fills
 *  them; a reader widens the answer to this and reads absent as nothing to say). */
export interface ModelCheckFields {
  readonly unavailable_models?: readonly ModelRow[]
  readonly unavailable_web_search_models?: readonly ModelRow[]
  readonly model_check?: ModelCheckSummary | null
  /** The legacy global pick, and the deployment's default, when the check fails it (judged on the default surface). */
  readonly model_id_fallback?: ModelFallback | null
  readonly deployment_default_fallback?: ModelFallback | null
}

/** How often the page re-reads the answer while a check runs (until it lands, the answer says `under_way`). */
export const MODEL_CHECK_POLL_MS = 10_000

/** How long the page re-reads after it first sees a check under way: one claim (lambda/shared/model_check.py
 *  `CLAIM_SECONDS`). A run that fails keeps its claim that long and the next read starts another, so past it the page
 *  stops: its own reads never restart a check that keeps failing. */
export const MODEL_CHECK_POLL_SPAN_MS = 15 * 60_000

/** The page's re-read while a check it judges by runs, for at most one claim from `underWaySince` (when the page first
 *  saw it under way; null: now); none otherwise, nor with enforcement off (the lists do not change by it). */
export function checkPollMs(check: ModelCheckSummary | null | undefined, underWaySince: number | null, now: number): number | false {
  const pastItsClaim = underWaySince !== null && now - underWaySince >= MODEL_CHECK_POLL_SPAN_MS
  const running = check?.under_way === true && check.enforced
  return running && !pastItsClaim ? MODEL_CHECK_POLL_MS : false
}

/** A surface's model check parts, each absent on an older API: no fall, Automatic usable. */
export interface SurfaceCheckFields {
  readonly fallback?: ModelFallback | null
  readonly default_usable?: boolean
}

/** A surface's built-in default, the model tuned for it ("Recommended"): a catalogue id, no verdict, not a model check
 *  part; unlike `default_id`, which is what Automatic runs (a pin, walked by the check). Absent or '': not known. */
export interface SurfaceDefaultField {
  readonly built_in_default?: string
}

/** An offered row's model check part: absent on an older API, confirmed. */
export interface OfferedCheckField {
  readonly not_confirmed?: boolean
}

/** The answer's `model_check`, or null on an older API that sends none. */
export function normalizeModelCheck(raw: unknown): ModelCheckSummary | null {
  const parsed = ModelCheckSummarySchema.safeParse(raw)
  return parsed.success ? parsed.data : null
}

const FallbackSchema = z.object({ from: z.string(), to: z.string().nullable(), why: z.string().optional() })

/** A pick that stopped passing: what it falls to (`to` null: nothing passes, its calls are refused); `why` is an
 *  administrator's. */
export type ModelFallback = z.infer<typeof FallbackSchema>

/** A surface's `fallback`, or null for a pick that passes (or an older API). */
export function readFallback(raw: unknown): ModelFallback | null {
  const parsed = FallbackSchema.safeParse(raw)
  return parsed.success ? parsed.data : null
}

/** A surface's `allowlist`: `web_search` when it says so, else `claude` (absent on an older API). */
export function readSurfaceAllowlist(raw: unknown): SurfaceAllowlist {
  return raw === 'web_search' ? 'web_search' : 'claude'
}

const CUSTOM_MODEL_KINDS = ['bedrock', 'imported'] as const
const CUSTOM_MODEL_SOURCES = ['model', 'profile', 'imported'] as const

const CustomModelRowSchema = ModelRowSchema.extend({
  kind: z.enum(CUSTOM_MODEL_KINDS),
  /** In-region Bedrock model, inference profile, or Custom Model Import. */
  source: z.enum(CUSTOM_MODEL_SOURCES),
  /** The picker surfaces it may serve. */
  surfaces: z.array(z.string()).catch([]),
  /** Declared (and synth-checked) EU residency. */
  eu: z.boolean().catch(false),
  /** The Regions its inference may run in; empty = any commercial AWS Region (a `global.` profile). */
  regions: z.array(z.string()).catch([]),
  capabilities: z.object({
    tools: z.boolean().catch(false),
    documents: z.boolean().catch(false),
    json: z.boolean().catch(false),
    temperature: z.boolean().catch(false),
  }),
  /** USD per million tokens. */
  price: z.object({ in: z.number().nonnegative(), out: z.number().nonnegative() }),
})

export type CustomModelRow = z.infer<typeof CustomModelRowSchema>

/** The valid rows of `custom_models`; anything else (an older API) is an empty list. */
export function normalizeCustomModels(raw: unknown): CustomModelRow[] {
  return parseEach(CustomModelRowSchema, raw)
}
