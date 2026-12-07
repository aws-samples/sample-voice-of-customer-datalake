/**
 * Where projects can be linked (a Library item's project, an interview saved to the Library): outside
 * a workspace before the projects' switch, inside one after it, never both.
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { renderHook } from '@testing-library/react'
import { setCurrentWorkspace } from './currentWorkspace'
import { projectsLinkable, useProjectsLinkable } from './projectLinks'

const perWorkspace = { on: false }
vi.mock('../runtimeConfig', async (importOriginal) => ({
  ...await importOriginal<typeof import('../runtimeConfig')>(),
  isProjectsPerWorkspace: () => perWorkspace.on,
}))

const A = { id: 'ws_a', slug: 'a', name: 'A', role: 'editor' } as const

afterEach(() => {
  setCurrentWorkspace(null)
  perWorkspace.on = false
})

describe('projectsLinkable', () => {
  it('is outside a workspace before the switch, inside one after it', () => {
    expect(([[false, false], [true, false], [false, true], [true, true]] as const).map(
      ([inWorkspace, on]) => projectsLinkable(inWorkspace, on))).toStrictEqual([true, false, false, true])
  })
})

describe('useProjectsLinkable', () => {
  it('reads the current workspace and the deployment switch', () => {
    const answers = []
    for (const [workspace, on] of [[null, false], [A, false], [null, true], [A, true]] as const) {
      setCurrentWorkspace(workspace)
      perWorkspace.on = on
      answers.push(renderHook(() => useProjectsLinkable()).result.current)
    }
    expect(answers).toStrictEqual([true, false, false, true])
  })
})
