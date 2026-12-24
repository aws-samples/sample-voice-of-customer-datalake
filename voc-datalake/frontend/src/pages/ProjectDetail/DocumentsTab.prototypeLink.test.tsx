/**
 * What the Documents tab says about a prototype link, and what it does when the
 * link is re-signed.
 *
 * A prototype URL is a signed, session-scoped credential the app replaces before it
 * expires. Two regressions are cheap to introduce and invisible in review, so both
 * are pinned here:
 *
 * 1. Feeding the re-signed URL to the iframe. That reloads it, resetting a reviewer
 *    several screens into the prototype — hourly, silently. The frame must keep the
 *    URL it loaded with while the anchors take the fresh one.
 * 2. Saying nothing about the lifetime, which is what let users treat a
 *    session-scoped credential as a share link in the first place.
 *
 * Almost none of this needs fake timers: the expiry branch is chosen by putting
 * `Expires` either side of the real clock. The one exception is
 * "keeps a URL that loaded successfully even after its signature expires", where the
 * distinguishing event IS a deadline passing — it enables timers itself and restores
 * them in a `finally`, so the leak that has bitten this suite before stays contained to
 * that test (see the note in useProjectData.test.ts).
 */
import { screen, act } from '@testing-library/react'
import { renderWithQueryClient as render } from '@test/query-client'
import { MemoryRouter } from 'react-router-dom'
import {
  HOUR_MS, signedPrototypeUrl, urlPrototypeDoc as prototypeDoc,
} from './prototype-fixtures'
import { documentsTabStubs, makeProject, preloadDocumentPage } from './project-detail-fixtures'
import DocumentsTab from './DocumentsTab'
import { formatExpiry } from '../../components/prototypeLinkLifetime'
import type { ProjectDocument } from '../../api/types'

await preloadDocumentPage()

const escapeRegExp = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

const project = makeProject({
  project_id: 'proj-1', name: 'Test Project', description: '', document_count: 1,
})

const PROTOTYPE_PATH = 'https://d111.cloudfront.net/prototypes/proj-1/doc-1.html'

/** A signed URL for the same document, with a distinct signature each time. */
const signedUrl = (expiresAtMs: number, signature: string) => signedPrototypeUrl(PROTOTYPE_PATH, expiresAtMs, signature)

const proseDoc: ProjectDocument = {
  document_id: 'doc-2',
  title: 'A PRD',
  content: '# Heading',
  document_type: 'prd',
  created_at: new Date().toISOString(),
}

const baseProps = {
  project,
  onSelectDoc: vi.fn(),
  ...documentsTabStubs(),
}

/** The tab showing `doc` alone and selected, for the first render and every re-render. */
const tabFor = (doc: ProjectDocument) => (
  <MemoryRouter>
    <DocumentsTab {...baseProps} documents={[doc]} selectedDoc={doc} />
  </MemoryRouter>
)

const renderTab = (selectedDoc: ProjectDocument) => render(tabFor(selectedDoc))

const frameSrc = () => screen.getByTitle('My Prototype').getAttribute('src')
const linkHref = (name: RegExp) => screen.getByRole('link', { name }).getAttribute('href')
/** The ids an element is described by, in order. */
const describedBy = (element: HTMLElement): string[] => (element.getAttribute('aria-describedby') ?? '').split(' ').filter(Boolean)

describe('prototype link lifetime', () => {
  it('states when the current link stops working', () => {
    const expiresAt = Date.now() + HOUR_MS
    renderTab(prototypeDoc(signedUrl(expiresAt, 'sig-1')))
    // Formatted the same way the component does, so the assertion holds in any timezone
    // and under any locale rather than only the one the suite happens to run in.
    const expected = formatExpiry(Math.floor(expiresAt / 1000) * 1000, Date.now(), 'en')
    expect(screen.getByText(new RegExp(`Link valid until ${escapeRegExp(expected)}`))).toBeInTheDocument()
  })

  /**
   * This warning is the entire point of the label, so it must not be hover-only. A
   * `title` is invisible on touch and announced inconsistently by screen readers.
   */
  it('says the link is session-scoped in VISIBLE text, not a tooltip', () => {
    renderTab(prototypeDoc(signedUrl(Date.now() + HOUR_MS, 'sig-1')))
    expect(screen.getByText(/tied to your session, not a share link/i)).toBeInTheDocument()
    expect(screen.queryByTitle(/tied to your session/i)).not.toBeInTheDocument()
  })

  it('points both link actions at that warning for assistive technology', () => {
    renderTab(prototypeDoc(signedUrl(Date.now() + HOUR_MS, 'sig-1')))
    const noteId = screen.getByText(/tied to your session/i).closest('span[id]')?.getAttribute('id')
    expect(noteId).toBeTruthy()
    // (7.627.00: the toolbar's anchors, each described by its tooltip, then the warning)
    for (const name of [/Open in new tab/i, /Download \.html/i]) {
      expect(describedBy(screen.getByRole('link', { name }))).toContain(noteId)
    }
  })

  it('does not dangle aria-describedby when there is no readable deadline', () => {
    // An unsigned URL renders no note, so the anchors must not reference a missing id (their tooltip's is there).
    const doc = prototypeDoc('https://d111.cloudfront.net/prototypes/proj-1/doc-1.html')
    renderTab(doc)
    const ids = describedBy(screen.getByRole('link', { name: /Open in new tab/i }))
    expect(ids.filter((id) => document.getElementById(id) === null)).toStrictEqual([])
    expect(ids.map((id) => document.getElementById(id)?.textContent)).not.toContainEqual(expect.stringMatching(/tied to your session/i))
  })

  it('reports a lapsed link instead of promising a window it cannot honour', () => {
    renderTab(prototypeDoc(signedUrl(Date.now() - HOUR_MS, 'sig-old')))
    expect(screen.getByText(/Link expired/)).toBeInTheDocument()
    expect(screen.queryByText(/Link valid until/)).not.toBeInTheDocument()
  })

  it('claims no lifetime for a legacy prototype, which has no signature to expire', () => {
    renderTab({ ...prototypeDoc(), content: '<html><body>legacy</body></html>' })
    expect(screen.queryByText(/Link valid until/)).not.toBeInTheDocument()
    expect(screen.queryByText(/Link expired/)).not.toBeInTheDocument()
  })
})

describe('re-signing the same prototype', () => {
  it('does not change the iframe src, so an open prototype is not reloaded underneath the reviewer', () => {
    const first = signedUrl(Date.now() + HOUR_MS, 'sig-1')
    const { rerender } = renderTab(prototypeDoc(first))
    expect(frameSrc()).toBe(first)

    // What the pre-expiry refresh produces: same document, new credential.
    const resigned = signedUrl(Date.now() + 2 * HOUR_MS, 'sig-2')
    const doc = prototypeDoc(resigned)
    rerender(tabFor(doc))

    expect(frameSrc()).toBe(first)
  })

  it('gives the fresh credential to the anchors, which each start a new request', () => {
    const first = signedUrl(Date.now() + HOUR_MS, 'sig-1')
    const { rerender } = renderTab(prototypeDoc(first))

    const resigned = signedUrl(Date.now() + 2 * HOUR_MS, 'sig-2')
    const doc = prototypeDoc(resigned)
    rerender(tabFor(doc))

    expect(linkHref(/Open in new tab/i)).toBe(resigned)
    expect(linkHref(/Download \.html/i)).toBe(resigned)
  })

  /**
   * The regression that the first attempt at the fix above introduced: releasing on the
   * loaded URL's DEADLINE rather than on whether it ever worked. A frame that loaded
   * fine at t+0 would swap at t+60m to the replacement delivered at t+55m, reloading the
   * prototype under the reviewer once an hour — the exact behaviour the freeze exists to
   * prevent, five minutes late.
   *
   * Needs timers, because the distinguishing event is a deadline passing on a frame that
   * is working. They are scoped to this test and torn down straight after.
   */
  it('keeps a URL that loaded successfully even after its signature expires', () => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    try {
      const live = signedUrl(Date.now() + HOUR_MS, 'sig-live')
      const { rerender } = renderTab(prototypeDoc(live))
      expect(frameSrc()).toBe(live)

      // The pre-expiry refresh lands: same document, later deadline. Frame keeps `live`.
      const resigned = signedUrl(Date.now() + 2 * HOUR_MS, 'sig-next')
      const doc = prototypeDoc(resigned)
      const render2 = () => rerender(tabFor(doc))
      render2()
      expect(frameSrc()).toBe(live)

      // Now push past `live`'s own deadline. The document is already in the browser, so
      // its signature is irrelevant and the frame must not move.
      act(() => {
        vi.advanceTimersByTime(HOUR_MS + 60_000)
      })
      render2()

      expect(frameSrc()).toBe(live)
    } finally {
      vi.useRealTimers()
    }
  })

  /**
   * The freeze is a courtesy to a WORKING document, and must not outlive one. Mounting
   * against an expired URL — stale cached project data, a machine resumed from suspend,
   * a refetch that failed once — loads a dead signature and renders CloudFront's 403.
   * If the frame then ignored the replacement, the pane would stay broken until
   * something remounted it, and the Prioritization page would inherit that too.
   */
  it('lets go of an expired URL as soon as a live replacement arrives', () => {
    const dead = signedUrl(Date.now() - HOUR_MS, 'sig-dead')
    const { rerender } = renderTab(prototypeDoc(dead))
    expect(frameSrc()).toBe(dead)

    const fresh = signedUrl(Date.now() + HOUR_MS, 'sig-fresh')
    const doc = prototypeDoc(fresh)
    rerender(tabFor(doc))

    expect(frameSrc()).toBe(fresh)
  })

  it('still loads a genuinely different document, which is a different address', () => {
    const { rerender } = renderTab(prototypeDoc(signedUrl(Date.now() + HOUR_MS, 'sig-1')))

    const otherUrl = 'https://d111.cloudfront.net/prototypes/proj-1/doc-9.html?Expires=99999999999&Signature=s&Key-Pair-Id=K1'
    const other: ProjectDocument = {
      ...prototypeDoc(otherUrl), document_id: 'doc-9', title: 'My Prototype',
    }
    rerender(tabFor(other))

    expect(frameSrc()).toBe(otherUrl)
  })
})

describe('document pane height', () => {
  /**
   * U7's remaining acceptance criterion. The pane was a flat `lg:min-h-[500px]`, so a
   * whole generated application previewed in ~430px whether the monitor was 900px or
   * 1440px tall.
   */
  // 7.617.00 (the owner's priority-0 bug): a 70vh pane left the frame what its title, notices and actions did not take
  // (a 938×214 strip on a 772 px tall window). The pane now grows with its content, at least 70vh, and from lg the
  // frame's row holds a height of its own, so the xl grid stretching the pane to a long documents list never stretches
  // the frame (its own viewport stays in view once the page is scrolled to it).
  it('gives a prototype at least 70% of the viewport and its frame\'s row a height of its own from lg', () => {
    renderTab(prototypeDoc(signedUrl(Date.now() + HOUR_MS, 'sig-1')))
    const pane = screen.getByTestId('document-detail-pane')
    expect(pane).toHaveClass('min-h-[70vh]')
    expect(pane).not.toHaveClass('lg:h-[70vh]')
    expect(pane.querySelector('iframe')?.parentElement?.parentElement).toHaveClass('lg:flex-none',
      'lg:h-[min(calc(100vh-10rem),900px)]')
  })

  it('leaves prose documents on the shorter pane, where extra height is only whitespace', async () => {
    renderTab(proseDoc)
    // The prose page is lazy-loaded.
    const pane = await screen.findByTestId('document-detail-pane')
    expect(pane).toHaveClass('lg:min-h-[500px]')
    expect(pane).not.toHaveClass('lg:h-[70vh]')
  })
})
