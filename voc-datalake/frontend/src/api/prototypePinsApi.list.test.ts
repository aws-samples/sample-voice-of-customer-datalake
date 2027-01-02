/**
 * The pins list a page at a time (G233): the first page has no query, a later one names the cursor, encoded; the
 * answer's `next_cursor` reads on, and a pin without an id is left out.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fetchApi } from '@test/fetchApiRoutes'
import { prototypePinsApi } from './prototypePinsApi'

vi.mock('./client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))

const PIN = 'pin_20261201000000000000a1b2c3'

describe('prototypePinsApi.list', () => {
  beforeEach(() => {
    fetchApi.mockReset().mockResolvedValue({ pins: [{ pin_id: PIN }, { status: 'open' }], next_cursor: PIN })
  })

  it('reads the first page with no query and keeps the cursor the server names', async () => {
    const page = await prototypePinsApi.list('proj 1', 'doc/3')
    expect(fetchApi).toHaveBeenCalledWith('/projects/proj%201/prototypes/doc%2F3/pins', undefined)
    expect(page.rows.map((pin) => pin.pin_id)).toStrictEqual([PIN])
    expect(page.nextCursor).toBe(PIN)
  })

  it('reads a later page after its cursor, encoded', async () => {
    await prototypePinsApi.list('proj_1', 'doc_1', 'pin x')
    expect(fetchApi).toHaveBeenCalledWith('/projects/proj_1/prototypes/doc_1/pins?cursor=pin%20x', undefined)
  })

  it('has no next page when the answer names no cursor', async () => {
    fetchApi.mockResolvedValue({ pins: [{ pin_id: PIN }], truncated: false, next_cursor: null })
    expect((await prototypePinsApi.list('proj_1', 'doc_1')).nextCursor).toBeNull()
  })
})
