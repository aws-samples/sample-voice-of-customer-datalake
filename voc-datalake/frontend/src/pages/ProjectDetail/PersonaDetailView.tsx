/**
 * PersonaDetailView - Displays full persona details with all sections
 */
import clsx from 'clsx'
import {
  Pencil, Trash2, Loader2, NotebookPen, RefreshCw,
} from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import ConfirmModal from '../../components/ConfirmModal/ConfirmModal'
import PersonaExportMenu from '../../components/PersonaExportMenu/PersonaExportMenu'
import PersonaAvatar from './PersonaAvatar'
import { getConfidenceClass } from './personaHelpers'
import PersonaSection from './PersonaSection'
import {
  IdentitySection,
  GoalsSection,
  PainPointsSection,
  BehaviorsSection,
  ContextSection,
  QuotesSection,
  ScenarioSection,
} from './PersonaSections'
import ErasedEvidenceNote from './ErasedEvidenceNote'
import PersonaEvidenceFreshness from './PersonaEvidenceFreshness'
import FeedbackCorpus from './FeedbackCorpus'
import { featureRequestIdsOf } from './featureRequestCitations'
import ResearchNotes from './ResearchNotes'
import { useRegenerateAvatar } from './useRegenerateAvatar'
import CopiedFromLine from './CopiedFromLine'
import NoEvidenceNote from './NoEvidenceNote'
import { PromotePersonaButton, PromoteStatus } from './PromotePersonaButton'
import { usePromotePersona } from './usePromotePersona'
import { useIsAdmin } from '../../store/authStore'
import { isVoiceAvailable } from '../../runtimeConfig'
import VoiceTalkButton from './voice/VoiceTalkButton'
import type { PersonaScope } from './personaScope'
import { PersonaProtectStatus, PersonaProtectToggle } from './PersonaProtectToggle'
import MicroFeedback from '../../components/MicroFeedback/MicroFeedback'
import { Tooltip } from '../../components/Tooltip/Tooltip'
import { TruncatedText } from '../../components/Tooltip/TruncatedText'
import type { PersonaProtection } from './usePersonaProtection'
import type { NoteItem } from './types'
import type { ProjectPersona } from '../../api/projectTypes'

interface PersonaDetailViewProps {
  /** A project's persona, or one in the company library (Knowledge → Company → Personas). */
  readonly scope: PersonaScope
  readonly persona: ProjectPersona
  /** False for a viewer: no Edit / Delete, and the research notes are read-only. Export stays — it is a read. */
  readonly canEdit: boolean
  readonly onEdit: () => void
  readonly onDelete: () => void
  readonly onSaveNotes: (notes: NoteItem[]) => void
  readonly isDeleting: boolean
  readonly isSavingNotes: boolean
  /** The tab's protect toggle (#429); absent = no toggle and no badge. */
  readonly protection?: PersonaProtection
}

/** The header's left side: avatar, name, tagline, confidence, protection, corpus, evidence freshness and copy origin. */
function PersonaHeaderIdentity({ persona, shown, protection, scope, canEdit }: {
  readonly persona: ProjectPersona
  /** The persona with a just-regenerated avatar URL, when there is one. */
  readonly shown: ProjectPersona
  readonly protection?: PersonaProtection
  readonly scope: PersonaScope
  readonly canEdit: boolean
}) {
  const { t } = useTranslation('projectDetail')
  return (
    <div className="flex items-center gap-3 sm:gap-4">
      <PersonaAvatar persona={shown} size="lg" />
      <div className="min-w-0">
        <TruncatedText as="h2" className="text-lg sm:text-xl font-bold tracking-tight text-text-strong truncate" text={persona.name} />
        <p className="text-text text-sm line-clamp-2">{persona.tagline}</p>
        {persona.confidence == null ? null : <span className={clsx('badge mt-1.5', getConfidenceClass(persona.confidence))}>
          {t('personas.confidence', { level: persona.confidence })}
          {persona.feedback_count == null ? '' : <> · <span className="font-mono">{t('personas.reviews', { count: persona.feedback_count })}</span></>}
        </span>}
        {protection ? (
          <PersonaProtectStatus personaId={persona.persona_id} isProtected={persona.protected === true} protection={protection} />
        ) : null}
        <FeedbackCorpus feedbackIds={persona.input_feedback_ids} citedIds={persona.evidence_feedback_ids}
          featureRequestIds={featureRequestIdsOf(persona)} className="mt-1.5" />
        {scope.kind === 'project' ? (
          <PersonaEvidenceFreshness projectId={scope.projectId} personaId={persona.persona_id} canEdit={canEdit} />
        ) : null}
        <ErasedEvidenceNote erasedEvidence={persona.erased_evidence} className="mt-1" />
        <CopiedFromLine copiedFrom={persona.copied_from} />
        <NoEvidenceNote persona={persona} className="mt-1" />
      </div>
    </div>
  )
}

export default function PersonaDetailView({
  scope,
  persona,
  protection,
  canEdit,
  onEdit,
  onDelete,
  onSaveNotes,
  isDeleting,
  isSavingNotes,
}: PersonaDetailViewProps) {
  const { t } = useTranslation('projectDetail')
  const avatar = useRegenerateAvatar(scope, persona.persona_id)
  // Promote to company: an admin who can edit this PROJECT (never offered inside the library).
  const canPromote = useIsAdmin() && canEdit && scope.kind === 'project'
  const promote = usePromotePersona({ projectId: scope.kind === 'project' ? scope.projectId : null, personaId: persona.persona_id })
  const shown = avatar.avatarUrl === undefined ? persona : { ...persona, avatar_url: avatar.avatarUrl }
  return (
    <div className="h-full overflow-y-auto">
      {/* Header with Avatar */}
      <div className="p-4 sm:p-6 border-b border-border bg-bg-accent">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
          <PersonaHeaderIdentity persona={persona} shown={shown} protection={protection} scope={scope} canEdit={canEdit} />
          <div className="flex items-center gap-1 self-end sm:self-start">
            <PersonaExportMenu persona={persona} />
            <PersonaVoiceTalk scope={scope} persona={persona} canEdit={canEdit} />
            {canEdit ? (
              <>
                {canPromote ? <PromotePersonaButton promote={promote} /> : null}
                {protection ? (
                  <PersonaProtectToggle personaId={persona.persona_id} isProtected={persona.protected === true} protection={protection} />
                ) : null}
                <RegenerateAvatarButton avatar={avatar} />
                <Tooltip kind="label" content={t('personas.editPersona')}>
                  <button
                    type="button"
                    onClick={onEdit}
                    className="icon-btn p-2"
                    aria-label={t('personas.editPersona')}
                  >
                    <Pencil size={16} aria-hidden />
                  </button>
                </Tooltip>
                <Tooltip kind="label" content={t('personas.deletePersona')}>
                  <button
                    type="button"
                    onClick={onDelete}
                    disabled={isDeleting}
                    className="icon-btn p-2 hover:text-danger"
                    aria-label={t('personas.deletePersona')}
                  >
                    {isDeleting ? <Loader2 size={16} className="animate-spin" aria-hidden /> : <Trash2 size={16} aria-hidden />}
                  </button>
                </Tooltip>
              </>
            ) : null}
          </div>
        </div>
        <AvatarRegenerationStatus isPending={avatar.isPending} failed={avatar.failed}
          notMade={persona.avatar_failed === true && !shown.avatar_url}
          retry={canEdit ? <RegenerateAvatarButton avatar={avatar} label={t('personas.avatarNotMadeRetry')} /> : null} />
        {canPromote ? <PromoteStatus promote={promote} /> : null}
        <GeneratedPersonaFeedback persona={persona} scope={scope} />
      </div>

      <div className="p-4 sm:p-6 space-y-4 sm:space-y-6">
        <IdentitySection persona={persona} />
        <GoalsSection persona={persona} />
        <PainPointsSection persona={persona} />
        <BehaviorsSection persona={persona} />
        <ContextSection persona={persona} />
        <QuotesSection persona={persona} />
        <ScenarioSection persona={persona} />

        <PersonaSection title={t('personas.researchNotes')} icon={NotebookPen} color="muted">
          <ResearchNotes
            key={persona.persona_id}
            persona={persona}
            canEdit={canEdit}
            onSave={onSaveNotes}
            isSaving={isSavingNotes}
          />
        </PersonaSection>
      </div>
    </div>
  )
}

/** Talk by voice (7.69.00): a project's persona, for an editor, on a deployment with `features.voice`; never in the library. */
function PersonaVoiceTalk({ scope, persona, canEdit }: Readonly<{ scope: PersonaScope; persona: ProjectPersona; canEdit: boolean }>) {
  if (!canEdit || scope.kind !== 'project' || !isVoiceAvailable()) return null
  return <VoiceTalkButton projectId={scope.projectId} personaId={persona.persona_id} name={persona.name} />
}

/** In-app micro-feedback (7.66.00) on a persona the project generated: never one imported or copied, nor in the library. */
function GeneratedPersonaFeedback({ persona, scope }: Readonly<{ persona: ProjectPersona; scope: PersonaScope }>) {
  if (scope.kind !== 'project' || persona.imported_from !== undefined || persona.copied_from !== undefined) return null
  return <MicroFeedback action="personas" instance={persona.persona_id} className="mt-3" />
}

/** A new avatar is an AI image generation, so it is asked first — never one click. With a `label`, a text button (the
 *  "couldn't be made" note's Regenerate), else the header's icon. */
function RegenerateAvatarButton({ avatar, label }: Readonly<{
  avatar: Pick<ReturnType<typeof useRegenerateAvatar>, 'regenerate' | 'isPending'>
  label?: string
}>) {
  const { t } = useTranslation('projectDetail')
  const [confirming, setConfirming] = useState(false)
  return (
    <>
      {label === undefined ? (
        <Tooltip kind="label" content={t('personas.regenerateAvatar')}>
          <button
            type="button"
            onClick={() => setConfirming(true)}
            disabled={avatar.isPending}
            className="icon-btn p-2"
            aria-label={t('personas.regenerateAvatar')}
          >
            {avatar.isPending ? <Loader2 size={16} className="animate-spin" aria-hidden /> : <RefreshCw size={16} aria-hidden />}
          </button>
        </Tooltip>
      ) : (
        <button type="button" onClick={() => setConfirming(true)} disabled={avatar.isPending}
          className="link ml-1 font-medium">
          {label}
        </button>
      )}
      <ConfirmModal
        isOpen={confirming}
        variant="info"
        title={t('personas.regenerateAvatarConfirmTitle')}
        message={t('personas.regenerateAvatarConfirmMessage')}
        confirmLabel={t('personas.regenerateAvatar')}
        onConfirm={() => { setConfirming(false); avatar.regenerate() }}
        onCancel={() => setConfirming(false)}
      />
    </>
  )
}

/** Progress while the image model runs (~5 s), and the failure, announced politely; and an avatar its generation could
 *  not make (`notMade`, 7.627.00), said with its Regenerate (`retry`, an editor's). */
function AvatarRegenerationStatus({ isPending, failed, notMade = false, retry = null }: Readonly<{
  isPending: boolean
  failed: boolean
  notMade?: boolean
  retry?: ReactNode
}>) {
  const { t } = useTranslation('projectDetail')
  if (isPending) {
    return <p role="status" className="mt-3 text-[12px] text-muted">{t('personas.regeneratingAvatar')}</p>
  }
  if (failed) {
    return <p role="alert" className="mt-3 text-[12px] text-danger">{t('personas.regenerateAvatarFailed')}</p>
  }
  if (notMade) {
    return <p role="status" className="mt-3 text-[12px] text-muted">{t('personas.avatarNotMade')}{retry}</p>
  }
  return null
}
