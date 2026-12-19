/**
 * The joined-title ban (../../../eslint-rules/joined-test-title.mjs `JOINED_TEST_TITLE_SELECTORS`, 7.616.00; shared
 * with the CDK's and the streaming Lambda's configs since 7.617.00): a test title built with `+` is
 * refused in every call the feature gate's scanner reads (scripts/feature_gate/jsscan.py: a block, up to three of its
 * modifiers, an optional pre-call), as the scanner keeps only the first literal and the test would be registered by
 * half its name; the config applies it to a spec, and keeps a Document component spec's raw-HTML ban beside it. One
 * literal, a template literal, a `+` in the body or a later argument, an `.each` table and calls the scanner never
 * reads are left alone. (In the frontend's own suite since 7.616.00, beside the config it tests.)
 */
import { readFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { ESLint, Linter } from 'eslint'
import { describe, expect, it } from 'vitest'

const linter = new Linter({ configType: 'flat' })
// As src/theme/tooltipUsage.test.ts finds them: the frontend and the repository's root.
const FRONTEND = resolve(__dirname, '..')
const REPO = resolve(FRONTEND, '../..')

/** The shared rule's source (the test reads it as text: Vite loads no module outside the frontend). */
const SHARED_RULE = readFileSync(join(REPO, 'eslint-rules/joined-test-title.mjs'), 'utf8')

/** The names of the shared rule's `TEST_TITLE_CALLS.<key>` list (it may span lines). */
function ruleNames(key: string): string[] {
  const start = SHARED_RULE.indexOf(`  ${key}: [`)
  const literal = start === -1 ? '' : SHARED_RULE.slice(start, SHARED_RULE.indexOf(']', start))
  return [...literal.matchAll(/'([^']+)'/g)].flatMap((match) => (match[1] === undefined ? [] : [match[1]]))
}

const TEST_TITLE_CALLS = {
  blocks: ruleNames('blocks'), modifiers: ruleNames('modifiers'), preCalls: ruleNames('preCalls'),
}

/** The names in the scanner's set literal `name = {'a', 'b', ...}` (it may span lines). */
function scannerNames(name: string): string[] {
  const source = readFileSync(join(REPO, 'scripts/feature_gate/jsscan.py'), 'utf8')
  const literal = new RegExp(`^${name} = \\{([^}]*)\\}`, 'm').exec(source)?.[1] ?? ''
  const names = [...literal.matchAll(/'([^']+)'/g)].flatMap((match) => (match[1] === undefined ? [] : [match[1]]))
  return names.sort((a, b) => a.localeCompare(b))
}

function sorted(names: readonly string[]): string[] {
  return [...names].sort((a, b) => a.localeCompare(b))
}

function isRuleEntry(value: unknown): value is Linter.RuleEntry {
  return Array.isArray(value)
}

type Selector = { selector: string; message: string }

/** A rule setting's options (the entries after its severity). */
function ruleOptions(entry: Linter.RuleEntry): unknown[] {
  return Array.isArray(entry) ? [...entry].slice(1) : []
}

function isSelector(value: unknown): value is Selector {
  return typeof value === 'object' && value !== null && 'selector' in value && typeof value.selector === 'string'
    && 'message' in value && typeof value.message === 'string'
}

/** The `no-restricted-syntax` setting this config gives `path` (relative to the frontend), as it resolves. */
async function restrictedSyntaxFor(path: string): Promise<Linter.RuleEntry> {
  const eslint = new ESLint({ cwd: FRONTEND, overrideConfigFile: join(FRONTEND, 'eslint.config.js') })
  const config: unknown = await eslint.calculateConfigForFile(join(FRONTEND, path))
  const entry: unknown = typeof config === 'object' && config !== null && 'rules' in config
    && typeof config.rules === 'object' && config.rules !== null && 'no-restricted-syntax' in config.rules
    ? config.rules['no-restricted-syntax'] : undefined
  if (!isRuleEntry(entry)) throw new TypeError(`no no-restricted-syntax setting for ${path}`)
  return entry
}

/** The messages that setting reports on `code` (JSX allowed). */
function reported(entry: Linter.RuleEntry, code: string): string[] {
  const config: Linter.Config[] = [{
    languageOptions: { parserOptions: { ecmaFeatures: { jsx: true } } },
    rules: { 'no-restricted-syntax': entry },
  }]
  return linter.verify(code, config).map((message) => message.message)
}

/** The joined-title entries the frontend's config gives a spec (eslint-rules/joined-test-title.mjs's, by message). */
const JOINED_TEST_TITLE_SELECTORS: Selector[] = ruleOptions(await restrictedSyntaxFor('src/x.test.tsx'))
  .filter(isSelector).filter((entry) => entry.message.includes('scripts/feature_gate/jsscan.py'))

/** How many joined titles `code` holds, as the frontend's spec block reports them. */
function joinedTitles(code: string): number {
  const config: Linter.Config[] = [{ rules: { 'no-restricted-syntax': ['error', ...JOINED_TEST_TITLE_SELECTORS] } }]
  return linter.verify(code, config).filter((message) => message.ruleId === 'no-restricted-syntax').length
}

describe("the frontend's config, as it resolves for a spec", () => {
  it('refuses a joined title in a spec file', async () => {
    const entry = await restrictedSyntaxFor('src/x.test.tsx')
    expect(reported(entry, "it('a joined ' + 'title', () => {})"))
      .toStrictEqual([expect.stringContaining('scripts/feature_gate/jsscan.py')])
  })

  it("keeps a Document component spec's raw-HTML ban beside the joined-title one", async () => {
    const entry = await restrictedSyntaxFor('src/components/Document/x.test.tsx')
    expect(reported(entry, "it('a ' + 'b', () => <div dangerouslySetInnerHTML={{ __html: '' }} />)")).toStrictEqual([
      expect.stringContaining('scripts/feature_gate/jsscan.py'),
      'Raw HTML is never rendered in a document (markdownPolicy.tsx).',
    ])
  })
})

describe('a test title joined with +', () => {
  it('refuses a block', () => {
    expect(joinedTitles("it('a ' + 'b', () => {})")).toBe(1)
  })

  it('refuses describe', () => {
    expect(joinedTitles("describe('a ' + 'b', () => {})")).toBe(1)
  })

  it('refuses test, with a name', () => {
    expect(joinedTitles("test('a ' + name, () => {})")).toBe(1)
  })

  it('refuses suite', () => {
    expect(joinedTitles("suite('a ' + 'b', () => {})")).toBe(1)
  })

  it('refuses a modifier', () => {
    expect(joinedTitles("it.skip('a ' + 'b', () => {})")).toBe(1)
  })

  it('refuses describe.concurrent', () => {
    expect(joinedTitles("describe.concurrent('a ' + 'b', () => {})")).toBe(1)
  })

  it('refuses test.describe.serial', () => {
    expect(joinedTitles("test.describe.serial('a ' + name, () => {})")).toBe(1)
  })

  it('refuses three modifiers', () => {
    expect(joinedTitles("it.concurrent.skip.only('a ' + 'b', () => {})")).toBe(1)
  })

  it('refuses a pre-call', () => {
    expect(joinedTitles("describe.each([1])('a ' + 'b', () => {})")).toBe(1)
  })

  it('refuses a pre-call after a modifier', () => {
    expect(joinedTitles("it.concurrent.each([1])('a ' + name, () => {})")).toBe(1)
  })

  it('refuses describe.skip.each', () => {
    expect(joinedTitles("describe.skip.each([1])('a ' + 'b', () => {})")).toBe(1)
  })

  it('refuses skipIf', () => {
    expect(joinedTitles("it.skipIf(slow)('a ' + 'b', () => {})")).toBe(1)
  })

  it('refuses a pre-call after two modifiers', () => {
    expect(joinedTitles("it.concurrent.skip.each([1])('a ' + 'b', () => {})")).toBe(1)
  })

  it('leaves alone one literal', () => {
    expect(joinedTitles("it('a b', () => {})")).toBe(0)
  })

  it('leaves alone a template literal', () => {
    expect(joinedTitles("it(`a ${1}`, () => {})")).toBe(0)
  })

  it('leaves alone a + in the body', () => {
    expect(joinedTitles("it('a', () => { expect('x' + 'y').toBe('xy') })")).toBe(0)
  })

  it('leaves alone a + in a later argument', () => {
    expect(joinedTitles("it('a', () => {}, 1000 + 500)")).toBe(0)
  })

  it('leaves alone an each table', () => {
    expect(joinedTitles("it.each(['a' + 'b'])('%s', () => {})")).toBe(0)
  })

  it('leaves alone a call no block (submit)', () => {
    expect(joinedTitles("submit('a ' + 'b')")).toBe(0)
  })

  it('leaves alone test.step, not a modifier', () => {
    expect(joinedTitles("test.step('Open ' + name, () => {})")).toBe(0)
  })

  it('leaves alone it.skip.step, not a modifier', () => {
    expect(joinedTitles("it.skip.step('a ' + 'b', () => {})")).toBe(0)
  })

  it("names jsscan.py's BASES, so the two cannot drift apart", () => {
    expect(sorted(TEST_TITLE_CALLS.blocks)).toStrictEqual(scannerNames('BASES'))
  })

  it("names jsscan.py's MODIFIERS, so the two cannot drift apart", () => {
    expect(sorted(TEST_TITLE_CALLS.modifiers)).toStrictEqual(scannerNames('MODIFIERS'))
  })

  it("names jsscan.py's PRE_CALL, so the two cannot drift apart", () => {
    expect(sorted(TEST_TITLE_CALLS.preCalls)).toStrictEqual(scannerNames('PRE_CALL'))
  })

  it('says why, naming the scanner', () => {
    expect(new Set(JOINED_TEST_TITLE_SELECTORS.map((entry) => entry.message)))
      .toStrictEqual(new Set([expect.stringContaining('scripts/feature_gate/jsscan.py')]))
  })
})
