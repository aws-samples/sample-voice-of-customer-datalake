/**
 * LOCKSTEP: the restore_document_version and update_prototype_pin approval boundaries (./documentVersionSchemas) ⇄
 * the stream Lambda's declarations (`lambda/stream/src/assistant/tools/client/document-versions.ts`) ⇄ the pin route
 * (`lambda/shared/prototype_pins.py`). The other sides are read as TEXT (server code, not in the browser bundle): a
 * reply the stream accepts but the card refuses would be a card the user can never approve, and the reverse a reply
 * the route refuses after approval.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { MAX_PIN_REPLY_CHARS, restoreDocumentVersionArgs, updatePrototypePinArgs } from './documentVersionSchemas'

const ROOT = join(__dirname, '../../../..')
const read = (path: string) => readFileSync(join(ROOT, path), 'utf8')
const stream = read('lambda/stream/src/assistant/tools/client/document-versions.ts')
const pins = read('lambda/shared/prototype_pins.py')

function bound(source: string, pattern: RegExp): number {
  const match = pattern.exec(source)
  if (match?.[1] === undefined) throw new Error(`${String(pattern)} not found`)
  return Number(match[1])
}

const target = { project_id: 'proj_1', document_id: 'proto_1', pin_id: 'pin_1' }
const reply = (text: string) => updatePrototypePinArgs.safeParse({ ...target, action: 'reply', text }).success

describe('the version and pin tools: stream ⇄ SPA ⇄ route', () => {
  it('bounds a reply as the stream tool and the pin route do', () => {
    expect([bound(stream, /export const MAX_PIN_REPLY_CHARS = (\d+);/), bound(pins, /^MAX_REPLY_CHARS = (\d+)$/m)])
      .toStrictEqual([MAX_PIN_REPLY_CHARS, MAX_PIN_REPLY_CHARS])
    expect([reply('x'.repeat(MAX_PIN_REPLY_CHARS)), reply('x'.repeat(MAX_PIN_REPLY_CHARS + 1)), reply('   ')])
      .toStrictEqual([true, false, false])
  })

  it('takes the stream tool’s actions, and text only with a reply', () => {
    expect(stream).toMatch(/PIN_ACTIONS = \['reply', 'resolve', 'reopen'\] as const/)
    const ok = (args: Record<string, unknown>) => updatePrototypePinArgs.safeParse({ ...target, ...args }).success
    expect([ok({ action: 'resolve' }), ok({ action: 'reopen' }), ok({ action: 'resolve', text: 'x' }), ok({ action: 'delete' })])
      .toStrictEqual([true, true, false, false])
  })

  it('restores by the same three ids the stream tool requires', () => {
    expect(stream).toMatch(/required: \['project_id', 'document_id', 'restore_from'\]/)
    const ok = (args: Record<string, unknown>) => restoreDocumentVersionArgs.safeParse(args).success
    expect([ok({ project_id: 'p', document_id: 'd', restore_from: 'r2' }), ok({ project_id: 'p', document_id: 'd' }),
      ok({ project_id: 'p', document_id: 'd', restore_from: '../r2' })]).toStrictEqual([true, false, false])
  })
})
