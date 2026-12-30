/**
 * Tests for the shared modal shell (issue #283).
 *
 * These pin the behaviours the shell exists to guarantee, so that adopting it in
 * a modal is enough to get them — the audit found 21 of 23 modal surfaces missing
 * dialog semantics and 20 missing Escape, precisely because each one had to
 * remember them independently.
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import React from 'react'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ModalShell from './ModalShell'
import { required } from '../component-spec-fixtures'
import { callOriginal, getOriginal, inheritedDescriptor, ownDescriptor } from '@test/originals'

const onClose = vi.fn<() => void>()

/**
 * Overridable props exclude the accessible-name pair on purpose. The name is a
 * union (exactly one of ariaLabel / ariaLabelledBy), and `Partial<>` of a union
 * makes both optional — which would let a spread satisfy neither arm and defeat
 * the very guarantee these tests pin. Tests needing a different naming strategy
 * render ModalShell directly, as the ariaLabelledBy cases below do.
 */
type ShellOverrides = Partial<
  Omit<React.ComponentProps<typeof ModalShell>, 'ariaLabel' | 'ariaLabelledBy'>
>

function renderShell(props: ShellOverrides = {}) {
  return renderShellWith(<><button>first</button><button>last</button></>, props)
}

/** The open "Test dialog" shell around `children`. */
function renderShellWith(children: React.ReactNode, props: ShellOverrides = {}) {
  return render(
    <ModalShell isOpen onClose={onClose} ariaLabel="Test dialog" {...props}>
      {children}
    </ModalShell>,
  )
}

/**
 * Count the `nestedDocuments` scans of `body`: it descends with
 * `querySelectorAll('iframe')`, so a call with that selector IS a scan.
 */
function spyOnFrameScans(body: HTMLElement): { readonly scans: () => number; readonly restore: () => void } {
  const walk = vi.spyOn(body, 'querySelectorAll')
  return {
    scans: () => walk.mock.calls.filter(([selector]) => selector === 'iframe').length,
    restore: () => walk.mockRestore(),
  }
}

/**
 * Insert `<div><iframe/></div>` into `doc`, let it settle, then remove the container
 * and resolve with how many frame scans of `doc.body` the REMOVAL caused. A removal
 * fires no `load`, so only the observer on `doc.body` can produce a scan here — which
 * makes this the probe for "is anything watching this body".
 */
async function scansForRemovingWrappedFrame(doc: Document): Promise<number> {
  const box = doc.createElement('div')
  box.innerHTML = '<iframe title="wrapped"></iframe>'
  doc.body.append(box)
  await new Promise((resolve) => setTimeout(resolve, 0))
  const { scans, restore } = spyOnFrameScans(doc.body)
  try {
    box.remove()
    await Promise.resolve()
    return scans()
  } finally {
    restore()
  }
}

/**
 * Two sibling shells, "Outer" then "Inner" in document order, each with its
 * own close spy. `inner` is the Inner shell's content (a button by default).
 */
function renderStackedShells(inner: React.ReactNode = <button>inner-button</button>) {
  const onCloseOuter = vi.fn()
  const onCloseInner = vi.fn()
  render(
    <>
      <ModalShell isOpen onClose={onCloseOuter} ariaLabel="Outer">
        <button>outer-button</button>
      </ModalShell>
      <ModalShell isOpen onClose={onCloseInner} ariaLabel="Inner">
        {inner}
      </ModalShell>
    </>,
  )
  return { onCloseOuter, onCloseInner }
}

/** The document inside the iframe titled `title`; throws when it has no body yet. */
function frameDocument(title: string): Document {
  const frame = screen.getByTitle(title)
  const doc = frame instanceof HTMLIFrameElement ? frame.contentDocument : null
  if (!doc?.body) throw new Error(`no document in the "${title}" frame`)
  return doc
}

/** Raise a bubbling Escape keydown on `doc`'s body, from that document's own window. */
function pressEscapeIn(doc: Document) {
  doc.body.dispatchEvent(
    new (doc.defaultView ?? window).KeyboardEvent('keydown', { key: 'Escape', bubbles: true }),
  )
}

describe('ModalShell', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders nothing when closed', () => {
    renderShell({ isOpen: false })

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('exposes the panel as a modal dialog with an accessible name', () => {
    renderShell()

    const dialog = screen.getByRole('dialog')
    expect(dialog).toHaveAttribute('aria-modal', 'true')
    expect(dialog).toHaveAccessibleName('Test dialog')
  })

  it('applies the dialog recipe and merges panelClassName onto the panel', () => {
    renderShell({ panelClassName: 'max-w-md' })

    expect(screen.getByRole('dialog')).toHaveClass('dialog-panel', 'w-full', 'max-w-md')
    expect(screen.getByTestId('modal-overlay')).toHaveClass('dialog-overlay')
  })

  it('closes when Escape is pressed', async () => {
    const user = userEvent.setup()
    renderShell()

    await user.keyboard('{Escape}')

    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('closes when the overlay is clicked', async () => {
    const user = userEvent.setup()
    renderShell()

    await user.click(screen.getByTestId('modal-overlay'))

    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('does not close when the panel is clicked', async () => {
    // The load-bearing negative: it pins the sibling-overlay layering against
    // being refactored back into one fused element, which is what made overlay
    // clicks impossible before #281.
    const user = userEvent.setup()
    renderShell()

    await user.click(screen.getByRole('dialog'))

    expect(onClose).not.toHaveBeenCalled()
  })

  it('ignores Escape and overlay clicks when not dismissable', async () => {
    const user = userEvent.setup()
    renderShell({ dismissable: false })

    await user.keyboard('{Escape}')
    await user.click(screen.getByTestId('modal-overlay'))

    expect(onClose).not.toHaveBeenCalled()
  })

  it('moves focus into the dialog when opened', () => {
    renderShell()

    expect(screen.getByRole('button', { name: 'first' })).toHaveFocus()
  })

  it('skips hidden controls when choosing where to put focus', () => {
    // A modal with collapsible sections would otherwise focus an invisible
    // control, leaving the user with no visible focus ring.
    renderShellWith(<><button style={{ display: 'none' }}>hidden</button><button>visible</button></>)

    expect(screen.getByRole('button', { name: 'visible' })).toHaveFocus()
  })

  it('skips controls inside a hidden container, not just hidden controls', () => {
    // The real collapsible-section shape: the CONTAINER is hidden, and computed
    // display of a child inside it is the child's own value — so checking only
    // the element misses this. Requires walking ancestors.
    renderShellWith(
      <>
        <div style={{ display: 'none' }}>
          <button>collapsed</button>
        </div>
        <button>visible</button>
      </>,
    )

    expect(screen.getByRole('button', { name: 'visible' })).toHaveFocus()
  })

  it('restores focus to the triggering element when closed', async () => {
    const user = userEvent.setup()
    function Harness() {
      const [open, setOpen] = React.useState(false)
      return (
        <>
          <button onClick={() => setOpen(true)}>open</button>
          <ModalShell isOpen={open} onClose={() => setOpen(false)} ariaLabel="Test dialog">
            <button onClick={() => setOpen(false)}>close</button>
          </ModalShell>
        </>
      )
    }
    render(<Harness />)
    const trigger = screen.getByRole('button', { name: 'open' })
    await user.click(trigger)

    await user.click(screen.getByRole('button', { name: 'close' }))

    expect(trigger).toHaveFocus()
  })

  it.each([
    ['shift-Tab from the first focusable back to the last', 'first', 'last', true],
    ['Tab from the last focusable back to the first', 'last', 'first', false],
  ] as const)('wraps %s', async (_case, from, to, shift) => {
    const user = userEvent.setup()
    renderShell()

    screen.getByRole('button', { name: from }).focus()
    await user.tab({ shift })

    expect(screen.getByRole('button', { name: to })).toHaveFocus()
  })

  it('closes the top-most dialog on Escape even when focus is on the body', async () => {
    // THE regression this guard exists for. The previous focus-based guard died
    // silently here — and focus lands on <body> in ordinary flows, e.g. when the
    // focused control is removed or disabled. Passing requires the stack/document
    // -order guard, not a focus check.
    const user = userEvent.setup()
    const { onCloseOuter, onCloseInner } = renderStackedShells()
    // Simulate focus being dropped to the body, as browsers do.
    ;(document.activeElement instanceof HTMLElement ? document.activeElement : null)?.blur()
    expect(document.activeElement).toBe(document.body)

    await user.keyboard('{Escape}')

    expect(onCloseInner).toHaveBeenCalledTimes(1)
    expect(onCloseOuter).not.toHaveBeenCalled()
  })

  it('closes the inner dialog when a nested shell is already open on first commit', async () => {
    // The bug the document-order guard fixes. React runs CHILD effects before
    // PARENT effects, so registration order here is [inner, outer] and a
    // "last registered wins" guard would close the OUTER dialog. Sibling shells
    // cannot catch this: there, registration and document order agree.
    const user = userEvent.setup()
    const onCloseOuter = vi.fn()
    const onCloseInner = vi.fn()
    render(
      <ModalShell isOpen onClose={onCloseOuter} ariaLabel="Outer">
        <button>outer-button</button>
        <ModalShell isOpen onClose={onCloseInner} ariaLabel="Inner">
          <button>inner-button</button>
        </ModalShell>
      </ModalShell>,
    )

    // Documents a consequence of the same effect ordering: the CHILD's focus
    // effect runs first, then the PARENT's overwrites it, so focus lands outside
    // the top-most dialog. Escape still works because the guard is document-order
    // based, not focus based — but stage 2 introduces genuinely nested wizards and
    // will need to decide whether the inner dialog should keep focus.
    expect(screen.getByRole('button', { name: 'outer-button' })).toHaveFocus()

    await user.keyboard('{Escape}')

    expect(onCloseInner).toHaveBeenCalledTimes(1)
    expect(onCloseOuter).not.toHaveBeenCalled()
  })

  it('closes only the top-most dialog on Escape when shells are stacked', async () => {
    // ConfirmModal is used as an unsaved-changes guard inside other modals, so
    // shells nest. An unguarded document listener would close both on one press.
    const user = userEvent.setup()
    const { onCloseOuter, onCloseInner } = renderStackedShells()
    screen.getByRole('button', { name: 'inner-button' }).focus()

    await user.keyboard('{Escape}')

    expect(onCloseInner).toHaveBeenCalledTimes(1)
    expect(onCloseOuter).not.toHaveBeenCalled()
  })

  it('does not trap Tab for a dialog that is not top-most', async () => {
    const user = userEvent.setup()
    render(
      <>
        <ModalShell isOpen onClose={vi.fn()} ariaLabel="Outer">
          <button>outer-first</button>
          <button>outer-last</button>
        </ModalShell>
        <ModalShell isOpen onClose={vi.fn()} ariaLabel="Inner">
          <button>inner-only</button>
        </ModalShell>
      </>,
    )
    const inner = screen.getByRole('button', { name: 'inner-only' })
    inner.focus()

    // Sole focusable in the focused dialog ⇒ Tab wraps to itself, and must not
    // hand focus to the other shell's panel.
    await user.tab()

    expect(inner).toHaveFocus()
  })
})

/**
 * A dialog whose content is an `<iframe>` — the prototype enlarge overlay (#314).
 *
 * A keydown raised inside a frame's own document does NOT reach the embedder, so a
 * listener on this page's document alone stops seeing keys the moment focus enters
 * the frame. The frame is also in `focusable()`'s selector list, so a single Tab
 * puts it there. For an overlay whose entire purpose is that a reviewer clicks into
 * the artifact and navigates it, that is the DOMINANT state, not an edge case:
 * without the per-frame listeners, Escape and the Tab trap are inert for almost all
 * of the dialog's useful life.
 *
 * The keys below are dispatched on the frame's own document, which is what a
 * browser does and what `user.keyboard` cannot do — it targets the top document,
 * i.e. the pre-iframe state only.
 */
/**
 * Whether `value` is a Document — by `nodeType`, because a frame's document belongs
 * to that frame's realm, where `instanceof Document` against this page is false.
 */
function isDocument(value: unknown): value is Document {
  return typeof value === 'object' && value !== null && 'nodeType' in value
    && value.nodeType === Node.DOCUMENT_NODE
}

/**
 * Run `wrap` once on every frame document any code reads while the returned restore
 * function has not been called, and undo every wrap on restore.
 *
 * Installed by patching `contentDocument` rather than the documents themselves,
 * because a frame's document does not exist until the frame is inserted and the shell
 * attaches during that same synchronous insertion — there is no moment in between for
 * a test to hold. Reading `contentDocument` is how the shell finds a document at all
 * (`frameDocument()`), so wrapping the getter puts the wrap in front of every attach
 * without changing which object anyone gets: the same document is returned, with its
 * own methods wrapped once.
 *
 * `restore()` undoes BOTH halves — the prototype getter and the methods on every
 * document already wrapped. Restoring only the getter would stop new documents being
 * wrapped while leaving live closures on the old ones still running, so a later test
 * that spied, restored and then rendered another framed shell would read
 * contributions from the previous one. Reusable rather than single-use.
 *
 * @param wrap installs own-property overrides on `doc` and names them, so restore can
 *   delete them and leave the document reading through its prototype as before.
 */
function onEachFrameDocument(wrap: (doc: Document) => readonly (keyof Document)[]): () => void {
  const real = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype, 'contentDocument')
  if (!real?.get) throw new Error('no contentDocument getter to wrap')
  const wrapped = new WeakSet<Document>()
  const unwrap: (() => void)[] = []
  Object.defineProperty(HTMLIFrameElement.prototype, 'contentDocument', {
    configurable: true,
    get(): Document | null {
      const got: unknown = getOriginal(real, this)
      const doc = isDocument(got) ? got : null
      if (doc && !wrapped.has(doc)) {
        wrapped.add(doc)
        const keys = wrap(doc)
        // `Reflect.deleteProperty` rather than `delete`, which TypeScript rejects for
        // a non-optional property and which would otherwise need a type assertion.
        unwrap.push(() => {
          for (const key of keys) Reflect.deleteProperty(doc, key)
        })
      }
      return doc
    },
  })
  return () => {
    Object.defineProperty(HTMLIFrameElement.prototype, 'contentDocument', real)
    for (const undo of unwrap) undo()
  }
}

/**
 * Record the keydown listeners added to, and removed from, every frame document any
 * code reads while the returned restore function has not been called.
 */
function spyOnFrameDocumentListeners(
  added: EventListenerOrEventListenerObject[],
  removed: EventListenerOrEventListenerObject[],
): () => void {
  return onEachFrameDocument((doc) => {
    const realAdd = doc.addEventListener.bind(doc)
    const realRemove = doc.removeEventListener.bind(doc)
    doc.addEventListener = (type: string, listener: EventListenerOrEventListenerObject, options?: boolean | AddEventListenerOptions) => {
      if (type === 'keydown') added.push(listener)
      realAdd(type, listener, options)
    }
    doc.removeEventListener = (type: string, listener: EventListenerOrEventListenerObject, options?: boolean | EventListenerOptions) => {
      if (type === 'keydown') removed.push(listener)
      realRemove(type, listener, options)
    }
    return ['addEventListener', 'removeEventListener']
  })
}

/** The capture flag of an add/remove options argument, which is all the DOM dedupes on. */
function captureOf(options?: boolean | EventListenerOptions): boolean {
  return typeof options === 'boolean' ? options : options?.capture === true
}

/** A listener's registration through `eraseListenersOnOpen`, and the generation it belongs to. */
interface Gate { readonly generation: number; readonly gate: EventListener }

/**
 * Make `document.open()` on every frame document erase that document's event
 * listeners, as the HTML standard's document open steps require and jsdom before 31 did
 * not (#386). A stand-in for a compliant engine, while the restore function is uncalled,
 * so the tests below do not depend on the jsdom version doing it.
 *
 * Each listener is registered through a GATE stamped with the document's generation,
 * and `open()` bumps the generation, so every gate registered before it goes inert —
 * the listener is, to any dispatch, gone. Re-adding the same function after that
 * attaches a fresh gate, exactly as a browser re-attaches an erased listener; re-adding
 * it while its gate is current is the usual no-op. That second half is what makes the
 * double faithful rather than merely hostile: a fix that re-asserts must pass, and only
 * one that trusts membership must fail.
 */
function eraseListenersOnOpen(): () => void {
  return onEachFrameDocument((doc) => {
    const realAdd = doc.addEventListener.bind(doc)
    const realRemove = doc.removeEventListener.bind(doc)
    const realOpen = inheritedDescriptor(doc, 'open')
    const state = { generation: 0 }
    // Per listener, its live gate per `type|capture` — the identity the DOM dedupes on.
    const gates = new WeakMap<object, Map<string, Gate>>()
    const gatesOf = (listener: EventListenerOrEventListenerObject) => {
      const held = gates.get(listener) ?? new Map<string, Gate>()
      gates.set(listener, held)
      return held
    }
    const slot = (type: string, options?: boolean | EventListenerOptions) => `${type}|${String(captureOf(options))}`
    doc.addEventListener = (type: string, listener: EventListenerOrEventListenerObject, options?: boolean | AddEventListenerOptions) => {
      const held = gatesOf(listener)
      const key = slot(type, options)
      if (held.get(key)?.generation === state.generation) return
      const generation = state.generation
      const gate: EventListener = (e) => {
        if (generation !== state.generation) return
        if (typeof listener === 'function') listener(e)
        else listener.handleEvent(e)
      }
      held.set(key, { generation, gate })
      realAdd(type, gate, options)
    }
    doc.removeEventListener = (type: string, listener: EventListenerOrEventListenerObject, options?: boolean | EventListenerOptions) => {
      const held = gatesOf(listener)
      const key = slot(type, options)
      const current = held.get(key)
      if (current) realRemove(type, current.gate, options)
      held.delete(key)
    }
    // Defined rather than assigned: `open` is overloaded (document form and window
    // form), and no single arrow is assignable to both signatures.
    Object.defineProperty(doc, 'open', {
      configurable: true,
      value: (...args: unknown[]): unknown => {
        state.generation += 1
        return callOriginal(realOpen, doc, ...args)
      },
    })
    return ['addEventListener', 'removeEventListener', 'open']
  })
}

/**
 * Count the `MutationObserver`s constructed, and how many have been disconnected,
 * while the returned restore function has not been called.
 *
 * The observers the shell attaches to nested frame documents are not reachable from
 * the test — they are effect-local — so the only way to see one being held is to
 * count constructions against disconnections. `disconnect` is wrapped per instance
 * rather than on the prototype so an observer constructed before the spy (there are
 * none today, but a future `beforeEach` could) cannot be double-counted.
 */
function spyOnObservers(): { readonly live: () => number; readonly restore: () => void } {
  const real = globalThis.MutationObserver
  const state = { made: 0, gone: 0 }
  class Counting extends real {
    constructor(callback: MutationCallback) {
      super(callback)
      state.made += 1
    }

    override disconnect() {
      state.gone += 1
      super.disconnect()
    }
  }
  globalThis.MutationObserver = Counting
  return {
    live: () => state.made - state.gone,
    restore: () => {
      globalThis.MutationObserver = real
    },
  }
}

describe('ModalShell alignment (7.49.00)', () => {
  // Before 8.00.00 the shell rendered where its trigger sat (a nested shell still does, inside its outer panel): a
  // control in a `text-right` wrapper (Agents → the agent's Set up, 7.47.00) right-aligned every title, label and hint
  // of its dialog. The shell starts its text from the start.
  it('never inherits the alignment of the wrapper it is rendered in', () => {
    render(
      <div className="text-right">
        <ModalShell isOpen onClose={() => {}} ariaLabel="Set up">
          <h2>Set up</h2>
        </ModalShell>
      </div>,
    )
    expect(screen.getByRole('dialog', { name: 'Set up' }).parentElement).toHaveClass('text-start')
  })
})

describe('ModalShell with a nested frame', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  /**
   * The shell with an `<iframe>` among its panel controls, its document filled with
   * `inner` controls.
   *
   * No `src`: jsdom gives a src-less frame a real about:blank document with a body,
   * where one loading over the network has `contentDocument` but no `body` — the
   * frame is a stand-in for a LOADED prototype, which is the state under test.
   *
   * @param options.trailing whether a control FOLLOWS the frame in the panel.
   *   `true` (the default) is the shape the frame-exit tests need: only a following
   *   item can show that focus resumes AFTER the frame rather than at the panel's
   *   edge. `false` is the shape the only real consumer actually has —
   *   `PrototypeEnlargeButton`'s panel is `[Close, <iframe>]` — where the frame is
   *   the panel's LAST focusable and the parent-document Tab path behaves
   *   differently. Both geometries are covered because the easier one cannot fail on
   *   the harder one's behaviour.
   * @param options.leading whether a control PRECEDES the frame. `false` makes the
   *   frame the panel's first focusable, which is where the backwards wrap is
   *   observable.
   * @param options.inner the frame's own content, so a test can give the frame
   *   nothing focusable — the case where Tab must NOT be allowed to descend.
   */
  function renderFramedShell(
    {
      leading = true,
      trailing = true,
      inner = '<button id="inner-first">inner one</button><button id="inner-last">inner two</button>',
    } = {},
  ) {
    render(
      <ModalShell isOpen onClose={onClose} ariaLabel="Framed dialog">
        {leading ? <button>close</button> : null}
        <iframe title="prototype" />
        {trailing ? <button>after</button> : null}
      </ModalShell>,
    )
    const frame = screen.getByTitle('prototype')
    const doc = frameDocument('prototype')
    doc.body.innerHTML = inner
    /** Raise a key in the FRAME's document, as a browser does for a key pressed inside it. */
    const pressInFrame = (key: string, shiftKey = false) => {
      const target = doc.activeElement ?? doc.body
      target.dispatchEvent(
        new (doc.defaultView ?? window).KeyboardEvent('keydown', { key, shiftKey, bubbles: true }),
      )
    }
    /**
     * Raise a key in THIS page's document, with focus wherever the test put it.
     * `user.keyboard` cannot be used for the frame-element case: it dispatches at
     * `document.activeElement` only after its own focus bookkeeping, and the
     * `<iframe>` element having focus is precisely the state under test.
     */
    const pressInPage = (key: string, shiftKey = false) => {
      const target = document.activeElement ?? document.body
      target.dispatchEvent(new KeyboardEvent('keydown', { key, shiftKey, bubbles: true }))
    }
    return { doc, frame, pressInFrame, pressInPage }
  }

  /**
   * A frame inside `doc` — the shape a generated prototype embedding a map, a video
   * or a docs frame produces without anyone choosing it.
   *
   * `querySelector('iframe')` rather than `instanceof HTMLIFrameElement`: the element
   * belongs to the OUTER FRAME's realm, whose `HTMLIFrameElement` is a different
   * constructor object from this document's — the realm trap `asFrame` exists for, and
   * it applies to the test too. The tag-name overload types it without an assertion,
   * which this repo bans.
   *
   * @param inserted whether the frame is added AFTER `doc` was first scanned, which is
   *   what a script inside the prototype does. `false` writes it in `doc`'s initial
   *   markup, where a static parse means the outer `load` fires with the nested
   *   document already present, so one scan of the panel happens to catch both.
   */
  function addNestedFrame(doc: Document, { inserted = false, inner = '<button id="deep">deep</button>' } = {}) {
    if (inserted) {
      const el = doc.createElement('iframe')
      el.title = 'nested'
      doc.body.append(el)
    } else {
      doc.body.insertAdjacentHTML('beforeend', '<iframe title="nested"></iframe>')
    }
    // The frame THIS call added — always the last one in the document, since both
    // branches append. `doc.querySelector('iframe')` returns the FIRST, so a second call
    // on the same document handed back the PREVIOUS frame and overwrote its content,
    // leaving the one just added dead and every later assertion silently about the old
    // element. Review found the swap test below in exactly that state: it ends its loop
    // with one frame, then adds another without clearing first.
    const nested = [...doc.querySelectorAll('iframe')].at(-1) ?? null
    const nestedDoc = nested?.contentDocument
    if (!nested || !nestedDoc?.body) throw new Error('no nested frame document')
    nestedDoc.body.innerHTML = inner
    /** Raise a key in the NESTED frame's document. */
    const pressInNested = (key: string, shiftKey = false) => {
      const target = nestedDoc.activeElement ?? nestedDoc.body
      target.dispatchEvent(
        new (nestedDoc.defaultView ?? window).KeyboardEvent('keydown', { key, shiftKey, bubbles: true }),
      )
    }
    return { nested, nestedDoc, pressInNested }
  }

  /**
   * Replace `doc`'s content with a fresh nested frame `times` times, letting the
   * shell's MutationObserver scan (and reap) between swaps rather than all at the
   * end — its callbacks are microtasks. Resolves with the last frame added.
   */
  async function swapNestedFrames(doc: Document, times: number): Promise<ReturnType<typeof addNestedFrame>> {
    doc.body.innerHTML = ''
    const frame = addNestedFrame(doc, { inserted: true })
    await Promise.resolve()
    await Promise.resolve()
    return times <= 1 ? frame : swapNestedFrames(doc, times - 1)
  }

  it('closes on Escape pressed inside the frame', () => {
    // Without the frame listener this is silent: the reviewer is inside the
    // artifact, which is where the overlay is meant to be used, and the documented
    // way out does nothing.
    const { doc, pressInFrame } = renderFramedShell()
    doc.getElementById('inner-first')?.focus()

    pressInFrame('Escape')

    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('leaves Tab alone while it still has somewhere to go inside the frame', () => {
    // The trap must not fire on every Tab: a prototype is a page of its own, and
    // yanking a reviewer out of it at the first control would make the overlay
    // unusable for the thing it exists for.
    const { doc, pressInFrame } = renderFramedShell()
    const innerFirst = doc.getElementById('inner-first')
    innerFirst?.focus()

    pressInFrame('Tab')

    expect(doc.activeElement).toBe(innerFirst)
    expect(screen.getByRole('button', { name: 'after' })).not.toHaveFocus()
  })

  it('brings Tab back into the panel from the frame\'s last control', () => {
    // Where a browser would hand focus to whatever follows the frame — the page
    // BEHIND the overlay, which for this consumer is a second copy of the same
    // interactive prototype.
    const { doc, pressInFrame } = renderFramedShell()
    doc.getElementById('inner-last')?.focus()

    pressInFrame('Tab')

    expect(screen.getByRole('button', { name: 'after' })).toHaveFocus()
  })

  it('brings shift-Tab back into the panel from the frame\'s first control', () => {
    const { doc, pressInFrame } = renderFramedShell()
    doc.getElementById('inner-first')?.focus()

    pressInFrame('Tab', true)

    expect(screen.getByRole('button', { name: 'close' })).toHaveFocus()
  })

  it('lets Tab into a frame that is the panel\'s last focusable', () => {
    // The direction the trap gets wrong by default, and the geometry the tests above
    // cannot see: with a control after the frame the frame is never `last`, so no wrap
    // fires. `PrototypeEnlargeButton`'s panel is `[Close, <iframe>]`, where the wrap
    // fires on the very keypress that would have descended into the artifact — and
    // `preventDefault()` cancels exactly that default action. Close ⇄ frame element
    // for ever, and every control inside the prototype is keyboard-unreachable in the
    // dialog built for walking through it.
    //
    // jsdom performs no default Tab action, so what is asserted is that the shell did
    // NOT intervene: focus is left on the frame element for the browser to descend
    // from. Redirected-to-`close` is the defect.
    const { frame, pressInPage } = renderFramedShell({ trailing: false })
    frame.focus()

    pressInPage('Tab')

    expect(frame).toHaveFocus()
    expect(screen.getByRole('button', { name: 'close' })).not.toHaveFocus()
  })

  it('wraps shift-Tab off a focused frame that is the panel\'s first focusable', () => {
    // Backwards there is no descent to protect — shift-Tab off a focused frame element
    // moves to whatever precedes the frame, never into it — so the trap must still act
    // at the panel's leading edge. Pinning it stops the entry fix above from being
    // widened into "never intervene while a frame has focus", which would let
    // shift-Tab out of the dialog and into the page behind.
    const { frame, pressInPage } = renderFramedShell({ leading: false })
    frame.focus()

    pressInPage('Tab', true)

    expect(screen.getByRole('button', { name: 'after' })).toHaveFocus()
  })

  it('wraps Tab off a frame with nothing focusable inside it', () => {
    // A frame the key cannot move focus within: the browser skips past it to whatever
    // follows, which is the page behind the overlay. Declining the wrap here would
    // strand a keyboard user outside the dialog, so an empty frame is not an entry.
    const { frame, pressInPage } = renderFramedShell({ trailing: false, inner: '<p>no controls here</p>' })
    frame.focus()

    pressInPage('Tab')

    expect(screen.getByRole('button', { name: 'close' })).toHaveFocus()
  })

  it('wraps Tab off a frame whose controls all exist but are hidden, pressed inside it', () => {
    // The sibling above has ZERO raw candidates and presses in the PAGE, so it exercises
    // `tabWouldEnterFrame`'s reachability gate. This one has TWO candidates that are all
    // unreachable and presses INSIDE the frame, which is the only route to
    // `tabWouldLeave`'s "focus is not on a candidate" branch — and that branch is where a
    // refactor asking the RAW candidate count instead of the reachable one answers "there
    // is somewhere to go here", declines to intervene, and lets the browser move focus
    // past the frame into the page behind the dialog. Both reviewers found it; neither
    // existing test could, because the zero-candidate fixture agrees with either reading.
    //
    // A `display:none` container is not a contrived fixture: it is what a generated
    // prototype's unopened modal and inactive screens are.
    const { doc, pressInFrame } = renderFramedShell({
      inner: '<div style="display:none"><button>one</button><button>two</button></div>',
    })
    // Both halves of the state are asserted rather than arranged, so this cannot decay
    // into the zero-candidate case it exists to be distinct from: the candidates are
    // present, and focus sits on the frame's `<body>` rather than on one of them.
    expect(doc.querySelectorAll('button')).toHaveLength(2)
    expect(doc.activeElement).toBe(doc.body)

    pressInFrame('Tab')

    expect(screen.getByRole('button', { name: 'after' })).toHaveFocus()
  })

  it('wraps Tab off a frame this page cannot read into', () => {
    // Cross-origin, or `sandbox` without `allow-same-origin` — how legacy `srcDoc`
    // prototypes render. There is no listener of ours inside such a frame to bring
    // focus back out, so letting Tab descend would be a one-way trip out of the
    // dialog. Today's wrap is the correct answer, and this pins that the entry fix
    // guards on readability rather than on the element being an iframe.
    render(
      <ModalShell isOpen onClose={onClose} ariaLabel="Opaque dialog">
        <button>close</button>
        <iframe title="opaque" />
      </ModalShell>,
    )
    const frame = screen.getByTitle('opaque')
    // Stand in for the browser refusing access: `frameDocument` catches the throw for
    // a cross-origin frame and returns null, which is the state under test. jsdom
    // enforces neither origins nor `sandbox`, so the refusal has to be arranged.
    Object.defineProperty(frame, 'contentDocument', {
      configurable: true,
      get() {
        throw new DOMException('cross-origin', 'SecurityError')
      },
    })
    frame.focus()

    frame.dispatchEvent(new KeyboardEvent('keydown', { key: 'Tab', bubbles: true }))

    expect(screen.getByRole('button', { name: 'close' })).toHaveFocus()
  })

  it('lets Tab into a frame nested inside the frame\'s own content', () => {
    // The same defect one level down. A prototype is generated HTML, so a page that
    // embeds a map, a video or a docs frame produces this shape without anyone
    // choosing it: the nested frame is the OUTER document's last focusable, so a Tab
    // raised in the outer document reads as an exit, wraps into the panel and cancels
    // the descent — exactly what the panel-level entry guard was added to stop.
    //
    // As above, jsdom performs no default Tab action, so the observable is that the
    // shell did not intervene: focus stays on the nested frame element for the browser
    // to descend from, and the panel's own controls are untouched.
    const { doc, pressInFrame } = renderFramedShell({ inner: '<button id="inner-first">inner one</button>' })
    const { nested } = addNestedFrame(doc)
    nested.focus()

    pressInFrame('Tab')

    expect(doc.activeElement).toBe(nested)
    expect(screen.getByRole('button', { name: 'after' })).not.toHaveFocus()
    expect(screen.getByRole('button', { name: 'close' })).not.toHaveFocus()
  })

  it('listens to a frame inserted inside the prototype\'s own document', () => {
    // The guarantee the entry guard rests on. Both of this page's re-scan triggers are
    // in the TOP document — the observer watches the panel's node subtree, and the
    // capture-phase `load` is on the panel — and neither sees a frame inserted into
    // another frame's document, because that document is not part of the panel's node
    // tree and a `load` raised in it never reaches the panel. So a frame a script in the
    // prototype adds after the outer document was scanned used to be readable and
    // UNLISTENED, and the entry guard (which checked only readability) let a keyboard
    // user descend into it: the exiting Tab was unobserved, so focus went on out of the
    // dialog, and Escape was dead in there too.
    //
    // The static-markup case passes either way, which is why it cannot stand in for
    // this: a parsed frame's `load` waits on its subframes, so one scan catches both.
    const { doc } = renderFramedShell()
    const { nestedDoc, pressInNested } = addNestedFrame(doc, { inserted: true })

    nestedDoc.getElementById('deep')?.focus()
    pressInNested('Escape')

    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('re-scans when a container holding a frame is removed from the prototype', async () => {
    // The mutation filter has to look INSIDE a moved node, not only at the node itself: a
    // prototype's own script works in containers, so `<div><iframe/></div>` reports the DIV
    // and a filter asking "is this a frame" drops the batch. For an INSERTION that gap
    // hides — the frame's own `load` re-scans a moment later, and a test asserting the end
    // state passes either way (measured: it survived the mutation).
    //
    // A REMOVAL is the case with no second chance. Nothing loads, so if the batch is
    // dropped the shell keeps a listener and an `isListened` entry for a document that has
    // gone — which is precisely what `reap` exists to prevent, and what makes a dead
    // document read as a safe place to send focus.
    //
    // `nestedDocuments` descends with `querySelectorAll('iframe')`, so a call with that
    // selector on this document is a scan of it. The spy goes on AFTER the insertion has
    // settled, so every call it sees belongs to the removal.
    const { doc } = renderFramedShell()

    expect(await scansForRemovingWrappedFrame(doc)).toBeGreaterThan(0)
  })

  it('listens to a second frame added beside the first in one document', () => {
    // Two sibling frames in one prototype document — an embedded map next to an embedded
    // video — and the second must be listened in its own right.
    //
    // It also pins `addNestedFrame`'s contract, which review found broken: the helper used
    // to hand back `doc.querySelector('iframe')`, the document's FIRST frame, so a second
    // call returned the previous frame and overwrote its content. Every assertion after
    // such a call was quietly about the wrong element.
    const { doc } = renderFramedShell()
    const first = addNestedFrame(doc, { inserted: true })
    const second = addNestedFrame(doc, { inserted: true })

    expect(doc.querySelectorAll('iframe')).toHaveLength(2)
    expect(second.nested).not.toBe(first.nested)

    second.nestedDoc.getElementById('deep')?.focus()
    second.pressInNested('Escape')

    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('re-scans for a frame\'s load but not for the prototype\'s own resource loads', () => {
    // A capture-phase `load` on the prototype's document sees every image, script and
    // stylesheet in it — hundreds for a generated page — and each one used to run the
    // recursive `nestedDocuments(panel)` walk. The panel-level cheap negative cannot help
    // here: this consumer's panel always holds a frame.
    //
    // Counting the walk rather than timing it, as the sibling below does for style
    // resolutions: `nestedDocuments` descends with `querySelectorAll('iframe')`, so a call
    // with that selector on this document IS a scan of it.
    const { doc } = renderFramedShell({ inner: '<img id="asset" alt="" /><iframe title="nested"></iframe>' })
    const { scans, restore } = spyOnFrameScans(doc.body)
    try {
      const asset = required(doc.getElementById('asset'), 'the fixture asset')
      const nested = required(doc.querySelector('iframe'), 'the fixture frame')
      const before = scans()

      // A resource load: ignored, or every asset in the prototype costs a tree walk.
      asset.dispatchEvent(new (doc.defaultView ?? window).Event('load'))
      const afterAsset = scans()

      // A FRAME's load: acted on, because it can change which documents exist to listen
      // to. Both directions in one test, so a filter that rejects everything — which would
      // pass a negative-only assertion — fails here.
      nested.dispatchEvent(new (doc.defaultView ?? window).Event('load'))

      expect(afterAsset).toBe(before)
      expect(scans()).toBeGreaterThan(afterAsset)
    } finally {
      restore()
    }
  })

  it('does not scan the whole prototype for a Tab that stays inside it', () => {
    // The common keypress, and the expensive one: a reviewer walking through a
    // prototype presses Tab repeatedly, and every one of those but the last is a Tab
    // this shell declines to act on. Deciding that by building the document's filtered
    // focusable list resolved styles and ran three `closest()` walks for EVERY control
    // in the frame — measured at 2800 style resolutions for the 400-control document
    // below, per keystroke, all of it to answer "no".
    //
    // Counting `getComputedStyle` rather than timing: the count is the property (jsdom's
    // style resolution is slower than a browser's, so the wall time is not a production
    // number) and a threshold in milliseconds would be flaky on shared CI.
    const { doc, pressInFrame } = renderFramedShell({ inner: '' })
    const controls = 400
    doc.body.innerHTML = Array.from(
      { length: controls },
      (_, i) => `<div><div><div><div><button id="c${i}">c${i}</button></div></div></div></div>`,
    ).join('')
    const view = required(doc.defaultView, 'a view for the prototype document')
    const real = view.getComputedStyle.bind(view)
    const calls: Element[] = []
    view.getComputedStyle = (el: Element, pseudo?: string | null) => {
      calls.push(el)
      return real(el, pseudo)
    }
    try {
      // Mid-document, so the key has somewhere to go and the shell must not intervene.
      doc.getElementById('c200')?.focus()

      pressInFrame('Tab')

      // Well under one per control: the answer comes from the first reachable control
      // beyond the focused one, not from the whole document. The unfixed code called it
      // 2800 times — seven times the control count — so any threshold near `controls`
      // separates the two, and this one does not have to be re-tuned as the fixture grows.
      expect(calls.length).toBeLessThan(controls)
    } finally {
      view.getComputedStyle = real
    }

    // Behaviour unchanged, which is the point: still no intervention.
    expect(doc.activeElement).toBe(doc.getElementById('c200'))
    expect(screen.getByRole('button', { name: 'after' })).not.toHaveFocus()
  })

  it('does not accumulate watchers for a frame the prototype keeps replacing', async () => {
    // Each nested document is watched in its own right, and a frame that is REPLACED
    // leaves its old document unreachable but still watched. Held to close, that was one
    // live `MutationObserver` per swap, each keeping a detached body alive — bounded by
    // the dialog's lifetime, but the wrong lifetime: the document is gone long before.
    //
    // A prototype swapping an embedded frame is what a generated page does when a
    // reviewer navigates it, so the count grows while the overlay is simply in use.
    const { doc } = renderFramedShell({ inner: '' })
    const spy = spyOnObservers()
    // The frame that SURVIVES the swaps, kept so the assertion after the spy block is
    // about that document rather than a freshly added one.
    const surviving = await (async () => {
      try {
        const atRest = spy.live()
        const last = await swapNestedFrames(doc, 8)

        // EXACTLY one watcher for whichever nested document is current — not eight.
      // `atRest` is the baseline because the outer frame's own watcher predates the spy.
      //
      // An equality, because review asked whether the previous `<= 1` was loose by
      // necessity and it was not: two microtasks after the last swap the reap has already
      // run, so the count is settled. The inequality also admitted the very failure this
      // test is named for — one watcher leaked permanently reads as `<= 1` too.
        expect(spy.live()).toBe(atRest + 1)
        return last
      } finally {
        spy.restore()
      }
    })()

    // And the SURVIVING frame still works, so the reaping did not take the live
    // document's listener with it. On the loop's own last frame, deliberately: adding a
    // fresh frame here would prove only that a new scan attaches a listener, a different
    // and weaker claim. That is what this assertion silently did before `addNestedFrame`
    // was fixed to hand back the frame it created rather than the document's first.
    surviving.nestedDoc.getElementById('deep')?.focus()
    surviving.pressInNested('Escape')

    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('disconnects every watcher when the dialog closes', () => {
    // The teardown half: whatever is still attached at close must go, including the
    // per-nested-document watchers. Counted rather than inspected, because the
    // observers are effect-local and unreachable from here.
    const spy = spyOnObservers()
    try {
      const { doc } = renderFramedShell({ inner: '' })
      addNestedFrame(doc, { inserted: true })
      // Anti-vacuous: a shell that stopped watching frames would trivially satisfy the
      // assertion below by never constructing one.
      expect(spy.live()).toBeGreaterThan(0)

      cleanup()

      expect(spy.live()).toBe(0)
    } finally {
      spy.restore()
    }
  })

  it('wraps Tab off a readable frame it is not listening to', async () => {
    // The other half of the guarantee above, and the reason the guard asks whether a
    // document is LISTENED to rather than merely readable. An exit this shell cannot see
    // is not an exit, so descending would be a one-way trip out of the dialog — exactly
    // the opaque-frame case, reached with a frame that IS readable by the time Tab is
    // pressed. Without this, "readable" and "listened" could drift back together.
    const { doc, pressInFrame } = renderFramedShell({ inner: '' })
    // Unreadable while it is inserted, so the shell's scan of the outer document skips
    // it exactly as it skips a cross-origin frame, then readable afterwards. That is a
    // real ordering rather than listener surgery: whatever the reason a frame was missed,
    // the guard must not treat it as an entry.
    const el = doc.createElement('iframe')
    el.title = 'nested'
    // The own-property override below only falls back to this getter once deleted.
    ownDescriptor(HTMLIFrameElement.prototype, 'contentDocument')
    Object.defineProperty(el, 'contentDocument', {
      configurable: true,
      get() {
        throw new DOMException('not yet', 'SecurityError')
      },
    })
    doc.body.append(el)
    // Let the observer run and skip it — MutationObserver callbacks are microtasks.
    await Promise.resolve()
    Reflect.deleteProperty(el, 'contentDocument')
    const nestedDoc = required(el.contentDocument, 'the nested frame document')
    required(nestedDoc.body, 'a body in the nested frame document').innerHTML = '<button id="deep">deep</button>'
    // THE PRECONDITION, ASSERTED. Review's point was that this test arranged the
    // readable-but-unlistened state through getter surgery and then trusted it: the Tab
    // assertion below also passes if the frame simply has nothing reachable inside it, so
    // a fixture that stopped taking effect would keep the test green while testing nothing.
    // Escape is the direct observable — with no listener inside that document it is dead —
    // so if the shell ever does pick this frame up, it fails HERE, naming the reason.
    nestedDoc.getElementById('deep')?.focus()
    ;(nestedDoc.activeElement ?? nestedDoc.body).dispatchEvent(
      new (nestedDoc.defaultView ?? window).KeyboardEvent('keydown', { key: 'Escape', bubbles: true }),
    )
    expect(onClose).not.toHaveBeenCalled()
    el.focus()

    pressInFrame('Tab')

    expect(screen.getByRole('button', { name: 'after' })).toHaveFocus()
  })

  it('resumes after a nested frame in the prototype\'s own document, not in the panel', () => {
    // `items` is the PANEL's focusables and the top document's activeElement is the
    // OUTERMOST frame element whenever focus is anywhere inside it, so resolving the
    // exit against those collapsed every depth to the panel's order: a Tab leaving a
    // frame nested in the prototype jumped to the panel item after the OUTER frame,
    // skipping whatever followed the nested frame inside the prototype. Focus left the
    // artifact entirely rather than continuing through it.
    const { doc } = renderFramedShell({ inner: '<button id="inner-first">inner one</button>' })
    const { nestedDoc, pressInNested } = addNestedFrame(doc, { inserted: true })
    doc.body.insertAdjacentHTML('beforeend', '<button id="o2">after the nested frame</button>')
    nestedDoc.getElementById('deep')?.focus()

    pressInNested('Tab')

    expect(doc.activeElement).toBe(doc.getElementById('o2'))
    expect(screen.getByRole('button', { name: 'after' })).not.toHaveFocus()
  })

  it('walks out to the panel when a nested frame is the prototype\'s last focusable', () => {
    // The recursive leg of the walk: leaving the nested frame leaves the outer document
    // too, because the nested frame is its last focusable. Only then does the panel's
    // order apply — and it must, or focus would be left inside a document the Tab has
    // already logically left.
    const { doc } = renderFramedShell({ inner: '<button id="inner-first">inner one</button>' })
    const { nestedDoc, pressInNested } = addNestedFrame(doc, { inserted: true })
    nestedDoc.getElementById('deep')?.focus()

    pressInNested('Tab')

    expect(screen.getByRole('button', { name: 'after' })).toHaveFocus()
  })

  it('keeps the frame\'s listener attached across an unrelated re-render', async () => {
    // Consumers pass `onClose` as an inline arrow, so with it in the wiring effect's
    // deps every re-render of the component holding the dialog detached and re-attached
    // the listener on every frame document — a frame-tree walk per render, and a window
    // in each one where a key pressed inside the prototype is unobserved. The page this
    // overlay lives on re-renders while it is open (a refetch, a slider, the hourly
    // re-signing), so that window recurs rather than being a one-off.
    const user = userEvent.setup()
    const added: EventListenerOrEventListenerObject[] = []
    const removed: EventListenerOrEventListenerObject[] = []
    // A fresh `onClose` identity per render, as every consumer of this shell writes it.
    // Still the shared mock underneath, so the listener can be shown to WORK and not
    // merely to be attached.
    function Rerendering() {
      const [n, setN] = React.useState(0)
      return (
        <ModalShell isOpen onClose={() => onClose()} ariaLabel="Re-rendering dialog">
          <button onClick={() => setN(n + 1)}>bump {n}</button>
          <iframe title="prototype" />
        </ModalShell>
      )
    }
    const restore = spyOnFrameDocumentListeners(added, removed)
    try {
      render(<Rerendering />)
      // Nothing about the dialog changes; only the consumer's own state does, which is
      // what a refetch or a slider move looks like from here.
      await user.click(screen.getByRole('button', { name: /bump/ }))
      await user.click(screen.getByRole('button', { name: /bump/ }))
    } finally {
      restore()
    }

    // Anti-vacuous first: a shell that never attached to the frame would also never
    // detach, and would pass the assertion below.
    expect(added.length).toBeGreaterThan(0)
    expect(removed).toHaveLength(0)
    // The bookkeeping above cannot tell a working listener from one that is merely
    // still attached — a handler closed over a panel node the re-render replaced, or
    // one that early-returns, keeps both counts identical while Escape silently stops
    // closing the dialog. So the property a reader actually cares about is asserted
    // directly: after the re-renders, a key raised inside the frame still works.
    const doc = frameDocument('prototype')
    pressEscapeIn(doc)

    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('listens to a frame that arrives after the dialog is already open', async () => {
    // The overlay's frame does not exist on the shell's first commit in every
    // consumer: content can arrive with a query. A one-shot scan at mount would
    // cover the prototype overlay and quietly miss those.
    const user = userEvent.setup()
    function Late() {
      const [shown, setShown] = React.useState(false)
      return (
        <ModalShell isOpen onClose={onClose} ariaLabel="Late dialog">
          <button onClick={() => setShown(true)}>load</button>
          {shown ? <iframe title="late" /> : null}
        </ModalShell>
      )
    }
    render(<Late />)
    await user.click(screen.getByRole('button', { name: 'load' }))
    const doc = frameDocument('late')

    pressEscapeIn(doc)

    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('closes only the top-most dialog for Escape raised inside a frame', () => {
    // The stacking guard is document-position based and must keep working for a key
    // that arrived through a frame: `ConfirmModal` opens over other modals, and one
    // Escape closing both is the defect that guard exists for.
    const { onCloseOuter, onCloseInner } = renderStackedShells(<iframe title="inner-frame" />)
    const doc = frameDocument('inner-frame')

    pressEscapeIn(doc)

    expect(onCloseInner).toHaveBeenCalledTimes(1)
    expect(onCloseOuter).not.toHaveBeenCalled()
  })

  it('detaches the frame\'s listener when the dialog closes', () => {
    // The listener lives on a document this shell does not own. Leaking it is not
    // caught by dispatching a key afterwards — the top-most guard makes a leaked
    // listener inert, so the only observable is the detach itself, and a page with
    // one of these per row would otherwise accumulate one per open.
    //
    // Listener IDENTITY, not just the event name: `expect(removals).toContain(
    // 'keydown')` passed for any keydown removal on that document by anyone, so it
    // stayed green if the shell detached the wrong handler, or only one of several —
    // a test that could not fail on the regression it is the sole guard against. What
    // is pinned here is that the exact function the shell ADDED is the one it removes.
    const added: EventListenerOrEventListenerObject[] = []
    const removed: EventListenerOrEventListenerObject[] = []
    // The spy has to exist before the shell attaches, and there is no moment in
    // between: jsdom creates a frame's document and fires its `load` synchronously
    // during insertion, which is when the shell attaches. Nor can the frame realm's
    // `EventTarget.prototype` be patched ahead of time — each frame has its own realm,
    // reachable only once the frame exists. So the spy is installed on the way IN, by
    // wrapping each frame document the first time anything reads it. `frameDocument()`
    // is that read.
    const restore = spyOnFrameDocumentListeners(added, removed)
    try {
      renderFramedShell()

      cleanup()
    } finally {
      restore()
    }

    // Anti-vacuous: "every added listener was removed" is satisfied by adding none,
    // which is also what a shell that stopped listening to frames at all would do —
    // the defect the rest of this describe exists to catch.
    expect(added.length).toBeGreaterThan(0)
    for (const listener of added) expect(removed).toContain(listener)
  })

  /**
   * The framed shell after its prototype rewrote itself through
   * `document.open()`/`write()`/`close()`, under a double that erases listeners on
   * `open()` as a compliant browser does (#386) — jsdom before 31 kept them, which hid the bug.
   *
   * The rewrite fires nothing this shell's re-scan triggers act on (measured in jsdom:
   * no `load` on the frame element after `close()`, and the old body is detached rather
   * than mutated), so the realistic route back in is the one returned: `enter()` is the
   * keyboard user's Tab from the frame element, which the entry guard answers by asking
   * whether the document is listened to.
   */
  function renderRewrittenFrame() {
    const restore = eraseListenersOnOpen()
    try {
      const shell = renderFramedShell()
      const oldBody = shell.doc.body
      shell.doc.open()
      shell.doc.close()
      // The tree `write('<button>…')` would parse, filled in through the DOM because
      // `write` is deprecated. An empty open/close leaves the parser's own
      // html/head/body, as a browser does (jsdom 31+); what matters here is only that
      // its body is a NEW object.
      const body = shell.doc.body
      if (body === oldBody) throw new Error('expected document.open() to replace the frame body')
      body.innerHTML = '<button id="r1">r one</button><button id="r2">r two</button>'
      const enter = () => {
        shell.frame.focus()
        shell.pressInPage('Tab')
      }
      return { ...shell, enter }
    } finally {
      restore()
    }
  }

  it('erases the frame\'s listeners on document.open() under the double', () => {
    // Anti-vacuous: the tests below only mean something if the double really leaves
    // the rewritten document unlistened until the shell re-arms it. Escape before any
    // re-arm must be dead — if this ever passes the other way, the double has stopped
    // standing in for a compliant engine and the rest prove nothing.
    const { doc, pressInFrame } = renderRewrittenFrame()
    doc.getElementById('r2')?.focus()

    pressInFrame('Escape')

    expect(onClose).not.toHaveBeenCalled()
  })

  it('still closes on Escape inside a frame that rewrote itself with document.open()', () => {
    // Fails on the membership check: `listening.has(doc)` stayed true across the erase,
    // so nothing re-attached and Escape inside the rewritten prototype did nothing —
    // after the entry guard had already let the keyboard user descend into it.
    const { doc, enter, pressInFrame } = renderRewrittenFrame()
    enter()
    doc.getElementById('r2')?.focus()

    pressInFrame('Escape')

    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('brings Tab back to the panel from the last control of a rewritten frame', () => {
    // The fail-OPEN half: with the listener erased, Tab off the rewritten document's
    // last control went unobserved and the browser moved focus out of the dialog.
    const { doc, enter, pressInFrame } = renderRewrittenFrame()
    enter()
    doc.getElementById('r2')?.focus()

    pressInFrame('Tab')

    expect(screen.getByRole('button', { name: 'after' })).toHaveFocus()
  })

  it('follows a body replaced by document.open() with its watcher', async () => {
    // `document.open()` replaces `body`, so an observer kept on the old one watches a
    // detached node for the rest of the dialog's life. Probed through a REMOVAL, because
    // an inserted frame's own `load` would re-scan anyway and hide a stale watcher; a
    // removal has only the observer, and a missed one leaves a gone document reading as
    // a safe place to send focus.
    const { doc, enter } = renderRewrittenFrame()
    enter()

    expect(await scansForRemovingWrappedFrame(doc)).toBeGreaterThan(0)
  })
})
