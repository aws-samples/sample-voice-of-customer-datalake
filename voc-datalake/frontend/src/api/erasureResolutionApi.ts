/**
 * @fileoverview An admin's resolution of an erasure job's participants part (8.00.00; lambda/shared/erasure_resolution.py,
 * docs/source-policies.md).
 *
 * A completed erasure by email whose participants part the worker could not finish (`participants_complete: false`,
 * after its own retry passes) is resolved by an admin of its scope with a reason:
 * `POST /settings/erasure/{job_id}/resolve-participants {reason}` → `{success, job_id, participants_resolution:
 * {by, at, reason}}`. The server records it first, keeps the job's legal basis, and answers 409 (`already_resolved`,
 * `not_resolvable`), 404 (not the scope's job) or 400 (a reason the legal basis's rules refuse: personal data, empty,
 * over 300 characters).
 *
 * @module api/erasureResolutionApi
 */
import { z } from 'zod'
import { post } from './requestKit'
import { fetchApi } from './client'
import type { HeaderScope } from './baseUrl'

/** The reason's limit, as the legal basis's (lambda/shared/legal_basis.py `MAX_LEGAL_BASIS_CHARS`). */
export const MAX_RESOLUTION_REASON_CHARS = 300

/** A resolution as the job row keeps it: who (their sub), when, and why. */
export const ErasureResolutionSchema = z.object({ by: z.string(), at: z.string(), reason: z.string() })
export type ErasureResolution = z.infer<typeof ErasureResolutionSchema>

const AnswerSchema = z.object({ participants_resolution: ErasureResolutionSchema })

/** Resolve `jobId`'s participants part with `reason`, in `scope` (the job's own: a workspace's, or the deployment's). */
export async function resolveErasureParticipants(jobId: string, reason: string,
  scope: HeaderScope = 'workspace'): Promise<ErasureResolution> {
  const raw = await fetchApi<unknown>(`/settings/erasure/${encodeURIComponent(jobId)}/resolve-participants`,
    post({ reason }), scope)
  return AnswerSchema.parse(raw).participants_resolution
}
