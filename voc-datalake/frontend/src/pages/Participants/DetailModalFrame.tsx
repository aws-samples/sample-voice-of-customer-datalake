/**
 * @fileoverview The frame of a participants detail dialog (an ask, a list, a person): the title,
 * the line of badges under it, the close button, and a body that scrolls.
 * @module pages/Participants/DetailModalFrame
 */
import { useId } from 'react'
import type { ReactNode } from 'react'
import ModalShell from '../../components/ModalShell/ModalShell'
import DialogClose from '../../components/DialogClose/DialogClose'

export default function DetailModalFrame({ title, meta, bodyClassName, onClose, children }: Readonly<{
  /** The heading, and the dialog's accessible name. */
  title: ReactNode
  /** What sits under the title (status, counts); null: nothing. */
  meta: ReactNode
  /** The body's spacing, e.g. `space-y-4`. */
  bodyClassName: string
  onClose: () => void
  children: ReactNode
}>) {
  const titleId = useId()
  return (
    <ModalShell isOpen onClose={onClose} ariaLabelledBy={titleId} panelClassName="w-full max-w-2xl max-h-[90vh]">
      <div className="dialog-header justify-between">
        <div className="min-w-0 space-y-1">
          <h2 id={titleId} className="dialog-title break-words">{title}</h2>
          {meta}
        </div>
        <DialogClose onClick={onClose} />
      </div>
      <div className={`dialog-body ${bodyClassName} overflow-y-auto`}>{children}</div>
    </ModalShell>
  )
}
