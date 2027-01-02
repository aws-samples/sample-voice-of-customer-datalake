/**
 * The delete dialog's numbers against the server's, read as TEXT: its window (workspaceDeleteApi.ts
 * `MEMBERSHIP_TTL_SECONDS`) against lambda/shared/workspace.py's membership cache (7.614.00), and its links' limit
 * (`WORKSPACE_LINK_MINUTES`) against lambda/shared/scoped_keys.py `WORKSPACE_LINK_SECONDS`, the longest a workspace's
 * signed link lasts, plus that window (7.615.00): changed on one side only, the dialog would promise a cut sooner or
 * later than the server makes it.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { z } from 'zod'
import { FAMILY_POLICIES, cacheFamilyOf } from './queryPolicies'
import { MEMBERSHIP_TTL_SECONDS, WORKSPACE_LINK_MINUTES } from './workspaceDeleteApi'

const LAMBDA_SHARED = join(__dirname, '../../../lambda/shared')

const LANGUAGES = ['en', 'de', 'es', 'fr', 'ja', 'ko', 'pl', 'pt', 'zh'] as const

const COMMON = z.object({ workspaces: z.object({ delete: z.object({ doneGone: z.string() }) }) })

/** `workspaces.delete.doneGone` in `language`'s common.json. */
function doneGone(language: string): string {
  const text = readFileSync(join(__dirname, `../../public/locales/${language}/common.json`), 'utf8')
  return COMMON.parse(JSON.parse(text)).workspaces.delete.doneGone
}

/** The value of `name: Final = ...` in a lambda/shared module: a number, or a product of numbers (`15 * 60`). */
function serverConstant(module: string, name: string): number {
  const prefix = `${name}: Final = `
  const line = readFileSync(join(LAMBDA_SHARED, module), 'utf8').split('\n').find((text) => text.startsWith(prefix))
  return (line?.slice(prefix.length).split('*') ?? ['NaN']).reduce((product, factor) => product * Number(factor), 1)
}

describe('the delete dialog names its window and its links\' limit, never an instant cut', () => {
  it.each(LANGUAGES)('%s says {{seconds}} and {{minutes}}', (language) => {
    expect([doneGone(language).includes('{{seconds}}'), doneGone(language).includes('{{minutes}}')])
      .toStrictEqual([true, true])
  })
})

/** The query roots whose answers carry a workspace's signed links: the design system's logo and assets (the
 *  assistant's approval preview reads them too, ['assistant', 'design-system-preview']), the projects' and the
 *  library's persona avatars and prototypes (a project's "Copy from..." sources too), the data explorer's previews. */
const SIGNED_LINK_ROOTS = [
  'design-system', 'assistant', 'project', 'all-project-details', 'company-personas', 'persona-copy-sources',
  'data-explorer-s3',
]

describe('a workspace\'s signed links leave an unused cache before they expire, refetched on focus', () => {
  it.each(SIGNED_LINK_ROOTS)('%s: gcTime under WORKSPACE_LINK_SECONDS, refetched on focus', (root) => {
    const policy = FAMILY_POLICIES[cacheFamilyOf([root])]
    const linkMs = serverConstant('scoped_keys.py', 'WORKSPACE_LINK_SECONDS') * 1_000
    expect([policy.gcTime < linkMs, policy.refetchOnWindowFocus]).toStrictEqual([true, true])
  })
})

describe('the delete dialog\'s numbers mirror lambda/shared', () => {
  it('MEMBERSHIP_TTL_SECONDS is workspace.py\'s', () => {
    expect(serverConstant('workspace.py', 'MEMBERSHIP_TTL_SECONDS')).toBe(MEMBERSHIP_TTL_SECONDS)
  })

  it('WORKSPACE_LINK_MINUTES is the last link\'s end: the longest link plus the window, rounded up', () => {
    const lastLinkEnds = serverConstant('scoped_keys.py', 'WORKSPACE_LINK_SECONDS')
      + serverConstant('workspace.py', 'MEMBERSHIP_TTL_SECONDS')
    expect(WORKSPACE_LINK_MINUTES).toBe(Math.ceil(lastLinkEnds / 60))
  })
})
