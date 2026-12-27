/**
 * The page's composition: which canvas a document gets (its own, or inside the review view for a PR/FAQ / PRD),
 * editable or read-only, which content it shows (stored vs display text), the title rule, where the evidence goes,
 * the action bar's seam and what sits around the canvas. The editor, the review view, the save hook, the bar and the
 * assistant's pending edit are other tracks' and mocked.
 */
import { afterEach, beforeEach, describe, expect, it, onTestFinished, vi } from 'vitest'
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useEffect } from 'react'
import { MemoryRouter } from 'react-router-dom'
import { canvasHandleDouble } from '@test/canvasHandleDouble'
import { renderWithQueryClient as render } from '@test/query-client'
import { stubElementScrollIntoView } from '@test/stubScrollTo'
import { makeProject } from '../../../pages/ProjectDetail/project-detail-fixtures'
import { VIEWER_ACCESS } from '../../../pages/ProjectDetail/projectAccess-fixtures'
import DocumentPage from './DocumentPage'
import { useFocusViewActive } from './focusView'
import { useDocumentViewStore } from './usePageView'
import { selectedRange } from '@test/selectText'
import type { ReactNode } from 'react'
import type { ProjectDocument } from '../../../api/types'
import type { OutlineItem } from '../../Document/types'

const handle = canvasHandleDouble()
const canvasState = {
  content: '', title: 'Notes', setTitle: vi.fn(), rename: vi.fn(() => Promise.resolve()), draft: '', onChange: vi.fn(),
  dirty: false, saving: false,
  save: vi.fn(), discard: vi.fn(), conflict: null, titleEditable: true, handleRef: { current: handle },
  editable: true, selectDoc: vi.fn(), reloadLatest: vi.fn(), guardDialog: null, reviseRefused: null,
}
/** The headings the mocked canvas reports on load. */
const outline: OutlineItem[] = []

vi.mock('../actions/useCanvasDocument', () => ({ useCanvasDocument: vi.fn(() => canvasState) }))
vi.mock('../actions/DocumentActionsBar', () => ({
  default: ({ share, threads, canEdit, focus, focusButtonRef }: {
    share: unknown; threads: readonly unknown[] | null; canEdit: boolean
    focus: { active: boolean; toggle: () => void }; focusButtonRef: React.Ref<HTMLButtonElement>
  }) => (
    <div data-testid="actions-bar" data-share={share === null ? 'none' : 'comments'} data-can-edit={String(canEdit)}
      data-threads={threads === null ? 'none' : String(threads.length)}>
      <button ref={focusButtonRef} type="button" aria-pressed={focus.active} onClick={focus.toggle}>Full screen</button>
    </div>
  ),
}))
vi.mock('../../Document/edit/editor/CanvasEditor', () => ({
  default: function MockCanvasEditor({ markdown, editable, ariaLabel, onOutlineChange }: {
    markdown: string; editable: boolean; ariaLabel: string; onOutlineChange?: (items: readonly OutlineItem[]) => void
  }) {
    useEffect(() => onOutlineChange?.([...outline]), [onOutlineChange])
    return <div data-testid="canvas" data-editable={String(editable)} aria-label={ariaLabel}>{markdown}</div>
  },
}))
vi.mock('../../../pages/ProjectDetail/DocumentReviewView', () => ({
  default: ({ markdown, editable, evidence, handleRef }: {
    markdown: string; editable: boolean; evidence?: ReactNode; handleRef?: unknown
  }) => (
    <div data-testid="review-view" data-editable={String(editable)} data-handle={String(handleRef === canvasState.handleRef)}>
      <div data-testid="review-markdown">{markdown}</div>
      {evidence}
    </div>
  ),
}))
vi.mock('../actions/AssistantDiffOnCanvas', () => ({
  default: ({ projectId, document, state }: { projectId: string; document: ProjectDocument; state: unknown }) => (
    <div data-testid="assistant-diff" data-project={projectId} data-document={document.document_id}
      data-state={String(state === canvasState)} />
  ),
}))
// Its own rule (AI mode, gated types) is HumanDrivenNotice's spec; here only where it sits.
vi.mock('../../AiCoach/HumanDrivenNotice', () => ({
  DocumentCoachingNotice: () => <div data-testid="document-coaching-notice" />,
}))
const comments = {
  query: { isSuccess: true, data: { threads: [{ comment_id: 'c1' }] } },
  share: null, createShare: vi.fn(), revokeShare: vi.fn(),
}
vi.mock('../../../pages/ProjectDetail/useDocumentComments', () => ({ useDocumentComments: vi.fn(() => comments) }))

const editor = makeProject({ project_id: 'proj-1', name: 'P', description: '' })
const viewer = { ...editor, access: VIEWER_ACCESS }
const STORED = 'Plan [FR:req123]'
const LINKED = '/feature-requests/requests/req123'

function doc(overrides: Partial<ProjectDocument>): ProjectDocument {
  return {
    document_id: 'doc-1', document_type: 'custom', title: 'Notes', content: STORED,
    created_at: '2026-01-05T00:00:00Z', ...overrides,
  }
}

/** `onCanvas`: the stored text the canvas is on (its baseline); the selected document's own by default. */
function renderPage(document: ProjectDocument, canEdit = true, onCanvas = document.content, entry = '/projects/proj-1/documents',
  opening: { openOn?: 'title' | 'text'; onOpened?: () => void } = {}) {
  // The canvas's own rule (useCanvasDocument): a viewer's canvas is never editable.
  if (!canEdit) canvasState.editable = false
  canvasState.content = onCanvas
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <DocumentPage project={canEdit ? editor : viewer} document={document} documents={[document]} canEdit={canEdit}
        onSelectDoc={vi.fn()} onDeleteDoc={vi.fn()} isDeleting={false} {...opening} />
    </MemoryRouter>,
  )
}

beforeEach(() => {
  outline.splice(0)
  canvasState.titleEditable = true
  canvasState.editable = true
  canvasState.dirty = false
  comments.query.isSuccess = true
  vi.clearAllMocks()
})

/** A document with no comments on the page, and its title field. */
function renderTitled() {
  const user = userEvent.setup()
  renderPage(doc({}))
  return { user, title: screen.getByRole('textbox', { name: 'Document title' }) }
}

describe('DocumentPage: a document with no comments (research, custom)', () => {
  it('is edited in place: the editable canvas on the stored content', () => {
    renderPage(doc({}))
    const canvas = screen.getByTestId('canvas')
    expect(canvas).toHaveAttribute('data-editable', 'true')
    // Stored, not display text: a save must never bake the citation links into the content.
    expect(canvas).toHaveTextContent(STORED)
    expect(canvas.textContent).not.toContain(LINKED)
  })

  it('gives the editable canvas the version it is on, not a newer copy the page selected meanwhile', () => {
    // Dirty by its title only, the canvas stays on the version it loaded: the refetched text must not replace its own.
    renderPage(doc({ content: 'Theirs, refetched', revision: 5 }), true, STORED)
    expect(screen.getByTestId('canvas')).toHaveTextContent(STORED)
  })

  it('renames in place: typing changes nothing yet, Enter saves the new name and leaves for the text', async () => {
    const { user, title } = renderTitled()
    await user.type(title, 'X')
    expect([title.getAttribute('value'), canvasState.rename.mock.calls.length]).toStrictEqual(['NotesX', 0])
    await user.keyboard('{Enter}')
    expect(canvasState.rename.mock.calls).toStrictEqual([['NotesX']])
    expect(handle.focus).toHaveBeenCalledWith()
  })

  it('saves the new name when the title is left, once, and trims it', async () => {
    const { user, title } = renderTitled()
    await user.clear(title)
    await user.type(title, '  Field notes  ')
    await user.tab()
    expect(canvasState.rename.mock.calls).toStrictEqual([['Field notes']])
  })

  it('puts the saved name back on Escape, saving nothing', async () => {
    const { user, title } = renderTitled()
    await user.type(title, ' draft')
    await user.keyboard('{Escape}')
    expect(title).toHaveValue('Notes')
    await user.tab()
    expect(canvasState.rename).not.toHaveBeenCalled()
  })

  it('refuses an empty name: Enter says why and keeps the field, leaving it puts the saved name back', async () => {
    const { user, title } = renderTitled()
    await user.clear(title)
    await user.keyboard('{Enter}')
    // (why first, then the field's own hint, its Tooltip description since 504f23203)
    expect(title).toHaveAccessibleDescription('A document needs a name. Click to rename. Enter saves, Escape cancels.')
    expect([title.getAttribute('aria-invalid'), handle.focus.mock.calls.length]).toStrictEqual(['true', 0])
    await user.tab()
    expect([title.getAttribute('aria-invalid'), canvasState.rename.mock.calls.length, title.getAttribute('value')])
      .toStrictEqual([null, 0, 'Notes'])
  })

  it('saves nothing when the name is left unchanged', async () => {
    const { user, title } = renderTitled()
    await user.type(title, 'X{Backspace}')
    await user.keyboard('{Enter}')
    expect(canvasState.rename).not.toHaveBeenCalled()
  })

  it('opens a document just created blank on its title, selected, and says it took the focus', () => {
    const onOpened = vi.fn()
    renderPage(doc({}), true, STORED, undefined, { openOn: 'title', onOpened })
    const title = screen.getByRole('textbox', { name: 'Document title' })
    expect(title).toHaveFocus()
    expect(selectedRange(title)).toStrictEqual([0, 'Notes'.length])
    expect(onOpened).toHaveBeenCalledTimes(1)
  })

  it('shows its details under the title: the owner, when it was edited, its words and type', () => {
    canvasState.draft = 'Two words'
    onTestFinished(() => { canvasState.draft = '' })
    renderPage(doc({ updated_at: new Date().toISOString() }))
    const details = screen.getByRole('list', { name: 'Document details' })
    expect(within(details).getAllByRole('listitem').map((chip) => chip.textContent))
      .toStrictEqual(['Edited now', '2 words · 1 min read', 'CUSTOM'])
  })

  it('shows the evidence beside the text and its type', () => {
    renderPage(doc({}))
    expect(screen.getByRole('heading', { name: 'Evidence' })).toBeInTheDocument()
    expect(screen.getByText('CUSTOM')).toBeInTheDocument()
    expect(screen.queryByTestId('review-view')).not.toBeInTheDocument()
  })

  it('hands the bar no review link', () => {
    renderPage(doc({}))
    expect(screen.getByTestId('document-detail-pane')).toBeInTheDocument()
    expect(screen.getByTestId('actions-bar')).toHaveAttribute('data-share', 'none')
  })

  it('is a read-only canvas on the display text for a viewer', () => {
    renderPage(doc({}), false)
    const canvas = screen.getByTestId('canvas')
    expect(canvas).toHaveAttribute('data-editable', 'false')
    expect(canvas.textContent).toContain(LINKED)
    expect(screen.getByTestId('actions-bar')).toHaveAttribute('data-can-edit', 'false')
  })

  it('shows a viewer the title as a heading', () => {
    renderPage(doc({}), false)
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 2, name: 'Notes' })).toBeInTheDocument()
  })

  it('keeps the title a heading when the hook says it is not editable', () => {
    canvasState.titleEditable = false
    renderPage(doc({}))
    expect(screen.queryByRole('textbox', { name: 'Document title' })).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { level: 2, name: 'Notes' })).toBeInTheDocument()
  })

  it('keeps the provenance under the text', () => {
    renderPage(doc({
      derivation: {
        sources: [{ document_id: 'gone_1', role: 'reference' }], selected_document_count: 1, feedback_count: 4,
        persona_ids: [], visual_document_ids: [], product_context_included: false,
      },
    }))
    expect(screen.getByTestId('document-derivation')).toHaveTextContent('4 feedback items used')
  })
})

describe('DocumentPage: a PR/FAQ or PRD', () => {
  const prd = doc({ document_type: 'prd', title: 'Checkout PRD (v2)', version: 2 })

  it('puts the editable canvas in the review view, on the stored content', () => {
    canvasState.titleEditable = false
    renderPage(prd)
    const review = screen.getByTestId('review-view')
    expect(review).toHaveAttribute('data-editable', 'true')
    expect(review).toHaveAttribute('data-handle', 'true')
    expect(screen.getByTestId('review-markdown')).toHaveTextContent(STORED)
    expect(screen.queryByTestId('canvas')).not.toBeInTheDocument()
  })

  it('gives the review view the evidence for its second rail tab', () => {
    renderPage(prd)
    const review = screen.getByTestId('review-view')
    expect(within(review).getByTestId('evidence-cards')).toBeInTheDocument()
    // Inside a tab, which names it: no heading of its own.
    expect(within(review).queryByRole('heading', { name: 'Evidence' })).not.toBeInTheDocument()
  })

  it('offers Lineage on the evidence rail of a document that cites reviews, to a viewer too (the route is view level)', () => {
    renderPage(doc({ content: 'Late again. [fb:r1]' }), false)
    expect(within(screen.getByTestId('evidence-cards')).getByRole('button', { name: 'Lineage' })).toBeInTheDocument()
  })

  it('offers no Lineage for a document with nothing to trace', () => {
    renderPage(doc({}))
    expect(screen.queryByRole('button', { name: 'Lineage' })).not.toBeInTheDocument()
  })

  it('hands the bar the comments’ review link once they load, and shows the series title as a heading', () => {
    canvasState.titleEditable = false
    renderPage(prd)
    expect(screen.getByTestId('actions-bar')).toHaveAttribute('data-share', 'comments')
    expect(screen.getByRole('heading', { level: 2, name: 'Checkout PRD (v2)' })).toBeInTheDocument()
  })

  it('offers no review link while the comments are unavailable', () => {
    comments.query.isSuccess = false
    renderPage(prd)
    expect(screen.getByTestId('actions-bar')).toHaveAttribute('data-share', 'none')
    expect(screen.getByTestId('actions-bar')).toHaveAttribute('data-threads', 'none')
  })

  it('hands the bar the threads for the PDF\'s "Include open comments" once they load', () => {
    renderPage(prd)
    expect(screen.getByTestId('actions-bar')).toHaveAttribute('data-threads', '1')
  })

  it('is read-only on the display text for a viewer', () => {
    renderPage(prd, false)
    expect(screen.getByTestId('review-view')).toHaveAttribute('data-editable', 'false')
    expect(screen.getByTestId('review-markdown').textContent).toContain(LINKED)
  })
})

describe('DocumentPage: a decision', () => {
  it('is a read-only canvas on the display text, even for an editor', () => {
    canvasState.editable = false
    canvasState.titleEditable = false
    renderPage(doc({ document_type: 'decision', title: 'Go with plan B' }))
    expect(screen.getByTestId('canvas')).toHaveAttribute('data-editable', 'false')
    expect(screen.getByTestId('canvas').textContent).toContain(LINKED)
    expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
  })
})

describe('DocumentPage: around the canvas', () => {
  it('shows the assistant’s pending edit of this document after the action bar, before the coaching notice', () => {
    renderPage(doc({}))
    const diff = screen.getByTestId('assistant-diff')
    // This project and document; the canvas it reloads after an approved edit is the page's own.
    expect(Object.fromEntries(Object.entries(diff.dataset))).toStrictEqual({
      testid: 'assistant-diff', project: 'proj-1', document: 'doc-1', state: 'true',
    })
    const bar = screen.getByTestId('actions-bar')
    const notice = screen.getByTestId('document-coaching-notice')
    expect(bar.compareDocumentPosition(diff) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(diff.compareDocumentPosition(notice) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
  })

  it('keeps a phone’s pinned Save bar off the text only while there are unsaved changes', () => {
    const { unmount } = renderPage(doc({}))
    expect(screen.getByTestId('document-detail-pane')).not.toHaveClass('max-sm:pb-20')
    unmount()
    canvasState.dirty = true
    renderPage(doc({}))
    expect(screen.getByTestId('document-detail-pane')).toHaveClass('max-sm:pb-20')
  })
})

describe('DocumentPage: the focus view', () => {
  // jsdom has no scrollIntoView: the stub notes any scroll the page would make.
  beforeEach(() => stubElementScrollIntoView())

  it('fills the window from `/focus` (no card edge), says how to leave, and the shell steps aside', () => {
    render(<ShellProbe />)
    renderPage(doc({}), true, STORED, '/projects/proj-1/documents/doc-1/focus')
    expect(paneLook()).toStrictEqual({ focus: true, card: false, fullHeight: true, note: 'Full screen. Press Escape to leave.' })
    expect(screen.getByTestId('canvas-focus-note')).toHaveAttribute('aria-live', 'polite')
    expect(screen.getByTestId('shell')).toHaveTextContent('true')
  })

  it('is the card on the page otherwise; the toggle enters it and moves focus to the canvas', async () => {
    const user = userEvent.setup()
    renderPage(doc({}))
    expect(paneLook()).toStrictEqual({ focus: false, card: true, fullHeight: false, note: '' })
    await user.click(screen.getByRole('button', { name: 'Full screen' }))
    expect(paneLook().focus).toBe(true)
    await nextFrame()
    expect(handle.focus).toHaveBeenCalledTimes(1)
  })

  it('brings the page header into view once the chrome is gone, then focuses the canvas without scrolling it into view', async () => {
    const user = userEvent.setup()
    const order: string[] = []
    const scrolled: Element[] = []
    vi.mocked(Element.prototype.scrollIntoView).mockImplementation(function (this: Element) { order.push('scroll'); scrolled.push(this) })
    handle.focus.mockImplementation(() => { order.push('focus') })
    onTestFinished(() => { handle.focus.mockReset() })
    renderPage(doc({}))
    await user.click(screen.getByRole('button', { name: 'Full screen' }))
    await nextFrame()
    // The pane's own header (its menu bar, save status, Full screen): a null here would not equal the element scrolled.
    expect(scrolled).toStrictEqual([screen.getByTestId('document-detail-pane').querySelector(':scope > header')])
    expect(Element.prototype.scrollIntoView).toHaveBeenCalledExactlyOnceWith({ block: 'start', behavior: 'auto' })
    expect(handle.focus).toHaveBeenCalledExactlyOnceWith({ scroll: false })
    expect(order).toStrictEqual(['scroll', 'focus'])
  })

  it('scrolls nothing when the page leaves before the next frame', async () => {
    // The frames are held: on the browser's own, a loaded run reached the frame inside the click (7.613.00).
    const frames = holdFrames()
    const user = userEvent.setup()
    const { unmount } = renderPage(doc({}))
    await user.click(screen.getByRole('button', { name: 'Full screen' }))
    expect(frames.waiting()).toBe(1)
    unmount()
    expect(frames.waiting()).toBe(0)
    frames.run()
    expect(Element.prototype.scrollIntoView).not.toHaveBeenCalled()
    expect(handle.focus).not.toHaveBeenCalled()
  })
})

/**
 * The window's animation frames, held until the test runs them (`run`), so no frame comes early or late whatever the
 * machine's load; `waiting` counts the frames asked for and not cancelled.
 */
function holdFrames(): { waiting: () => number; run: () => void } {
  const frames = new Map<number, FrameRequestCallback>()
  // Every frame ever asked for, in order: its id is its count when asked (1, 2, ...; never reused after a cancel).
  const asked: FrameRequestCallback[] = []
  const request = vi.spyOn(window, 'requestAnimationFrame').mockImplementation((callback) => {
    const id = asked.push(callback)
    frames.set(id, callback)
    return id
  })
  const cancel = vi.spyOn(window, 'cancelAnimationFrame').mockImplementation((id) => { frames.delete(id) })
  onTestFinished(() => { request.mockRestore(); cancel.mockRestore() })
  return {
    waiting: () => frames.size,
    run: () => {
      const due = [...frames.values()]
      frames.clear()
      for (const callback of due) callback(performance.now())
    },
  }
}

/** Resolves after the browser's next animation frame (the focus view's entering work runs in it). */
function nextFrame(): Promise<void> {
  return new Promise<void>((resolve) => { requestAnimationFrame(() => { resolve() }) })
}

/** How the page pane looks: in focus view or not, a card on the page or the window's full height, its live note. */
function paneLook() {
  const pane = screen.getByTestId('document-detail-pane')
  return {
    focus: pane.hasAttribute('data-focus-view'),
    card: pane.classList.contains('rounded-xl'),
    fullHeight: pane.classList.contains('min-h-screen'),
    note: screen.getByTestId('canvas-focus-note').textContent,
  }
}

function ShellProbe() {
  return <p data-testid="shell">{String(useFocusViewActive())}</p>
}

describe('DocumentPage: the outline', () => {
  // As one who chose Contents (7.627.00: without a stored choice the page has no outline), and back after.
  beforeEach(() => { useDocumentViewStore.setState({ outline: true }) })
  afterEach(() => { useDocumentViewStore.setState(useDocumentViewStore.getInitialState()) })

  it('lists the headings the canvas reports and scrolls the canvas to one', async () => {
    const user = userEvent.setup()
    outline.push({ id: 'goals', level: 2, text: 'Goals' }, { id: 'risks', level: 2, text: 'Risks' })
    renderPage(doc({}))
    const nav = await screen.findByRole('navigation', { name: 'Contents' })
    await user.click(within(nav).getByRole('link', { name: 'Risks' }))
    expect(handle.scrollToHeading).toHaveBeenCalledWith('risks')
  })

  it('takes no column when the document has no headings', () => {
    renderPage(doc({}))
    expect(screen.queryByRole('navigation', { name: 'Contents' })).not.toBeInTheDocument()
  })
})
