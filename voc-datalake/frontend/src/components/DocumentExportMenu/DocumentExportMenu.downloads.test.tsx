/**
 * The document export menu's files: Markdown as written, plain text with the Markdown marks and links taken out, and
 * the printed PDF, which carries the open comments placed in its text (or on the whole document) when asked to.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import type { ReactElement } from 'react'
import { openExportMenu } from '@test/export-menu'
import { at } from '@test/defined'
import DocumentExportMenu from './DocumentExportMenu'
import { prdDocument } from './documentExport-fixtures'
import type { CommentThread } from '../../api/documentReviewSchema'
import type { ProjectDocument } from '../../api/types'

interface PrintRequest { readonly title: string; readonly content: ReactElement }

const downloadFile = vi.hoisted(() => vi.fn<(content: string, filename: string, mimeType: string) => void>())
const openPrintWindow = vi.hoisted(() => vi.fn<(options: PrintRequest) => Window | null>())
vi.mock('../../utils/file', async (importOriginal) => ({
  ...(await importOriginal<typeof import('../../utils/file')>()),
  downloadFile: (content: string, filename: string, mimeType: string) => downloadFile(content, filename, mimeType),
}))
vi.mock('../../utils/printUtils', () => ({ openPrintWindow: (options: PrintRequest) => openPrintWindow(options) }))

const TRIGGER = /download options/i
const RICH = '# Overview\n\nThis is **bold**, *italic* and `code` with [a link](https://example.com).\n\n- first\n1. second'

function commentThread(commentId: string, text: string, fields: Partial<CommentThread> = {}): CommentThread {
  return {
    comment_id: commentId, text, document_id: 'doc-1', version: 1, anchor: null, status: 'open', flagged: false,
    created_at: '2026-11-02T09:00:00Z', replies: [], addressed: null, from_review_link: false,
    author: { kind: 'user', name: 'Ada' }, ...fields,
  }
}

const quote = (exact: string) => ({ exact, prefix: '', suffix: '', heading: '' })

const SETTLED = commentThread('c3', 'Settled', { anchor: quote('Test content'), status: 'resolved' })
const STALE = commentThread('c4', 'Stale', { anchor: quote('A passage this version lost') })
const THREADS: CommentThread[] = [
  commentThread('c1', 'Looks right', {
    anchor: quote('Test content'),
    replies: [{ reply_id: 'r1', author: { kind: 'user', name: 'Ben' }, text: 'Agreed', flagged: false, at: '' }],
  }),
  commentThread('c2', 'Missing pricing', { author: { kind: 'persona', name: 'Cy', persona_id: 'p1' } }),
  SETTLED,
  STALE,
]

async function openMenu(document: ProjectDocument = prdDocument(), threads: readonly CommentThread[] | null = null) {
  return openExportMenu(<DocumentExportMenu document={document} threads={threads} />, TRIGGER)
}

/** Open the menu, optionally tick "Include open comments", print, and mount what was sent to print. */
async function printDocument(threads: readonly CommentThread[] | null, includeComments: boolean) {
  const user = await openMenu(prdDocument(), threads)
  if (includeComments) await user.click(screen.getByRole('menuitemcheckbox', { name: 'Include open comments' }))
  await user.click(screen.getByRole('menuitem', { name: /print or save as pdf/i }))
  render(at(openPrintWindow.mock.calls, 0)[0].content)
}

beforeEach(() => {
  downloadFile.mockReset()
  openPrintWindow.mockReset()
  openPrintWindow.mockReturnValue(window)
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('DocumentExportMenu — Markdown and text files', () => {
  it('downloads the Markdown as written, named after the title', async () => {
    const user = await openMenu(prdDocument({ content: RICH }))
    await user.click(screen.getByRole('menuitem', { name: /download as markdown/i }))
    expect(downloadFile).toHaveBeenCalledWith(RICH, 'Test_PRD.md', 'text/markdown')
  })

  it('downloads plain text without headings, emphasis, code marks, links or list numbers', async () => {
    const user = await openMenu(prdDocument({ content: RICH }))
    await user.click(screen.getByRole('menuitem', { name: /download as txt/i }))
    expect(downloadFile).toHaveBeenCalledWith(
      'Overview\n\nThis is bold, italic and code with a link.\n\n• first\nsecond', 'Test_PRD.txt', 'text/plain',
    )
  })

  it.each([
    ['a bracket that never closes', 'An [unclosed bracket', 'An [unclosed bracket'],
    ['brackets not followed by a link', 'A [note] here', 'A [note] here'],
    ['a link whose parenthesis never closes', 'A [label](no close', 'A [label](no close'],
    ['a link nested in another, kept once', '[a [b](u)](v)', 'a [b](v)'],
  ])('keeps the text around %s', async (_case, content, expected) => {
    const user = await openMenu(prdDocument({ content }))
    await user.click(screen.getByRole('menuitem', { name: /download as txt/i }))
    expect(downloadFile).toHaveBeenCalledWith(expected, 'Test_PRD.txt', 'text/plain')
  })
})

describe('DocumentExportMenu — the printed PDF and its comments', () => {
  it('offers "Include open comments" only for a document with comment threads', async () => {
    await openMenu()
    expect(screen.queryByRole('menuitemcheckbox', { name: 'Include open comments' })).not.toBeInTheDocument()
  })

  it('ticks "Include open comments" and keeps the menu open', async () => {
    const user = await openMenu(prdDocument(), THREADS)
    await user.click(screen.getByRole('menuitemcheckbox', { name: 'Include open comments' }))
    expect(screen.getByRole('menuitemcheckbox', { name: 'Include open comments' })).toHaveAttribute('aria-checked', 'true')
  })

  it('prints no comments unless asked to', async () => {
    await printDocument(THREADS, false)
    expect(screen.queryByRole('region', { name: 'Open comments' })).not.toBeInTheDocument()
  })

  it('prints the open threads still in the text, and those on the whole document, after it', async () => {
    await printDocument(THREADS, true)
    const section = screen.getByRole('region', { name: 'Open comments' })
    expect(section).toHaveTextContent('Test contentAda: Looks rightBen: Agreed')
    expect(section).toHaveTextContent('On the whole documentCy: Missing pricing')
    expect(section).not.toHaveTextContent(/Settled|Stale/)
  })

  it('prints no comments section when no open thread is left to print', async () => {
    await printDocument([SETTLED, STALE], true)
    expect(screen.queryByRole('region', { name: 'Open comments' })).not.toBeInTheDocument()
  })

  it('says so in development when the print document cannot be prepared', async () => {
    openPrintWindow.mockReturnValue(null)
    const consoleError = vi.spyOn(console, 'error').mockReturnValue(undefined)
    const user = await openMenu()
    await user.click(screen.getByRole('menuitem', { name: /print or save as pdf/i }))
    expect(consoleError).toHaveBeenCalledWith('Failed to prepare the print document.')
  })
})
