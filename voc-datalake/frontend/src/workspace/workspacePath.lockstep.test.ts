/**
 * The slug rule of workspacePath.ts (the create form's check and its suggestion) against the API's, read as TEXT from
 * lambda/shared/workspace_ids.py: `WORKSPACE_SLUG` is `SLUG_PATTERN` without its anchors, and `PLATFORM_SLUGS` with
 * `DEFAULT_WORKSPACE_SLUG` and `BOARD_SIGN_IN_SLUG` (`RESERVED_WORKSPACE_SLUGS`) is `RESERVED_WORKSPACE_SLUGS`.
 * Changed on one side only, the
 * form would suggest or send a slug the server refuses. One case per test.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { RESERVED_WORKSPACE_SLUGS, SLUG_PATTERN } from './workspacePath'

const SOURCE = readFileSync(join(__dirname, '../../../lambda/shared/workspace_ids.py'), 'utf8')

/** The text after `<name>: Final = ` on its code line, or null. */
function assigned(name: string): string | null {
  const line = SOURCE.split('\n').find((text) => text.startsWith(`${name}: Final = `))
  return line === undefined ? null : line.slice(`${name}: Final = `.length).trim()
}

/** The quoted literals of a line's value (`frozenset({'a', 'b'})` → a, b). */
function literals(text: string | null): string[] {
  return [...(text ?? '').matchAll(/'([^'\\]*)'/g)].map((match) => match[1] ?? '')
}

describe('the slug rule mirrors lambda/shared/workspace_ids.py', () => {
  it('SLUG_PATTERN is WORKSPACE_SLUG, anchored', () => {
    const pattern = /^re\.compile\(r'([^']*)'\)$/.exec(assigned('WORKSPACE_SLUG') ?? '')?.[1]
    expect(SLUG_PATTERN.source).toBe(`^${pattern ?? '(WORKSPACE_SLUG not found)'}$`)
  })

  it('RESERVED_WORKSPACE_SLUGS is PLATFORM_SLUGS with DEFAULT_WORKSPACE_SLUG and BOARD_SIGN_IN_SLUG, as the API reserves them', () => {
    expect(assigned('RESERVED_WORKSPACE_SLUGS')).toBe('PLATFORM_SLUGS | {DEFAULT_WORKSPACE_SLUG, BOARD_SIGN_IN_SLUG}')
    const server = [
      ...literals(assigned('PLATFORM_SLUGS')),
      ...literals(assigned('DEFAULT_WORKSPACE_SLUG')),
      ...literals(assigned('BOARD_SIGN_IN_SLUG')),
    ]
    expect(RESERVED_WORKSPACE_SLUGS).toStrictEqual(new Set(server))
  })
})
