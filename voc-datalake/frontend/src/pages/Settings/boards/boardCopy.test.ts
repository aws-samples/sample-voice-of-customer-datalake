/**
 * @fileoverview The sentence the Boards section shows for a refused board request: the API's own
 * reason code first, else the HTTP status, else a generic sentence.
 */
import { describe, expect, it } from 'vitest'
import { ApiError } from '../../../lib/errors'
import { boardErrorMessage } from './boardCopy'

/** Answers the key itself, so a spec reads which sentence was chosen. */
const keyOnly = (key: string): string => key

describe('boardErrorMessage', () => {
  it.each([
    ['a slug another board holds', new ApiError(409, 'slug_taken'), 'settings:boards.errors.slugTaken'],
    ['a status still in use, inside a longer reason', new ApiError(409, 'Cannot remove: status_in_use'), 'settings:boards.errors.statusInUse'],
  ])('explains %s by its reason code', (_label, error, key) => {
    expect(boardErrorMessage(error, keyOnly)).toBe(key)
  })

  it.each([
    ['403 without a reason', new ApiError(403), 'settings:boards.errors.forbidden'],
    ['404 with a reason it does not know', new ApiError(404, 'Board not found'), 'settings:boards.errors.notFound'],
    ['409 from a plain Error', new Error('API Error: 409'), 'settings:boards.errors.conflict'],
  ])('falls back to the status for %s', (_label, error, key) => {
    expect(boardErrorMessage(error, keyOnly)).toBe(key)
  })

  it.each([
    ['a 500', new ApiError(500)],
    ['a network failure', new TypeError('Failed to fetch')],
    ['no error at all', undefined],
  ])('says the generic sentence for %s', (_label, error) => {
    expect(boardErrorMessage(error, keyOnly)).toBe('settings:boards.errors.generic')
  })

  it('passes the chosen key through the translator', () => {
    const english = (key: string): string => `EN(${key})`
    expect(boardErrorMessage(new ApiError(403), english)).toBe('EN(settings:boards.errors.forbidden)')
  })
})
