/**
 * @fileoverview The API client keeps a repeated paste's first import from an error body (7.184.00, `imported`: its
 * count and time), so the paste dialog can say what was imported; a malformed one is dropped, never an error of its own.
 */
import { describe, it, expect } from 'vitest'
import { apiErrorFor } from './client'

const answer = (body: unknown) => new Response(JSON.stringify(body), { status: 409 })

describe('an error body\'s first import', () => {
  it('is kept with its count and time', async () => {
    const error = await apiErrorFor(answer({ success: false, error: 'This paste was imported already.',
      code: 'paste_imported', imported: { count: 3, at: '2026-11-29T18:00:04+00:00' } }))
    expect([error.code, error.imported]).toStrictEqual(['paste_imported', { count: 3, at: '2026-11-29T18:00:04+00:00' }])
  })

  it('is dropped when malformed, the rest of the answer kept', async () => {
    const error = await apiErrorFor(answer({ error: 'This paste was imported already.', code: 'paste_imported',
      imported: { count: -1, at: 7 } }))
    expect([error.code, error.message, error.imported]).toStrictEqual(
      ['paste_imported', 'This paste was imported already.', undefined])
  })
})
