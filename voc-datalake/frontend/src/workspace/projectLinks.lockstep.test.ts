/**
 * The server refusal a project link is recognised by (projectLinks.ts `isLinkRefusedHere`), against the value the
 * API raises, read as text from lambda/shared/library_routes.py `NOT_IN_A_WORKSPACE`. Changed on one side only, a
 * refused link would show as a failed save instead of a save without the link.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { LINK_NOT_IN_A_WORKSPACE } from './projectLinks'

const SHARED = join(__dirname, '../../../lambda/shared')

/** The one-line module constant `NAME: Final = '…'` of `file`, or null. */
function constant(file: string, name: string): string | null {
  const line = readFileSync(join(SHARED, file), 'utf8').split('\n').find((text) => text.startsWith(`${name}: Final = `))
  return line === undefined ? null : /= '([^'\\]*)'$/.exec(line)?.[1] ?? null
}

describe('the project link refusals, in step with the server', () => {
  it('reads the library\'s refusal in a workspace as the server raises it', () => {
    expect(constant('library_routes.py', 'NOT_IN_A_WORKSPACE')).toBe(LINK_NOT_IN_A_WORKSPACE)
  })
})
