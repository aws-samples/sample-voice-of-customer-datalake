/**
 * @fileoverview (7.616.00) "Use Fable for the judgement seats" (administrators only, while the engineering agents are on;
 * `lambda/shared/agents_engineering_judgement_routes.py`):
 * - `GET /agents/engineering/judgement-fable` → `{on, by, at, seats}`: whether it is on, who set it and when, and for
 *   each judgement seat what turning it on does here (`applies`, the `model` it would run, or the `reason` it can't);
 * - `PUT /agents/engineering/judgement-fable` `{on}` → the same, set (audited).
 *
 * @module api/engineeringJudgementApi
 */
import { z } from 'zod'
import { fetchApi } from './client'
import { put } from './requestKit'

const maybeText = z.string().nullable().catch(null)

const SeatSchema = z.object({ applies: z.boolean().catch(false), model: maybeText, reason: maybeText })

const JudgementFableSchema = z.object({
  on: z.boolean().catch(false),
  by: maybeText,
  at: maybeText,
  seats: z.record(z.string(), SeatSchema).catch({}),
})
export type JudgementFable = z.output<typeof JudgementFableSchema>

function parse(raw: unknown): JudgementFable {
  const parsed = JudgementFableSchema.safeParse(raw)
  if (!parsed.success) throw new Error('The judgement seats setting was unreadable')
  return parsed.data
}

export const judgementKeys = { state: () => ['engineering-judgement-fable'] as const }

export const engineeringJudgementApi = {
  state: async (): Promise<JudgementFable> => parse(await fetchApi<unknown>('/agents/engineering/judgement-fable')),
  set: async (on: boolean): Promise<JudgementFable> =>
    parse(await fetchApi<unknown>('/agents/engineering/judgement-fable', put({ on }))),
}
