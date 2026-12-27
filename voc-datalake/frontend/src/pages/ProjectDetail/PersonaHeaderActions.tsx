/**
 * @fileoverview The persona header's actions: Export (every reader), and for an editor one ⋯ menu holding the rest,
 * so the header keeps two controls a row (docs/kiro-design-system.md rule 10): Talk by voice (a project's persona on a
 * deployment with `features.voice`, docs/voice-personas.md), Promote to company (an admin who can edit the project,
 * 5.60), Protect / Stop protecting (a protected persona is kept when the project's personas are replaced, #429),
 * Regenerate avatar (an AI image generation, so asked first), Edit persona and, last, Delete persona. A step on its way
 * stays in the menu with "Saving…" under it and does nothing.
 *
 * @module pages/ProjectDetail/PersonaHeaderActions
 */
import { useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Building2, Lock, LockOpen, Mic, Pencil, RefreshCw, Trash2 } from 'lucide-react'
import type { TFunction } from 'i18next'
import PersonaExportMenu from '../../components/PersonaExportMenu/PersonaExportMenu'
import { RowActionsMenu } from '../../components/RowActionsMenu/RowActionsMenu'
import { isVoiceAvailable } from '../../runtimeConfig'
import RegenerateAvatarConfirm from './RegenerateAvatarConfirm'
import VoiceSessionFlow from './voice/VoiceSessionFlow'
import type { RowMenuAction, RowMenuEntry } from '../../components/RowActionsMenu/rowMenuEntries'
import type { VoiceSubject } from '../../api/voiceSessionsApi'
import type { PersonaScope } from './personaScope'
import type { PersonaProtection } from './usePersonaProtection'
import type { usePromotePersona } from './usePromotePersona'
import type { useRegenerateAvatar } from './useRegenerateAvatar'
import type { ProjectPersona } from '../../api/projectTypes'

interface PersonaHeaderActionsProps {
  readonly scope: PersonaScope
  readonly persona: ProjectPersona
  readonly canEdit: boolean
  /** Promote to company is offered (an admin who can edit this project). */
  readonly canPromote: boolean
  readonly promote: ReturnType<typeof usePromotePersona>
  readonly avatar: Pick<ReturnType<typeof useRegenerateAvatar>, 'regenerate' | 'isPending'>
  readonly protection?: PersonaProtection
  readonly onEdit: () => void
  readonly onDelete: () => void
  readonly isDeleting: boolean
}

/** A step an item starts, as its mutation says whether it is on its way. */
interface ItemStep { readonly isPending: boolean }

/** An item that waits while its `step` is on its way: still listed, "Saving…" under it, doing nothing. */
function waiting(entry: RowMenuAction, step: ItemStep, t: TFunction<'projectDetail'>): RowMenuAction {
  return step.isPending ? { ...entry, reason: t('personas.actionWorking') } : entry
}

/** The editor's items, in the menu's order, those not offered here left out. */
function editorEntries(props: PersonaHeaderActionsProps, open: { talk: () => void; avatar: () => void }, t: TFunction<'projectDetail'>): RowMenuEntry[] {
  const { scope, persona, canPromote, promote, avatar, protection } = props
  const isProtected = persona.protected === true
  const entries: RowMenuEntry[] = []
  if (scope.kind === 'project' && isVoiceAvailable()) {
    entries.push({ kind: 'action', id: 'talk', label: t('voice.talkTo', { name: persona.name }), icon: Mic, onSelect: open.talk })
  }
  if (canPromote) {
    entries.push(waiting({ kind: 'action', id: 'promote', label: t('personas.promote.button'), icon: Building2, onSelect: () => promote.mutate() }, promote, t))
  }
  if (protection !== undefined) {
    entries.push(waiting({
      kind: 'action', id: 'protect', label: isProtected ? t('personas.unprotect') : t('personas.protect'), icon: isProtected ? Lock : LockOpen,
      onSelect: () => protection.setProtected(persona.persona_id, !isProtected),
    }, { isPending: protection.isPendingFor(persona.persona_id) }, t))
  }
  entries.push(
    waiting({ kind: 'action', id: 'avatar', label: t('personas.regenerateAvatar'), icon: RefreshCw, onSelect: open.avatar }, avatar, t),
    { kind: 'action', id: 'edit', label: t('personas.editPersona'), icon: Pencil, onSelect: props.onEdit },
    { kind: 'separator', id: 'delete-group' },
    waiting({ kind: 'action', id: 'delete', label: t('personas.deletePersona'), icon: Trash2, onSelect: props.onDelete, danger: true }, { isPending: props.isDeleting }, t),
  )
  return entries
}

export default function PersonaHeaderActions(props: PersonaHeaderActionsProps) {
  const { scope, persona, canEdit, avatar } = props
  const { t } = useTranslation('projectDetail')
  const [talking, setTalking] = useState(false)
  const [confirmingAvatar, setConfirmingAvatar] = useState(false)
  const subject = useMemo<VoiceSubject>(() => ({ kind: 'persona', personaId: persona.persona_id }), [persona.persona_id])
  return (
    <div className="flex items-center gap-1 self-end sm:self-start">
      <PersonaExportMenu persona={persona} />
      {canEdit ? (
        <RowActionsMenu label={t('common:actions.moreFor', { name: persona.name })} className="p-2"
          entries={editorEntries(props, { talk: () => setTalking(true), avatar: () => setConfirmingAvatar(true) }, t)} />
      ) : null}
      {talking && scope.kind === 'project'
        ? <VoiceSessionFlow projectId={scope.projectId} subject={subject} name={persona.name} onClose={() => setTalking(false)} />
        : null}
      <RegenerateAvatarConfirm isOpen={confirmingAvatar} onClose={() => setConfirmingAvatar(false)} onConfirm={avatar.regenerate} />
    </div>
  )
}
