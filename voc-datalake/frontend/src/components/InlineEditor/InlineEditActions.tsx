/**
 * @fileoverview The foot of an inline editor ("Change category", "Edit tags"): the save
 * error, if any, then Cancel / Save in a `StickyActionBar`, so the assistant launcher never
 * covers Save. Save shows a spinner while the write is in flight.
 * @module components/InlineEditor/InlineEditActions
 */
import { AlertCircle, Check, Loader2 } from 'lucide-react'
import StickyActionBar from '../StickyActionBar/StickyActionBar'

interface InlineEditActionsProps {
  /** The save error, already translated, or null when there is none. */
  readonly error: string | null
  readonly cancelLabel: string
  readonly saveLabel: string
  readonly onCancel: () => void
  readonly onSave: () => void
  readonly saveDisabled: boolean
  readonly pending: boolean
}

export default function InlineEditActions({
  error, cancelLabel, saveLabel, onCancel, onSave, saveDisabled, pending,
}: InlineEditActionsProps) {
  return (
    <>
      {error !== null && (
        <p role="alert" className="text-xs text-danger flex items-center gap-1">
          <AlertCircle size={12} aria-hidden="true" /> {error}
        </p>
      )}
      <StickyActionBar variant="inline" className="flex justify-end gap-2 py-2">
        <button type="button" onClick={onCancel} className="btn btn-secondary btn-sm">{cancelLabel}</button>
        <button type="button" onClick={onSave} disabled={saveDisabled} className="btn btn-primary btn-sm">
          {pending ? <Loader2 size={14} className="animate-spin" aria-hidden="true" /> : <Check size={14} aria-hidden="true" />}
          {saveLabel}
        </button>
      </StickyActionBar>
    </>
  )
}
