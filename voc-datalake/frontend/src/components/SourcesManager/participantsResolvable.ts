/**
 * @fileoverview Whether an erasure job's participants part waits for an admin's resolution (8.00.00; the control is
 * erasureResolution.tsx, the route api/erasureResolutionApi.ts).
 *
 * @module components/SourcesManager/participantsResolvable
 */
import type { ErasureJob } from '../../api/sourceProfilesApi'

/** Whether the job's participants part is left for an admin to resolve: completed, not complete, not resolved. */
export function participantsResolvable(job: ErasureJob): boolean {
  return job.status === 'completed' && job.participants_complete === false && job.participants_resolution === undefined
}
