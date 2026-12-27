// An admin's resolution of an erasure job's participants part (8.00.00), in the wire shape of
// lambda/shared/erasure_resolution.py and settings_handler.py `resolve_erasure_participants_route`:
//
//   POST /settings/erasure/{job_id}/resolve-participants  {reason}  → {success, job_id, participants_resolution:
//        {by, at, reason}}; 404 for a job not in the request's scope (X-Workspace-Id: that workspace's jobs only),
//        409 `already_resolved` / `not_resolvable` (not completed, or `participants_complete` not false), 400 for a
//        reason the legal basis's rules refuse (mock-legal-basis.js).
//
// The jobs are mock-dimensions.js' (stateful for the life of the process); one seeded job needs a resolution so the
// erasure panel shows the control in dev (RESOLVABLE_JOB).

import { legalBasisError } from './mock-legal-basis.js';

/** The mock caller's sub (the dev mock's admin, as authStore's DEV_MOCK_SUB). */
const MOCK_CALLER_SUB = 'sub-admin-demo';

/** The path this module serves. */
export const RESOLVE_ROUTE = /^\/settings\/erasure\/([^/]+)\/resolve-participants$/;

/** A finished deployment erasure by email whose participants part the worker could not finish (one person refused). */
export const RESOLVABLE_JOB = {
  job_id: 'er_mockrefuse01', status: 'completed', field: 'email', value_hash: 'f'.repeat(64),
  legal_basis: 'Erasure request (preview)', deleted_items: 1, deleted_objects: 1, deleted_radar_items: 0,
  artifacts_marked: 0, started_by: 'admin@example.com', created_at: '2026-01-04T09:00:00Z',
  finished_at: '2026-01-04T09:03:00Z', phase: 'participants', review_registries: 'complete',
  deployment_projects_walked: true, pins_walked: true, participants_walked: true, participants_complete: false,
  participants_not_erased: 1,
};

/** Resolve `jobId` in `jobs` for the scope `workspace` (null: the deployment's): `[status, body]`. */
export function resolveParticipants(jobs, jobId, body, workspace) {
  // The reason first, then the job, as the route checks them.
  const refused = legalBasisError(body?.reason, 'reason');
  if (refused) return [400, { success: false, error: refused }];
  const job = jobs.find((each) => each.job_id === jobId && (each.workspace_id ?? null) === workspace);
  if (!job) return [404, { success: false, error: 'Erasure job not found' }];
  if (job.participants_resolution) {
    return [409, { success: false, error: "This erasure's participants part is already resolved", code: 'already_resolved' }];
  }
  if (job.status !== 'completed' || job.participants_complete !== false) {
    return [409, { success: false, error: 'Only a completed erasure whose participants part did not finish can be resolved',
      code: 'not_resolvable' }];
  }
  job.participants_resolution = { by: MOCK_CALLER_SUB, at: new Date().toISOString(), reason: body.reason.trim() };
  return [200, { success: true, job_id: job.job_id, participants_resolution: job.participants_resolution }];
}
