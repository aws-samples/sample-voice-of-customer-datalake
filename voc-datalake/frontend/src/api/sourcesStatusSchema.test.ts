/**
 * @fileoverview Tests for the GET /sources/status and reset normalizers.
 * @module api/sourcesStatusSchema.test
 */
import { describe, it, expect } from 'vitest'
import { CLOSED_CIRCUIT, normalizeResetSource, normalizeSourcesStatus, normalizeToggleSource } from './sourcesStatusSchema'

const TRIPPED = {
  tripped: true, tripped_at: '2026-10-08T09:15:00+00:00', failure_count: 5, last_error: 'HTTPError: 503',
}

describe('normalizeSourcesStatus', () => {
  it('keeps a tripped circuit as the server sent it', () => {
    const status = normalizeSourcesStatus({ sources: { webscraper: { enabled: false, exists: true, circuit: TRIPPED } } })

    expect(status.sources.webscraper?.circuit).toStrictEqual(TRIPPED)
  })

  it('reads a record from a backend that predates the circuit as closed', () => {
    const status = normalizeSourcesStatus({ sources: { webscraper: { enabled: true, schedule: 'rate(1 hour)' } } })

    expect(status.sources.webscraper).toStrictEqual({ enabled: true, schedule: 'rate(1 hour)', circuit: CLOSED_CIRCUIT })
  })

  it('degrades each wrong-typed circuit field instead of dropping the record', () => {
    const status = normalizeSourcesStatus({
      sources: { webscraper: { enabled: 'yes', circuit: { tripped: true, tripped_at: 7, failure_count: '3', last_error: {} } } },
    })

    expect(status.sources.webscraper?.enabled).toBe(false)
    expect(status.sources.webscraper?.circuit).toStrictEqual({ tripped: true, tripped_at: null, failure_count: 3, last_error: null })
  })

  it('never reports a negative or fractional failure count', () => {
    const negative = normalizeSourcesStatus({ sources: { a: { circuit: { tripped: true, failure_count: -2 } } } })
    const fractional = normalizeSourcesStatus({ sources: { a: { circuit: { tripped: true, failure_count: 1.5 } } } })

    expect(negative.sources.a?.circuit.failure_count).toBe(0)
    expect(fractional.sources.a?.circuit.failure_count).toBe(0)
  })

  it('keeps the server error that says the circuit could not be read', () => {
    const status = normalizeSourcesStatus({
      sources: { a: { enabled: true, circuit: { ...CLOSED_CIRCUIT, error: 'Failed to retrieve circuit state' } } },
    })

    expect(status.sources.a?.circuit.error).toBe('Failed to retrieve circuit state')
  })

  it.each([null, 'nope', { sources: 'x' }])('reads %j as no sources', (raw) => {
    expect(normalizeSourcesStatus(raw)).toStrictEqual({ sources: {} })
  })

  it('reads a non-object entry as a disabled source with a closed circuit', () => {
    expect(normalizeSourcesStatus({ sources: { a: 'x' } }).sources.a).toStrictEqual({ enabled: false, circuit: CLOSED_CIRCUIT })
  })

  // 8.00.00 (G13): in a workspace each source carries its newest scheduled run there.
  describe('the scheduled run', () => {
    const RUN = {
      status: 'completed', started_at: '2026-11-15T09:00:00+00:00', completed_at: '2026-11-15T09:01:00+00:00',
      items_found: 2, errors: ['Example App: 3 storefronts failed (HTTP 403 x3)'],
    }
    const runOf = (scheduled: unknown) =>
      normalizeSourcesStatus({ sources: { a: { enabled: true, circuit: CLOSED_CIRCUIT, scheduled_run: scheduled } } }).sources.a?.scheduled_run

    it('keeps it as the server sent it', () => {
      expect(runOf(RUN)).toStrictEqual(RUN)
    })

    it('reads never_run, which names nothing else, with no times, nothing found and no errors', () => {
      expect(runOf({ status: 'never_run' })).toStrictEqual({
        status: 'never_run', started_at: null, completed_at: null, items_found: 0, errors: [],
      })
    })

    it('degrades each wrong-typed field instead of dropping the run', () => {
      expect(runOf({ status: '', started_at: 9, completed_at: null, items_found: '4', errors: ['RuntimeError', 7, ' '] }))
        .toStrictEqual({ status: 'unknown', started_at: null, completed_at: null, items_found: 4, errors: ['RuntimeError'] })
    })

    it.each([null, 'running', 3])('reads %j as no run', (scheduled) => {
      expect(runOf(scheduled)).toBeUndefined()
    })

    it('is absent outside a workspace, where the server names none', () => {
      const status = normalizeSourcesStatus({ sources: { a: { enabled: true, circuit: CLOSED_CIRCUIT } } })
      expect(Object.hasOwn(status.sources.a ?? {}, 'scheduled_run')).toBe(false)
    })
  })
})

describe('normalizeResetSource', () => {
  it('passes a successful reset through with its closed circuit', () => {
    const response = normalizeResetSource({ success: true, source: 'webscraper', enabled: false, circuit: CLOSED_CIRCUIT })

    expect(response).toStrictEqual({ success: true, source: 'webscraper', enabled: false, circuit: CLOSED_CIRCUIT })
  })

  it('reads a non-object answer as a failed reset', () => {
    expect(normalizeResetSource('oops').success).toBe(false)
  })
})

describe('normalizeToggleSource (a source enabled or disabled, and the breaker an enable closed)', () => {
  const ENABLED = { success: true, source: 'webscraper', enabled: true }

  it('carries the closed circuit an enable answers before the move', () => {
    expect(normalizeToggleSource({ ...ENABLED, circuit: CLOSED_CIRCUIT })).toStrictEqual({ ...ENABLED, circuit: CLOSED_CIRCUIT })
  })

  it.each([
    ['after the move (circuit_reset: false, no circuit)', { ...ENABLED, circuit_reset: false }],
    ['with circuit_reset: false beside a circuit', { ...ENABLED, circuit_reset: false, circuit: CLOSED_CIRCUIT }],
    ['a disable', { success: true, source: 'webscraper', enabled: false }],
    ['with a circuit that is null', { ...ENABLED, circuit: null }],
    ['with a circuit that is no object', { ...ENABLED, circuit: 'closed' }],
  ])('names no circuit %s', (_case, raw) => {
    expect(normalizeToggleSource(raw)).not.toHaveProperty('circuit')
  })

  it('reads a non-object answer as a failed toggle that closed nothing', () => {
    expect(normalizeToggleSource('oops')).toStrictEqual({ success: false, source: '', enabled: false })
  })
})
