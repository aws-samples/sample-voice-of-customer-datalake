/**
 * @fileoverview (7.607.00) A run's model field's offer: the harness every launchable role runs on, from the Registry
 * listing (a start checks every role of the run's flow); `any` until read.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { renderHook, waitFor } from '@testing-library/react'
import { createQueryWrapper } from '@test/query-client'
import { resetFetchApi, routeFetchApi } from '@test/fetchApiRoutes'
import { fableListing, launchableRoleCard as card } from '@test/registryCardFixtures'
import { BEDROCK_MODELS } from './modelChoice'

vi.mock('../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { blocksStart, useRunModelOffer } = await import('./useRunModelOffer')

describe('useRunModelOffer', () => {
  beforeEach(() => {
    resetFetchApi()
    routeFetchApi({ 'GET /agents/engineering/registry': () => ({
      cards: [card('fixer', 'native'), card('hunter', 'native'), card('builder', 'kiro')],
      bedrock_enabled: ['global.anthropic.claude-fable-5-2'] }) })
  })

  it('is for both harnesses when any launchable role runs on each: never the agents a run has so far', async () => {
    const every = renderHook(() => useRunModelOffer(), { wrapper: createQueryWrapper() })
    await waitFor(() => { expect(every.result.current.harness).toBe('mixed') })
    expect(every.result.current.enabled).toStrictEqual(['global.anthropic.claude-fable-5-2'])
    expect(every.result.current.check).toStrictEqual(['global.anthropic.claude-fable-5-2'])
    // (8.00.00: no card says a Kiro listing here, so none is listed)
    expect(every.result.current.kiroFable).toBeNull()
  })

  it('passes on the Fable model the Kiro key lists, from any card that says it (8.00.00)', async () => {
    const kiro = { defaults: { main: 'claude-sonnet-5.5', backup: 'claude-opus-5.5' }, main: 'claude-sonnet-5.5', backup: null,
      not_listed: ['claude-opus-5.5'], on_kiro: true, listed_at: '2026-12-26T05:00:00+00:00', key_set: true,
      fable: 'claude-fable-5.2' }
    routeFetchApi({ 'GET /agents/engineering/registry': () => ({
      cards: [card('fixer', 'native'), { ...card('builder', 'kiro'), kiro }], bedrock_enabled: [] }) })
    const listed = renderHook(() => useRunModelOffer(), { wrapper: createQueryWrapper() })
    await waitFor(() => { expect(listed.result.current.harness).toBe('mixed') })
    expect(listed.result.current.kiroFable).toBe('claude-fable-5.2')
  })

  it('blocks a start on a pick the harness does not take, or an Other id not enabled where checked (7.607.00)', () => {
    const native = { harness: 'native', enabled: ['global.anthropic.claude-opus-5'], check: ['global.anthropic.claude-opus-5'],
      refused: {} } as const
    expect([blocksStart({ pick: 'sol', other: '' }, native), blocksStart({ pick: 'fable', other: '' }, native),
      blocksStart({ pick: 'opus', other: '' }, native), blocksStart({ pick: 'other', other: 'global.anthropic.claude-opus-5' }, native),
      blocksStart({ pick: 'other', other: 'vendor.model-x' }, native)]).toStrictEqual([true, true, false, false, true])
    // (Auto runs as the role's default natively)
    expect(blocksStart({ pick: 'auto', other: '' }, native)).toBe(false)
    // (8.00.00: on Kiro a Fable pick waits on a listed Fable model only; an Other id naming Fable is the start's to judge)
    const kiro = { harness: 'kiro', enabled: [], check: null, refused: {} } as const
    expect([blocksStart({ pick: 'other', other: 'claude-fable-5.2' }, kiro), blocksStart({ pick: 'other', other: 'gpt-5.6-sol' }, kiro),
      blocksStart({ pick: 'fable', other: '' }, { ...kiro, kiroFable: 'claude-fable-5.2' }),
      blocksStart({ pick: 'fable', other: '' }, { ...kiro, kiroFable: null })]).toStrictEqual([false, false, false, true])
    const any = { harness: 'any', enabled: null, check: null, refused: {} } as const
    expect([blocksStart({ pick: 'sol', other: '' }, any), blocksStart({ pick: 'fable', other: '' }, any)]).toStrictEqual(
      [false, false])
  })

  it('blocks a start on a pick the model check refuses, as the Registry blocks its save, and never on Kiro', () => {
    const refused = { 'global.anthropic.claude-opus-5-5': 'refused by the check', 'global.anthropic.claude-opus-5': 'too' }
    const native = { harness: 'native', enabled: ['global.anthropic.claude-sonnet-5-5'], check: ['global.anthropic.claude-sonnet-5-5'], refused } as const
    const kiro = { harness: 'kiro', enabled: [], check: null, refused } as const
    expect([blocksStart({ pick: 'opus', other: '' }, native), blocksStart({ pick: 'other', other: 'global.anthropic.claude-opus-5' }, native),
      blocksStart({ pick: 'sonnet', other: '' }, native), blocksStart({ pick: 'opus', other: '' }, kiro)])
      .toStrictEqual([true, true, false, false])
  })

  it('passes on the listing\'s held models and mode (7.616.00), none and unknown where it names neither', async () => {
    routeFetchApi({ 'GET /agents/engineering/registry': () => fableListing('held') })
    const held = renderHook(() => useRunModelOffer(), { wrapper: createQueryWrapper() })
    await waitFor(() => { expect(held.result.current.harness).toBe('native') })
    expect([held.result.current.refused, held.result.current.retentionMode]).toStrictEqual(
      [{ [BEDROCK_MODELS.fable]: 'held for retention' }, 'inherit'])
    routeFetchApi({ 'GET /agents/engineering/registry': () => ({ cards: [card('fixer', 'native')], bedrock_enabled: [] }) })
    const bare = renderHook(() => useRunModelOffer(), { wrapper: createQueryWrapper() })
    await waitFor(() => { expect(bare.result.current.harness).toBe('native') })
    expect([bare.result.current.refused, bare.result.current.retentionMode]).toStrictEqual([{}, 'unknown'])
  })

  it('reads nothing while the field is not shown, and is for any harness until it reads', async () => {
    const listing = vi.fn(() => ({ cards: [card('fixer', 'native')], bedrock_enabled: [] }))
    routeFetchApi({ 'GET /agents/engineering/registry': listing })
    const idle = renderHook(() => useRunModelOffer(false), { wrapper: createQueryWrapper() })
    await new Promise((resolve) => { setTimeout(resolve, 50) })
    expect(listing).not.toHaveBeenCalled()
    expect(idle.result.current).toStrictEqual({ harness: 'any', enabled: null, check: null, refused: {}, retentionMode: 'unknown' })
  })
})
