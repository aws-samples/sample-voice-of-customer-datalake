/**
 * What an approval reports back for a refused write: a status-derived sentence, never the server's text, or the
 * projects' own refusal by its code (`projects_in_deployment`). Since 8.00.00
 * the shared stores are split per workspace, so the old sharing codes (`shared_until_switched_on`,
 * `shared_in_every_workspace`) have no sentence of their own: an older server's 400 with one is the generic 400.
 */
import { describe, expect, it } from 'vitest'
import { ApiError } from '../../lib/errors'
import { safeErrorMessage } from './safeError'

describe('safeErrorMessage', () => {
  it.each(['shared_until_switched_on', 'shared_in_every_workspace', 'something_else'])(
    'keeps a 400 coded %s generic, never the server text', (code) => {
      expect(safeErrorMessage(new ApiError(400, 'server text', code))).toBe('The request was rejected as invalid.')
    })

  it("relays the projects' refusal of a create in a workspace by its code, never the server text", () => {
    expect(safeErrorMessage(new ApiError(400, 'server text', 'projects_in_deployment'))).toMatch(
      /^Projects are this deployment's until it moves into its default workspace/)
  })

  it('says a 403 is no permission', () => {
    expect(safeErrorMessage(new ApiError(403, 'server text', 'forbidden'))).toBe("You don't have permission to do this.")
  })
})
