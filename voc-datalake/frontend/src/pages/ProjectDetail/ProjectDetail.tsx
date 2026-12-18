/**
 * @fileoverview Project detail page with personas, documents and product context.
 * (The former Chat tab is gone: the floating assistant knows the project.)
 * Split into multiple components for maintainability.
 */
import { Loader2 } from 'lucide-react'
import {
  useState, useCallback, useEffect, useRef,
} from 'react'
import { useTranslation } from 'react-i18next'
import {
  useParams, useNavigate,
} from 'react-router-dom'
import { useFocusViewActive } from '../../components/DocumentCanvas/page/focusView'
import ProjectSharingModal from '../../components/ProjectSharingModal/ProjectSharingModal'
import { useGuardedAction } from '../../components/UnsavedChangesGuard/guardRegistry'
import { useConfigStore } from '../../store/configStore'
import JobsBadge from './JobsBadge'
import ProjectHeader from './ProjectHeader'
import {
  ConfirmModalWrapper, CopyPersonasModalWrapper,
} from './ProjectModals'
import ProjectTabs from './ProjectTabs'
import ReadOnlyBanner from './ReadOnlyBanner'
import { canEditProject } from './projectAccess'
import TabContent from './TabContent'
import {
  useSelectionState, useImportModalState, useConfirmModalState, personaListHandlers,
} from './useModalState'
import {
  useProjectData, useProjectMutations, useDocumentMutations,
} from './useProjectData'
import { usePersonaMutations } from './usePersonaMutations'
import PersonaModals from './PersonaModals'
import { projectPersonaScope } from './personaScope'
import { projectJobsKey } from '../../api/projectQueryKeys'
import { useDocumentSelection } from './useDocumentSelection'
import { documentPlace, projectDocumentPath, tabPlace } from './projectPaths'
import { useCanonicalProjectPath, useProjectPlace } from './useProjectPlace'
import { useBlankDocument } from './useBlankDocument'
import { useProjectWizardState } from './useProjectWizardState'
import WizardSection from './WizardSection'
import { startedSoFar } from './docStarts'
import type { Tab } from './types'
import type { ProjectDocument } from '../../api/types'
import type { Project } from '../../api/projectTypes'
import type { ComponentProps } from 'react'
import { isVoiceAvailable } from '../../runtimeConfig'
import DeploymentDataNotice from '../../workspace/DeploymentDataNotice'

/** The project's header (with its jobs badge) and, for a viewer, the read-only banner. */
function ProjectHeading({ project, canEdit, jobs, onShare, onDismissJob, onBack }: Readonly<{
  project: Project; canEdit: boolean; jobs: ComponentProps<typeof JobsBadge>['jobs']
  onShare: () => void; onDismissJob: (jobId: string) => void; onBack: () => void
}>) {
  return (
    <>
      <ProjectHeader
        name={project.name}
        description={project.description}
        visibility={project.visibility}
        onShare={onShare}
        projectId={project.project_id}
        // Background jobs: one header badge on every tab, opening the jobs panel. Dismissing a
        // job is a DELETE the gate refuses for viewers, so they get no handler and no button.
        status={<JobsBadge jobs={jobs} onDismiss={canEdit ? onDismissJob : undefined} />}
        onBack={onBack}
      />
      {canEdit ? null : <ReadOnlyBanner />}
    </>
  )
}

export default function ProjectDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { config } = useConfigStore()

  // The tab, and on Documents the open document, are the path (`/projects/<id>/documents/<docId>`, projectPaths.ts):
  // the assistant's page context names them, and Back and Forward walk them. An old `?tab=` / `?doc=` link is
  // replaced by its path.
  useCanonicalProjectPath()
  const projectPlace = useProjectPlace()
  const { place, go } = projectPlace
  const activeTab = place.tab
  // The document last open on Documents: the tab opens on it again.
  const lastDocument = useRef<string | null>(null)
  useEffect(() => {
    if (place.documentId !== null) lastDocument.current = place.documentId
  }, [place.documentId])
  const setActiveTab = useCallback((tab: Tab) => {
    if (tab === activeTab) return
    const reopen = tab === 'documents' ? lastDocument.current : null
    go(reopen === null ? tabPlace(tab) : documentPlace(reopen))
  }, [activeTab, go])
  // When a long-running action last reported that it started a job. Keeps the
  // jobs poll alive while the new row becomes readable — see
  // JOB_START_POLL_WINDOW_MS in useProjectData.
  const [jobStartedAt, setJobStartedAt] = useState<number | null>(null)
  const [showSharing, setShowSharing] = useState(false)
  const [showCopyPersonas, setShowCopyPersonas] = useState(false)
  const { t } = useTranslation('projectDetail')

  // Custom hooks for state management
  const wizard = useProjectWizardState()
  const selection = useSelectionState()
  const importModal = useImportModalState()
  const confirm = useConfirmModalState()

  // Data fetching
  const {
    data, isLoading, jobsData, productContext, productDocs, designSystem, queryClient,
  } = useProjectData({
    id,
    apiEndpoint: config.apiEndpoint,
    jobStartedAt,
  })

  // The Documents tab's selection, deep-linkable as `/projects/<id>/documents/<docId>`.
  const loadedDocuments = data?.documents
  const docSelection = useDocumentSelection(loadedDocuments, projectPlace)
  // Selecting another document, or another tab, while the open one has unsaved changes asks
  // first (its canvas registers the guard: DocumentCanvas/actions/useCanvasDocument). A route
  // change and closing the window are caught by that guard itself.
  const guarded = useGuardedAction()
  const focusView = useFocusViewActive()
  const { setSelectedDoc } = docSelection
  // A blank document from a section's New (no modal): created at once, or named first (a PRD / PR/FAQ).
  const blank = useBlankDocument({ projectId: id, documents: loadedDocuments, guarded, setSelectedDoc })
  const { pending: blankPending, cancelPending } = blank
  const selectDoc = useCallback((doc: ProjectDocument) => guarded(() => {
    // Another document chosen while a blank PRD / PR/FAQ is being named: that draft goes (nothing was filed).
    if (blankPending !== null) cancelPending()
    setSelectedDoc(doc)
  }), [blankPending, cancelPending, guarded, setSelectedDoc])
  const changeTab = useCallback((tab: Tab) => guarded(() => setActiveTab(tab)), [guarded, setActiveTab])

  // Mutations
  const {
    personaMut, docMut, resMut, mergeMut, dismissJobMut, resetStarts,
  } = useProjectMutations({
    id,
    contextConfig: wizard.contextConfig,
    personaConfig: wizard.personaConfig,
    researchConfig: wizard.researchConfig,
    docConfig: wizard.docConfig,
    mergeConfig: wizard.mergeConfig,
    documents: data?.documents,
    onSuccess: wizard.resetWizard,
    onError: () => wizard.setGenerating(null),
  })

  const personaMutations = usePersonaMutations({
    scope: projectPersonaScope(id),
    selectedPersona: selection.selectedPersona,
    editingPersona: selection.editingPersona,
    setEditingPersona: selection.setEditingPersona,
    setSelectedPersona: selection.setSelectedPersona,
  })
  const { updatePersonaMut, deletePersonaMut, saveNotes } = personaMutations

  const {
    deleteDocMut,
  } = useDocumentMutations({
    id,
    selectedDoc: docSelection.selectedDoc,
    setSelectedDoc,
  })

  // Handlers
  /**
   * Long-running actions (prototype build, prototype revision, product report)
   * hand their wait to the Background Jobs panel instead of polling in local
   * state. Invalidating is what makes the panel *see* the new job: its
   * refetchInterval is 0 whenever nothing is already in flight (see
   * useProjectData), so without this the panel would never start polling and a
   * build started from an idle project would stay invisible.
   *
   * The timestamp matters as much as the invalidation. The invalidation buys one
   * refetch, and the job row is read without ConsistentRead, so that one refetch
   * can come back empty and leave the panel blind again. Recording the start
   * keeps the poll alive until the row appears.
   *
   * The wizard mutations invalidate for themselves in useProjectMutations, and
   * are unaffected: their jobs are created on the same synchronous path.
   */
  const handleJobStarted = useCallback(() => {
    setJobStartedAt(Date.now())
    void queryClient.invalidateQueries({ queryKey: projectJobsKey(id) })
  }, [queryClient, id])

  const handleConfirmDelete = useCallback(() => {
    const {
      type, id: itemId,
    } = confirm.confirmModal
    if (type === 'persona' && itemId != null && itemId !== '') deletePersonaMut.mutate(itemId)
    else if (type === 'document' && itemId != null && itemId !== '') deleteDocMut.mutate(itemId)
    confirm.closeConfirm()
  }, [confirm, deletePersonaMut, deleteDocMut])

  // Loading state
  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="animate-spin text-accent" size={32} />
      </div>
    )
  }

  // Not found state
  if (data?.project == null) {
    return (
      <div className="text-center py-12">
        <p className="text-muted">{t('notFound.message')}</p>
        <button
          onClick={() => {
            void navigate('/projects')
          }}
          className="mt-4 link"
        >
          {t('notFound.backToProjects')}
        </button>
      </div>
    )
  }

  const {
    project, personas, documents, methodology,
  } = data
  const jobs = jobsData?.jobs ?? []
  // Viewers see the banner and none of the controls that would only 403.
  const canEdit = canEditProject(project)

  return (
    // A document page in focus view has the window: the project's header, banner and tabs step aside (in place, so
    // the tab's content never remounts).
    <div className={focusView ? undefined : 'space-y-6'}>
      {focusView ? null : (
        <>
          <ProjectHeading project={project} canEdit={canEdit} jobs={jobs} onShare={() => setShowSharing(true)}
            onDismissJob={(jobId) => dismissJobMut.mutate(jobId)} onBack={() => { void navigate('/projects') }} />
          <DeploymentDataNotice projects />
        </>
      )}
      <ProjectSharingModal
        isOpen={showSharing}
        onClose={() => setShowSharing(false)}
        projectId={project.project_id}
        projectName={project.name}
        onLeft={() => {
          void navigate('/projects')
        }}
      />
      {focusView ? null : (
        <ProjectTabs
          activeTab={activeTab}
          personasCount={personas.length}
          documentsCount={documents.length}
          onTabChange={changeTab}
        />
      )}

      <WizardSection
        activeWizard={wizard.activeWizard}
        projectId={project.project_id}
        personas={personas}
        documents={documents}
        contextConfig={wizard.contextConfig}
        personaConfig={wizard.personaConfig}
        researchConfig={wizard.researchConfig}
        docConfig={wizard.docConfig}
        mergeConfig={wizard.mergeConfig}
        generating={wizard.generating}
        personaStartError={personaMut.error}
        researchStartError={resMut.error}
        docStartError={docMut.error}
        mergeStartError={mergeMut.error}
        onContextChange={wizard.setContextConfig}
        onPersonaConfigChange={wizard.setPersonaConfig}
        onResearchConfigChange={wizard.setResearchConfig}
        onDocConfigChange={wizard.setDocConfig}
        onMergeConfigChange={wizard.setMergeConfig}
        onClose={() => {
          // A refusal belongs to the attempt it answered, not to the next opening.
          resetStarts(); wizard.resetWizard()
        }}
        onSubmitPersona={() => {
          wizard.setGenerating('personas'); personaMut.mutate()
        }}
        onSubmitResearch={() => {
          wizard.setGenerating('research'); resMut.mutate()
        }}
        onSubmitDoc={() => {
          // A retry asks only for the types the last attempt did not start (docStarts.ts).
          wizard.setGenerating('doc'); docMut.mutate(startedSoFar(docMut.error))
        }}
        onSubmitMerge={() => {
          wizard.setGenerating('merge'); mergeMut.mutate()
        }}
        onOpenDocument={(documentId) => void navigate(projectDocumentPath(project.project_id, documentId))}
      />

      <TabContent
        activeTab={activeTab}
        project={project}
        canEdit={canEdit}
        personas={personas}
        documents={documents}
        methodology={methodology}
        productContext={productContext}
        productDocs={productDocs}
        designSystem={designSystem}
        selectedPersona={selection.selectedPersona}
        selectedDoc={docSelection.selectedDoc}
        isDeleting={deletePersonaMut.isPending || deleteDocMut.isPending}
        isSavingNotes={updatePersonaMut.isPending}
        onGeneratePersonas={() => wizard.setActiveWizard('persona')}
        onGenerateDoc={() => wizard.setActiveWizard('doc')}
        onRunResearch={() => wizard.openResearchWizard(personas.map((p) => p.persona_id))}
        onRemixDocuments={wizard.openMergeWizard}
        onOpenProductTool={() => setActiveTab('product')}
        onOpenValidation={() => setActiveTab('validation')}
        {...personaListHandlers(selection, confirm)}
        onSaveNotes={saveNotes}
        onImportPersona={() => importModal.setShowImportModal(true)}
        onCopyPersonas={() => setShowCopyPersonas(true)}
        onSelectDoc={selectDoc}
        onDeleteDoc={() => docSelection.selectedDoc && confirm.openDocumentConfirm(docSelection.selectedDoc.document_id)}
        onDeleteDocument={(doc) => confirm.openDocumentConfirm(doc.document_id)}
        blank={blank}
        onWriteDocument={wizard.openDocWizard}
        onJobStarted={handleJobStarted}
      />

      <PersonaModals selection={selection} importModal={importModal} mutations={personaMutations} showVoice={isVoiceAvailable()} />

      <CopyPersonasModalWrapper
        showModal={showCopyPersonas}
        projectId={project.project_id}
        onClose={() => setShowCopyPersonas(false)}
        // Show the first copy, so the result of the copy is on screen.
        onCopied={(copies) => selection.setSelectedPersona(copies.at(0) ?? null)}
      />

      <ConfirmModalWrapper
        type={confirm.confirmModal.type}
        onConfirm={handleConfirmDelete}
        onCancel={confirm.closeConfirm}
      />
    </div>
  )
}
