/**
 * @fileoverview Administration → Privacy & access → Users → "Category access": which categories of
 * reviews one user may see, and from which sources (`SourceAccessFields`).
 *
 * "All categories" (the default — no stored row means all, so nobody loses
 * access when the feature ships) or a selected list. Two facts the dialog states
 * because the backend applies them regardless of what is saved here: admins
 * always see everything, and a category's product owners always see it.
 *
 * The stored rule is summarised on top (`AccessSummary`), and every save sends
 * the source rule explicitly with the categories (`null` = default rule), so
 * restoring "All categories" can never keep an unnoticed source list. "Give full
 * access" fills the form with all categories + every source; Save applies it.
 *
 * Two places use it ({@link CategoryAccessDialog}): Administration edits the deployment's row (the default export),
 * Members → Category access a member's row in the current workspace (its admins; 7.456.00's route). Each lists the
 * categories and sources of the place it saves to, the ones the server checks the save against.
 *
 * @module components/UserAdmin/CategoryAccessModal
 */
import { useId, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertCircle, Loader2, ShieldCheck, Unlock } from 'lucide-react'
import { callerCategoryScopeKey, categoryAccessApi, memberCategoryAccessKey, userCategoryAccessKey } from '../../api/categoryAccessApi'
import { useInvalidateFeedbackData } from '../../api/invalidateFeedbackData'
import { useCategoriesConfig } from '../../hooks/useCategories'
import { useDisplayLabels } from '../../hooks/useDisplayLabels'
import { OTHER_CATEGORY } from '../../utils/displayLabels'
import ModalShell from '../ModalShell/ModalShell'
import SourceAccessFields from './SourceAccessFields'
import AccessSummary from './AccessSummary'
import DialogClose from '../DialogClose/DialogClose'
import type { CategoryScope, SourceGrant, UserCategoryGrant } from '../../api/categoryAccessApi'
import type { CognitoUser } from '../../api/types'
import type { HeaderScope } from '../../api/baseUrl'

/** Whose access the dialog edits. */
interface AccessTarget {
  /** The name the route takes: the username (the deployment's row) or the member's sub (a workspace's). */
  readonly id: string
  /** How the dialog and the saved line name them (an email, or a member's name). */
  readonly label: string
  /** In the deployment's admins group, who sees every category whatever is saved (Administration knows; Members
   *  does not, so its note says it for everyone). */
  readonly isAdmin: boolean
}

/** Where the row lives: the deployment's, or a workspace's (named by id in each request; `name` for the note). */
type AccessPlace =
  | { readonly scope: 'deployment' }
  | { readonly scope: 'workspace'; readonly workspaceId: string; readonly name: string }

interface DialogProps {
  readonly target: AccessTarget | null
  readonly place: AccessPlace
  readonly onClose: () => void
  readonly onSaved: (label: string) => void
}

function grantKey(target: AccessTarget, place: AccessPlace) {
  return place.scope === 'deployment' ? userCategoryAccessKey(target.id) : memberCategoryAccessKey(place.workspaceId, target.id)
}

/** The request's `X-Workspace-Id`: none for the deployment's row, else the place's own workspace, named. */
function requestScope(place: AccessPlace): HeaderScope {
  return place.scope === 'deployment' ? 'deployment' : { workspaceId: place.workspaceId }
}

function CategoryChecklist({ selected, onToggle, disabled, place }: Readonly<{
  selected: ReadonlySet<string>
  onToggle: (name: string) => void
  disabled: boolean
  place: AccessPlace
}>) {
  const { t } = useTranslation('components')
  const { data, isLoading } = useCategoriesConfig(place.scope)
  const labels = useDisplayLabels()
  const categories = data?.categories ?? []
  // "Other" (reviews with no category or the fallback one) is not configured but is grantable,
  // so a restricted user can be shown the Other row (the API accepts `other` on its own).
  const showOther = !categories.some((c) => c.name === OTHER_CATEGORY)
  if (isLoading) return <Loader2 size={16} className="animate-spin text-muted" aria-hidden="true" />
  if (categories.length === 0) return <p className="text-sm text-muted">{t('userAdmin.categoryAccess.noCategories')}</p>
  return (
    <ul className="max-h-64 overflow-y-auto space-y-1 rounded-md border border-border p-2">
      {categories.map((c) => (
        <li key={c.id}>
          <label className="flex items-start gap-2 rounded-sm px-2 py-1 hover:bg-bg-hover cursor-pointer">
            <input
              type="checkbox"
              checked={selected.has(c.name)}
              onChange={() => onToggle(c.name)}
              disabled={disabled}
              className="mt-0.5 rounded-sm accent-accent"
            />
            <span className="min-w-0">
              <span className="block text-sm text-text-strong">{c.description ?? c.name}</span>
              <span className="block text-xs text-muted font-mono">
                {c.product === undefined ? c.name : `${c.name} · ${c.product}`}
              </span>
            </span>
          </label>
        </li>
      ))}
      {showOther && (
        <li key={OTHER_CATEGORY}>
          <label className="flex items-start gap-2 rounded-sm px-2 py-1 hover:bg-bg-hover cursor-pointer">
            <input
              type="checkbox"
              checked={selected.has(OTHER_CATEGORY)}
              onChange={() => onToggle(OTHER_CATEGORY)}
              disabled={disabled}
              className="mt-0.5 rounded-sm accent-accent"
            />
            <span className="min-w-0">
              <span className="block text-sm text-text-strong">{labels.category(OTHER_CATEGORY)}</span>
              <span className="block text-xs text-muted">{t('userAdmin.categoryAccess.otherHint')}</span>
            </span>
          </label>
        </li>
      )}
    </ul>
  )
}

function PlaceNote({ target, place }: Readonly<{ target: AccessTarget; place: AccessPlace }>) {
  const { t } = useTranslation('components')
  if (place.scope === 'workspace') {
    return (
      <>
        <p className="text-xs text-muted">{t('userAdmin.categoryAccess.workspaceNote', { name: place.name })}</p>
        <p className="text-xs text-muted">{t('userAdmin.categoryAccess.workspaceAdminNote')}</p>
      </>
    )
  }
  return (
    <>
      {target.isAdmin && <p className="text-sm text-text bg-info-subtle border border-info/30 rounded-md px-3 py-2">{t('userAdmin.categoryAccess.adminNote')}</p>}
      {/* 7.456.00: this editor sets the deployment's access; a workspace's own admins set theirs. */}
      <p className="text-xs text-muted">{t('userAdmin.categoryAccess.deploymentNote')}</p>
    </>
  )
}

function AccessForm({ target, place, grant, onClose, onSaved }: Readonly<{
  target: AccessTarget
  place: AccessPlace
  grant: UserCategoryGrant
  onClose: () => void
  onSaved: (email: string) => void
}>) {
  const { t } = useTranslation('components')
  const queryClient = useQueryClient()
  const invalidateFeedbackData = useInvalidateFeedbackData()
  const [all, setAll] = useState(grant.all)
  const [selected, setSelected] = useState<ReadonlySet<string>>(new Set(grant.categories))
  const [sourceGrant, setSourceGrant] = useState<SourceGrant>(grant.sourceGrant)
  const save = useMutation({
    mutationFn: (scope: CategoryScope) => categoryAccessApi.saveUserGrant(target.id, scope, sourceGrant, requestScope(place)),
    onSuccess: (saved) => {
      queryClient.setQueryData(grantKey(target, place), saved)
      // Only matters when an admin edits their own row, but it is cheap and
      // keeps that admin's filters in step with what was just stored.
      void queryClient.invalidateQueries({ queryKey: callerCategoryScopeKey() })
      // And everything that grant filters (metrics, lists, Radar), for the same case.
      invalidateFeedbackData()
      onSaved(target.label)
      onClose()
    },
  })
  const toggle = (name: string) => setSelected((prev) => {
    const next = new Set(prev)
    if (next.has(name)) next.delete(name)
    else next.add(name)
    return next
  })
  // Full access = every category and the DEFAULT source rule (every source that is not restricted),
  // what a never-limited user sees. A restricted source stays a separate, deliberate grant (owner, 2026-10-21).
  const isFull = all && sourceGrant.mode === 'default'
  const giveFullAccess = () => {
    setAll(true)
    setSourceGrant({ mode: 'default', sources: [] })
  }

  return (
    <>
      <div className="dialog-body space-y-3">
        <PlaceNote target={target} place={place} />
        <AccessSummary grant={grant} />
        <div>
          <button type="button" onClick={giveFullAccess} disabled={save.isPending || isFull} className="btn btn-ghost btn-sm">
            <Unlock size={14} aria-hidden="true" /> {t('userAdmin.categoryAccess.fullAccess')}
          </button>
          <p className="text-xs text-muted mt-1">{t('userAdmin.categoryAccess.fullAccessHint')}</p>
        </div>
        <fieldset className="space-y-2">
          <legend className="sr-only">{t('userAdmin.categoryAccess.title')}</legend>
          <label className="flex items-center gap-2 text-sm">
            <input type="radio" name="category-access" checked={all} onChange={() => setAll(true)} className="accent-accent" />
            <span className="text-text-strong">{t('userAdmin.categoryAccess.all')}</span>
          </label>
          <label className="flex items-center gap-2 text-sm">
            <input type="radio" name="category-access" checked={!all} onChange={() => setAll(false)} className="accent-accent" />
            <span className="text-text-strong">{t('userAdmin.categoryAccess.selected')}</span>
          </label>
        </fieldset>
        {!all && <CategoryChecklist selected={selected} onToggle={toggle} disabled={save.isPending} place={place} />}
        <p className="text-xs text-muted">{t('userAdmin.categoryAccess.ownersNote')}</p>
        <SourceAccessFields value={sourceGrant} onChange={setSourceGrant} disabled={save.isPending} scope={place.scope} />
        {save.isError && (
          <p role="alert" className="text-sm text-danger flex items-center gap-2">
            <AlertCircle size={14} aria-hidden="true" /> {t('userAdmin.categoryAccess.saveError')}
          </p>
        )}
      </div>
      <div className="dialog-footer flex-col-reverse sm:flex-row sm:gap-3">
        <button type="button" onClick={onClose} className="btn btn-secondary w-full sm:w-auto">{t('userAdmin.cancel')}</button>
        <button
          type="button"
          onClick={() => save.mutate({ all, categories: [...selected] })}
          disabled={save.isPending || (!all && selected.size === 0) || (sourceGrant.mode === 'list' && sourceGrant.sources.length === 0)}
          className="btn btn-primary w-full sm:w-auto"
        >
          {save.isPending ? <Loader2 size={16} className="animate-spin" aria-hidden="true" /> : <ShieldCheck size={16} aria-hidden="true" />}
          {t('userAdmin.saveChanges')}
        </button>
      </div>
    </>
  )
}

function AccessBody({ target, place, onClose, onSaved }: Readonly<{
  target: AccessTarget
  place: AccessPlace
  onClose: () => void
  onSaved: (email: string) => void
}>) {
  const { t } = useTranslation('components')
  const { data: grant, isLoading, isError } = useQuery({
    queryKey: grantKey(target, place),
    queryFn: () => categoryAccessApi.getUserGrant(target.id, requestScope(place)),
  })
  if (isLoading) {
    return <div className="dialog-body flex justify-center py-6"><Loader2 className="animate-spin text-accent" size={24} aria-hidden="true" /></div>
  }
  if (isError || grant === undefined) {
    return <div className="dialog-body"><p role="alert" className="text-sm text-danger">{t('userAdmin.categoryAccess.loadError')}</p></div>
  }
  return <AccessForm key={target.id} target={target} place={place} grant={grant} onClose={onClose} onSaved={onSaved} />
}

/** The dialog for `target`'s row in `place` (nothing while `target` is null). */
export function CategoryAccessDialog({ target, place, onClose, onSaved }: DialogProps) {
  const { t } = useTranslation('components')
  const titleId = useId()
  if (target === null) return null
  return (
    <ModalShell isOpen onClose={onClose} ariaLabelledBy={titleId} panelClassName="max-w-md w-full max-h-[90vh]">
      <div className="dialog-header justify-between">
        <div className="flex items-center gap-3 min-w-0">
          <ShieldCheck size={20} className="text-accent shrink-0" aria-hidden="true" />
          <div className="min-w-0">
            <h2 id={titleId} className="dialog-title">{t('userAdmin.categoryAccess.title')}</h2>
            <p className="dialog-description truncate">{target.label}</p>
          </div>
        </div>
        <DialogClose onClick={onClose} />
      </div>
      <AccessBody target={target} place={place} onClose={onClose} onSaved={onSaved} />
    </ModalShell>
  )
}

const DEPLOYMENT: AccessPlace = { scope: 'deployment' }

/** Administration → Users: one user's deployment row. */
export default function CategoryAccessModal({ user, onClose, onSaved }: Readonly<{
  user: CognitoUser | null
  onClose: () => void
  onSaved: (email: string) => void
}>) {
  const target = user === null ? null : { id: user.username, label: user.email, isAdmin: user.groups.includes('admins') }
  return <CategoryAccessDialog target={target} place={DEPLOYMENT} onClose={onClose} onSaved={onSaved} />
}
