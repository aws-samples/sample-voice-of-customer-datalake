/**
 * @fileoverview Whether a `ModalShell` sits inside another open shell's panel, and so where it renders.
 *
 * A shell with no shell around it renders through a portal into `document.body`. Rendered in place, its `fixed
 * z-[70]` wrapper was only as high as the page's own stacking context allowed: on a document's page (the version
 * sheet, 8.00.00 live run) the assistant launcher and floating panel (`fixed z-50`, rendered by the layout) painted
 * over the aria-modal sheet and took its footer "Close" click. From `document.body` the z-[70] is compared with the
 * launcher's directly, wherever the trigger sits.
 *
 * A shell INSIDE an open shell (ConfirmModal as an unsaved-changes guard, a wizard step's dialog) renders in place,
 * inside the outer panel, as it always has. Its outer shell is already at the body's level, and staying in the outer
 * panel keeps the two in document order: `topMostShell` reads "top-most" from document position, and two portals
 * that mount in one commit are appended child-first, which would put the outer dialog after (and over) the inner.
 *
 * @module components/ModalShell/shellLayer
 */
import { createContext, useContext } from 'react'

/** True below an open shell's panel. React context passes through portals, so a portalled shell's subtree sees it. */
export const InsideShell = createContext(false)

/** Whether the calling shell is nested inside another open shell. */
export function useInsideShell(): boolean {
  return useContext(InsideShell)
}
