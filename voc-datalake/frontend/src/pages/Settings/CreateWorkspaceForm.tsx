/**
 * @fileoverview Create a workspace (`POST /platform/workspaces`, platform admins only), the one form of the platform
 * console (Administration → Workspaces → All workspaces) and of the workspace gate's picker and no-workspace page
 * (workspace/WorkspaceChoice.tsx): a name and a slug, checked here by the server's own rules before sending
 * (`isNewWorkspaceSlug`: 3 to 40 of a-z, 0-9 and "-", not starting or ending with "-", not a reserved word, `default`
 * included since 7.110.00; a name of 1
 * to 80 characters). The slug is the workspace's address, `/workspace/{slug}/`, fixed once made; the server answers
 * 409 when another workspace has it, said in words under the form (`PLATFORM_REFUSALS`). The caller becomes the new
 * workspace's admin; what follows is the caller's (`onCreated`): the console offers Enter, the gate enters it.
 * While the slug field is empty, the form suggests an address from the name (`suggestWorkspaceSlug`, 7.162.00):
 * "Use it" fills the field and focuses it; a typed slug is never replaced.
 *
 * @module pages/Settings/CreateWorkspaceForm
 */
import { useId, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Plus } from 'lucide-react'
import { myWorkspacesKey } from '../../api/workspacesApi'
import { platformWorkspacesApi, platformWorkspacesKey, WORKSPACE_NAME_MAX } from '../../api/platformWorkspacesApi'
import type { CreatedWorkspace } from '../../api/platformWorkspacesApi'
import RefusalAlert from '../../workspace/RefusalAlert'
import { SLUG_MAX_LENGTH, suggestWorkspaceSlug } from '../../workspace/workspacePath'
import { PLATFORM_REFUSALS } from '../../workspace/workspaceRefusals'
import { workspaceDraftProblems } from './workspaceDraft'
import type { DraftProblem } from './workspaceDraft'

interface CreateWorkspaceFormProps {
  readonly onCreated: (workspace: CreatedWorkspace) => void
}

function hadWorkspaces(mine: unknown): boolean {
  return Array.isArray(mine) && mine.length > 0
}

function useCreateWorkspace() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ name, slug }: { name: string; slug: string }) => platformWorkspacesApi.create(name, slug),
    // The new workspace is in the console's list and in the caller's own (they are its admin). The caller's own
    // list is re-read only when it already held a workspace: from none, a list of one would make the gate redirect
    // into it with a full page load, losing the console's result and its Enter button (Enter's own load reads it
    // afresh). On the gate's pages the caller's full page load into the workspace follows either way.
    onSettled: () => Promise.all([
      queryClient.invalidateQueries({ queryKey: platformWorkspacesKey() }),
      hadWorkspaces(queryClient.getQueryData(myWorkspacesKey()))
        ? queryClient.invalidateQueries({ queryKey: myWorkspacesKey() })
        : null,
    ]),
  })
}

export default function CreateWorkspaceForm({ onCreated }: CreateWorkspaceFormProps) {
  const { t } = useTranslation()
  const create = useCreateWorkspace()
  const ids = {
    title: useId(), name: useId(), slug: useId(), slugHint: useId(), slugSuggestion: useId(), nameError: useId(), slugError: useId(),
  }
  const [name, setName] = useState('')
  const [slug, setSlug] = useState('')
  const [shown, setShown] = useState<DraftProblem[]>([])
  const nameRef = useRef<HTMLInputElement>(null)
  const slugRef = useRef<HTMLInputElement>(null)

  const submit = () => {
    // Spaces around a pasted slug are not part of it.
    const address = slug.trim()
    const problems = workspaceDraftProblems(name, address)
    // The errors are rendered (each named as its field's description) before focus moves to the first, so it is read.
    flushSync(() => setShown(problems))
    const [first] = problems
    if (first !== undefined) {
      (first === 'name' ? nameRef : slugRef).current?.focus()
      return
    }
    create.mutateAsync({ name: name.trim(), slug: address }).then((workspace) => {
      setName('')
      setSlug('')
      onCreated(workspace)
    }, () => {
      // The refusal is said under the form (a slug taken meanwhile); the draft stays to correct.
    })
  }

  // Only while the slug field is empty, so a typed slug is never replaced (7.162.00).
  const suggestion = slug === '' ? suggestWorkspaceSlug(name) : null
  const takeSuggestion = (address: string) => {
    setSlug(address)
    // The button goes with the suggestion; the field it filled takes the focus.
    slugRef.current?.focus()
  }

  const nameInvalid = shown.includes('name')
  const slugInvalid = shown.includes('slug')
  const slugDescription = [slugInvalid ? ids.slugError : null, ids.slugHint, suggestion === null ? null : ids.slugSuggestion]
    .filter((id) => id !== null).join(' ')
  return (
    <form className="space-y-3 rounded-lg border border-border p-4" noValidate aria-labelledby={ids.title}
      onSubmit={(event) => { event.preventDefault(); submit() }}>
      <h3 id={ids.title} className="text-sm font-semibold tracking-tight text-text-strong">{t('workspaces.platform.createTitle')}</h3>
      <div className="grid gap-3 sm:grid-cols-2">
        <div className="flex min-w-0 flex-col gap-1 text-sm text-text">
          <label htmlFor={ids.name}>{t('workspaces.platform.name')}</label>
          <input ref={nameRef} id={ids.name} className="input" value={name} maxLength={WORKSPACE_NAME_MAX} autoComplete="off"
            aria-invalid={nameInvalid} aria-describedby={nameInvalid ? ids.nameError : undefined}
            onChange={(event) => setName(event.target.value)} />
          {nameInvalid ? <span id={ids.nameError} className="text-xs text-danger">{t('workspaces.platform.nameInvalid', { max: WORKSPACE_NAME_MAX })}</span> : null}
        </div>
        <div className="flex min-w-0 flex-col gap-1 text-sm text-text">
          <label htmlFor={ids.slug}>{t('workspaces.platform.slug')}</label>
          <input ref={slugRef} id={ids.slug} className="input font-mono" value={slug} maxLength={SLUG_MAX_LENGTH} autoComplete="off"
            spellCheck={false} autoCapitalize="none"
            aria-invalid={slugInvalid} aria-describedby={slugDescription}
            onChange={(event) => setSlug(event.target.value)} />
          <span id={ids.slugHint} className="text-xs text-muted">{t('workspaces.platform.slugHint')}</span>
          {suggestion === null ? null : (
            <div className="flex flex-wrap items-center gap-2">
              <span id={ids.slugSuggestion} className="text-xs text-muted">
                {t('workspaces.platform.slugSuggestion')} <code className="font-mono">{suggestion}</code>
              </span>
              {/* Named by its visible words (WCAG 2.5.3), described by the suggestion it takes. */}
              <button type="button" className="btn btn-ghost btn-sm" aria-describedby={ids.slugSuggestion}
                onClick={() => takeSuggestion(suggestion)}>
                {t('workspaces.platform.useSuggestion')}
              </button>
            </div>
          )}
          {slugInvalid ? <span id={ids.slugError} className="text-xs text-danger">{t('workspaces.platform.slugInvalid')}</span> : null}
        </div>
      </div>
      <button type="submit" className="btn btn-primary gap-2 justify-center" disabled={create.isPending}>
        <Plus size={16} aria-hidden="true" />
        {t('workspaces.platform.create')}
      </button>
      <RefusalAlert error={create.error} refusals={PLATFORM_REFUSALS} />
    </form>
  )
}
