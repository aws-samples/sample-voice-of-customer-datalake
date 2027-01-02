/**
 * useProjectData - Custom hook for project data fetching and mutations
 */
import {
  useQuery, useMutation, useQueryClient,
} from '@tanstack/react-query'
import { useEffect } from 'react'
import { useTranslation } from 'react-i18next'
import { designSystemApi, designSystemKey } from '../../api/designSystemApi'
import { projectsApi } from '../../api/projectsApi'
import { projectJobsKey, projectKey } from '../../api/projectQueryKeys'
import { usePrototypeLinkRefresh } from '../../components/usePrototypeLinkRefresh'
import { realtimePollInterval, useRealtimeJobRefresh } from '../../realtime/jobRefresh'
import { DocStartError, startDocuments } from './docStarts'
import { generatedDocTitle, type SeriesDocument } from './generatedDocTitle'
import { hasRecentlyCompletedJob } from './jobCompletion'
import type {
  PersonaToolConfig, ResearchToolConfig, DocToolConfig, MergeToolConfig,
} from './types'
import type {
  DocType, ProjectDocument,
} from '../../api/types'
import type {
  ProjectJob,
} from '../../api/projectTypes'
import type { ContextConfig } from '../../components/DataSourceWizard/types'
import { documentBoardIds, featureRequestEvidenceFields } from '../../components/DataSourceWizard/featureRequestEvidence'

/**
 * Query key for a project's product context.
 *
 * Exported for the same reason as the jobs key: more than one place needs it —
 * this page (the Overview card), the Product tab (the form) and the assistant's
 * `update_product_context` approval, which refreshes it so the form shows what
 * the assistant just filled in.
 */
export const productContextKey = (id: string | undefined) => ['product-context', id] as const

/**
 * Query key for a project's product sources (`GET …/product-docs`).
 *
 * Shared by this page (the prototype card's visual picker) and the Product tab's
 * Sources card (useProductSources.ts), which uploads, deletes and polls them: a
 * screenshot added there shows in the picker without a reload.
 */
export const productDocsKey = (id: string | undefined) => ['product-docs', id] as const

/**
 * How long to keep polling the jobs list after an action reports that it started
 * a job.
 *
 * A single invalidation is not enough: `api_list_jobs` queries DynamoDB without
 * `ConsistentRead`, and the handler returns `job_id` as soon as it has written
 * the row and invoked the worker — so the one refetch an invalidation triggers
 * can legitimately come back empty. If it does, `refetchInterval` drops to 0 and
 * the panel is blind again, which is the exact defect this file's polling exists
 * to prevent. Polling for a short window instead means the panel does not have
 * to win that race on the first try.
 */
export const JOB_START_POLL_WINDOW_MS = 30_000

const JOB_POLL_INTERVAL_MS = 3000

/**
 * How long a fetched product context counts as fresh.
 *
 * Generous because both writers keep this cache current: the Product tab pushes
 * each saved field into it, and the assistant's approval card refreshes it. Five
 * minutes bounds the staleness if the record is ever changed elsewhere (the
 * assistant's `create_project` can seed five of its fields) without paying a
 * request every time the window regains focus.
 */
const PRODUCT_CONTEXT_STALE_MS = 5 * 60_000

/**
 * The one product-context query, shared by this page and the Product tab, so both
 * read the same cache entry. `retry: false`: a failure reads as "unknown" (the
 * Overview card shows no state, the form starts blank) and a retry storm buys nothing.
 */
export function productContextQuery(id: string | undefined) {
  return {
    queryKey: productContextKey(id),
    queryFn: () => projectsApi.getProductContext(id ?? ''),
    staleTime: PRODUCT_CONTEXT_STALE_MS,
    retry: false,
  } as const
}

/**
 * How long until the jobs list should be read again: the poll cadence while
 * there is work to watch, 0 to stop.
 *
 * Pure and exported so the window above can be pinned without driving a
 * component through 30 seconds of timers — the interesting cases are all about
 * *when* polling stops, and that decision is entirely here.
 */
export function jobsPollInterval(
  jobs: ReadonlyArray<Pick<ProjectJob, 'status'>>,
  jobStartedAt: number | null,
  now: number,
  runningEveryMs = JOB_POLL_INTERVAL_MS,
): number {
  if (jobs.some((job) => job.status === 'running' || job.status === 'pending')) {
    return runningEveryMs
  }
  const withinStartWindow = jobStartedAt != null && now - jobStartedAt < JOB_START_POLL_WINDOW_MS
  return withinStartWindow ? JOB_POLL_INTERVAL_MS : 0
}

/**
 * {@link jobsPollInterval} now, as the jobs queries use it: while push is live a running job's end arrives as a
 * notice (useRealtimeJobRefresh), so its poll slows to the fallback (docs/realtime.md).
 */
export function liveJobsPollInterval(
  jobs: ReadonlyArray<Pick<ProjectJob, 'status'>>,
  jobStartedAt: number | null,
): number {
  return jobsPollInterval(jobs, jobStartedAt, Date.now(), realtimePollInterval(JOB_POLL_INTERVAL_MS))
}

interface UseProjectDataProps {
  id: string | undefined
  apiEndpoint: string
  /**
   * `Date.now()` of the last long-running action kicked off from this page, or
   * null if none. Only used to keep the jobs poll alive across the window above.
   */
  jobStartedAt?: number | null
}

export function useProjectData({
  id, apiEndpoint, jobStartedAt = null,
}: UseProjectDataProps) {
  const queryClient = useQueryClient()
  const isEnabled = apiEndpoint !== '' && id != null && id !== ''

  // `projectKey` is shared rather than spelled here because the header reads this
  // same entry — see api/projectQueryKeys.ts.
  const {
    data, isLoading,
  } = useQuery({
    queryKey: projectKey(id),
    queryFn: () => projectsApi.getProject(id ?? ''),
    enabled: isEnabled,
  })

  const { data: jobsData } = useQuery({
    queryKey: projectJobsKey(id),
    queryFn: () => projectsApi.getJobs(id ?? ''),
    enabled: isEnabled,
    // Re-evaluated after every fetch, so the start window closes itself without
    // needing a re-render. 0 means no refetch (same as false).
    refetchInterval: (query) => liveJobsPollInterval(query.state.data?.jobs ?? [], jobStartedAt),
  })
  // A project job's end (shared/job_notices.py) re-reads the jobs and the project at once (docs/realtime.md).
  useRealtimeJobRefresh({ projectId: id }, [projectJobsKey(id), projectKey(id)], isEnabled)

  /**
   * The product context, fetched here rather than only in the Product tab so the
   * Overview card can report how complete the description is.
   *
   * This is the one Overview card whose state is not derivable from data the page
   * already loads, and it is card #1 in the numbered sequence — a first step that
   * cannot say whether it is done would undercut the numbering. The cost is one
   * small extra request per project open.
   *
   * Failing is not fatal: `undefined` reaches the card as "unknown", which renders
   * no state rather than a wrong one.
   *
   * `staleTime` is what keeps the cost honest. Without it the default refetch on
   * window focus makes "one request per project open" untrue for anyone who tabs
   * away and back. The Product tab reads and writes this same cache entry
   * (`productContextQuery`), so there is nothing a background refetch would discover.
   */
  const { data: productContextData } = useQuery({ ...productContextQuery(id), enabled: isEnabled })

  /**
   * The project's uploaded product docs, for the prototype card's visual picker.
   *
   * Fetched here rather than in the card so the Overview tab stays a pure function
   * of its props, exactly as the product context above is — and so a project with
   * no uploads pays one small request instead of the card holding its own loading
   * state.
   *
   * `retry: false` and nothing else: a failure reaches the card as `undefined`,
   * which offers no visuals — the build then reads none, which is what it did
   * before this feature. No `staleTime`, unlike the context: the Product tab's
   * Sources card reads and polls this same entry, and the default refetch on mount
   * and focus covers a change made elsewhere.
   */
  const { data: productDocsData } = useQuery({
    queryKey: productDocsKey(id),
    queryFn: () => projectsApi.listProductDocs(id ?? ''),
    enabled: isEnabled,
    retry: false,
  })

  // The company design system, for the prototype build dialog's "Design system" box.
  // Company-wide (one cached config GET shared with Knowledge → Design system, which
  // invalidates it on save); a failure reaches the dialog as undefined, which hides
  // the box and leaves the build on the API default.
  const { data: designSystemData } = useQuery({
    queryKey: designSystemKey(),
    queryFn: designSystemApi.get,
    enabled: isEnabled,
    retry: false,
  })

  // When a job completes, refresh project data
  useEffect(() => {
    if (hasRecentlyCompletedJob(jobsData?.jobs ?? [], Date.now())) {
      void queryClient.invalidateQueries({ queryKey: projectKey(id) })
    }
  }, [jobsData, id, queryClient])

  /**
   * Replace the prototype links before their signatures lapse.
   *
   * Refetching the project IS the re-sign mechanism: the API mints a fresh
   * signature on every read and never trusts a stored one, so all this page has to
   * do is ask again in time. The when — the lead, the floor, and re-arming off the
   * replacement so the cycle continues — lives in `usePrototypeLinkRefresh`, which
   * the Prioritization page shares.
   */
  usePrototypeLinkRefresh(
    data?.documents,
    () => {
      void queryClient.invalidateQueries({ queryKey: projectKey(id) })
    },
    // `id` is what this refresh is scoped to, and passing it keeps the guarantee the
    // inlined version had: a timer cannot outlive the project it was armed for, not
    // even when the next project's deadline happens to match to the second.
    id,
  )

  return {
    data,
    isLoading,
    jobsData,
    productContext: productContextData?.context,
    productDocs: productDocsData?.docs,
    designSystem: designSystemData,
    queryClient,
  }
}

interface UseProjectMutationsProps {
  id: string | undefined
  contextConfig: ContextConfig
  personaConfig: PersonaToolConfig
  researchConfig: ResearchToolConfig
  docConfig: DocToolConfig
  mergeConfig: MergeToolConfig
  /** The project's documents, so a generated title continues its existing series. */
  documents?: readonly SeriesDocument[]
  onSuccess: () => void
  onError: () => void
}

export function useProjectMutations({
  id,
  contextConfig,
  personaConfig,
  researchConfig,
  docConfig,
  mergeConfig,
  documents = [],
  onSuccess,
  onError,
}: UseProjectMutationsProps) {
  const queryClient = useQueryClient()
  const projectId = id ?? ''
  const { i18n } = useTranslation()

  /** Wakes the jobs query: its poll is off while nothing is known to be running. */
  const wakeJobs = () => void queryClient.invalidateQueries({ queryKey: projectJobsKey(id) })

  /**
   * What every job-starting mutation does once the request is accepted: wake the
   * jobs query (its poll is off while nothing is known to be running) and tell the
   * caller; failures go straight to the caller.
   */
  const jobRequestCallbacks = {
    onSuccess: () => {
      wakeJobs()
      onSuccess()
    },
    onError,
  }

  const personaMut = useMutation({
    mutationFn: () => projectsApi.generatePersonas(projectId, {
      sources: contextConfig.sources,
      categories: contextConfig.categories,
      sentiments: contextConfig.sentiments,
      persona_count: personaConfig.personaCount,
      custom_instructions: personaConfig.customInstructions,
      days: contextConfig.days,
      response_language: i18n.language,
      keep_existing_personas: personaConfig.mode === 'add',
      ...featureRequestEvidenceFields(contextConfig),
    }),
    ...jobRequestCallbacks,
  })

  const docMut = useMutation({
    // One or both of PRD / PR/FAQ may be selected. Each fires as its own async
    // job (they run in parallel server-side), so the user can request both at once.
    // Each is settled on its own (docStarts.ts): a refused one is reported, a started one
    // runs, and a retry passes the types already started so they are not asked for again.
    mutationFn: async (alreadyStarted: readonly DocType[] = []) => {
      const types = docConfig.docTypes.length > 0 ? docConfig.docTypes : ['prfaq' as const]
      const base = {
        title: docConfig.title,
        feature_idea: docConfig.featureIdea,
        data_sources: {
          feedback: contextConfig.useFeedback,
          personas: contextConfig.usePersonas,
          documents: contextConfig.useDocuments,
          research: contextConfig.useResearch,
          // Only when ticked: the API's default is off, and an older body stays byte-identical.
          ...(contextConfig.useFeatureRequests ? { feature_requests: true } : {}),
        },
        selected_persona_ids: contextConfig.selectedPersonaIds,
        selected_document_ids: [...contextConfig.selectedDocumentIds, ...contextConfig.selectedResearchIds],
        feedback_sources: contextConfig.sources,
        feedback_categories: contextConfig.categories,
        days: contextConfig.days,
        customer_questions: docConfig.customerQuestions.filter((q) => q.trim() !== ''),
        response_language: i18n.language,
        ...documentBoardIds(contextConfig),
      }
      // The title counts every type selected or already started, so a retry of one keeps the title it had beside
      // the other ("X — PRD"), even if the person unticked the one that is running.
      const typeCount = new Set([...types, ...alreadyStarted]).size
      return startDocuments(types, alreadyStarted, (docType) => projectsApi.generateDocument(projectId, {
        doc_type: docType, ...base, title: generatedDocTitle(base.title, docType, typeCount, documents),
      }))
    },
    ...jobRequestCallbacks,
    onError: (error: unknown) => {
      // A refusal of one type beside a started one: that job is running, so the jobs list wakes for it.
      if (error instanceof DocStartError && error.started.length > 0) wakeJobs()
      onError()
    },
  })

  const resMut = useMutation({
    mutationFn: () => projectsApi.runResearch(projectId, {
      question: researchConfig.question,
      title: researchConfig.title === '' ? researchConfig.question.slice(0, 100) : researchConfig.title,
      sources: contextConfig.sources,
      categories: contextConfig.categories,
      sentiments: contextConfig.sentiments,
      days: contextConfig.days,
      selected_persona_ids: contextConfig.selectedPersonaIds,
      selected_document_ids: [...contextConfig.selectedDocumentIds, ...contextConfig.selectedResearchIds],
      response_language: i18n.language,
      use_web_search: researchConfig.useWebSearch,
      ...featureRequestEvidenceFields(contextConfig),
    }),
    ...jobRequestCallbacks,
  })

  const mergeMut = useMutation({
    mutationFn: () => projectsApi.mergeDocuments(projectId, {
      output_type: mergeConfig.outputType,
      title: mergeConfig.title,
      instructions: mergeConfig.instructions,
      selected_document_ids: [...contextConfig.selectedDocumentIds, ...contextConfig.selectedResearchIds],
      selected_persona_ids: contextConfig.selectedPersonaIds,
      use_feedback: contextConfig.useFeedback,
      feedback_sources: contextConfig.sources,
      feedback_categories: contextConfig.categories,
      days: contextConfig.days,
      response_language: i18n.language,
    }),
    ...jobRequestCallbacks,
  })

  const dismissJobMut = useMutation({
    mutationFn: (jobId: string) => projectsApi.dismissJob(projectId, jobId),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: projectJobsKey(id) }),
  })

  /** Clears every start's refusal: one belongs to the attempt it answered, not to the next opening. */
  const resetStarts = () => {
    personaMut.reset()
    resMut.reset()
    docMut.reset()
    mergeMut.reset()
  }

  return {
    personaMut,
    docMut,
    resMut,
    mergeMut,
    dismissJobMut,
    resetStarts,
  }
}

/** A save of an existing document (the update mutation's variables). */
export interface DocumentUpdate {
  docId: string
  title?: string
  /** Absent: a rename (the server keeps the stored content; research / custom documents only). */
  content?: string
  /** The revision the editor loaded (documentEdit.documentRevision); absent = no stale check. */
  expectedRevision?: number
  /**
   * The job id of the "Revise from comments" pass whose accepted changes the content holds: sent as
   * `revise_job_id`, the server checks that pass and records the version as a revise (D4), or answers 400.
   */
  reviseJobId?: string
}

interface UseDocumentMutationsProps {
  id: string | undefined
  /** Deleting the selected document clears the selection; a card's Delete of another one keeps it. */
  selectedDoc: ProjectDocument | null
  setSelectedDoc: (d: ProjectDocument | null) => void
}

/** Delete. A blank document is created by useBlankDocument; edits are the canvas's: {@link useUpdateDocument}. */
export function useDocumentMutations({
  id,
  selectedDoc,
  setSelectedDoc,
}: UseDocumentMutationsProps) {
  const queryClient = useQueryClient()
  const projectId = id ?? ''

  const deleteDocMut = useMutation({
    mutationFn: (docId: string) => projectsApi.deleteDocument(projectId, docId),
    onSuccess: (_result, docId) => {
      void queryClient.invalidateQueries({ queryKey: projectKey(id) })
      if (docId === selectedDoc?.document_id) setSelectedDoc(null)
    },
  })

  return {
    deleteDocMut,
  }
}

/**
 * The save of an existing document: `PUT /projects/{id}/documents/{doc}`, ONE new
 * version per call (D1: the server never overwrites; it records the time and the
 * version, D4). Resolves with the version just saved (a PRD / PR/FAQ version has a
 * new id), or null when the server answered without one.
 */
export function useUpdateDocument(id: string | undefined) {
  const queryClient = useQueryClient()
  const projectId = id ?? ''
  return useMutation({
    mutationFn: (data: DocumentUpdate) => {
      const body = {
        ...(data.title === undefined ? {} : { title: data.title }),
        ...(data.content === undefined ? {} : { content: data.content }),
        ...(data.expectedRevision === undefined ? {} : { expected_revision: data.expectedRevision }),
        // A fresh id per save, so the server can tell a replayed request from a second save.
        edit_id: crypto.randomUUID(),
      }
      // A plain edit names no pass (the server records it as an edit).
      return data.reviseJobId === undefined
        ? projectsApi.updateDocument(projectId, data.docId, body)
        : projectsApi.updateDocument(projectId, data.docId, body, data.reviseJobId)
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: projectKey(id) })
    },
  })
}
