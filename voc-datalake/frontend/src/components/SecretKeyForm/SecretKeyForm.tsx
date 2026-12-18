/**
 * @fileoverview One write-only key form (7.615.00; the Kiro CLI card and Radar's Exa card): a password box to store or
 * replace a key, Remove behind a danger confirm, the key refused before any call when it is off its shape, and one
 * line of feedback (the refusal, a failure in the caller's words, or the one Saved pattern). The key is never shown
 * back: the box is cleared once it is saved. Each caller keeps its own labels, its own shape and what an answer does
 * to its caches (`onSaved`, `onRemoved`).
 * @module components/SecretKeyForm
 */
import { useMutation } from '@tanstack/react-query'
import { KeyRound, Save, Trash2 } from 'lucide-react'
import { useId, useState } from 'react'
import { serverReason } from '../../lib/errors'
import ConfirmModal from '../ConfirmModal/ConfirmModal'
import SavedStatus from '../SavedStatus/SavedStatus'
import StickyActionBar from '../StickyActionBar/StickyActionBar'

/** The form's words, each the caller's own (its namespace, its product's name). */
interface SecretKeyLabels {
  key: string
  placeholder: string
  replacePlaceholder: string
  save: string
  remove: string
  saved: string
  removed: string
  invalid: string
  removeTitle: string
  removeMessage: string
}

interface SecretKeyFormProps<S, R> {
  /** Whether a key is stored now: the box says replace, and Remove is offered. */
  stored: boolean
  /** The key's shape (the server's own rule): a key off it is refused before any call. */
  pattern: RegExp
  store: (key: string) => Promise<S>
  remove: () => Promise<R>
  onSaved: (answer: S) => void
  onRemoved: (answer: R) => void
  labels: SecretKeyLabels
  /** A failed store or removal, said in the caller's words (the server's reason, when it gave one). */
  failed: (which: 'save' | 'remove', reason: string | null) => string
}

function Feedback({ invalid, failure, saved, labels }: Readonly<{
  invalid: boolean; failure: string | null; saved: 'save' | 'remove' | null; labels: SecretKeyLabels
}>) {
  if (invalid) return <p role="alert" className="text-xs text-danger">{labels.invalid}</p>
  if (failure !== null) return <p role="alert" className="text-xs text-danger">{failure}</p>
  // The one Saved pattern (components/SavedStatus): said until the next edit of the key.
  return <SavedStatus saved={saved !== null} label={saved === 'save' ? labels.saved : labels.removed} small />
}

/** The failed store's or removal's line, in the caller's words; null when neither failed. */
function failureOf(save: { isError: boolean; error: unknown }, removal: { isError: boolean; error: unknown },
  failed: SecretKeyFormProps<unknown, unknown>['failed']): string | null {
  if (save.isError) return failed('save', serverReason(save.error))
  if (removal.isError) return failed('remove', serverReason(removal.error))
  return null
}

/** Which change went through, for the one Saved line; null for none. */
function savedOf(stored: boolean, removed: boolean): 'save' | 'remove' | null {
  if (stored) return 'save'
  return removed ? 'remove' : null
}

export default function SecretKeyForm<S, R>({
  stored, pattern, store, remove, onSaved, onRemoved, labels, failed,
}: Readonly<SecretKeyFormProps<S, R>>) {
  const inputId = useId()
  const [key, setKey] = useState('')
  const [tried, setTried] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const save = useMutation({
    mutationFn: store,
    onSuccess: (answer: S) => { onSaved(answer); setKey(''); setTried(false) },
  })
  const removal = useMutation({
    mutationFn: remove,
    onSuccess: (answer: R) => { onRemoved(answer); setConfirming(false) },
  })
  const trimmed = key.trim()
  const invalid = tried && !pattern.test(trimmed)
  const submit = () => {
    setTried(true)
    removal.reset()
    if (pattern.test(trimmed)) save.mutate(trimmed)
  }
  const failure = failureOf(save, removal, failed)
  const saved = savedOf(save.isSuccess, removal.isSuccess)
  return (
    <>
      <form className="flex flex-col gap-2 sm:flex-row sm:items-end" onSubmit={(e) => { e.preventDefault(); submit() }}>
        <div className="flex-1 min-w-0">
          <label htmlFor={inputId} className="flex items-center gap-1.5 text-xs font-medium text-text mb-1">
            <KeyRound size={12} className="text-muted" aria-hidden="true" />{labels.key}
          </label>
          <input id={inputId} type="password" autoComplete="off" spellCheck={false} className="input font-mono" value={key}
            placeholder={stored ? labels.replacePlaceholder : labels.placeholder} aria-invalid={invalid}
            onChange={(e) => { save.reset(); removal.reset(); setKey(e.target.value) }} />
        </div>
        <StickyActionBar variant="footer" className="flex flex-wrap gap-2">
          <button type="submit" className="btn btn-primary btn-sm" disabled={trimmed === '' || save.isPending}>
            <Save size={14} aria-hidden="true" />{labels.save}
          </button>
          {stored ? (
            <button type="button" className="btn btn-ghost btn-sm hover:text-danger" onClick={() => { save.reset(); setConfirming(true) }}>
              <Trash2 size={14} aria-hidden="true" />{labels.remove}
            </button>
          ) : null}
        </StickyActionBar>
      </form>
      <Feedback invalid={invalid} failure={failure} saved={saved} labels={labels} />
      <ConfirmModal isOpen={confirming} variant="danger" title={labels.removeTitle} message={labels.removeMessage}
        confirmLabel={labels.remove} isLoading={removal.isPending} onConfirm={() => removal.mutate()}
        onCancel={() => setConfirming(false)} />
    </>
  )
}
