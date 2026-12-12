/**
 * The shared stores' refusal sentence the web app shows (sharedUntilSwitched.ts): before the deployment's move into
 * default, "do this outside a workspace…"; once `GET /me/workspaces` says `deployment_moved` (the route split, slice
 * E), "…in the default workspace", as the server's own since slice B. A refusal is told by the server's sentence
 * first, so its ask-your-administrator case reads right though the web app cannot tell it; the codes are unchanged.
 */
import { afterEach, describe, expect, it } from 'vitest'
import { ApiError } from '../lib/errors'
import { sharedUntilSwitchedMessage, sharedUntilSwitchedText } from './sharedUntilSwitched'
import { setDeploymentMoved } from './workspacesRequired'

const BEFORE = 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this '
  + 'outside a workspace or in the default workspace.'
const EVERY_BEFORE = 'People and agents are shared across the deployment until workspaces are switched on: do this '
  + 'outside a workspace.'
const MOVED = 'Projects, people and agents are shared across the deployment until workspaces are switched on: do this '
  + 'in the default workspace.'
const EVERY_MOVED = 'People and agents are shared across the deployment until workspaces are switched on: do this in '
  + 'the default workspace.'
const ASK = "People and agents can't be changed in this workspace until the deployment's move into the default "
  + 'workspace is finished: ask your administrator.'

const refusal = (code: string, sentence = 'Shared until switched on') => new ApiError(400, sentence, code)

afterEach(() => setDeploymentMoved(false))

describe('the up-front sentence (no refusal yet)', () => {
  it.each([
    ['before the move', false, false, BEFORE], ['before the move, every workspace refused', true, false, EVERY_BEFORE],
    ['after the move', false, true, MOVED], ['after the move, every workspace refused', true, true, EVERY_MOVED],
  ])('%s', (_case, every, moved, sentence) => {
    setDeploymentMoved(moved)
    expect(sharedUntilSwitchedText(every)).toBe(sentence)
  })
})

describe('the up-front sentence in a workspace itself slugged default but refused (not the mark\'s)', () => {
  it.each([[false], [true]])('asks an administrator once moved, every workspace refused: %s', (every) => {
    expect(sharedUntilSwitchedText(every, true, 'default')).toBe(ASK)
  })

  it('is the plain one there before the move', () => {
    expect(sharedUntilSwitchedText(false, false, 'default')).toBe(BEFORE)
  })
})

describe("a refusal's sentence", () => {
  it.each([
    ['shared_until_switched_on', false, BEFORE], ['shared_in_every_workspace', false, EVERY_BEFORE],
    ['shared_until_switched_on', true, MOVED], ['shared_in_every_workspace', true, EVERY_MOVED],
  ])('%s, moved: %s, the server saying no known sentence: as the state says', (code, moved, sentence) => {
    setDeploymentMoved(moved)
    expect(sharedUntilSwitchedMessage(refusal(code))).toBe(sentence)
  })

  it.each([
    ['the moved sentence, though the app has not learnt the move', MOVED, false, MOVED],
    ['the sentence from before the move, though the app thinks it moved', BEFORE, true, BEFORE],
    ['ask your administrator (a workspace slugged default not the mark\'s, or a malformed mark)', ASK, true, ASK],
    ['ask your administrator, the app not knowing of the move', ASK, false, ASK],
  ])("is the server's own when it is one of the five: %s", (_case, sent, moved, shown) => {
    setDeploymentMoved(moved)
    expect(sharedUntilSwitchedMessage(refusal('shared_in_every_workspace', sent))).toBe(shown)
  })

  it('is none for any other error, the same sentence under another code included', () => {
    expect([sharedUntilSwitchedMessage(refusal('workspace_required', MOVED)), sharedUntilSwitchedMessage(new Error(MOVED))])
      .toStrictEqual([null, null])
  })
})
