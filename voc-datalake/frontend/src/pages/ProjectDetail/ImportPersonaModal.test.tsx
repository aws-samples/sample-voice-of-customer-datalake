/**
 * ImportPersonaModal — what it offers, and the PDF step (8.00.00, G187).
 *
 * PDF import was once offered here while nothing read the file: the job handed the model a placeholder sentence and
 * the model invented a persona. Since 8.00.00 the API reads the PDF's text first (lambda/shared/persona_import_pdf.py),
 * so the option is back, with a step that takes a PDF and nothing else.
 *
 * Presence is asserted beside every absence: "X is not rendered" is satisfied by a component that renders nothing.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import {
  act, render, screen, fireEvent, waitFor,
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import {
  expectAcceptsImagesNotPdf, fileInput, pasteFiles, pasteText, zoneChild,
  stubImaging, stubOversizedImaging, stubUnreadableImage,
} from './imaging-fixtures'
import ImportPersonaModal from './ImportPersonaModal'
import { useImportModalState } from './useModalState'

const defaultProps = {
  importType: 'text' as const,
  importContent: '',
  importFileName: '',
  isImporting: false,
  onTypeChange: vi.fn(),
  onContentChange: vi.fn(),
  onFileChange: vi.fn(),
  onClose: vi.fn(),
  onImport: vi.fn(),
}

/**
 * Each option is identified by its accessible name — the label and description
 * the user actually reads — rather than by walking the DOM from the heading. A
 * selector like `heading.parentElement.querySelector('div')` breaks the moment
 * anyone adds a wrapper, which would report the PDF button as gone for a reason
 * that has nothing to do with the PDF button.
 */
const OPTION_NAMES = {
  image: /Screenshot or card/i,
  text: /Paste content/i,
  pdf: /Upload document/i,
} as const

describe('ImportPersonaModal import type options', () => {
  it('offers image, PDF and text, each from the catalogue', () => {
    render(<ImportPersonaModal {...defaultProps} />)

    for (const name of [OPTION_NAMES.image, OPTION_NAMES.pdf, OPTION_NAMES.text]) {
      expect(screen.getByRole('button', { name })).toBeInTheDocument()
    }
    expect([screen.getByText('PDF'), screen.getByText('Upload document')]).toHaveLength(2)
  })

  it('switches to the PDF step', async () => {
    const onTypeChange = vi.fn()
    render(<ImportPersonaModal {...defaultProps} onTypeChange={onTypeChange} />)

    await userEvent.setup().click(screen.getByRole('button', { name: OPTION_NAMES.pdf }))

    expect(onTypeChange).toHaveBeenCalledWith('pdf')
  })
})

describe('ImportPersonaModal PDF step', () => {
  const pdf = () => new File(['%PDF-1.4'], 'persona.pdf', { type: 'application/pdf' })

  it('asks for one PDF and says PDF files only', () => {
    render(<ImportPersonaModal {...defaultProps} importType="pdf" />)

    expect(screen.getByRole('heading', { name: 'Upload PDF Document' })).toBeInTheDocument()
    expect(screen.getByText('PDF files only')).toBeInTheDocument()
    expect(screen.getByLabelText('Upload PDF Document')).toHaveAttribute('accept', 'application/pdf,.pdf')
  })

  it('shows no image picker, and names the PDF type in its info line', () => {
    render(<ImportPersonaModal {...defaultProps} importType="pdf" />)

    expect(screen.queryByRole('heading', { name: 'Upload Image' })).not.toBeInTheDocument()
    // The info line names the type from the catalogue (importTypePdf).
    expect(screen.getByText(/from your PDF document/)).toBeInTheDocument()
  })

  it('takes a picked PDF', async () => {
    const onFileChange = vi.fn()
    render(<ImportPersonaModal {...defaultProps} importType="pdf" onFileChange={onFileChange} />)

    await userEvent.setup().upload(screen.getByLabelText('Upload PDF Document'), pdf())

    expect(onFileChange).toHaveBeenCalledTimes(1)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('refuses a dropped image out loud and sends nothing', () => {
    const onFileChange = vi.fn()
    render(<ImportPersonaModal {...defaultProps} importType="pdf" onFileChange={onFileChange} />)

    fireEvent.drop(screen.getByTestId('persona-pdf-dropzone'), {
      dataTransfer: { files: [new File(['x'], 'shot.png', { type: 'image/png' })] },
    })

    expect(onFileChange).not.toHaveBeenCalled()
    expect(screen.getByRole('alert')).toHaveTextContent('PDF files only')
  })

  it('takes a dropped PDF', () => {
    const onFileChange = vi.fn()
    render(<ImportPersonaModal {...defaultProps} importType="pdf" onFileChange={onFileChange} />)

    fireEvent.drop(screen.getByTestId('persona-pdf-dropzone'), { dataTransfer: { files: [pdf()] } })

    expect(onFileChange).toHaveBeenCalledTimes(1)
  })

  it('shows the chosen PDF by name', () => {
    render(<ImportPersonaModal {...defaultProps} importType="pdf" importFileName="persona.pdf" />)

    expect(screen.getByText('persona.pdf')).toBeInTheDocument()
    expect(screen.getByText('Click to change file')).toBeInTheDocument()
  })
})

describe('ImportPersonaModal file picker', () => {
  it('accepts only image types and never a pdf', () => {
    render(<ImportPersonaModal {...defaultProps} importType="image" />)

    const accept = fileInput().getAttribute('accept') ?? ''

    expectAcceptsImagesNotPdf(accept)
  })

  it('tells the user which image formats are accepted, not "PDF files only" (the PDF step\'s words)', () => {
    render(<ImportPersonaModal {...defaultProps} importType="image" />)

    expect(screen.getByText('PNG, JPG, GIF, WebP')).toBeInTheDocument()
    expect(screen.queryByText('PDF files only')).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Upload Image' })).toBeInTheDocument()
  })

  /**
   * Every string this section renders from the catalogue is asserted, not just the
   * two the PDF removal touched. A missing key makes t() return the key NAME, so an
   * unasserted string shows the user `importPersona.clickToUpload` and no test
   * notices — which a probe deleting each key from all eight catalogues confirmed
   * for exactly these two before they were pinned here.
   */
  it('renders the empty dropzone prompt from the catalogue', () => {
    render(<ImportPersonaModal {...defaultProps} importType="image" />)

    expect(screen.getByText('Click to upload or drag and drop')).toBeInTheDocument()
  })

  it('renders the chosen-file prompt from the catalogue', () => {
    render(
      <ImportPersonaModal {...defaultProps} importType="image" importFileName="shot.png" />,
    )

    expect(screen.getByText('shot.png')).toBeInTheDocument()
    expect(screen.getByText('Click to change file')).toBeInTheDocument()
    // Control: the two states are mutually exclusive, so asserting the second
    // without this would pass on a section that renders both at once.
    expect(screen.queryByText('Click to upload or drag and drop')).not.toBeInTheDocument()
  })

  it('keeps Import disabled for whitespace-only content, as the server would', () => {
    // The API refuses blank content before it creates a job, so the button has to
    // use the same predicate. `=== ''` did not: a spacebar press enabled Import and
    // the user's first feedback was a 400 telling them there was nothing to read.
    // An expression, not a string attribute: JSX does not process escapes, so
    // importContent="\n" would be a literal backslash-n and NOT whitespace —
    // the test would pass against a button that ignores whitespace entirely.
    render(<ImportPersonaModal {...defaultProps} importContent={'   \n\t '} />)

    expect(screen.getByRole('button', { name: /Import Persona/i })).toBeDisabled()
  })

  it('enables Import once there is real content', () => {
    // Control: without it, "disabled on whitespace" also passes on a button that
    // is disabled always.
    render(<ImportPersonaModal {...defaultProps} importContent="Name: Sarah Chen" />)

    expect(screen.getByRole('button', { name: /Import Persona/i })).toBeEnabled()
  })

  it('shows the text area and no file picker on the default text type', () => {
    render(<ImportPersonaModal {...defaultProps} />)

    // The default selection must still render a usable section — narrowing the
    // union would otherwise be able to leave the modal blank on open.
    expect(screen.getByRole('heading', { name: 'Paste Persona Content' })).toBeInTheDocument()
    expect(document.querySelector('input[type="file"]')).toBeNull()
  })
})

/**
 * Drop and paste — the two paths the zone's own hint promised and neither of
 * which existed.
 *
 * Driven through the REAL state hook (useImportModalState) rather than a spy on
 * onFileChange, because what a reviewer of the original bug needs to see is what
 * the user sees: the filename appears, Import becomes clickable, and the request
 * that leaves has a media_type from the four types the API will accept. An
 * assertion on "onFileChange was called" would have passed on a handler that
 * fed the state something the server then 400s.
 *
 * jsdom has no image codec, so the imaging primitives are faked the same way
 * ProductSourcesCard.upload.test.tsx fakes them.
 */
describe('ImportPersonaModal image input paths', () => {
  interface ImportRequest {
    readonly input_type: string
    readonly content: string
    readonly media_type: string
  }

  const submitted = vi.fn<(request: ImportRequest) => void>()

  /**
   * The modal wired to the state it really runs against, and to the same request
   * body ProjectDetail.handleImportPersona sends.
   */
  function ImportHarness() {
    const state = useImportModalState()
    return (
      <ImportPersonaModal
        importType={state.importType}
        importContent={state.importContent}
        importFileName={state.importFileName}
        isImporting={false}
        onTypeChange={state.handleTypeChange}
        onContentChange={state.setImportContent}
        onFileChange={state.handleFileChange}
        onClose={state.closeModal}
        onImport={() => submitted({
          input_type: state.importType,
          content: state.importContent,
          media_type: state.importMediaType,
        })}
      />
    )
  }

  /**
   * The visible drop target — the element the handlers have to be on.
   *
   * By testid rather than by `.border-dashed`: a restyle (a shade, a switch to
   * `outline`, a utility rename) must not fail as if the drop handlers broke, and
   * a class selector would silently pick the wrong box if a second dashed element
   * ever appeared in this modal.
   */
  function dropZone(): HTMLElement {
    return screen.getByTestId('persona-dropzone')
  }

  /**
   * The modal panel — the box a near-miss drop lands on.
   *
   * By testid for the same reason the zone is: `.max-w-2xl` is a layout utility
   * that a wider modal would change with no behaviour change at all, and the
   * failure would read as "modal panel not found" from a test about drop
   * cancellation.
   */
  function panel(): HTMLElement {
    return screen.getByTestId('persona-import-panel')
  }

  /**
   * The dimmed area covering the viewport — the biggest miss region there is, and
   * where the cancel handlers actually live.
   */
  function backdrop(): HTMLElement {
    return screen.getByTestId('persona-import-backdrop')
  }

  function importButton(): HTMLElement {
    return screen.getByRole('button', { name: /Import Persona/i })
  }

  /** The dataTransfer a file drag carries; `files` is empty until the drop itself. */
  function filesDrag(files: readonly File[] = []) {
    return { dataTransfer: { files, types: ['Files'] } }
  }

  function dropFiles(files: readonly File[]) {
    fireEvent.drop(dropZone(), filesDrag(files))
  }

  /** The non-image the refusal tests drop: the one type this modal used to offer. */
  function pdfFile() {
    return new File(['%PDF'], 'plan.pdf', { type: 'application/pdf' })
  }

  /**
   * A `dragleave` on `from` whose pointer went to `to`.
   *
   * A real MouseEvent rather than `fireEvent.dragLeave(el, { relatedTarget })`:
   * jsdom has no DragEvent, so testing-library builds a plain `Event` for the drag
   * family and `relatedTarget` is dropped on the floor — the handler would see
   * `undefined` and the containment guard could never be exercised.
   */
  function dragLeaveTowards(from: HTMLElement, to: HTMLElement) {
    fireEvent(from, new MouseEvent('dragleave', {
      bubbles: true, cancelable: true, relatedTarget: to,
    }))
  }

  function readRequest(): ImportRequest {
    expect(submitted).toHaveBeenCalledTimes(1)
    const call = submitted.mock.calls.at(0)
    if (call === undefined) throw new Error('the import was not submitted')
    return call[0]
  }

  /** Waits for the chosen image to enable Import, submits, and checks the media type sent. */
  async function expectImportSendsMediaType(mediaType: string) {
    await waitFor(() => expect(importButton()).toBeEnabled())
    fireEvent.click(importButton())
    expect(readRequest().media_type).toBe(mediaType)
  }

  /**
   * Drops a PNG on `target`, off the zone, then drags over it. Both must be
   * cancelled — `fireEvent` returns false when a handler called preventDefault —
   * and NOT accepted: the dashed zone stays the single place where a drop selects
   * something, so a near-miss is inert rather than a second target.
   */
  function expectMissedDropCancelled(target: HTMLElement) {
    const dropped = fireEvent.drop(target, filesDrag([imageFile('card.png', 'image/png', 512)]))
    const draggedOver = fireEvent.dragOver(target, filesDrag())

    expect({
      dropped,
      draggedOver,
      fileNamed: screen.queryByText('card.png') !== null,
      importDisabled: importButton().hasAttribute('disabled'),
    }).toStrictEqual({ dropped: false, draggedOver: false, fileNamed: false, importDisabled: true })
  }

  /** Switches to the image type, which is where the dropzone lives. */
  async function openImageStep() {
    const user = userEvent.setup({ applyAccept: false })
    render(<ImportHarness />)
    await user.click(screen.getByRole('button', { name: /Screenshot or card/i }))
    return user
  }

  function imageFile(name: string, type: string, bytes: number): File {
    return new File([new Uint8Array(bytes)], name, { type })
  }

  beforeEach(() => {
    vi.unstubAllGlobals()
    submitted.mockReset()
  })

  it('selects a dropped PNG exactly as the picker does', async () => {
    // The bug: the visible zone had no onDrop, so a real DragEvent carrying a PNG
    // left the modal unchanged — no filename, Import still disabled.
    stubImaging(800, 600)
    await openImageStep()

    dropFiles([imageFile('persona-card.png', 'image/png', 1024)])

    expect(await screen.findByText('persona-card.png')).toBeInTheDocument()
    await waitFor(() => expect(importButton()).toBeEnabled())

    fireEvent.click(importButton())
    const request = readRequest()
    // The API returns 400 before doing any work when media_type is blank or
    // outside the four Converse types — a real one has to be sent. The content is
    // non-empty base64, not a data URL: the server decodes this directly.
    expect({ inputType: request.input_type, mediaType: request.media_type })
      .toStrictEqual({ inputType: 'image', mediaType: 'image/png' })
    expect(request.content).toMatch(/^[A-Za-z0-9+/=]+$/)
  })

  it('selects a picked PNG the same way, as the control for the drop above', async () => {
    // The path that already worked must keep working — every assertion in the
    // drop test would otherwise be satisfiable by a component that only ever had
    // one entry point.
    stubImaging(800, 600)
    const user = await openImageStep()

    const input = fileInput()
    await user.upload(input, imageFile('picked.png', 'image/png', 1024))

    expect(await screen.findByText('picked.png')).toBeInTheDocument()
    await expectImportSendsMediaType('image/png')
  })

  it('marks the zone while a drag is over it, and unmarks it on leave', async () => {
    await openImageStep()
    // The drag state is read from data-drag-active rather than from the Tailwind
    // border colour: a restyle is not a behaviour change and must not fail here.
    // Baseline included, so this cannot pass on a zone that is always marked.
    expect(dropZone()).toHaveAttribute('data-drag-active', 'false')

    fireEvent.dragEnter(dropZone(), filesDrag())
    expect(dropZone()).toHaveAttribute('data-drag-active', 'true')

    fireEvent.dragLeave(dropZone(), { dataTransfer: { files: [], types: ['Files'] } })
    expect(dropZone()).toHaveAttribute('data-drag-active', 'false')
  })

  it('leaves a TEXT drag over the zone alone, as the control for the file drag above', async () => {
    // preventDefault on dragenter/dragover is what MAKES an element a drop
    // target, so an ungated zone volunteers for a text drag — and then onDrop
    // gets an empty dataTransfer.files and returns silently, which is the
    // "gesture taken, nothing happened" defect this change exists to remove. It
    // also painted the accept highlight for a drop it would discard. Ungated, the
    // browser keeps its "you cannot drop that here" cursor instead.
    await openImageStep()

    const draggedOver = fireEvent.dragOver(dropZone(), {
      dataTransfer: { types: ['text/plain'], files: [] },
    })
    const entered = fireEvent.dragEnter(dropZone(), {
      dataTransfer: { types: ['text/plain'], files: [] },
    })

    // fireEvent returns true when NOTHING called preventDefault.
    expect(draggedOver).toBe(true)
    expect(entered).toBe(true)
    expect(dropZone()).toHaveAttribute('data-drag-active', 'false')
  })

  it('keeps the zone marked when the drag merely moves onto its own children', async () => {
    // dragenter/dragleave fire on descendants and BUBBLE, and this zone has an
    // icon and two <p>s. Without the relatedTarget containment guard the leave
    // reported for a child unmarks a zone the pointer is still inside, and the
    // next dragover marks it again — a visible flicker of the highlight.
    await openImageStep()
    fireEvent.dragEnter(dropZone(), filesDrag())

    const child = zoneChild(dropZone(), 'p')
    dragLeaveTowards(dropZone(), child)

    expect(dropZone()).toHaveAttribute('data-drag-active', 'true')
    // Control: a leave for something OUTSIDE the zone still unmarks it, so the
    // guard cannot be satisfied by never unmarking at all.
    dragLeaveTowards(dropZone(), panel())
    expect(dropZone()).toHaveAttribute('data-drag-active', 'false')
  })

  it('unmarks the zone when the drag is released somewhere else entirely', async () => {
    // A drag that ENTERS the zone and is then released over the footer or the
    // dimmed backdrop fires no dragleave for the zone — the browser does not
    // report leaving an element the drag left by being dropped elsewhere — so the
    // purple highlight stayed on until the modal was closed, showing a state that
    // was not true.
    stubImaging(800, 600)
    await openImageStep()
    fireEvent.dragEnter(dropZone(), filesDrag())
    expect(dropZone()).toHaveAttribute('data-drag-active', 'true')

    fireEvent.drop(backdrop(), {
      dataTransfer: { files: [imageFile('card.png', 'image/png', 512)], types: ['Files'] },
    })

    expect(dropZone()).toHaveAttribute('data-drag-active', 'false')
  })

  it('unmarks the zone when a drag is abandoned rather than dropped', async () => {
    // dragend is the other way a drag ends without the zone hearing about it: the
    // user dragged in, changed their mind, and let go outside the window.
    await openImageStep()
    fireEvent.dragEnter(dropZone(), filesDrag())
    expect(dropZone()).toHaveAttribute('data-drag-active', 'true')

    fireEvent(document, new Event('dragend', { bubbles: true }))

    expect(dropZone()).toHaveAttribute('data-drag-active', 'false')
  })

  it('cancels a drop that misses the zone, instead of navigating away from the modal', async () => {
    // The zone is p-8 inside a max-w-2xl panel, so most of the modal — heading,
    // type buttons, hint, info box, footer — is a few pixels off it. A drop there
    // used to reach the browser default, which NAVIGATES to the dropped file and
    // takes the modal and any chosen image with it: the worst outcome in this
    // flow, and indistinguishable from a crash.
    stubImaging(800, 600)
    await openImageStep()

    expectMissedDropCancelled(panel())
  })

  it('cancels a drop on the dimmed backdrop, which is most of the screen', async () => {
    // The handlers were on the max-w-2xl panel only, and the backdrop covers the
    // whole viewport — so the LARGEST miss region, and the one a user aiming at a
    // small centred panel is most likely to hit, still reached the browser default
    // and navigated away from the app entirely. They are on the backdrop now,
    // which is an ancestor of the panel, so one pair covers both. Fired on the
    // shell's real dimmed overlay (ModalShell's), which the user actually hits.
    stubImaging(800, 600)
    await openImageStep()

    expectMissedDropCancelled(screen.getByTestId('modal-overlay'))
  })

  it('leaves a TEXT drag into the persona textarea alone, unlike a file drag', () => {
    // The control for the two cancel tests above, and a regression they caused:
    // the cancel handler sits on the backdrop, an ancestor of the textarea, and
    // dropping dragged text on a textarea is exactly how a browser inserts it at
    // the caret. Cancelling every drag there killed that insertion silently —
    // the same "the UI took the gesture and nothing happened" defect this change
    // exists to remove, one element out. So the cancel is gated on the drag
    // actually carrying files.
    render(<ImportHarness />)
    const textarea = screen.getByPlaceholderText(/Paste your persona description/i)

    const textDrop = fireEvent.drop(textarea, {
      dataTransfer: { types: ['text/plain'], getData: () => 'persona notes', files: [] },
    })
    const textDragOver = fireEvent.dragOver(textarea, {
      dataTransfer: { types: ['text/plain'], getData: () => 'persona notes', files: [] },
    })

    // Not cancelled ⇒ the browser still inserts the text at the caret.
    expect(textDrop).toBe(true)
    expect(textDragOver).toBe(true)
  })

  it('still cancels a FILE drag over the text step, where nothing wants it', () => {
    // The other half of the gate: a file drop is destructive wherever it lands,
    // including over the text step, so the type of the drag decides this — not
    // which step is showing.
    render(<ImportHarness />)

    const fileDrop = fireEvent.drop(backdrop(), {
      dataTransfer: { files: [imageFile('card.png', 'image/png', 512)], types: ['Files'] },
    })

    expect(fileDrop).toBe(false)
  })

  it('cancels the drop so the browser does not navigate to the file', async () => {
    // Without preventDefault on drop (and on dragover) the browser's default
    // wins and OPENS the dropped file, discarding the modal entirely.
    stubImaging(800, 600)
    await openImageStep()

    const dropped = fireEvent.drop(dropZone(), {
      dataTransfer: { files: [imageFile('card.png', 'image/png', 512)], types: ['Files'] },
    })
    const draggedOver = fireEvent.dragOver(dropZone(), {
      dataTransfer: { files: [], types: ['Files'] },
    })

    // fireEvent returns false when a handler called preventDefault.
    expect(dropped).toBe(false)
    expect(draggedOver).toBe(false)
    // Settle the selection the drop started, so its state update lands inside the
    // test rather than after it (React reports an unwrapped update otherwise).
    expect(await screen.findByText('card.png')).toBeInTheDocument()
  })

  it('selects a screenshot pasted with focus nowhere in particular', async () => {
    // THE ORDINARY GESTURE: open the modal, press ⌘V. Nothing focuses the panel on
    // open — focus stays on the PersonasTab trigger, or lands on <body> — so a
    // React onPaste on the panel, which only fires for a target inside its own
    // subtree, never ran for the gesture the paste hint advertises. The target
    // here is document.body deliberately: it is outside the modal's subtree.
    stubImaging(800, 600)
    await openImageStep()

    pasteFiles(document.body, [new File([new Uint8Array(2048)], 'clip.png', { type: 'image/png' })])

    expect(await screen.findByText('clip.png')).toBeInTheDocument()
    await waitFor(() => expect(importButton()).toBeEnabled())
  })

  it('ignores a paste once the text step is showing, listener and all', async () => {
    // Control for the document-level listener: it is registered only while the
    // image step is showing, so it cannot reach across the rest of the app. The
    // text step's own paste behaviour is untouched.
    stubImaging(800, 600)
    const user = await openImageStep()
    await user.click(screen.getByRole('button', { name: /Paste content/i }))

    const pasted = pasteFiles(document.body, [
      new File([new Uint8Array(2048)], 'clip.png', { type: 'image/png' }),
    ])

    expect(pasted).toBe(true)
    expect(screen.queryByText('clip.png')).not.toBeInTheDocument()
  })

  it('selects a pasted screenshot and gives the nameless bitmap a name', async () => {
    // A pasted bitmap has file.name === '', which rendered as a blank row.
    stubImaging(800, 600)
    await openImageStep()

    pasteFiles(dropZone(), [new File([new Uint8Array(2048)], '', { type: 'image/png' })])

    const name = await screen.findByText(/^pasted-.+\.png$/)
    expect(name).toBeInTheDocument()
    await expectImportSendsMediaType('image/png')
  })

  it('names a pasted JPEG .jpg, the extension the rest of the app uses', async () => {
    // image/jpeg's MIME subtype is "jpeg" while this app calls the extension
    // .jpg everywhere (utils/imageInput.ts, resizeImage.ts, image_limits.py).
    // Reachable because an image already inside both limits passes through the
    // resize untouched and keeps the name given here.
    stubImaging(400, 300)
    await openImageStep()

    pasteFiles(dropZone(), [new File([new Uint8Array(512)], '', { type: 'image/jpeg' })])

    expect(await screen.findByText(/^pasted-.+\.jpg$/)).toBeInTheDocument()
    expect(screen.queryByText(/\.jpeg$/)).not.toBeInTheDocument()
  })

  it('resizes a pasted retina screenshot instead of sending it over the model limit', async () => {
    // The normal paste case. 4 MB is already past the 3.75 MB per-image Converse
    // cap, so sending the original would 400 after submission — which is why
    // every image path goes through the resize helper.
    stubImaging(3000, 2000)
    await openImageStep()

    pasteFiles(dropZone(), [new File([new Uint8Array(4_000_000)], '', { type: 'image/png' })])

    await waitFor(() => expect(importButton()).toBeEnabled())
    fireEvent.click(importButton())
    const request = readRequest()
    // 1568x1045 at the fake half-byte-per-pixel encoder.
    const bytesSent = atob(request.content).length
    expect(bytesSent).toBe(Math.round((1568 * 1045) / 2))
    expect(bytesSent).toBeLessThan(3_750_000)
    // And the media type describes the PREPARED bytes, which is what the server
    // is handed.
    expect(request.media_type).toBe('image/png')
  })

  it('refuses a dropped PDF out loud and keeps the image already chosen', async () => {
    // Silently ignoring it is indistinguishable from the bug being fixed here.
    stubImaging(800, 600)
    await openImageStep()
    dropFiles([imageFile('good.png', 'image/png', 512)])
    await screen.findByText('good.png')

    dropFiles([pdfFile()])

    expect(await screen.findByRole('alert')).toHaveTextContent(/not an image we can read/i)
    // The exact set the server enforces, so the two refusals name the same four.
    expect(screen.getByRole('alert')).toHaveTextContent('.gif, .jpg, .png, .webp')
    // The earlier good selection survived — a refusal must not throw work away.
    expect(screen.getByText('good.png')).toBeInTheDocument()
    // Awaited: the name shows before the file's content is read in, so under load the
    // button can still be waiting for that read. A refusal that cleared the content
    // would leave it disabled for good, and this would time out.
    await waitFor(() => expect(importButton()).toBeEnabled())
  })

  it('refuses a dropped folder, which arrives with no content type at all', async () => {
    stubImaging(800, 600)
    await openImageStep()

    // A dropped directory surfaces as an entry with an empty type.
    dropFiles([new File([], 'screenshots', { type: '' })])

    expect(await screen.findByRole('alert')).toHaveTextContent(/not an image we can read/i)
    // Localized, not the raw empty string — "(unknown type)" rather than "()".
    expect(screen.getByRole('alert')).toHaveTextContent('unknown type')
    expect(importButton()).toBeDisabled()
  })

  it('refuses a DROPPED .docx and says why', async () => {
    // A drop is unambiguous: the user chose that file, so silence would be the
    // bug being fixed here. Compare the pasted .docx below, which is not.
    stubImaging(800, 600)
    await openImageStep()

    dropFiles([new File(['PK'], 'persona.docx', {
      type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    })])

    expect(await screen.findByRole('alert')).toHaveTextContent(/not an image we can read/i)
    expect(importButton()).toBeDisabled()
  })

  it('leaves a paste whose only file flavour is a document completely alone', async () => {
    // Copying from Word/Excel/Outlook, or copying a file in Finder/Explorer, puts
    // a non-image file flavour on the clipboard NEXT TO the text the user thinks
    // they copied. Refusing those would turn an ordinary text paste into a
    // cancelled paste plus a red error about a file the user never chose — worse
    // than ignoring a flavour they never meant to send. A DROP of the same file is
    // refused out loud (above), because a drop IS a choice.
    stubImaging(800, 600)
    await openImageStep()

    const pasted = pasteFiles(dropZone(), [new File(['PK'], 'persona.docx', {
      type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    })])

    expect(pasted).toBe(true)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('refuses a pasted BMP out loud, because that one really was meant as an image', async () => {
    // The filter is the `image/` prefix, not the accepted four, precisely so a
    // bitmap format the model cannot read still reaches the refusal instead of
    // vanishing.
    stubImaging(800, 600)
    await openImageStep()

    const pasted = pasteFiles(dropZone(), [new File([new Uint8Array(64)], 'shot.bmp', { type: 'image/bmp' })])

    expect(pasted).toBe(false)
    expect(await screen.findByRole('alert')).toHaveTextContent(/not an image we can read/i)
    expect(screen.getByRole('alert')).toHaveTextContent('image/bmp')
  })

  it('clears a refusal once an image is accepted', async () => {
    // The mirror of "a refusal keeps the earlier selection": a message about a
    // file the user has already replaced is describing something abandoned.
    stubImaging(800, 600)
    await openImageStep()
    dropFiles([pdfFile()])
    expect(await screen.findByRole('alert')).toBeInTheDocument()

    dropFiles([imageFile('card.png', 'image/png', 512)])

    expect(await screen.findByText('card.png')).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByRole('alert')).not.toBeInTheDocument())
  })

  it('shows no refusal after a round trip through the text step', async () => {
    // The hook outlives the section: FileUploadSection returns null for the text
    // step while ImportPersonaModal — and therefore the error — stays mounted. The
    // selection is cleared by handleTypeChange, so the alert came back over an
    // empty zone, describing a file that was no longer anywhere in the modal.
    stubImaging(800, 600)
    const user = await openImageStep()
    dropFiles([pdfFile()])
    expect(await screen.findByRole('alert')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /Paste content/i }))
    await user.click(screen.getByRole('button', { name: /Screenshot or card/i }))

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    // Control: the zone is back and empty, so this is not passing on a modal that
    // rendered nothing.
    expect(screen.getByText('Click to upload or drag and drop')).toBeInTheDocument()
  })

  it('accepts the same file again after refusing it, which needs the picker value cleared', async () => {
    // An <input type="file"> emits no change event when the file chosen is the one
    // it already holds. After a refusal that made re-picking the SAME file a dead
    // end: the user's obvious next move — pick it again — did nothing at all.
    // Refused first (the imaging stub is missing, so the resize fails), then the
    // very same File is offered again with imaging working.
    stubUnreadableImage()
    const user = await openImageStep()
    const input = fileInput()
    const same = imageFile('retry.png', 'image/png', 4_000_000)

    await user.upload(input, same)
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not read that image/i)
    expect(input.value).toBe('')

    stubImaging(800, 600)
    await user.upload(input, same)

    expect(await screen.findByText('retry.png')).toBeInTheDocument()
    await waitFor(() => expect(importButton()).toBeEnabled())
  })

  it('says so when a multi-file drop keeps only the first image', async () => {
    // One persona card per import, but taking the first SILENTLY is the milder
    // version of this whole defect: three dropped screenshots would look like they
    // worked and two would be gone with no explanation.
    stubImaging(800, 600)
    await openImageStep()

    dropFiles([
      imageFile('first.png', 'image/png', 512),
      imageFile('second.png', 'image/png', 512),
    ])

    expect(await screen.findByText('first.png')).toBeInTheDocument()
    // role="status", NOT role="alert": the drop succeeded. An assertive alert
    // would interrupt a screen-reader user to announce a failure that did not
    // happen, and the red styling says the same to everyone else.
    expect({
      statusNotice: screen.queryByRole('status')?.textContent.includes('Only the first image was used'),
      alert: screen.queryByRole('alert') !== null,
    }).toStrictEqual({ statusNotice: true, alert: false })
    // The notice is about the file that WAS taken, so it survives its acceptance
    // rather than being cleared by it — and the second file was never taken.
    await waitFor(() => expect(importButton()).toBeEnabled())
    expect({
      notice: screen.queryByRole('status') !== null,
      secondFile: screen.queryByText('second.png') !== null,
    }).toStrictEqual({ notice: true, secondFile: false })
  })

  it('reports a refusal as an alert, as the control for that notice being a status', async () => {
    // The pair that keeps the severity split honest: same slot, same position,
    // different role and colour, because one of the two describes a failure.
    stubImaging(800, 600)
    await openImageStep()

    dropFiles([pdfFile()])

    expect(await screen.findByRole('alert')).toHaveTextContent(/not an image we can read/i)
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it('lets a refusal replace a multi-file notice, rather than showing both', async () => {
    // A multi-file drop whose FIRST file is unreadable produces both a notice and a
    // refusal. Only one slot exists, and the failure is what the user must act on.
    stubImaging(800, 600)
    await openImageStep()

    dropFiles([
      new File(['%PDF'], 'plan.pdf', { type: 'application/pdf' }),
      imageFile('second.png', 'image/png', 512),
    ])

    expect(await screen.findByRole('alert')).toHaveTextContent(/not an image we can read/i)
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it('says nothing extra for a single-file drop, as the control for that notice', async () => {
    stubImaging(800, 600)
    await openImageStep()

    dropFiles([imageFile('only.png', 'image/png', 512)])

    expect(await screen.findByText('only.png')).toBeInTheDocument()
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(screen.queryByRole('status')).not.toBeInTheDocument()
  })

  it('lets a newer selection win when an older attempt fails after it', async () => {
    // prepare() is async and nothing serializes two drops. A slow failure from the
    // first can settle AFTER the second succeeded, which paired a good filename
    // with a red refusal about a file already replaced.
    const gate: { release: () => void } = { release: () => {} }
    const slowFailure = new Promise((_, reject) => { gate.release = () => reject(new Error('bad bytes')) })
    vi.stubGlobal('createImageBitmap', vi.fn(() => slowFailure))
    await openImageStep()

    dropFiles([imageFile('slow.png', 'image/png', 4_000_000)])
    // Second attempt starts and finishes while the first is still pending.
    stubImaging(800, 600)
    dropFiles([imageFile('fast.png', 'image/png', 512)])
    expect(await screen.findByText('fast.png')).toBeInTheDocument()

    // The stale rejection is given room to propagate all the way through
    // resizeImageForUpload's await chain and into a render BEFORE the absence is
    // asserted. `waitFor(no alert)` would instead pass on its very first check —
    // before the late failure had written anything — and would hold even with the
    // latest-wins guard removed, which a mutation run confirmed.
    await act(async () => {
      gate.release()
      await new Promise((resolve) => { setTimeout(resolve, 0) })
    })

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    expect(screen.getByText('fast.png')).toBeInTheDocument()
  })

  it('leaves a paste carrying no file completely alone', async () => {
    await openImageStep()

    const event = pasteText(dropZone())

    // Not cancelled ⇒ an ordinary text paste still behaves like a paste, and no
    // error is invented for something that was never an image attempt.
    expect(event).toBe(true)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('cancels a paste that does carry an image, as the control for the above', async () => {
    stubImaging(400, 300)
    await openImageStep()

    const event = pasteFiles(dropZone(), [
      new File([new Uint8Array(256)], '', { type: 'image/png' }),
    ])

    expect(event).toBe(false)
    expect(await screen.findByText(/^pasted-.+\.png$/)).toBeInTheDocument()
  })

  it('reads the clipboard files list when items is empty', async () => {
    // Some paste sources populate only `files`. Dropping that fallback loses
    // whole browsers, and the loss is silent.
    stubImaging(400, 300)
    await openImageStep()

    fireEvent.paste(dropZone(), {
      clipboardData: { items: [], files: [new File([new Uint8Array(256)], 'shot.png', { type: 'image/png' })] },
    })

    expect(await screen.findByText('shot.png')).toBeInTheDocument()
  })

  it('does not intercept a paste into the persona textarea', () => {
    // The text-import path has its own paste behaviour and must stay untouched:
    // the modal-level handler is scoped to the image step, and an image-carrying
    // clipboard is not a reason to cancel a paste aimed at a textarea.
    render(<ImportHarness />)
    const textarea = screen.getByPlaceholderText(/Paste your persona description/i)

    const textPaste = pasteText(textarea)
    const imagePaste = pasteFiles(textarea, [new File([new Uint8Array(64)], '', { type: 'image/png' })])

    expect(textPaste).toBe(true)
    expect(imagePaste).toBe(true)
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('says an image is unreadable rather than failing silently', async () => {
    stubUnreadableImage()
    await openImageStep()

    dropFiles([imageFile('broken.png', 'image/png', 4_000_000)])

    expect(await screen.findByRole('alert')).toHaveTextContent(/could not read that image/i)
    expect(importButton()).toBeDisabled()
  })

  it('says an image is still too large when no quality step gets it under the cap', async () => {
    stubOversizedImaging()
    await openImageStep()

    dropFiles([imageFile('huge.png', 'image/png', 9_000_000)])

    expect(await screen.findByRole('alert')).toHaveTextContent(/still too large after resizing/i)
    expect(importButton()).toBeDisabled()
  })

  it('tells the user paste is a way in, from the catalogue', async () => {
    // A missing key makes t() return the key name, which is what an unasserted
    // string ships to users.
    await openImageStep()

    expect(screen.getByText('Or paste a screenshot from your clipboard')).toBeInTheDocument()
  })
})

describe('ImportPersonaModal dialog behaviour (E2E F5: it ignored Escape)', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('is a named modal dialog', () => {
    render(<ImportPersonaModal {...defaultProps} />)

    const dialog = screen.getByRole('dialog', { name: 'Import Persona' })
    expect(dialog).toHaveAttribute('aria-modal', 'true')
  })

  it('closes on Escape', async () => {
    render(<ImportPersonaModal {...defaultProps} />)

    await userEvent.keyboard('{Escape}')

    expect(defaultProps.onClose).toHaveBeenCalledTimes(1)
  })

  it('does not close on Escape while an import is in flight', async () => {
    render(<ImportPersonaModal {...defaultProps} importContent="Ann, 34" isImporting />)

    await userEvent.keyboard('{Escape}')

    expect(defaultProps.onClose).not.toHaveBeenCalled()
  })

  it('moves focus into the dialog on open and traps Tab inside it', async () => {
    render(<ImportPersonaModal {...defaultProps} />)
    const dialog = screen.getByRole('dialog', { name: 'Import Persona' })
    expect(dialog).toContainElement(document.activeElement instanceof HTMLElement ? document.activeElement : null)

    // More Tabs than the dialog has stops, so the trap has to wrap at least once.
    await Array.from({ length: 12 }).reduce<Promise<void>>((done) => done.then(() => userEvent.tab()), Promise.resolve())

    expect(dialog).toContainElement(document.activeElement instanceof HTMLElement ? document.activeElement : null)
  })
})
