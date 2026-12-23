/**
 * @fileoverview Pairs each project with its detail read. The page fans out one detail query per
 * project, so the details are aligned with `projects` by INDEX.
 *
 * @module pages/Prioritization/loadedProjectDetails
 */
import type { Project } from '../../api/projectTypes'

/**
 * Every project whose detail has loaded, with that detail, in the projects' order.
 *
 * A detail can be absent even when the array is not: a caller mapping
 * `useQueries().map((q) => q.data)` yields undefined for every entry still loading,
 * and dereferencing that would throw mid-load. Either list missing: no pairs.
 */
export function loadedProjectDetails<D>(
  allProjectDetails: readonly (D | undefined)[] | undefined,
  projects: readonly Project[] | undefined,
): { project: Project; detail: D }[] {
  if (!allProjectDetails || !projects) return []
  return allProjectDetails.flatMap((detail, index) => {
    const project = projects.at(index)
    return project === undefined || detail === undefined ? [] : [{ project, detail }]
  })
}
