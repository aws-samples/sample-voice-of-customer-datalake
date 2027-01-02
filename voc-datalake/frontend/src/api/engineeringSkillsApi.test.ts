/** The skills' answers as the screens read them: an unreadable answer is an error, never "no versions". */
import { afterEach, describe, it, expect, vi } from 'vitest'
import { engineeringSkillsApi, parseDetail, parseHistory, parseRoles, parseScorecards } from './engineeringSkillsApi'

describe('the skills answers', () => {
  it('refuse an answer with no list where the list should be', () => {
    expect(() => parseRoles({})).toThrow('The skills answer was unreadable')
    expect(() => parseHistory({ versions: 'none' })).toThrow('The skills answer was unreadable')
    expect(() => parseScorecards(null)).toThrow('The skills answer was unreadable')
    expect(() => parseDetail({ version: { version: 0 } })).toThrow('The skill version answer was unreadable')
  })

  it('keep the good entries of a list and drop a role off the catalog', () => {
    const roles = parseRoles({ roles: [{ role: 'fixer', current_version: 2, versions: 3, latest: null }, { role: 'wizard' }] })
    expect(roles.map((line) => line.role)).toStrictEqual(['fixer'])
  })

  it('read the scorecards\' scope as unknown unless the server says it is known', () => {
    expect(parseScorecards({ cards: [] }).scopeKnown).toBe(false)
    expect(parseScorecards({ cards: [], scope_known: true }).scopeKnown).toBe(true)
  })

  it('read the next page\'s token as the server gave it, and none on the last page', () => {
    expect(parseHistory({ versions: [], next_page: 'abc', current_version: 2 })).toStrictEqual(
      { currentVersion: 2, versions: [], nextPage: 'abc', template: null })
    expect(parseHistory({ versions: [], next_page: null }).nextPage).toBeNull()
  })
})

describe('a role\'s accepted versions (Registry → Create from a skill, frontend-15)', () => {
  afterEach(() => { vi.restoreAllMocks() })

  it('are read across every page of its history, an accepted one past the first page offered too', async () => {
    const pages: Record<string, unknown> = {
      '': { versions: [{ version: 22, status: 'proposed' }, { version: 21, status: 'rejected' }], next_page: 'p2' },
      p2: { versions: [{ version: 3, status: 'accepted' }, { version: 2, status: 'rejected' }], next_page: null },
    }
    const history = vi.spyOn(engineeringSkillsApi, 'history')
      .mockImplementation((_connection, _role, page) => Promise.resolve(parseHistory(pages[page])))
    const accepted = await engineeringSkillsApi.acceptedVersions('conn_1', 'fixer')
    expect([accepted.map((line) => line.version), history.mock.calls.map((call) => call[2])]).toStrictEqual([[3], ['', 'p2']])
  })
})
