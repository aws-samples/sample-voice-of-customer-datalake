/**
 * The prototype tools' approval boundary (./prototypeSchemas): `draft_prototype_revision` takes exactly one of an
 * instruction and pin ids, each up to the stream tool's bounds (`@stream/assistant/tools/client/prototype-limits`,
 * the one declaration both sides read), with each pin id held to the id rule; `set_prototype_walkthrough` takes the
 * walkthrough route's bounds.
 */
import { describe, expect, it } from 'vitest'
import { MAX_DRAFT_INSTRUCTION_CHARS, MAX_DRAFT_PINS, WALKTHROUGH_LIMITS } from '@stream/assistant/tools/client/prototype-limits'
import { draftPrototypeRevisionArgs, setPrototypeWalkthroughArgs } from './prototypeSchemas'

const base = { project_id: 'proj_1', document_id: 'proto_1' }
const pinId = (n: number) => `pin_${String(n).padStart(20, '0')}abcdef`
const pins = (count: number) => Array.from({ length: count }, (_, index) => pinId(index))
const ok = (args: Record<string, unknown>) => draftPrototypeRevisionArgs.safeParse({ ...base, ...args }).success

describe('draft_prototype_revision', () => {
  it('admits an instruction exactly up to the tool’s bound', () => {
    const bound = MAX_DRAFT_INSTRUCTION_CHARS
    expect([ok({ instruction: 'x'.repeat(bound) }), ok({ instruction: 'x'.repeat(bound + 1) }), ok({ instruction: '  ' })])
      .toStrictEqual([true, false, false])
  })

  it('admits pin ids exactly up to the tool’s bound, and exactly one of instruction / pin_ids', () => {
    expect([ok({ pin_ids: pins(MAX_DRAFT_PINS) }), ok({ pin_ids: pins(MAX_DRAFT_PINS + 1) }), ok({ pin_ids: [] })])
      .toStrictEqual([true, false, false])
    expect([ok({}), ok({ instruction: 'x', pin_ids: pins(1) })]).toStrictEqual([false, false])
  })

  it('checks each pin id with the id rule, the format left to the route, and folds a repeat', () => {
    expect([ok({ pin_ids: ['pin_odd_but_plain'] }), ok({ pin_ids: ['../x'] })]).toStrictEqual([true, false])
    expect(draftPrototypeRevisionArgs.parse({ ...base, pin_ids: [pinId(1), pinId(1)] })).toStrictEqual({ ...base, pin_ids: [pinId(1)] })
  })
})

describe('set_prototype_walkthrough', () => {
  const step = { title: 'Start', body: 'Open the menu.', selector: '#menu' }
  const steps = (count: number, over: Record<string, unknown> = {}) => Array.from({ length: count }, () => ({ ...step, ...over }))
  const fits = (list: unknown[]) => setPrototypeWalkthroughArgs.safeParse({ ...base, steps: list }).success

  it('takes the route’s step count and text bounds', () => {
    expect([fits(steps(WALKTHROUGH_LIMITS.steps)), fits(steps(WALKTHROUGH_LIMITS.steps + 1)), fits([])])
      .toStrictEqual([true, false, true])
    expect(fits(steps(1, { title: 'x'.repeat(WALKTHROUGH_LIMITS.titleChars + 1) }))).toBe(false)
    expect(fits(steps(1, { body: 'x'.repeat(WALKTHROUGH_LIMITS.bodyChars + 1) }))).toBe(false)
    expect(fits(steps(1, { selector: 'x'.repeat(WALKTHROUGH_LIMITS.selectorChars + 1) }))).toBe(false)
  })

  it('needs a selector or an anchor on each step', () => {
    expect(fits([{ title: 'Start', body: 'Open the menu.' }])).toBe(false)
    expect(fits([{ title: 'Start', body: 'Open the menu.', anchor: { bbox: { x: 0, y: 0, w: 1, h: 1 } } }])).toBe(true)
  })
})
