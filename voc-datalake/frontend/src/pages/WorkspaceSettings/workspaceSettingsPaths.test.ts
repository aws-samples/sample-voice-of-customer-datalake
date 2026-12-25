/**
 * The workspace settings page's places: the page, its boards and one board's editor, and nothing else under it.
 */
import { describe, expect, it } from 'vitest'
import { boardsCardOf, workspaceBoardsCardPath, workspaceBoardsPath, workspaceSettingsPlaceOf } from './workspaceSettingsPaths'

describe('workspaceSettingsPaths', () => {
  it('writes the boards, a board (its id encoded) and a card of the boards', () => {
    expect([workspaceBoardsPath(), workspaceBoardsPath('brd 1'), workspaceBoardsCardPath('domains')]).toStrictEqual(
      ['/workspace-settings/boards', '/workspace-settings/boards/brd%201', '/workspace-settings/boards#domains'])
  })

  it.each([
    ['/workspace-settings', { view: 'cards' }],
    ['/workspace-settings/', { view: 'cards' }],
    ['/workspace-settings/boards', { view: 'boards', boardId: null }],
    ['/workspace-settings/boards/brd%201', { view: 'boards', boardId: 'brd 1' }],
    ['/workspace-settings/elsewhere', { view: 'unknown' }],
    ['/workspace-settings/boards/brd_1/more', { view: 'unknown' }],
    ['/workspace-settingsx', { view: 'unknown' }],
  ])('reads %s', (pathname, place) => {
    expect(workspaceSettingsPlaceOf(pathname)).toStrictEqual(place)
  })

  it("reads the boards' cards a hash names, and no other", () => {
    expect(['#domains', '#participants', '#brand', ''].map(boardsCardOf)).toStrictEqual(['domains', 'participants', null, null])
  })
})
