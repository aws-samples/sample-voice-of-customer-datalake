/**
 * @fileoverview What the benchmark case form checks before it sends (benchmarkCaseRules.ts): the case id's shape, the
 * JSON, and the `{record, files}` object with 1 to 100 fixture files as text; the record is sent under the id the
 * form names.
 */
import { describe, it, expect } from 'vitest'
import { readBenchCase } from './benchmarkCaseRules'

const RECORD = { schema: 'voc-bench/1', id: 'other-id', kind: 'bug', title: 'A cart of one item totals zero' }
const FILES = { 'cart.py': 'def total(items):\n    return 0\n' }
const json = (value: unknown) => JSON.stringify(value)
/** `count` empty fixture files. */
const filesOf = (count: number) => Object.fromEntries(Array.from({ length: count }, (_, i) => [`f${String(i)}.py`, '']))

describe('readBenchCase: the case id', () => {
  it.each(['', 'Cart-bug', '-cart', 'cart_bug', 'a'.repeat(64)])('refuses %j as a case id', (id) => {
    expect(readBenchCase(id, json({ record: RECORD, files: FILES }))).toStrictEqual({ ok: false, problem: 'id' })
  })

  it('takes lower-case letters, digits and hyphens up to 63, and a workspace id', () => {
    expect(readBenchCase('a'.repeat(63), json({ record: RECORD, files: FILES })).ok).toBe(true)
    expect(readBenchCase('ws_01JDA7K3M9Q2R5T8V0W4X6Y1Z3', json({ record: RECORD, files: FILES })).ok).toBe(true)
  })

  it('names the id first when the JSON is wrong too', () => {
    expect(readBenchCase('Bad', '{')).toStrictEqual({ ok: false, problem: 'id' })
  })
})

describe('readBenchCase: the case', () => {
  it('says the text is not JSON', () => {
    expect(readBenchCase('cart-bug', '{"record": ')).toStrictEqual({ ok: false, problem: 'json' })
  })

  it.each([
    ['an array', []],
    ['no files', { record: RECORD }],
    ['no record', { files: FILES }],
    ['a key of its own', { record: RECORD, files: FILES, note: 'x' }],
    ['a record that is a list', { record: [RECORD], files: FILES }],
    ['a file that is not text', { record: RECORD, files: { 'cart.py': 3 } }],
    ['no file at all', { record: RECORD, files: {} }],
    ['more than 100 files', { record: RECORD, files: filesOf(101) }],
  ])('refuses a case with %s', (_what, value) => {
    expect(readBenchCase('cart-bug', json(value))).toStrictEqual({ ok: false, problem: 'shape' })
  })

  it('sends the record under the id the form names, with the files as given', () => {
    expect(readBenchCase('cart-bug', json({ record: RECORD, files: FILES }))).toStrictEqual({
      ok: true, body: { record: { ...RECORD, id: 'cart-bug' }, files: FILES },
    })
  })

  it('takes 100 files', () => {
    expect(readBenchCase('cart-bug', json({ record: RECORD, files: filesOf(100) })).ok).toBe(true)
  })
})
