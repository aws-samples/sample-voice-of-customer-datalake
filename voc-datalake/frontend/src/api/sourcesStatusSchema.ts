/**
 * @fileoverview Runtime normalization for `GET /sources/status` (batch form) and
 * `POST /sources/{source}/reset`.
 *
 * Each source carries its schedule state plus `circuit` — the plugin circuit
 * breaker (plugins/_shared/circuit_breaker.py): `tripped` while repeated failures
 * have paused the source. Lenient like api/scrapersSchema.ts: a field that is
 * missing or the wrong type degrades to the closed / disabled reading instead of
 * rejecting the record, and a record from a backend that predates `circuit`
 * reads as closed.
 *
 * @module api/sourcesStatusSchema
 */
import { z } from 'zod'
import { nonBlankStringList, toOptionalFiniteNumber } from './lenientFields'
import { isRecord } from '../lib/typeGuards'

const nullableString = z.string().nullable().catch(null)
const optionalString = z.string().optional().catch(undefined)

const closedCircuit = () => ({ tripped: false, tripped_at: null, failure_count: 0, last_error: null })

/**
 * `last_error` is the plugin's last error, bounded; `null` for non-admins (the
 * server withholds it). `error` is set when the server could not read the state.
 */
const CircuitSchema = z
  .object({
    tripped: z.boolean().catch(false),
    tripped_at: nullableString,
    failure_count: z.preprocess(toOptionalFiniteNumber, z.number().int().nonnegative().catch(0)),
    last_error: nullableString,
    error: optionalString,
  })
  .catch(closedCircuit)

export type SourceCircuit = z.infer<typeof CircuitSchema>

/** What a source with no TRIPPED row (or a backend that predates `circuit`) reads as. */
export const CLOSED_CIRCUIT: SourceCircuit = Object.freeze(closedCircuit())

/**
 * In a workspace (8.00.00), the source's newest scheduled run there (`scheduled_run`, integrations_handler.py
 * `_scheduled_runs`: the `WS#{ws}#SCHEDULED_RUN#{plugin}` row the ingestor writes, kept a day): its `status`
 * (`running`, `completed`, `error`, `handed_off`; `never_run` without a row, `unknown` when the read failed), its
 * times, the items it found and its `errors` (exception types and one short line per app or page, never an
 * exception's text). Absent outside a workspace. Each field degrades on its own.
 */
const ScheduledRunSchema = z.object({
  status: z.string().min(1).catch('unknown'),
  started_at: nullableString,
  completed_at: nullableString,
  items_found: z.preprocess(toOptionalFiniteNumber, z.number().int().nonnegative().catch(0)),
  errors: nonBlankStringList,
})

export type SourceScheduledRun = z.infer<typeof ScheduledRunSchema>

const SourceStatusSchema = z
  .looseObject({
    enabled: z.boolean().catch(false),
    schedule: optionalString,
    rule_name: optionalString,
    exists: z.boolean().optional().catch(undefined),
    error: optionalString,
    circuit: CircuitSchema,
    scheduled_run: ScheduledRunSchema.optional().catch(undefined),
  })
  .catch(() => ({ enabled: false, circuit: closedCircuit() }))

export type SourceStatus = z.infer<typeof SourceStatusSchema>

const SourcesStatusSchema = z
  .object({ sources: z.record(z.string(), SourceStatusSchema).catch({}) })
  .catch(() => ({ sources: {} }))

export type SourcesStatus = z.infer<typeof SourcesStatusSchema>

export function normalizeSourcesStatus(raw: unknown): SourcesStatus {
  return SourcesStatusSchema.parse(raw)
}

/** The fields every schedule answer carries (a reset, an enable or a disable), each read leniently. */
const SCHEDULE_ANSWER = {
  success: z.boolean().catch(false),
  source: z.string().catch(''),
  enabled: z.boolean().catch(false),
}
const FAILED_ANSWER = { success: false, source: '', enabled: false }

const ResetSourceSchema = z
  .looseObject({ ...SCHEDULE_ANSWER, circuit: CircuitSchema })
  .catch(() => ({ ...FAILED_ANSWER, circuit: closedCircuit() }))

type ResetSourceResponse = z.infer<typeof ResetSourceSchema>

export function normalizeResetSource(raw: unknown): ResetSourceResponse {
  return ResetSourceSchema.parse(raw)
}

const ToggleSourceSchema = z
  .looseObject({ ...SCHEDULE_ANSWER, message: optionalString })
  .catch(() => ({ ...FAILED_ANSWER }))

/**
 * `PUT /sources/{source}/enable` or `/disable` (api/integrations_handler.py). `circuit` is the deployment's breaker an
 * enable closed, set only when it did: before the move into default an enable clears it and answers it; after the move
 * (the route split) it leaves the moved breaker as it is and answers `circuit_reset: false` with no `circuit`, so the
 * card must not show it closed. A disable, or an answer that names no circuit, closed none.
 */
export interface ToggleSourceResponse {
  readonly success: boolean
  readonly source: string
  readonly enabled: boolean
  readonly message?: string
  readonly circuit?: SourceCircuit
}

export function normalizeToggleSource(raw: unknown): ToggleSourceResponse {
  const toggled = ToggleSourceSchema.parse(raw)
  const answer = isRecord(raw) ? raw : {}
  // A circuit that is no object (null, a string) is not one the enable closed: never read as closed by the lenient
  // schema's fallback.
  const reset = answer.circuit_reset !== false && isRecord(answer.circuit)
  const base = { success: toggled.success, source: toggled.source, enabled: toggled.enabled,
    ...(toggled.message === undefined ? {} : { message: toggled.message }) }
  return reset ? { ...base, circuit: CircuitSchema.parse(answer.circuit) } : base
}
