/**
 * @fileoverview Add a profile: pick a source the platform already writes
 * (plugins, feedback forms, manual import) or type an import source id of your
 * own (`sales_csv`, `support_tickets`) — that id is what CSV uploads select.
 * A web scraper's source id is its scraper NAME, so suggestions list each
 * scraper name's key in the id format (`knownSourceIds`), and a name typed
 * outside the format is added under its key (`Shop Reviews` → `shop_reviews`,
 * the profile its reviews bind to, 8.00.00). The windows' editor adds the id
 * exactly as typed: a window deletes the items of that very id.
 *
 * @module components/SourcesManager/AddSourceProfile
 */
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Plus } from 'lucide-react'
import { newIdProblem, newProfileId } from './sourceDraft'
import { sourceLabel } from '../../utils/displayLabels'
import type { DraftProfile } from './sourceDraft'

interface AddSourceProfileProps {
  knownIds: readonly string[]
  draft: readonly DraftProfile[]
  disabled: boolean
  onAdd: (id: string) => void
  /** The field's words when it adds something other than a profile (the windows' own editor, RetentionWindowsEditor.tsx):
   *  its label, its hint (no scraper line then) and what it says of a source already listed. */
  copy?: { label: string; hint: string; duplicate: string }
}

/** The duplicate's message key (sourceDraft.ts `newIdProblem`), which `copy.duplicate` words instead. */
const DUPLICATE_KEY = 'components:sourcesManager.problems.idDuplicate'

/** The problem's words, `copy`'s own for a duplicate; null with no problem. */
function problemText(problem: string | null, copy: AddSourceProfileProps['copy'], tAll: (key: string) => string): string | null {
  if (problem === null) return null
  return problem === DUPLICATE_KEY && copy !== undefined ? copy.duplicate : tAll(problem)
}

interface PendingAdd {
  readonly trimmed: string
  /** The id the field adds: a profile binds a name outside the id format through its key; the windows' editor keeps
   *  the id as typed. */
  readonly candidate: string
  /** The message key of what is wrong with it; null with nothing typed or nothing wrong. */
  readonly problem: string | null
  /** Whether a valid id is added under another id than the one typed. */
  readonly renamed: boolean
}

/** What adding the typed `id` would add, and what stands in its way. */
function pendingAdd(id: string, draft: readonly DraftProfile[], keepTyped: boolean): PendingAdd {
  const trimmed = id.trim()
  const candidate = keepTyped ? trimmed : newProfileId(trimmed)
  const problem = trimmed === '' ? null : newIdProblem(candidate, draft)
  return { trimmed, candidate, problem, renamed: problem === null && candidate !== trimmed }
}

/** The field's hint: `copy`'s own, else the profiles' `fallback`. */
function hintText(copy: AddSourceProfileProps['copy'], fallback: string): string {
  return copy === undefined ? fallback : copy.hint
}

export default function AddSourceProfile({ knownIds, draft, disabled, onAdd, copy }: Readonly<AddSourceProfileProps>) {
  const { t } = useTranslation('components', { keyPrefix: 'sourcesManager' })
  const { t: tAll } = useTranslation()
  const inputId = useId()
  const listId = useId()
  const [id, setId] = useState('')
  const { trimmed, candidate, problem, renamed } = pendingAdd(id, draft, copy !== undefined)
  const savedAs = renamed ? t('savedAs', { id: candidate }) : null
  const unprofiled = knownIds.filter((known) => !draft.some((d) => d.profile.id === known))

  const add = () => {
    if (trimmed === '' || problem !== null) return
    onAdd(candidate)
    setId('')
  }

  return (
    <div>
      <label htmlFor={inputId} className="block text-xs font-medium text-text mb-1">{copy === undefined ? t('addLabel') : copy.label}</label>
      <div className="flex flex-col sm:flex-row gap-2">
        <input
          id={inputId}
          type="text"
          list={listId}
          value={id}
          onChange={(e) => setId(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter') add() }}
          placeholder="support_tickets"
          aria-invalid={problem !== null}
          className={problem === null ? 'input font-mono flex-1' : 'input font-mono flex-1 border-danger'}
        />
        <datalist id={listId}>
          {unprofiled.map((known) => <option key={known} value={known}>{sourceLabel(known)}</option>)}
        </datalist>
        <button type="button" onClick={add} disabled={disabled || trimmed === '' || problem !== null} className="btn btn-secondary">
          <Plus size={14} aria-hidden="true" /> {t('add')}
        </button>
      </div>
      <p className={problem === null ? 'text-xs text-muted mt-1' : 'text-xs text-danger mt-1'}>
        {problemText(problem, copy, tAll) ?? savedAs ?? hintText(copy, t('addHint'))}
      </p>
      {copy === undefined && <p className="text-xs text-muted mt-1">{t('scraperHint')}</p>}
    </div>
  )
}
