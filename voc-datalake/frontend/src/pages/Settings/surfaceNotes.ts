/**
 * @fileoverview What a surface row of Administration -> AI models says under its select about the model check: a saved
 * pick that stopped passing and what the surface runs instead (or that nothing passes and its calls are refused, with
 * the check's why for an administrator), Automatic's walk passing nothing, Automatic's pin that stopped passing and what
 * the surface runs instead, the model the row runs kept only on a transient read (not confirmed), or one of the
 * deployment's own models (not checked). Pure: the words are the page's.
 *
 * @module pages/Settings/surfaceNotes
 */
import type { ModelFallback } from '../../api/modelSettingsSchema'

/** One note, as the page says it (`aiModel.check.<key>` with its values). */
export interface SurfaceNote {
  readonly key: 'fallsTo' | 'fallsToNothing' | 'why' | 'defaultUnusable' | 'notConfirmed' | 'notChecked'
  readonly values: Readonly<Record<string, string>>
}

export interface SurfaceNoteInput {
  /** The row's draft ('' Automatic) and what is stored ('' Automatic). */
  readonly draft: string
  readonly stored: string
  /** The model the draft resolves to. */
  readonly resolvedId: string
  readonly fallback: ModelFallback | null
  /** Automatic's pin when the check fails it, on a row that follows the pin (else null): the row runs `resolvedId`. */
  readonly automaticFall: ModelFallback | null
  readonly defaultUsable: boolean
  readonly notConfirmed: ReadonlySet<string>
  readonly custom: ReadonlySet<string>
  readonly labelOf: (id: string) => string
}

/** The row's notes, in the order the page says them. */
export function surfaceNotes(input: SurfaceNoteInput): SurfaceNote[] {
  const savedFall = input.draft === input.stored && input.stored !== '' ? input.fallback : null
  // The model the row runs: on a saved pick's fall, the one it falls to.
  const runs = savedFall?.to ?? input.resolvedId
  return [...fallNotes(input, savedFall), ...runNotes(input, runs)]
}

/** What stopped passing: a saved pick (what it falls to, or nothing), Automatic passing nothing, Automatic's pin. */
function fallNotes(input: SurfaceNoteInput, savedFall: ModelFallback | null): SurfaceNote[] {
  const { automaticFall, labelOf } = input
  if (savedFall !== null) {
    const fall: SurfaceNote = savedFall.to === null
      ? { key: 'fallsToNothing', values: { from: labelOf(savedFall.from) } }
      : { key: 'fallsTo', values: { from: labelOf(savedFall.from), to: labelOf(savedFall.to) } }
    return [fall, ...whyNotes(savedFall)]
  }
  if (input.draft !== '') return []
  if (!input.defaultUsable) return [{ key: 'defaultUnusable', values: {} }]
  if (automaticFall === null) return []
  return [{ key: 'fallsTo', values: { from: labelOf(automaticFall.from), to: labelOf(input.resolvedId) } },
    ...whyNotes(automaticFall)]
}

/** The check's why, for an administrator (the answer carries it only for one). */
function whyNotes(fall: ModelFallback): SurfaceNote[] {
  return fall.why === undefined ? [] : [{ key: 'why', values: { why: fall.why } }]
}

/** What the model the row runs is: not confirmed, or one of the deployment's own (not checked). */
function runNotes(input: SurfaceNoteInput, runs: string): SurfaceNote[] {
  const notes: SurfaceNote[] = []
  if (input.notConfirmed.has(runs)) notes.push({ key: 'notConfirmed', values: { model: input.labelOf(runs) } })
  if (input.custom.has(runs)) notes.push({ key: 'notChecked', values: { model: input.labelOf(runs) } })
  return notes
}
