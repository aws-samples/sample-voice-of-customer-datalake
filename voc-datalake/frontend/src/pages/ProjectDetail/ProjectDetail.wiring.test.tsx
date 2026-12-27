/**
 * @fileoverview What the project page wires between its parts, with each part a probe and the page's own hooks,
 * router and queries real: loading and not found, Back, sharing (and leaving), a job's dismissal, each wizard opened
 * from its tab card and started, the tabs (a document reopened on Documents), the delete confirmations of a persona
 * and a document, and the persona import and copy dialogs.
 */
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from 'i18next'
import { QueryClientProvider } from '@tanstack/react-query'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import LocationWhere from '@test/LocationWhere'
import { createQueryClient, makeDocument, makePersona, PAGE_PROJECT } from './project-detail-fixtures'
import { EDITOR_ACCESS } from './projectAccess-fixtures'
import { useConfigStore } from '../../store/configStore'
import type { ProjectDocument } from '../../api/types'
import type { ProjectJob, ProjectPersona } from '../../api/projectTypes'
import type { Tab } from './types'

/** The page's open wizard, as WizardSection takes it (the type is local to the page's hooks). */
type WizardType = 'persona' | 'research' | 'doc' | 'merge' | null

const api = vi.hoisted(() => ({
  getProject: vi.fn<(id: string) => Promise<unknown>>(),
  getJobs: vi.fn<(id: string) => Promise<unknown>>(),
  getProductContext: vi.fn<(id: string) => Promise<unknown>>(),
  listProductDocs: vi.fn<(id: string) => Promise<unknown>>(),
  getProjectMembers: vi.fn<(id: string) => Promise<unknown>>(),
  dismissJob: vi.fn<(id: string, jobId: string) => Promise<unknown>>(),
  deletePersona: vi.fn<(id: string, personaId: string) => Promise<unknown>>(),
  deleteDocument: vi.fn<(id: string, documentId: string) => Promise<unknown>>(),
  generatePersonas: vi.fn<(id: string, body: unknown) => Promise<unknown>>(),
  runResearch: vi.fn<(id: string, body: unknown) => Promise<unknown>>(),
  mergeDocuments: vi.fn<(id: string, body: unknown) => Promise<unknown>>(),
}))
vi.mock('../../api/projectsApi', () => ({ projectsApi: api }))

vi.mock('./ProjectHeader', () => ({
  default: ({ name, onShare, onBack, status }: { name: string; onShare?: () => void; onBack: () => void; status?: ReactNode }) => (
    <header>
      <h1>{name}</h1>
      <button onClick={onShare}>Share</button>
      <button onClick={onBack}>Back</button>
      {status}
    </header>
  ),
}))

vi.mock('./JobsBadge', () => ({
  default: ({ jobs, onDismiss }: { jobs: ProjectJob[]; onDismiss?: (jobId: string) => void }) => (
    <div>{jobs.map((job) => <button key={job.job_id} onClick={() => onDismiss?.(job.job_id)}>{`Dismiss ${job.job_id}`}</button>)}</div>
  ),
}))

vi.mock('../../components/ProjectSharingModal/ProjectSharingModal', () => ({
  default: ({ isOpen, onClose, onLeft }: { isOpen: boolean; onClose: () => void; onLeft?: () => void }) => (isOpen
    ? <div role="dialog" aria-label="Sharing"><button onClick={onClose}>Close sharing</button><button onClick={onLeft}>Leave</button></div>
    : null),
}))

vi.mock('./ProjectTabs', () => ({
  default: ({ onTabChange }: { onTabChange: (tab: Tab) => void }) => (
    <nav>
      <button onClick={() => onTabChange('overview')}>Overview tab</button>
      <button onClick={() => onTabChange('documents')}>Documents tab</button>
    </nav>
  ),
}))

vi.mock('./WizardSection', () => ({
  default: (props: {
    activeWizard: WizardType
    onClose: () => void
    onSubmitPersona: () => void
    onSubmitResearch: () => void
    onSubmitMerge: () => void
    onOpenDocument?: (documentId: string) => void
  }) => (
    <section aria-label="Wizard">
      <p>{`wizard: ${props.activeWizard ?? 'none'}`}</p>
      <button onClick={props.onSubmitPersona}>Submit personas</button>
      <button onClick={props.onSubmitResearch}>Submit research</button>
      <button onClick={props.onSubmitMerge}>Submit merge</button>
      <button onClick={props.onClose}>Close wizard</button>
      <button onClick={() => props.onOpenDocument?.('d1')}>Open made document</button>
    </section>
  ),
}))

interface TabProbeProps {
  activeTab: Tab
  documents: ProjectDocument[]
  personas: ProjectPersona[]
  selectedDoc: ProjectDocument | null
  selectedPersona: ProjectPersona | null
  onGeneratePersonas: () => void
  onGenerateDoc: () => void
  onRunResearch: () => void
  onRemixDocuments: () => void
  onOpenProductTool: () => void
  onOpenValidation: () => void
  onImportPersona: () => void
  onCopyPersonas: () => void
  onSelectDoc: (d: ProjectDocument) => void
  onDeleteDoc: () => void
  onDeleteDocument: (d: ProjectDocument) => void
  onSelectPersona: (p: ProjectPersona | null) => void
  onDeletePersona: () => void
}

vi.mock('./TabContent', () => ({
  default: (props: TabProbeProps) => {
    const [doc] = props.documents
    const [persona] = props.personas
    return (
      <main>
        <p>{`tab: ${props.activeTab}`}</p>
        <p>{`doc: ${props.selectedDoc?.document_id ?? 'none'}`}</p>
        <p>{`persona: ${props.selectedPersona?.persona_id ?? 'none'}`}</p>
        <button onClick={props.onGeneratePersonas}>Generate personas</button>
        <button onClick={props.onGenerateDoc}>Generate documents</button>
        <button onClick={props.onRunResearch}>Run research</button>
        <button onClick={props.onRemixDocuments}>Remix documents</button>
        <button onClick={props.onOpenProductTool}>Open product</button>
        <button onClick={props.onOpenValidation}>Open validation</button>
        <button onClick={props.onImportPersona}>Import persona</button>
        <button onClick={props.onCopyPersonas}>Copy personas</button>
        <button onClick={() => { if (doc) props.onSelectDoc(doc) }}>Select document</button>
        <button onClick={props.onDeleteDoc}>Delete open document</button>
        <button onClick={() => { if (doc) props.onDeleteDocument(doc) }}>Delete document card</button>
        <button onClick={() => props.onSelectPersona(persona ?? null)}>Select persona</button>
        <button onClick={props.onDeletePersona}>Delete persona</button>
      </main>
    )
  },
}))

vi.mock('./PersonaModals', () => ({
  default: ({ importModal }: { importModal: { showImportModal: boolean } }) => (importModal.showImportModal
    ? <div role="dialog" aria-label="Import persona dialog" />
    : null),
}))

vi.mock('./ProjectModals', () => ({
  CopyPersonasModalWrapper: ({ showModal, onClose, onCopied }: {
    showModal: boolean; onClose: () => void; onCopied: (copies: ProjectPersona[]) => void
  }) => (showModal
    ? (
      <div role="dialog" aria-label="Copy personas dialog">
        <button onClick={() => onCopied([{ persona_id: 'p-copy', name: 'Copied', tagline: '', created_at: '' }])}>Copied</button>
        <button onClick={onClose}>Close copy</button>
      </div>
    )
    : null),
  ConfirmModalWrapper: ({ type, onConfirm, onCancel }: { type: 'persona' | 'document' | null; onConfirm: () => void; onCancel: () => void }) => (type === null
    ? null
    : <div role="dialog" aria-label={`Delete ${type}`}><button onClick={onConfirm}>Confirm</button><button onClick={onCancel}>Cancel</button></div>),
}))

import ProjectDetail from './ProjectDetail'

const PROJECT = { ...PAGE_PROJECT, access: EDITOR_ACCESS }
const PERSONA = makePersona({ persona_id: 'p1', name: 'Dana' })
const DOCUMENT = makeDocument({ document_id: 'd1', title: 'Launch PRD' })
const JOB: ProjectJob = {
  job_id: 'job-1', job_type: 'research', status: 'failed', progress: 100, error: 'boom',
  created_at: '2026-09-01T10:00:00Z', updated_at: '2026-09-01T10:00:00Z',
}

/** Mount the page at `url`, a projects list beside it and the current path on screen. */
function mount(url = '/projects/proj-1/overview') {
  const user = userEvent.setup()
  const rendered = render(
    <QueryClientProvider client={createQueryClient()}>
      <MemoryRouter initialEntries={[url]}>
        <Routes>
          <Route path="/projects" element={<p>Projects list</p>} />
          <Route path="/projects/:id/*" element={<ProjectDetail />} />
        </Routes>
        <LocationWhere />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  return { user, container: rendered.container }
}

/** Mount the page and wait for the project's name. */
async function renderPage() {
  const { user } = mount()
  await screen.findByRole('heading', { name: PROJECT.name })
  return user
}

const where = () => screen.getByTestId('where')
const press = (user: ReturnType<typeof userEvent.setup>, name: string) => user.click(screen.getByRole('button', { name }))

beforeEach(() => {
  useConfigStore.setState({ config: { ...useConfigStore.getState().config, apiEndpoint: 'https://api.test' } })
  api.getProject.mockResolvedValue({ project: PROJECT, personas: [PERSONA], documents: [DOCUMENT] })
  api.getJobs.mockResolvedValue({ jobs: [JOB] })
  api.getProductContext.mockResolvedValue({ context: {} })
  api.listProductDocs.mockResolvedValue({ docs: [] })
  api.getProjectMembers.mockReturnValue(new Promise(() => {}))
  api.dismissJob.mockResolvedValue({ success: true })
  api.deletePersona.mockResolvedValue({ success: true })
  api.deleteDocument.mockResolvedValue({ success: true })
  api.generatePersonas.mockResolvedValue({ job_id: 'job-2' })
  api.runResearch.mockResolvedValue({ job_id: 'job-3' })
  api.mergeDocuments.mockResolvedValue({ job_id: 'job-4' })
})

describe('ProjectDetail before the project is there', () => {
  it('shows a spinner and nothing of the project while it loads', () => {
    api.getProject.mockReturnValue(new Promise(() => {}))
    const { container } = mount()
    expect(container.querySelector('svg.animate-spin')).not.toBeNull()
    expect(screen.queryByRole('heading', { name: PROJECT.name })).not.toBeInTheDocument()
  })

  it('says the project was not found and leads back to the projects', async () => {
    api.getProject.mockResolvedValue({ personas: [], documents: [] })
    const { user } = mount('/projects/gone/overview')
    expect(await screen.findByText(i18n.t('notFound.message', { ns: 'projectDetail' }))).toBeInTheDocument()
    await press(user, i18n.t('notFound.backToProjects', { ns: 'projectDetail' }))
    expect(screen.getByText('Projects list')).toBeInTheDocument()
  })
})

describe('ProjectDetail header', () => {
  it('goes back to the projects', async () => {
    const user = await renderPage()
    await press(user, 'Back')
    expect(where()).toHaveTextContent(/^\/projects$/)
    expect(screen.getByText('Projects list')).toBeInTheDocument()
  })

  it('opens the sharing dialog and closes it', async () => {
    const user = await renderPage()
    await press(user, 'Share')
    expect(screen.getByRole('dialog', { name: 'Sharing' })).toBeInTheDocument()
    await press(user, 'Close sharing')
    expect(screen.queryByRole('dialog', { name: 'Sharing' })).not.toBeInTheDocument()
  })

  it('goes back to the projects once the person left the project', async () => {
    const user = await renderPage()
    await press(user, 'Share')
    await press(user, 'Leave')
    expect(screen.getByText('Projects list')).toBeInTheDocument()
  })

  it('dismisses a finished job of this project', async () => {
    const user = await renderPage()
    await user.click(await screen.findByRole('button', { name: 'Dismiss job-1' }))
    await waitFor(() => expect(api.dismissJob).toHaveBeenCalledWith('proj-1', 'job-1'))
  })
})

describe('ProjectDetail wizards', () => {
  const wizardSays = (name: string) => within(screen.getByRole('region', { name: 'Wizard' })).getByText(`wizard: ${name}`)

  it('opens the documents wizard from its card, and closes it', async () => {
    const user = await renderPage()
    await press(user, 'Generate documents')
    expect(wizardSays('doc')).toBeInTheDocument()
    await press(user, 'Close wizard')
    expect(wizardSays('none')).toBeInTheDocument()
  })

  it('starts persona generation and closes the wizard once it started', async () => {
    const user = await renderPage()
    await press(user, 'Generate personas')
    expect(wizardSays('persona')).toBeInTheDocument()
    await press(user, 'Submit personas')
    await waitFor(() => expect(api.generatePersonas).toHaveBeenCalledWith('proj-1', expect.objectContaining({ response_language: i18n.language })))
    expect(await screen.findByText('wizard: none')).toBeInTheDocument()
  })

  it('starts research with the project\'s personas preselected', async () => {
    const user = await renderPage()
    await press(user, 'Run research')
    expect(wizardSays('research')).toBeInTheDocument()
    await press(user, 'Submit research')
    await waitFor(() => expect(api.runResearch).toHaveBeenCalledWith('proj-1', expect.objectContaining({ selected_persona_ids: ['p1'] })))
  })

  it('starts a remix with its default instructions', async () => {
    const user = await renderPage()
    await press(user, 'Remix documents')
    expect(wizardSays('merge')).toBeInTheDocument()
    await press(user, 'Submit merge')
    await waitFor(() => expect(api.mergeDocuments).toHaveBeenCalledWith('proj-1', expect.objectContaining({ use_feedback: false })))
  })

  it('opens a document a wizard made at its path', async () => {
    const user = await renderPage()
    await press(user, 'Open made document')
    expect(where()).toHaveTextContent('/projects/proj-1/documents/d1')
    expect(await screen.findByText('doc: d1')).toBeInTheDocument()
  })
})

describe('ProjectDetail tabs', () => {
  it.each([
    ['Open product', 'product'],
    ['Open validation', 'validation'],
  ])('%s moves to its tab', async (button, tab) => {
    const user = await renderPage()
    await press(user, button)
    expect(screen.getByText(`tab: ${tab}`)).toBeInTheDocument()
    expect(where()).toHaveTextContent(`/projects/proj-1/${tab}`)
  })

  it('stays put when the open tab is chosen again', async () => {
    const user = await renderPage()
    await press(user, 'Overview tab')
    expect(where()).toHaveTextContent('/projects/proj-1/overview')
  })

  it('reopens the last document when Documents is chosen again', async () => {
    const user = await renderPage()
    await press(user, 'Select document')
    await press(user, 'Overview tab')
    expect(screen.getByText('tab: overview')).toBeInTheDocument()
    await press(user, 'Documents tab')
    expect(where()).toHaveTextContent('/projects/proj-1/documents/d1')
  })
})

describe('ProjectDetail delete confirmations', () => {
  it.each(['Delete open document', 'Delete document card'])('%s asks first, then deletes it', async (button) => {
    const user = await renderPage()
    await press(user, 'Select document')
    await press(user, button)
    await user.click(within(screen.getByRole('dialog', { name: 'Delete document' })).getByRole('button', { name: 'Confirm' }))
    await waitFor(() => expect(api.deleteDocument).toHaveBeenCalledWith('proj-1', 'd1'))
    expect(screen.queryByRole('dialog', { name: 'Delete document' })).not.toBeInTheDocument()
  })

  /** Select the persona and press its Delete: the user, the confirmation open. */
  async function askToDeletePersona() {
    const user = await renderPage()
    await press(user, 'Select persona')
    await press(user, 'Delete persona')
    return user
  }

  it('deletes the selected persona once confirmed', async () => {
    const user = await askToDeletePersona()
    await user.click(within(screen.getByRole('dialog', { name: 'Delete persona' })).getByRole('button', { name: 'Confirm' }))
    await waitFor(() => expect(api.deletePersona).toHaveBeenCalledWith('proj-1', 'p1'))
  })

  it('deletes nothing when the confirmation is cancelled', async () => {
    const user = await askToDeletePersona()
    await press(user, 'Cancel')
    expect(screen.queryByRole('dialog', { name: 'Delete persona' })).not.toBeInTheDocument()
    expect(api.deletePersona.mock.calls).toStrictEqual([])
  })
})

describe('ProjectDetail persona dialogs', () => {
  it('opens the persona import', async () => {
    const user = await renderPage()
    await press(user, 'Import persona')
    expect(screen.getByRole('dialog', { name: 'Import persona dialog' })).toBeInTheDocument()
  })

  it('selects the first copy once personas are copied in', async () => {
    const user = await renderPage()
    await press(user, 'Copy personas')
    await press(user, 'Copied')
    expect(screen.getByText('persona: p-copy')).toBeInTheDocument()
  })

  it('closes the copy dialog', async () => {
    const user = await renderPage()
    await press(user, 'Copy personas')
    await press(user, 'Close copy')
    expect(screen.queryByRole('dialog', { name: 'Copy personas dialog' })).not.toBeInTheDocument()
  })
})
