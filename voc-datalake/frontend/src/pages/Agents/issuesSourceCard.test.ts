/**
 * @fileoverview The GitHub Issues card of the page's scope (issuesSourceCard.ts, 8.00.00): inside a workspace its own
 * card, never the deployment's; outside one the deployment's, as since 7.50.02.
 */
import { afterEach, describe, expect, it } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { useIssuesSourceCardPath } from './issuesSourceCard'

const ACME = { id: 'ws_01JCACME0000000000000000A1', slug: 'acme', name: 'Acme', role: 'admin' } as const

afterEach(() => { setCurrentWorkspace(null) })

describe('the GitHub Issues card a token-signed source points to', () => {
  it('is the deployment\'s outside a workspace', () => {
    const { result } = renderHook(() => useIssuesSourceCardPath())
    expect(result.current).toBe('/admin/sources/plugins/github_issues?scope=deployment')
  })

  it('is the workspace\'s own inside one, and follows the workspace the app is in', () => {
    setCurrentWorkspace(ACME)
    const { result } = renderHook(() => useIssuesSourceCardPath())
    expect(result.current).toBe('/admin/sources/plugins/github_issues')
    act(() => { setCurrentWorkspace(null) })
    expect(result.current).toBe('/admin/sources/plugins/github_issues?scope=deployment')
  })
})
