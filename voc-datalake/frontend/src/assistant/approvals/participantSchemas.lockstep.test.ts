/**
 * LOCKSTEP: the participants tools' schemas, which the stream Lambda declares and the SPA's approval cards parse
 * with (`@stream/assistant/tools/client/participant-schemas`, one declaration) ⇄ what the engagement routes accept
 * (`lambda/shared/participants_intake.py`, `participants_store.py`, `participants_lists.py`, `ops_alerts.py`), read
 * as TEXT. A bound the tool accepts and the route does not would be rows the route rejects after the user approved
 * them.
 */
import { describe, it, expect } from 'vitest'
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { LIST_KINDS } from '../../api/participantsSchema'
import {
  LIST_ID_PATTERN, PARTICIPANT_LIMITS, PARTICIPANT_LIST_KINDS, isParticipantEmail,
} from '@stream/assistant/tools/client/participant-schemas'
import { optionalNonEmpty } from '@stream/assistant/tools/client/text-schemas'

const ROOT = join(__dirname, '../../../..')
const read = (file: string) => readFileSync(join(ROOT, file), 'utf8')
const intake = read('lambda/shared/participants_intake.py')
const store = read('lambda/shared/participants_store.py')
const lists = read('lambda/shared/participants_lists.py')
const opsAlerts = read('lambda/shared/ops_alerts.py')
const common = read('lambda/shared/engagement_common.py')

/** `NAME: Final = <int>` (or `NAME = <int>`) at the start of a line. */
function pythonInt(source: string, name: string): number {
  const captured = new RegExp(`^${name}(?:: Final)? = ([\\d_]+)`, 'm').exec(source)?.[1]
  if (captured === undefined) throw new Error(`${name} not found`)
  return Number(captured.replaceAll('_', ''))
}

/** `ops_alerts._EMAIL` itself (it is a valid JS pattern), full-matched as `re.fullmatch` does. */
const ROUTE_EMAIL_SOURCE = /^_EMAIL: Final = re\.compile\(r'([^']+)'\)$/m.exec(opsAlerts)?.[1] ?? '(?!)'
const ROUTE_EMAIL = new RegExp(`^(?:${ROUTE_EMAIL_SOURCE})$`)

const sorted = (values: readonly string[]) => [...values].sort((a, b) => a.localeCompare(b))

describe('participants tools: the address rule', () => {
  it.each([
    'ana@example.com', 'Ana.Lopez+beta@Example.CO.uk', 'a_b%c@acme-example.example', 'a@b.c',
    'no-at.example.com', 'a@@example.com', 'a@localhost', 'a@example..com', 'a b@example.com', '@example.com', 'a@example.com.',
    `${'x'.repeat(65)}@example.com`, `a@${'x'.repeat(64)}.com`,
  ])('judges the address %j as the route\u2019s own pattern does', (value) => {
    const routeAccepts = value.length <= PARTICIPANT_LIMITS.maxEmailChars && ROUTE_EMAIL.test(value.trim().toLowerCase())
    expect(isParticipantEmail(value)).toBe(routeAccepts)
  })
})

describe('participants tools ⇄ the routes', () => {
  it('one card is one members request, with the person field bounds of the store', () => {
    const L = PARTICIPANT_LIMITS
    expect(L.maxPeople).toBe(pythonInt(intake, 'MAX_PEOPLE_PER_REQUEST'))
    expect(store).toContain(`TEXT_LIMITS: Final = {'name': ${String(L.maxNameChars)}, 'company': ${String(L.maxCompanyChars)}, 'title': ${String(L.maxTitleChars)}, `)
    expect([L.maxTags, L.maxTagChars]).toStrictEqual([pythonInt(store, 'MAX_TAGS'), pythonInt(store, 'MAX_TAG_CHARS')])
  })

  it('the address rule is ops_alerts.normalize_email\u2019s', () => {
    expect(PARTICIPANT_LIMITS.maxEmailChars).toBe(pythonInt(opsAlerts, 'MAX_EMAIL_LENGTH'))
    expect(opsAlerts).toContain(String.raw`_EMAIL: Final = re.compile(r'[a-z0-9._%+\-]{1,64}@[a-z0-9\-]{1,63}(?:\.[a-z0-9\-]{1,63})+')`)
  })

  it('a list\u2019s name and description bounds are participants_lists\u2019', () => {
    expect(PARTICIPANT_LIMITS.maxListNameChars).toBe(pythonInt(lists, 'MAX_LIST_NAME'))
    expect(PARTICIPANT_LIMITS.maxListDescriptionChars).toBe(pythonInt(lists, 'MAX_LIST_DESCRIPTION'))
  })

  it('a list\u2019s kinds and id are participants_lists\u2019 (the tools\u2019 kinds and the SPA\u2019s list reads)', () => {
    const kinds = /^LIST_KINDS: Final = frozenset\(\{([^}]*)\}\)/m.exec(lists)?.[1] ?? ''
    const python = sorted(kinds.split(',').map((kind) => kind.trim().replaceAll("'", '')))
    expect(sorted(PARTICIPANT_LIST_KINDS)).toStrictEqual(python)
    expect(sorted(LIST_KINDS)).toStrictEqual(python)
    expect(LIST_ID_PATTERN.source).toBe(`^lst_[0-9a-f]{${String(pythonInt(common, 'ID_HEX_BYTES') * 2)}}$`)
  })
})

describe('optionalNonEmpty (the stream text rule the tools build their optional fields from)', () => {
  it('accepts an absent or non-blank value within the bound and refuses the rest', () => {
    const samples: unknown[] = [undefined, '', '   ', ' ok ', 'abcd', 'abcde', 7, null]
    const verdicts = (schema: { safeParse: (v: unknown) => { success: boolean } }) => samples.map((v) => schema.safeParse(v).success)
    expect(verdicts(optionalNonEmpty(4))).toStrictEqual([true, false, false, true, true, false, false, false])
  })
})
