/**
 * @fileoverview The scoring setup routes (docs/prioritization.md): the read answers the stored setup (bare or
 * wrapped in `config`), or the default at version 0 when the body is unreadable; a save answers a result, never a
 * throw: ok, a conflict (409), an invalid setup with the server's reason (400), or a failure.
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { resetFetchApi, routeFetchApi as route, sentFetchApiBody } from '@test/fetchApiRoutes'
import { ApiError } from '../lib/errors'
import { DEFAULT_AXES } from './prioritizationAxes'
import type { ScoringAxis } from './prioritizationAxes'
import type { AxisInput, PrioritizationConfig } from './prioritizationConfigApi'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const { prioritizationConfigApi, SCORING_CONFIG_KEY } = await import('./prioritizationConfigApi')

const PATH = '/projects/prioritization/config'

const AXIS: ScoringAxis = {
  id: 'reach', builtin: false, label: 'Reach', description: null, weight: 40,
  direction: 'higher_better', low_label: null, high_label: null, archived: false,
}

const STORED = { axes: [AXIS], config_version: 7, updated_at: '2026-12-01T10:00:00Z', updated_by: 'Ana Example' }

const READ: PrioritizationConfig = { axes: [AXIS], configVersion: 7, updatedAt: '2026-12-01T10:00:00Z', updatedBy: 'Ana Example' }

const UNSAVED: PrioritizationConfig = { axes: DEFAULT_AXES, configVersion: 0, updatedAt: null, updatedBy: null }

const INPUT: AxisInput = {
  label: 'Reach', description: null, weight: 40, direction: 'higher_better', low_label: null, high_label: null, archived: false,
}

function refuseSave(error: unknown): void {
  route({ [`PUT ${PATH}`]: () => { throw error } })
}

beforeEach(() => {
  resetFetchApi()
})

describe('getConfig', () => {
  it.each([
    ['a bare setup', STORED, READ],
    ['a setup wrapped in config', { config: STORED }, READ],
    ['a setup never saved, as the default axes, nobody and no time', { updated_at: '', updated_by: 5 }, UNSAVED],
    ['a body that is no setup, as the default at version 0', 'not a setup', UNSAVED],
  ])('reads %s', async (_label, answer, expected) => {
    route({ [`GET ${PATH}`]: () => answer })

    await expect(prioritizationConfigApi.getConfig()).resolves.toStrictEqual(expected)
  })

  it('names its read for the shared query cache', () => {
    expect(SCORING_CONFIG_KEY).toStrictEqual(['prioritization-config'])
  })
})

describe('saveConfig', () => {
  it('puts the axes with the version they were read at and answers ok', async () => {
    route({ [`PUT ${PATH}`]: () => STORED })

    const result = await prioritizationConfigApi.saveConfig([INPUT], 7)

    expect(sentFetchApiBody(PATH, 'PUT')).toStrictEqual({ axes: [INPUT], base_version: 7 })
    expect(result).toStrictEqual({ ok: true })
  })

  it.each([
    ['a save since the read (409)', new ApiError(409, 'Changed meanwhile'), { ok: false, kind: 'conflict' }],
    ['an invalid setup with its reason (400)', new ApiError(400, 'Weights must add up'), { ok: false, kind: 'invalid', message: 'Weights must add up' }],
    ['an invalid setup without a reason (400)', new ApiError(400), { ok: false, kind: 'invalid', message: null }],
    ['a refusal of a non-admin (403)', new ApiError(403, 'Admins only'), { ok: false, kind: 'failed', message: 'Admins only' }],
    ['a network failure', new TypeError('Failed to fetch'), { ok: false, kind: 'failed', message: null }],
  ])('answers %s as a result', async (_label, error, expected) => {
    refuseSave(error)

    await expect(prioritizationConfigApi.saveConfig([INPUT], 7)).resolves.toStrictEqual(expected)
  })
})
