/**
 * @fileoverview The header button that opens the scoring setup: "Scoring setup" (the
 * editor) for whoever the board says administers it (`board_admin`, the server's own
 * `_require_board_admin`: the deployment's admins on its board, a workspace's admin on
 * the workspace's), "How scoring works" (read-only) for everyone else. The server is what
 * refuses a save; this only offers what it would accept.
 * @module pages/Prioritization/ScoringSetupButton
 */
import { lazy, Suspense, useState } from 'react'
import { Info, SlidersHorizontal } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import type { ReactElement } from 'react'

// Loaded on first open: most visits never open the setup.
const ScoringSetupDialog = lazy(() => import('./ScoringSetupDialog'))
const ScoringSetupView = lazy(() => import('./ScoringSetupView'))

export function ScoringSetupButton({ canEdit, onSaved }: {
  /** Whether the board's answer says this caller administers it (`board_admin`, the save's own gate). */
  readonly canEdit: boolean
  /** After an admin's save landed — the page re-reads the board with the new setup. */
  readonly onSaved: () => void
}): ReactElement {
  const { t } = useTranslation('prioritization')
  const [open, setOpen] = useState(false)
  const label = canEdit ? t('setup.open') : t('setup.viewOpen')
  const Icon = canEdit ? SlidersHorizontal : Info
  const close = () => setOpen(false)
  return (
    <>
      <button type="button" className="btn btn-secondary" onClick={() => setOpen(true)}>
        <Icon size={16} aria-hidden="true" />
        {/* Visible on phones too: a tooltip never shows on touch. */}
        <span>{label}</span>
      </button>
      {open ? (
        <Suspense fallback={null}>
          {canEdit ? <ScoringSetupDialog onClose={close} onSaved={onSaved} /> : <ScoringSetupView onClose={close} />}
        </Suspense>
      ) : null}
    </>
  )
}
