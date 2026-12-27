/**
 * @fileoverview The current workspace's erasure list is cached under that workspace's id (7.614.00; 7.613.00's
 * review): a person's "Within source" list read in one workspace never answers for the next one entered in the same
 * page (`setCurrentWorkspace`), where an erasure on one of its ids would match nothing.
 */
import { act, renderHook, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { sourceProfilesApi } from '../../api/sourceProfilesApi'
import { createQueryWrapper } from '../../test/query-client'
import { currentWorkspace, setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { usePersonErasureSources } from './useErasureJobs'

const ALPHA = { id: 'ws_alpha', slug: 'alpha', name: 'Alpha', role: 'admin' } as const
const BETA = { id: 'ws_beta', slug: 'beta', name: 'Beta', role: 'admin' } as const

afterEach(() => {
  setCurrentWorkspace(null)
  vi.restoreAllMocks()
})

describe("the current workspace's erasure list", () => {
  it("reads the next workspace's sources when the page enters it, never the last one's", async () => {
    // The server answers the workspace its header names (the API client reads the current workspace).
    vi.spyOn(sourceProfilesApi, 'listErasure').mockImplementation(() => Promise.resolve({
      jobs: [], sources: [], sourcesUnread: false, personSources: [`${currentWorkspace()?.id ?? 'none'}-source`],
      nextCursor: null,
    }))
    setCurrentWorkspace(ALPHA)
    const { result } = renderHook(() => usePersonErasureSources(), { wrapper: createQueryWrapper() })
    await waitFor(() => { expect(result.current.data).toBeDefined() })
    const first = result.current.data
    act(() => { setCurrentWorkspace(BETA) })
    await waitFor(() => { expect(result.current.isFetching).toBe(false) })
    expect([first, result.current.data]).toStrictEqual([['ws_alpha-source'], ['ws_beta-source']])
  })
})
