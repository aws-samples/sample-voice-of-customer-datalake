/**
 * @fileoverview An answer's actions under it: Copy, Regenerate (the thread's last answer) and, on a project page,
 * Save as document. Two buttons a row (docs/kiro-design-system.md rule 10): beside Copy and Regenerate, Save as
 * document is the item of a More menu, and what it did is said on a status line next to it.
 *
 * @module assistant/components/AnswerActions
 */
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useQueryClient } from '@tanstack/react-query'
import { Check, Copy, FilePlus2, Loader2, RotateCcw } from 'lucide-react'
import { projectsApi } from '../../api/projectsApi'
import { projectKey } from '../../api/projectQueryKeys'
import { useCopyToClipboard } from '../../hooks/useCopyToClipboard'
import { formatDate } from '../../utils/dateUtils'
import MoreMenu from './MoreMenu'
import type { PageContext } from '@stream/assistant/contract'

type SaveState = 'idle' | 'saving' | 'saved' | 'error'

function useSaveAsDocument(projectId: string | undefined) {
  const queryClient = useQueryClient()
  const { t, i18n } = useTranslation('assistant')
  const [state, setState] = useState<SaveState>('idle')
  const save = async (content: string) => {
    if (projectId === undefined) return
    setState('saving')
    try {
      await projectsApi.createDocument(projectId, {
        title: t('message.savedDocumentTitle', { date: formatDate(new Date(), i18n.language) }),
        content,
        document_type: 'custom',
      })
      await queryClient.invalidateQueries({ queryKey: projectKey(projectId) })
      setState('saved')
    } catch {
      setState('error')
    }
  }
  return { state, save }
}

function RegenerateButton({ onRegenerate }: Readonly<{ onRegenerate: () => void }>) {
  const { t } = useTranslation('assistant')
  return (
    <button type="button" onClick={onRegenerate} className="btn btn-ghost btn-sm">
      <RotateCcw size={12} aria-hidden />
      {t('message.regenerate')}
    </button>
  )
}

/** Save as document: a button, or (beside Copy and Regenerate) a More menu item with its outcome said beside it. */
function SaveAsDocument({ state, folded, onSave }: Readonly<{ state: SaveState; folded: boolean; onSave: () => void }>) {
  const { t } = useTranslation('assistant')
  const label = t(`message.saveAsDocument.${state}`)
  const done = state === 'saving' || state === 'saved'
  if (folded) {
    return (
      <>
        <MoreMenu label={t('panel.more')} iconSize={14}
          items={[{ key: 'save', label: t('message.saveAsDocument.idle'), icon: <FilePlus2 size={14} aria-hidden />, onSelect: onSave, disabled: done }]} />
        {state === 'idle' ? null : <span role="status" className="text-[12px] text-muted">{label}</span>}
      </>
    )
  }
  return (
    <button type="button" disabled={done} onClick={onSave} className="btn btn-ghost btn-sm">
      {state === 'saving' ? <Loader2 size={12} className="animate-spin motion-reduce:animate-none" aria-hidden /> : <FilePlus2 size={12} aria-hidden />}
      {label}
    </button>
  )
}

export default function AnswerActions({ text, page, onRegenerate, saves = true }: Readonly<{
  text: string; page: PageContext; onRegenerate?: () => void
  /** False on a focus group's synthesis: its own card saves the whole group. */
  saves?: boolean
}>) {
  const { t } = useTranslation('assistant')
  const { copy, copiedKey } = useCopyToClipboard()
  const projectId = page.kind === 'project' && saves ? page.projectId : undefined
  const { state, save } = useSaveAsDocument(projectId)
  if (text.trim() === '') return onRegenerate === undefined ? null : <div className="mt-1 flex items-center gap-1"><RegenerateButton onRegenerate={onRegenerate} /></div>
  return (
    <div className="mt-1 flex items-center gap-1">
      <button type="button" onClick={() => copy(text)} className="btn btn-ghost btn-sm">
        {copiedKey === null ? <Copy size={12} aria-hidden /> : <Check size={12} aria-hidden />}
        {copiedKey === null ? t('message.copy') : t('message.copied')}
      </button>
      {onRegenerate !== undefined && <RegenerateButton onRegenerate={onRegenerate} />}
      {projectId === undefined ? null : (
        <SaveAsDocument state={state} folded={onRegenerate !== undefined} onSave={() => { void save(text) }} />
      )}
    </div>
  )
}
