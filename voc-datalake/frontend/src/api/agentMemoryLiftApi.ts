/**
 * @fileoverview An admin's lift of a person's refusal to the engineering agents' memory (8.00.00;
 * lambda/shared/erasure_lift.py, docs/source-policies.md "The engineering agents").
 *
 * An erasure by email refuses the person to the agents' memory for good; an admin of the refusal's scope lifts it:
 * `POST /settings/erasure/agent-memory-lift {email, reason}` → `{success, lift: {tombstone_sk, tombstone_at,
 * lifted_by, lifted_at, reason, person_hash}}`. Inside a workspace (its `X-Workspace-Id`) its admins lift its own
 * refusal; outside one the deployment's admins lift the deployment's. The server records it first and answers 404
 * (no verified account, no refusal, no engineering agents), 409 (`already_lifted`) or 400 (a bad address, or a reason
 * the legal basis's rules refuse).
 *
 * @module api/agentMemoryLiftApi
 */
import { z } from 'zod'
import { post } from './requestKit'
import { fetchApi } from './client'

/** The reason's limit, as the legal basis's (lambda/shared/legal_basis.py `MAX_LEGAL_BASIS_CHARS`). */
export const MAX_LIFT_REASON_CHARS = 300

const LiftSchema = z.object({
  tombstone_at: z.string(),
  lifted_at: z.string(),
  reason: z.string(),
})

const AnswerSchema = z.object({ lift: LiftSchema })

/** Lift `email`'s person's refusal with `reason`, in the current scope (a workspace's inside one). */
export async function liftAgentMemoryRefusal(email: string, reason: string): Promise<z.infer<typeof LiftSchema>> {
  const raw = await fetchApi<unknown>('/settings/erasure/agent-memory-lift', post({ email, reason }))
  return AnswerSchema.parse(raw).lift
}
