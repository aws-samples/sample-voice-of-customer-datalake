/**
 * The workspace gate's decision table (docs/multi-workspace.md, Request flow step 1).
 */
import { describe, expect, it } from 'vitest'
import { gateDecision } from './gateDecision'
import { ACME, JUNIPER } from '../test/workspaceFixtures'
const NONE = { kind: 'none' } as const

describe('gateDecision with a slug in the address', () => {
  it('enters the workspace the slug names', () => {
    expect(gateDecision({ kind: 'slug', slug: 'juniper' }, [ACME, JUNIPER], '/dashboard')).toStrictEqual({ kind: 'enter', workspace: JUNIPER })
  })

  it('enters a slug outside the list only with the platform console\'s record for that slug, as admin until the server says', () => {
    const entry = { id: 'ws_01JCFLDT0000000000000000F1', slug: 'acme-field' }
    expect(gateDecision({ kind: 'slug', slug: 'acme-field' }, [ACME], '/', entry)).toStrictEqual({ kind: 'enter-unlisted', workspace: { ...entry, name: '', role: 'admin' } })
    expect(gateDecision({ kind: 'slug', slug: 'juniper' }, [ACME], '/', entry)).toStrictEqual({ kind: 'not-found', workspaces: [ACME] })
    // A listed workspace is entered by its membership row, whatever the record says.
    expect(gateDecision({ kind: 'slug', slug: 'acme' }, [ACME], '/', { ...entry, slug: 'acme' })).toStrictEqual({ kind: 'enter', workspace: ACME })
  })

  it('answers not-found, with the caller\'s own, for a slug that is not theirs or cannot exist', () => {
    expect(gateDecision({ kind: 'slug', slug: 'globex' }, [ACME], '/')).toStrictEqual({ kind: 'not-found', workspaces: [ACME] })
    expect(gateDecision({ kind: 'invalid' }, [], '/')).toStrictEqual({ kind: 'not-found', workspaces: [] })
  })
})

describe('gateDecision without a slug', () => {
  it('moves a caller with one workspace into it, keeping the path, query and hash', () => {
    expect(gateDecision(NONE, [ACME], '/projects/p1?tab=docs#top')).toStrictEqual({ kind: 'redirect', to: '/workspace/acme/projects/p1?tab=docs#top' })
    expect(gateDecision(NONE, [ACME], '/')).toStrictEqual({ kind: 'redirect', to: '/workspace/acme/' })
  })

  it('offers the picker for two or more, never choosing one itself, keeping the path asked for', () => {
    expect(gateDecision(NONE, [ACME, JUNIPER], '/')).toStrictEqual({ kind: 'pick', workspaces: [ACME, JUNIPER], path: '/' })
    expect(gateDecision(NONE, [ACME, JUNIPER], '/dashboard')).toStrictEqual({ kind: 'pick', workspaces: [ACME, JUNIPER], path: '/dashboard' })
  })

  it('opens the app as before workspaces for none', () => {
    expect(gateDecision(NONE, [], '/dashboard')).toStrictEqual({ kind: 'without-workspace' })
  })
})

describe('gateDecision where a workspace is required (3h-S12a-2b: the projects\' switch on)', () => {
  it('shows the first run, never the app without a workspace, to a caller with none', () => {
    expect(gateDecision(NONE, [], '/projects', null, null, true)).toStrictEqual({ kind: 'first-run' })
  })

  it('says the list is unavailable, never opening the app, when it could not be read', () => {
    expect(gateDecision(NONE, null, '/prioritization', null, null, true)).toStrictEqual({ kind: 'unavailable', outside: true })
  })

  it('still moves a caller with one workspace into it and offers the picker for two', () => {
    expect(gateDecision(NONE, [ACME], '/projects', null, null, true)).toStrictEqual({ kind: 'redirect', to: '/workspace/acme/projects' })
    expect(gateDecision(NONE, [ACME, JUNIPER], '/', null, null, true)).toStrictEqual({ kind: 'pick', workspaces: [ACME, JUNIPER], path: '/' })
  })
})

describe('gateDecision when the list could not be read', () => {
  it('opens the app as before workspaces for an address without a slug', () => {
    expect(gateDecision(NONE, null, '/')).toStrictEqual({ kind: 'without-workspace' })
  })

  it.each([{ kind: 'slug', slug: 'acme' } as const, { kind: 'invalid' } as const])(
    'never opens a workspace address without its workspace (%j): it says the list is unavailable',
    (path) => {
      expect(gateDecision(path, null, '/')).toStrictEqual({ kind: 'unavailable' })
    },
  )
})
