/**
 * @fileoverview An action behind a confirmation: a button that opens an info ConfirmModal, the mutation run on
 * Confirm (the modal closes once it settles), and a live status line for its outcome. The caller owns the action,
 * the words and the outcome's text (an engineering run's "Ask for reactions", a flow's "Start learning").
 *
 * @module components/ConfirmedAction
 */
import { useState, type ReactNode } from 'react'

import ConfirmModal from '../ConfirmModal/ConfirmModal'

/** The confirmation's words. */
interface ConfirmWords {
  readonly title: string
  readonly message: string
  readonly confirmLabel: string
  readonly cancelLabel: string
}

interface ConfirmedActionProps {
  /** Run the action; call `done` once it settles (TanStack's `mutate(undefined, { onSettled: done })`). */
  readonly onConfirm: (done: () => void) => void
  /** The action is running: the button is off and the confirmation shows it. */
  readonly isPending: boolean
  readonly label: string
  readonly buttonClassName: string
  /** Off for another reason than a pending run (the run is pending: always off). */
  readonly disabled?: boolean
  /** The id of the note that says why the button is off. */
  readonly describedBy?: string
  /** Between the button and the status line (the note `describedBy` names). */
  readonly note?: ReactNode
  /** The outcome, read out as it changes (`role="status"`). */
  readonly status: ReactNode
  readonly confirm: ConfirmWords
}

export default function ConfirmedAction({
  onConfirm, isPending, label, buttonClassName, disabled = false, describedBy, note, status, confirm,
}: ConfirmedActionProps) {
  const [confirming, setConfirming] = useState(false)
  return (
    <div className="space-y-1">
      <button type="button" className={buttonClassName} disabled={disabled || isPending}
        aria-describedby={describedBy} onClick={() => { setConfirming(true) }}>
        {label}
      </button>
      {note}
      <p role="status" className="text-[13px]">{status}</p>
      {confirming && (
        <ConfirmModal isOpen variant="info" title={confirm.title} message={confirm.message}
          confirmLabel={confirm.confirmLabel} cancelLabel={confirm.cancelLabel} isLoading={isPending}
          onConfirm={() => { onConfirm(() => { setConfirming(false) }) }}
          onCancel={() => { setConfirming(false) }} />
      )}
    </div>
  )
}
