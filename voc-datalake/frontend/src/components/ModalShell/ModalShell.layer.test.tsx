/**
 * Where a ModalShell renders (8.00.00 live run): the outermost shell leaves the page's stacking contexts, so its
 * z-[70] is compared with the assistant launcher's z-50 directly; a nested shell stays inside its outer panel.
 *
 * The live failure: on a document's page the version sheet rendered in place, inside a stacking context of the page,
 * and the launcher (`fixed z-50`, rendered by the layout) painted over the aria-modal sheet and took the click on its
 * footer "Close". jsdom paints nothing, so these tests read the stacking context each element competes in, the way a
 * browser forms one (a positioned element with a z-index, a transform, isolation).
 */
import { afterEach, describe, expect, it, vi } from 'vitest'
import { useState, type ReactNode } from 'react'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ModalShell from './ModalShell'
import { defined } from '@test/defined'

afterEach(cleanup)

/** Whether `el` forms a stacking context for its descendants (the CSS rules jsdom can compute from inline styles). */
function formsStackingContext(el: Element): boolean {
  const style = getComputedStyle(el)
  const positioned = style.position !== '' && style.position !== 'static'
  return (positioned && style.zIndex !== '' && style.zIndex !== 'auto')
    || (style.transform !== '' && style.transform !== 'none')
    || style.getPropertyValue('isolation') === 'isolate'
}

/** The nearest ancestor of `el` that forms a stacking context, or null for the root one. */
function stackingRoot(el: Element): Element | null {
  const parent = el.parentElement
  if (parent === null || parent === document.body) return null
  return formsStackingContext(parent) ? parent : stackingRoot(parent)
}

/** The page shape of the live failure: the dialog's trigger inside a stacking context, the launcher beside it. */
function renderOnPage(children: ReactNode) {
  return render(
    <>
      <div data-testid="page" style={{ position: 'relative', zIndex: 0, transform: 'translateZ(0)' }}>
        {children}
      </div>
      <button type="button" data-testid="assistant-launcher" className="fixed z-50" style={{ position: 'fixed', zIndex: 50 }}>
        Assistant
      </button>
    </>,
  )
}

describe('ModalShell layer (8.00.00)', () => {
  /** The open "Versions" sheet on the page, and its fixed wrapper. */
  function renderVersionSheet(): HTMLElement {
    renderOnPage(
      <ModalShell isOpen onClose={() => {}} ariaLabel="Versions" placement="end">
        <button type="button">Close</button>
      </ModalShell>,
    )
    return defined(screen.getByRole('dialog', { name: 'Versions' }).parentElement ?? undefined, 'the dialog wrapper')
  }

  it('leaves the stacking context of the page its trigger sits in', () => {
    const wrapper = renderVersionSheet()
    // Rendered in place, the wrapper competed inside the page's stacking context (z-index 0), under the launcher's 50.
    expect(screen.getByTestId('page')).not.toContainElement(wrapper)
    expect(wrapper.parentElement).toBe(document.body)
    expect(stackingRoot(wrapper)).toBeNull()
  })

  it('covers a fixed z-50 launcher in the same root stacking context', () => {
    const wrapper = renderVersionSheet()
    const launcher = screen.getByTestId('assistant-launcher')
    expect(stackingRoot(launcher)).toBeNull()
    expect(wrapper).toHaveClass('z-[70]')
    // At the root level, a later sibling paints over an earlier one of the same z-index; here 70 > 50 decides.
    expect(launcher.compareDocumentPosition(wrapper) & Node.DOCUMENT_POSITION_FOLLOWING).not.toBe(0)
  })

  it('keeps a nested shell inside its outer panel, so the top-most rule still reads document order', async () => {
    const user = userEvent.setup()
    const onCloseOuter = vi.fn()
    const onCloseInner = vi.fn()
    renderOnPage(
      <ModalShell isOpen onClose={onCloseOuter} ariaLabel="Outer">
        <button type="button">outer-button</button>
        <ModalShell isOpen onClose={onCloseInner} ariaLabel="Inner">
          <button type="button">inner-button</button>
        </ModalShell>
      </ModalShell>,
    )
    const outer = screen.getByRole('dialog', { name: 'Outer' })
    expect(outer).toContainElement(screen.getByRole('dialog', { name: 'Inner' }))
    expect(outer.parentElement?.parentElement).toBe(document.body)

    await user.keyboard('{Escape}')

    expect(onCloseInner).toHaveBeenCalledTimes(1)
    expect(onCloseOuter).not.toHaveBeenCalled()
  })

  it('moves focus in, closes on Escape and returns focus to its trigger in the page', async () => {
    const user = userEvent.setup()
    function Harness() {
      const [open, setOpen] = useState(false)
      return (
        <>
          <button type="button" onClick={() => setOpen(true)}>Open</button>
          <ModalShell isOpen={open} onClose={() => setOpen(false)} ariaLabel="Portalled">
            <button type="button">inside</button>
          </ModalShell>
        </>
      )
    }
    renderOnPage(<Harness />)

    await user.click(screen.getByRole('button', { name: 'Open' }))
    expect(screen.getByRole('button', { name: 'inside' })).toHaveFocus()
    expect(screen.getByRole('dialog', { name: 'Portalled' })).toHaveAttribute('aria-modal', 'true')

    await user.keyboard('{Escape}')
    expect(screen.queryByRole('dialog', { name: 'Portalled' })).toBeNull()
    expect(screen.getByRole('button', { name: 'Open' })).toHaveFocus()
  })
})
