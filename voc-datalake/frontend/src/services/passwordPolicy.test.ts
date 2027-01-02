/**
 * @fileoverview Tests for newPasswordProblem: a mismatch first, then the minimum length, else nothing.
 */
import { describe, it, expect } from 'vitest'
import { APP_PASSWORD_MIN_LENGTH, newPasswordProblem } from './passwordPolicy'

const LONG = 'x'.repeat(APP_PASSWORD_MIN_LENGTH)

describe('newPasswordProblem', () => {
  it('names a mismatch before the length', () => {
    expect(newPasswordProblem('short', 'other')).toBe('mismatch')
  })

  it('names a password one character under the minimum', () => {
    const short = LONG.slice(1)
    expect(newPasswordProblem(short, short)).toBe('tooShort')
  })

  it('finds nothing in a matching password of the minimum length', () => {
    expect(newPasswordProblem(LONG, LONG)).toBeNull()
  })
})
