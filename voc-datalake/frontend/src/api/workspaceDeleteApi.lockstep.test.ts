/**
 * The delete dialog's window (workspaceDeleteApi.ts `MEMBERSHIP_TTL_SECONDS`) against the server's membership cache,
 * read as TEXT from lambda/shared/workspace.py: changed on one side only, the dialog would promise a cut sooner or
 * later than the cache makes it (7.614.00).
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { z } from 'zod'
import { MEMBERSHIP_TTL_SECONDS } from './workspaceDeleteApi'

const SOURCE = readFileSync(join(__dirname, '../../../lambda/shared/workspace.py'), 'utf8')

const LANGUAGES = ['en', 'de', 'es', 'fr', 'ja', 'ko', 'pl', 'pt', 'zh'] as const

const COMMON = z.object({ workspaces: z.object({ delete: z.object({ doneGone: z.string() }) }) })

/** `workspaces.delete.doneGone` in `language`'s common.json. */
function doneGone(language: string): string {
  const text = readFileSync(join(__dirname, `../../public/locales/${language}/common.json`), 'utf8')
  return COMMON.parse(JSON.parse(text)).workspaces.delete.doneGone
}

describe('the delete dialog names the window, never an instant cut', () => {
  it.each(LANGUAGES)('%s says {{seconds}}', (language) => {
    expect(doneGone(language)).toContain('{{seconds}}')
  })
})

describe('the delete dialog\'s window mirrors lambda/shared/workspace.py', () => {
  it('MEMBERSHIP_TTL_SECONDS is the server\'s', () => {
    const line = SOURCE.split('\n').find((text) => text.startsWith('MEMBERSHIP_TTL_SECONDS: Final = '))
    expect(Number(line?.slice('MEMBERSHIP_TTL_SECONDS: Final = '.length).trim())).toBe(MEMBERSHIP_TTL_SECONDS)
  })
})
