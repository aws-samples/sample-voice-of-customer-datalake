/**
 * What an approval reports back for a deployment write the server refused from a workspace that still shares the
 * deployment's data (`shared_until_switched_on`): the fixed sentence, by the answer's code, for every tool
 * (create_project, create_participant_list, add_participants); any other 400 stays the generic one.
 */
import { describe, expect, it } from 'vitest'
import { ApiError } from '../../lib/errors'
import { safeErrorMessage } from './safeError'

describe('safeErrorMessage', () => {
  it("says the refusal of a write from a workspace that still shares the deployment's data", () => {
    expect(safeErrorMessage(new ApiError(400, 'server text', 'shared_until_switched_on'))).toMatch(
      /^Projects, people and agents are shared across the deployment until workspaces are switched on: do this/)
  })

  it("says the switch-on refusal without sending anyone to default (3h-S12a-1: every workspace is refused then)", () => {
    expect(safeErrorMessage(new ApiError(400, 'server text', 'shared_in_every_workspace'))).toBe(
      'People and agents are shared across the deployment until workspaces are switched on: do this outside a workspace.')
  })

  it('keeps any other 400 generic, never the server text', () => {
    expect(safeErrorMessage(new ApiError(400, 'server text', 'something_else'))).toBe('The request was rejected as invalid.')
  })
})
