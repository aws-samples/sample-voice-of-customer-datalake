/**
 * @fileoverview The workflow editor's toolbar and banners (split from WorkflowEditor.tsx in 7.52.00 C2): the status
 * line, the title, the actions (Save and one More menu, design system rule 10); (7.52.00) the SHARED-FLOW banner, "Used by" the automations other than this
 * page's that run the flow, whose save changes each of them from its next run, and its confirmation; what the
 * palette is built from (the Registry, the gates, the library and who calls this flow); and whether the screen is
 * wide enough to dock the inspector (from `lg`; below it the inspector is a side sheet).
 *
 * @module components/WorkflowEditor/EditorParts
 */
import { AlertTriangle, CheckCircle2, ChevronDown, Copy, Download, Eraser, History, Loader2, RotateCcw, Save, Upload, Users } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import type { TFunction } from 'i18next'
import ConfirmModal from '../ConfirmModal/ConfirmModal'
import { RowActionsMenu } from '../RowActionsMenu/RowActionsMenu'
import type { RowMenuEntry } from '../RowActionsMenu/rowMenuEntries'
import Notice from '../Notice/Notice'
import { TruncatedText } from '../Tooltip/TruncatedText'
import { isEngineeringFlow } from '../../api/workflowsApi'
import { savesAsNew, useNames } from './editorHooks'
import type { UsingAutomation, WorkflowDefinition } from '../../api/workflowsApi'
import type { SaveOutcome } from './useWorkflowEditor'

export type EditorOutcome = SaveOutcome | 'import_failed' | null

function validKey(dirty: boolean, outcome: EditorOutcome): string {
  if (dirty) return 'editor.validUnsaved'
  return outcome === 'saved' ? 'editor.outcome.saved' : 'editor.valid'
}

export function StatusLine({ outcome, dirty, issueCount, notice }: Readonly<{
  outcome: EditorOutcome; dirty: boolean; issueCount: number; notice?: string
}>) {
  const { t } = useTranslation('agents')
  if (outcome === 'failed' || outcome === 'import_failed' || outcome === 'invalid') {
    return <span role="status" className="text-[12px] text-danger">{t(`editor.outcome.${outcome}`)}</span>
  }
  if (issueCount > 0) {
    return (
      <span role="status" className="inline-flex items-center gap-1 text-[12px] text-danger">
        <AlertTriangle size={13} aria-hidden="true" /> {t('editor.issueCount', { count: issueCount })}
      </span>
    )
  }
  return (
    <span role="status" className="inline-flex items-center gap-1 text-[12px] text-muted">
      <CheckCircle2 size={13} className="text-ok" aria-hidden="true" />
      {notice !== undefined && !dirty && outcome === null ? notice : t(validKey(dirty, outcome))}
    </span>
  )
}

/** The toolbar's title: the host's (the agent page's workflow picker) or the workflow's name, then its badges. */
export function EditorTitle({ name, builtin, dirty }: Readonly<{ name: string; builtin: boolean; dirty: boolean }>) {
  const { t } = useTranslation('agents')
  return (
    <div className="mr-auto min-w-0">
      <TruncatedText as="p" className="truncate text-sm font-semibold text-text-strong" text={name} />
      {(builtin || dirty) && (
        <p className="flex gap-2 text-[12px] text-muted">
          {builtin && <span className="badge badge-info">{t('editor.builtin')}</span>}
          {dirty && <span className="badge badge-warn">{t('editor.unsaved')}</span>}
        </p>
      )}
    </div>
  )
}

/** What the toolbar's actions do; `onHistory` absent for an unsaved copy (it has no saved revisions). */
interface EditorActionHandlers {
  readonly onSave: () => void
  readonly onSaveAs: () => void
  readonly onImport: () => void
  readonly onReset: () => void
  readonly onClear: () => void
  readonly onExport: () => void
  readonly onHistory?: () => void
}

/** The More menu's items: the edits (an editor's), then Export and History (everyone's). */
function moreEntries(draft: WorkflowDefinition, canEdit: boolean, unsaved: boolean, on: EditorActionHandlers,
  t: TFunction<'agents'>): RowMenuEntry[] {
  // Save as needs a stored workflow; Reset loads the built-in template, an agents workflow: never offered on an
  // engineering flow (it keeps its kind), nor on an unsaved copy.
  const canSaveAs = !unsaved && savesAsNew(draft)
  const canReset = !unsaved && !isEngineeringFlow(draft)
  const empty = draft.nodes.length === 0
  const edits: RowMenuEntry[] = canEdit ? [
    ...(canSaveAs ? [{ kind: 'action' as const, id: 'save-as', label: t('editor.saveAs'), icon: Copy, onSelect: on.onSaveAs }] : []),
    { kind: 'action', id: 'import', label: t('editor.import'), icon: Upload, onSelect: on.onImport },
    ...(canReset ? [{ kind: 'action' as const, id: 'reset', label: t('editor.reset'), icon: RotateCcw, onSelect: on.onReset }] : []),
    { kind: 'action', id: 'clear', label: t('editor.clear'), icon: Eraser, onSelect: on.onClear, ...(empty ? { reason: t('editor.emptyCanvas') } : {}) },
    { kind: 'separator', id: 'edits' },
  ] : []
  return [
    ...edits,
    { kind: 'action', id: 'export', label: t('editor.export'), icon: Download, onSelect: on.onExport },
    ...(on.onHistory === undefined ? [] : [{ kind: 'action' as const, id: 'history', label: t('editor.history.open'), icon: History, onSelect: on.onHistory }]),
  ]
}

/**
 * The toolbar's actions: Save (an editor's) and one More menu holding Save as, Import, Reset, Clear, Export and
 * History, so the toolbar holds two buttons (docs/kiro-design-system.md rule 10). An unsaved copy: no Save as, Reset or
 * History; an engineering flow: no Reset; a viewer: Export and History only.
 */
export function EditorActions({ draft, canEdit, unsaved, canSave, saving, on }: Readonly<{
  draft: WorkflowDefinition; canEdit: boolean; unsaved: boolean; canSave: boolean; saving: boolean; on: EditorActionHandlers
}>) {
  const { t } = useTranslation('agents')
  return (
    <>
      {canEdit && (
        <button type="button" className="btn btn-primary btn-sm" disabled={!canSave} onClick={on.onSave}>
          {saving ? <Loader2 size={14} className="animate-spin" aria-hidden="true" /> : <Save size={14} aria-hidden="true" />}
          {t('editor.save')}
        </button>
      )}
      <RowActionsMenu label={t('editor.moreActions')} className="btn btn-secondary btn-sm"
        face={<>{t('common:actions.moreFace')}<ChevronDown size={14} aria-hidden="true" /></>}
        entries={moreEntries(draft, canEdit, unsaved, on, t)} />
    </>
  )
}

/** The shared-flow banner: the other automations that run this flow, and what a save does to them. */
export function SharedFlowBanner({ automations }: Readonly<{ automations: readonly UsingAutomation[] }>) {
  const { t } = useTranslation('agents')
  const names = useNames(automations)
  if (automations.length === 0) return null
  return <Notice variant="banner" tone="warn" icon={Users} role="note" text={t('canvas.shared.banner', { count: automations.length, names })} />
}

/** "Save a shared flow?": confirming saves it with `confirm_shared` (for every automation that runs it). */
export function SharedFlowConfirm({ automations, open, onConfirm, onCancel }: Readonly<{
  automations: readonly UsingAutomation[]; open: boolean; onConfirm: () => void; onCancel: () => void
}>) {
  const { t } = useTranslation('agents')
  const names = useNames(automations)
  return (
    <ConfirmModal isOpen={open} title={t('canvas.shared.confirmTitle')} message={t('canvas.shared.confirmMessage', { names })}
      confirmLabel={t('canvas.shared.confirmAction')} cancelLabel={t('common.cancel')} variant="warning"
      onConfirm={onConfirm} onCancel={onCancel} />
  )
}

