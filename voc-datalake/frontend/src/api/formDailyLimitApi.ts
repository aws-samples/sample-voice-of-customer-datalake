/**
 * @fileoverview A form's daily response cap (8.00.00, docs/feedback-forms.md "Each form's own daily cap"): its shape as
 * the form routes show it (`daily_limit` on `GET /feedback-forms/{id}` and every save's answer), and the admins' one
 * write, `POST /feedback-forms/{id}/daily-limit` `{daily_limit: number | null}` → `{form_id, daily_limit}` (null: back
 * to the default). The server decides who may (an admin of the form's workspace, else of the deployment, acting as
 * themselves) and the range (400 `daily_limit_out_of_range`).
 *
 * @module api/formDailyLimitApi
 */
import { z } from 'zod'
import { fetchApi } from './client'
import { post } from './requestKit'
import { definedField } from '../utils/definedField'
import type { DailyLimit } from '../pages/FeedbackForms/model/formsV2'

const count = z.number().int().positive()

/** `daily_limit` as a form route answers it; a malformed one is left out (the card then says nothing it can't know). */
export const dailyLimitSchema = z.object({
  limit: count,
  default: count,
  highest: count,
  raised: z.boolean(),
  set_by: z.string().optional().catch(undefined),
  set_at: z.string().optional().catch(undefined),
}).transform((view): DailyLimit => ({
  limit: view.limit, default: view.default, highest: view.highest, raised: view.raised,
  ...definedField('set_by', view.set_by),
  ...definedField('set_at', view.set_at),
}))

const answer = z.object({ daily_limit: dailyLimitSchema })

/** Set `formId`'s cap to `limit` (null: the default); resolves to the cap as the server now holds it. */
export function setFormDailyLimit(formId: string, limit: number | null): Promise<DailyLimit> {
  return fetchApi<unknown>(`/feedback-forms/${encodeURIComponent(formId)}/daily-limit`, post({ daily_limit: limit }))
    .then((raw) => answer.parse(raw).daily_limit)
}
