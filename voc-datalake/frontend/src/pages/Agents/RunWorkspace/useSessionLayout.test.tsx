/**
 * @fileoverview The sessions' layout of a run opened in place (the page stays mounted, a parent or child run's link):
 * the first change there starts from that run's own saved layout, never from an empty one that would be saved over it.
 */
import { afterEach, describe, expect, it } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import type { ReactNode } from 'react'
import { gridOf, loadLayout, saveLayout } from './agentGridModel'
import { useSessionLayout } from './useSessionLayout'

const NONE: ReadonlySet<string> = new Set()

function Router({ children }: Readonly<{ children: ReactNode }>) {
  return <MemoryRouter initialEntries={['/agents/engineering/RUN1']}>{children}</MemoryRouter>
}

afterEach(() => { window.sessionStorage.clear() })

describe('a run opened in place', () => {
  it('keeps its saved tabs through the first change made there (frontend-16)', () => {
    saveLayout('RUN2', { mode: 'grid', tabs: ['o', 'a'], grid: gridOf(2, ['o', 'a']) })
    const hook = renderHook(({ runId }) => useSessionLayout(runId, null, 'o', NONE),
      { wrapper: Router, initialProps: { runId: 'RUN1' } })

    hook.rerender({ runId: 'RUN2' })
    act(() => { hook.result.current.showTabs() })

    expect(loadLayout('RUN2')).toMatchObject({ mode: 'tabs', tabs: ['o', 'a'] })
  })
})
