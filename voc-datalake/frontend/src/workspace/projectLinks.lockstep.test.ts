/**
 * The server refusal a project link is recognised by (projectLinks.ts `isLinkRefusedHere`, the Library page's
 * libraryErrors.ts `BY_CODE`), against the code the API raises, read as text from lambda/shared/library_routes.py
 * `NOT_IN_A_WORKSPACE_CODE`. Changed on one side only, a refused link would show as a failed save instead of a save
 * without the link.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { ApiError } from '../lib/errors'
import { libraryFailure } from '../pages/Library/libraryErrors'
import { LINK_UNAVAILABLE_CODE } from './projectLinks'

const SHARED = join(__dirname, '../../../lambda/shared')

/** The one-line module constant `NAME: Final = '…'` of `file`, or null. */
function constant(file: string, name: string): string | null {
  const line = readFileSync(join(SHARED, file), 'utf8').split('\n').find((text) => text.startsWith(`${name}: Final = `))
  return line === undefined ? null : /= '([^'\\]*)'$/.exec(line)?.[1] ?? null
}

describe('the project link refusals, in step with the server', () => {
  it('reads the library\'s refusal in a workspace by the code the server raises', () => {
    expect(constant('library_routes.py', 'NOT_IN_A_WORKSPACE_CODE')).toBe(LINK_UNAVAILABLE_CODE)
  })

  it('has the Library page say that refusal in its own words, by the same code', () => {
    expect(libraryFailure(new ApiError(400, 'any words', LINK_UNAVAILABLE_CODE))).toBe('linkUnavailable')
  })
})
