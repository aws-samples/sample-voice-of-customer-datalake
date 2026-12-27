/**
 * @fileoverview Argument schemas of the plan-mode client tools
 * (docs/assistant-plan-mode.md → "Tools used by plans"): `run_source`, `set_source_enabled`, `build_prototype`,
 * `cancel_plan` and `propose_plan`.
 *
 * `run_source`, `set_source_enabled` and `build_prototype` are the stream Lambda's own schemas
 * (`@stream/assistant/tools/client/plan-write-schemas`), `build_prototype` with the SPA's id rule, and the sources
 * the first two accept are the manifests' (`@stream/plugin-capabilities`, 8.00.00, never spelled out); the REST request
 * each executor makes is pinned to `plan/write-requests.ts` by `plan/writeRequests.lockstep.test.ts`.
 *
 * @module assistant/approvals/planSchemas
 */
import { z } from 'zod'
import { PLAN_ID_RE, planSchema } from '@stream/assistant/plan/schema'
import { buildPrototypeArgsSchema } from '@stream/assistant/tools/client/plan-write-schemas'
import type { runSourceArgsSchema, setSourceEnabledArgsSchema } from '@stream/assistant/tools/client/plan-write-schemas'
import { idSchema } from './schemas'

/** `POST /projects/{id}/build-prototype` (the stream's schema, with the SPA's id rule). */
export const buildPrototypeArgs = buildPrototypeArgsSchema(idSchema)

export const cancelPlanArgs = z.strictObject({ plan_id: z.string().regex(PLAN_ID_RE, 'must be pl_<12 hex>') })

/** The client tool that proposes a plan (its card is the PlanCard with plan buttons). */
export const PLAN_PROPOSAL_TOOL = 'propose_plan'

/** The proposal's arguments ARE the `voc-plan/1` plan. */
export const proposePlanArgs = planSchema

export type RunSourceArgs = z.infer<typeof runSourceArgsSchema>
export type SetSourceEnabledArgs = z.infer<typeof setSourceEnabledArgsSchema>
export type BuildPrototypeArgs = z.infer<typeof buildPrototypeArgs>
export type CancelPlanArgs = z.infer<typeof cancelPlanArgs>
export type ProposePlanArgs = z.infer<typeof proposePlanArgs>
