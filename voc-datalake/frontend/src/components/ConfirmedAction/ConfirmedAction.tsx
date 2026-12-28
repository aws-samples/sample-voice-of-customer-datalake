/**
 * @fileoverview An action behind a confirmation: a button that opens an info ConfirmModal, the mutation run on
 * Confirm (the modal closes once it settles), and a live status line for its outcome. The caller owns the mutation,
 * the words and the outcome's text (an engineering run's "Ask for reactions", a flow's "Start learning").
 *
 * @module components/ConfirmedAction
 */
import { useState, type ReactNode } from 'react'

import ConfirmModal from '../ConfirmModal/ConfirmModal'

/** The part of a TanStack mutation without variables this component drives. */
interface VoidMutation {
  readonly mutate: (variables: undefined, options: { readonly onSettled: () => void }) => void
  readonly isPending: boolean
}

/** The confirmation's words. */
interface ConfirmWords {
  readonly title: string
  readonly message: string
  readonly confirmLabel: string
  readonly cancelLabel: string
}

interface ConfirmedActionProps {
  readonly mutation: VoidMutation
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
  mutation, label, buttonClassName, disabled = false, describedBy, note, status, confirm,
}: ConfirmedActionProps) {
  const [confirming, setConfirming] = useState(false)
  return (
    <div className="space-y-1">
      <button type="button" className={buttonClassName} disabled={disabled || mutation.isPending}
        aria-describedby={describedBy} onClick={() => { setConfirming(true) }}>
        {label}
      </button>
      {note}
      <p role="status" className="text-[13px]">{status}</p>
      {confirming && (
        <ConfirmModal isOpen variant="info" title={confirm.title} message={confirm.message}
          confirmLabel={confirm.confirmLabel} cancelLabel={confirm.cancelLabel} isLoading={mutation.isPending}
          onConfirm={() => { mutation.mutate(undefined, { onSettled: () => { setConfirming(false) } }) }}
          onCancel={() => { setConfirming(false) }} />
      )}
    </div>
  )
}
