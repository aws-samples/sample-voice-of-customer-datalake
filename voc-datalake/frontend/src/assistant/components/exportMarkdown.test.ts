/**
 * @fileoverview "Export conversation (Markdown)": the thread becomes a document of the person's and the assistant's
 * turns under the conversation's title (tool and system messages and empty turns left out), downloaded through a
 * temporary object URL that is freed after the click.
 */
import { afterEach, describe, it, expect, vi } from 'vitest'
import { downloadMarkdown, threadToMarkdown } from './exportMarkdown'
import type { Message } from '@ag-ui/core'

const LABELS = { user: 'You', assistant: 'Assistant' }

describe('threadToMarkdown', () => {
  it('writes each turn under its speaker, text parts joined and trimmed', () => {
    const messages: Message[] = [
      { id: 'm1', role: 'user', content: '  Why are reviews down?  ' },
      { id: 'm2', role: 'assistant', content: 'Late flights.' },
      { id: 'm3', role: 'user', content: [{ type: 'text', text: 'Show ' }, { type: 'text', text: 'three.' }] },
    ]

    expect(threadToMarkdown('Delays', messages, LABELS)).toBe(
      '# Delays\n\n## You\n\nWhy are reviews down?\n\n## Assistant\n\nLate flights.\n\n## You\n\nShow three.\n',
    )
  })

  it('leaves out tool and system messages and turns without text', () => {
    const messages: Message[] = [
      { id: 's1', role: 'system', content: 'Be brief.' },
      { id: 't1', role: 'tool', toolCallId: 'c1', content: '{"ok":true}' },
      { id: 'm1', role: 'assistant', content: '   ' },
    ]

    expect(threadToMarkdown('Empty', messages, LABELS)).toBe('# Empty\n')
  })
})

/** Spy on the object URL calls and the link click, recording them in order and keeping the saved blob. */
function recordDownload(): { events: string[]; blobs: Blob[] } {
  const recorded: { events: string[]; blobs: Blob[] } = { events: [], blobs: [] }
  vi.spyOn(URL, 'createObjectURL').mockImplementation((blob) => {
    if (blob instanceof Blob) recorded.blobs.push(blob)
    return 'blob:conversation'
  })
  vi.spyOn(URL, 'revokeObjectURL').mockImplementation((url) => { recorded.events.push(`revoke ${url}`) })
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function record(this: HTMLAnchorElement) {
    recorded.events.push(`click ${this.download} ${this.href}`)
  })
  return recorded
}

describe('downloadMarkdown', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('saves the Markdown under its file name and frees the object URL after the click', () => {
    const { events, blobs } = recordDownload()

    downloadMarkdown('chat.md', '# Delays\n')

    expect(events).toStrictEqual(['click chat.md blob:conversation', 'revoke blob:conversation'])
    expect(blobs.map((blob) => [blob.type, blob.size])).toStrictEqual([['text/markdown;charset=utf-8', 9]])
  })
})
