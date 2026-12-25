/**
 * @fileoverview Tests for Projects page component.
 * @module pages/Projects
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { TestRouter } from '../../test/TestRouter'
import { navigateSpy as mockNavigate } from '../../test/page-mocks'
import { ApiError } from '../../lib/errors'

// Mock API
const mockGetProjects = vi.fn<(...args: unknown[]) => unknown>()
const mockCreateProject = vi.fn<(...args: unknown[]) => unknown>()
const mockDeleteProject = vi.fn<(...args: unknown[]) => unknown>()

vi.mock('../../api/projectsApi', () => ({
  projectsApi: {
    getProjects: () => mockGetProjects(),
    createProject: (data: unknown) => mockCreateProject(data),
    deleteProject: (id: string) => mockDeleteProject(id),
  },
}))

// Mock config store
vi.mock('../../store/configStore', () => import('@test/page-mocks').then((m) => m.configStoreHookMock({
  config: { apiEndpoint: 'https://api.example.com' },
})))

// Mock navigate
vi.mock('react-router-dom', () => import('@test/page-mocks').then((m) => m.routerWithNavigateSpy()))

// Mock ConfirmModal
vi.mock('../../components/ConfirmModal/ConfirmModal', () => import('@test/page-mocks').then((m) => m.confirmModalMock('Confirm Delete')))

import Projects from './Projects'
import { at } from '@test/defined'
import { workspacesApi } from '../../api/workspacesApi'
import type { ServerWorkspace } from '../../api/workspacesApi'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { ACME } from '../../test/workspaceFixtures'

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>
      <TestRouter initialEntries={['/projects']}>
        {children}
      </TestRouter>
    </QueryClientProvider>
  )
}

const mockProjectsData = {
  projects: [
    {
      project_id: 'proj_1',
      name: 'Q1 Product Improvements',
      description: 'Analyzing customer feedback for Q1',
      status: 'active',
      created_at: '2025-01-15T10:00:00Z',
      updated_at: '2025-01-15T10:00:00Z',
      persona_count: 3,
      document_count: 5,
      // The caller manages this one, so its card offers delete.
      access: { role: 'owner', can_view: true, can_edit: true, can_manage: true },
    },
    {
      project_id: 'proj_2',
      name: 'Customer Support Analysis',
      description: 'Support ticket analysis',
      status: 'active',
      created_at: '2025-01-10T10:00:00Z',
      updated_at: '2025-01-10T10:00:00Z',
      persona_count: 2,
      document_count: 3,
    },
  ],
}

function renderProjects() {
  render(<Projects />, { wrapper: createWrapper() })
}

function renderEmptyList() {
  mockGetProjects.mockResolvedValue({ projects: [] })
  renderProjects()
}

/** Render, click the header button and hand back the user for the modal. */
async function openCreateModal() {
  const user = userEvent.setup()
  renderProjects()
  await user.click(screen.getByRole('button', { name: /New Project/i }))
  return user
}

function typeProjectName(user: ReturnType<typeof userEvent.setup>, name: string) {
  return user.type(screen.getByPlaceholderText(/Q1 Product Improvements/i), name)
}

function submitCreateForm(user: ReturnType<typeof userEvent.setup>) {
  return user.click(screen.getByRole('button', { name: /Create Project$/i }))
}

/** Render and wait for the first fixture card to be on screen. */
async function renderLoadedList() {
  const user = userEvent.setup()
  renderProjects()
  await waitFor(() => {
    expect(screen.getByText('Q1 Product Improvements')).toBeInTheDocument()
  })
  return user
}

/** Click the first card's delete control and assert the confirm modal opened. */
async function expectDeleteConfirmOpen() {
  const user = await renderLoadedList()
  await user.click(screen.getByRole('button', { name: 'Actions for Q1 Product Improvements' }))
  await user.click(screen.getByRole('menuitem', { name: 'Delete project Q1 Product Improvements' }))
  await waitFor(() => {
    expect(screen.getByTestId('confirm-modal')).toBeInTheDocument()
  })
  return user
}

describe('Projects', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGetProjects.mockResolvedValue(mockProjectsData)
    mockCreateProject.mockResolvedValue({ project_id: 'proj_new', name: 'New Project' })
    mockDeleteProject.mockResolvedValue({ success: true })
  })

  describe('not configured state', () => {
    it('displays configuration prompt when API endpoint not set', async () => {
      vi.resetModules()
      vi.doMock('../../store/configStore', () => ({
        useConfigStore: () => ({
          config: { apiEndpoint: '' },
        }),
      }))
      
      const { default: ProjectsNotConfigured } = await import('./Projects')
      
      render(<ProjectsNotConfigured />, { wrapper: createWrapper() })
      
      expect(screen.getByText(/Configure API endpoint/i)).toBeInTheDocument()
    })
  })

  describe('loading state', () => {
    it('displays loading skeleton while fetching projects', () => {
      mockGetProjects.mockReturnValue(new Promise(() => {}))
      
      renderProjects()
      
      // LoadingSkeleton uses `.skeleton` blocks (the recipe pulses), not role="status"
      expect(document.querySelector('.skeleton')).toBeInTheDocument()
    })
  })

  describe('empty state', () => {
    it('displays empty state when no projects data returned', async () => {
      // When query returns undefined data, empty state is shown after loading
      renderEmptyList()
      
      // An empty list shows the empty state (it used to render an empty grid,
      // because the check only caught a nullish `projects`).
      await waitFor(() => {
        expect(screen.getByText('Projects')).toBeInTheDocument()
      })
      expect(await screen.findByText('No projects yet')).toBeInTheDocument()
      expect(screen.getByRole('button', { name: 'Create Project' })).toBeInTheDocument()
    })

    it('displays New Project button when projects list is empty', async () => {
      renderEmptyList()
      
      await waitFor(() => {
        // The header New Project button is always visible
        expect(screen.getByRole('button', { name: /New Project/i })).toBeInTheDocument()
      })
    })

    // Regression (e2e network.spec.ts, P3): a failed list read used to fall
    // through to "No projects yet" + "Create Project" — offline, the page told
    // the user they had no projects.
    it('says the list could not be loaded, not "no projects", when the read fails', async () => {
      mockGetProjects.mockRejectedValueOnce(new Error('Failed to fetch'))
      renderProjects()

      expect(await screen.findByRole('alert')).toHaveTextContent('This could not be loaded. Check your connection and try again.')
      expect(screen.queryByText('No projects yet')).not.toBeInTheDocument()
      expect(screen.queryByRole('button', { name: 'Create Project' })).not.toBeInTheDocument()
    })

    it('recovers in place when the failed read is retried', async () => {
      mockGetProjects.mockRejectedValueOnce(new Error('Failed to fetch'))
      const user = userEvent.setup()
      renderProjects()

      await user.click(within(await screen.findByRole('alert')).getByRole('button', { name: 'Try again' }))

      expect(await screen.findByText('Q1 Product Improvements')).toBeInTheDocument()
      expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    })
  })

  describe('projects display', () => {
    it('displays project cards after loading', async () => {
      renderProjects()
      
      await waitFor(() => {
        expect(screen.getByText('Q1 Product Improvements')).toBeInTheDocument()
        expect(screen.getByText('Customer Support Analysis')).toBeInTheDocument()
      })
    })

    it('displays project description', async () => {
      renderProjects()
      
      await waitFor(() => {
        expect(screen.getByText('Analyzing customer feedback for Q1')).toBeInTheDocument()
      })
    })

    it('displays persona count for each project', async () => {
      renderProjects()
      
      await waitFor(() => {
        expect(screen.getByText('3 personas')).toBeInTheDocument()
        expect(screen.getByText('2 personas')).toBeInTheDocument()
      })
    })

    it('displays document count for each project', async () => {
      renderProjects()
      
      await waitFor(() => {
        expect(screen.getByText('5 docs')).toBeInTheDocument()
        expect(screen.getByText('3 docs')).toBeInTheDocument()
      })
    })

    it('displays creation date for each project', async () => {
      renderProjects()
      
      await waitFor(() => {
        expect(screen.getByText('Jan 15, 2025')).toBeInTheDocument()
      })
    })
  })

  describe('header', () => {
    it('displays page title', () => {
      renderProjects()
      
      expect(screen.getByText('Projects')).toBeInTheDocument()
    })

    it('displays page description', () => {
      renderProjects()
      
      expect(screen.getByText(/Create projects to build personas/i)).toBeInTheDocument()
    })

    it('displays New Project button in header', () => {
      renderProjects()
      
      expect(screen.getByRole('button', { name: /New Project/i })).toBeInTheDocument()
    })
  })

  describe('create project', () => {
    it('opens create modal when New Project button is clicked', async () => {
      await openCreateModal()
      
      expect(screen.getByText('Create New Project')).toBeInTheDocument()
    })

    it('displays project name input in create modal', async () => {
      await openCreateModal()
      
      expect(screen.getByPlaceholderText(/Q1 Product Improvements/i)).toBeInTheDocument()
    })

    it('displays description textarea in create modal', async () => {
      await openCreateModal()
      
      expect(screen.getByPlaceholderText(/What is this project about/i)).toBeInTheDocument()
    })

    it('creates project when form is submitted', async () => {
      const user = await openCreateModal()
      await typeProjectName(user, 'Test Project')
      await user.type(screen.getByPlaceholderText(/What is this project about/i), 'Test description')
      await submitCreateForm(user)
      
      await waitFor(() => {
        expect(mockCreateProject).toHaveBeenCalledWith({
          name: 'Test Project',
          description: 'Test description',
          visibility: 'private',
        })
      })
    })

    it("says the server's refusal of the create by its code (projects_in_deployment), in the projects' sentence", async () => {
      mockCreateProject.mockRejectedValueOnce(new ApiError(400, 'server text', 'projects_in_deployment'))
      const user = await openCreateModal()
      await typeProjectName(user, 'Test Project')
      await submitCreateForm(user)
      expect(await within(screen.getByRole('dialog')).findByRole('alert')).toHaveTextContent(
        /^Projects are this deployment's until it moves into its default workspace/)
    })

    describe("in a workspace that still shows the deployment's projects (the projects' switch off)", () => {
      beforeEach(() => {
        setCurrentWorkspace(ACME)
        // (the other stores are the workspace's own since 8.00.00: only the projects' answer refuses)
        const shared: ServerWorkspace = { ...ACME, trial: null, playbook: null, deployment_shared: false,
          projects_shared: true }
        vi.spyOn(workspacesApi, 'current').mockResolvedValue(shared)
      })
      afterEach(() => {
        setCurrentWorkspace(null)
        vi.restoreAllMocks()
      })

      it('says why as the dialog opens and keeps Create disabled whatever is typed, sending nothing', async () => {
        const user = await openCreateModal()
        const dialog = screen.getByRole('dialog')
        expect(await within(dialog).findByRole('alert')).toHaveTextContent(
          /^Projects are this deployment's until it moves into its default workspace/)
        await typeProjectName(user, 'Test Project{Enter}')
        expect(within(dialog).getByRole('button', { name: /Create Project$/i })).toBeDisabled()
        expect(mockCreateProject).not.toHaveBeenCalled()
      })

      it('says nothing and keeps Create off while the answer is coming', async () => {
        vi.spyOn(workspacesApi, 'current').mockReturnValue(new Promise<ServerWorkspace>(() => { /* never answers */ }))
        const user = await openCreateModal()
        const dialog = screen.getByRole('dialog')
        await typeProjectName(user, 'Test Project')
        expect(within(dialog).queryByRole('alert')).not.toBeInTheDocument()
        expect(within(dialog).getByRole('button', { name: /Create Project$/i })).toBeDisabled()
      })

      it('says the check could not be made, and keeps Create off, when the answer cannot be read', async () => {
        vi.spyOn(workspacesApi, 'current').mockRejectedValue(new Error('offline'))
        const user = await openCreateModal()
        const dialog = screen.getByRole('dialog')
        expect(await within(dialog).findByRole('alert')).toHaveTextContent(/^Could not check whether this workspace/)
        await typeProjectName(user, 'Test Project')
        expect(within(dialog).getByRole('button', { name: /Create Project$/i })).toBeDisabled()
      })

      it("says Public means everyone in the deployment there, not the workspace", async () => {
        await openCreateModal()
        const dialog = screen.getByRole('dialog')
        expect(await within(dialog).findByText(/^Everyone in the deployment can view and edit it/)).toBeInTheDocument()
        expect(within(dialog).queryByText('Everyone in this workspace can view and edit it.')).not.toBeInTheDocument()
      })
    })

    it('says Public means everyone in the workspace, and offers Create, outside one', async () => {
      const user = await openCreateModal()
      await typeProjectName(user, 'Test Project')
      expect(screen.getByText('Everyone in this workspace can view and edit it.')).toBeInTheDocument()
      expect(screen.getByRole('button', { name: /Create Project$/i })).toBeEnabled()
      expect(screen.queryByRole('alert')).not.toBeInTheDocument()
    })

    it('disables create button when name is empty', async () => {
      await openCreateModal()
      
      const createButton = screen.getByRole('button', { name: /Create Project$/i })
      expect(createButton).toBeDisabled()
    })

    it('closes modal when Cancel is clicked', async () => {
      const user = await openCreateModal()
      await user.click(screen.getByRole('button', { name: /Cancel/i }))
      
      expect(screen.queryByText('Create New Project')).not.toBeInTheDocument()
    })

    it('closes modal after successful creation', async () => {
      const user = await openCreateModal()
      await typeProjectName(user, 'Test Project')
      await submitCreateForm(user)
      
      await waitFor(() => {
        expect(screen.queryByText('Create New Project')).not.toBeInTheDocument()
      })
    })
  })

  describe('open project', () => {
    it('navigates to project detail when Open Project is clicked', async () => {
      const user = await renderLoadedList()
      
      const openButtons = screen.getAllByRole('button', { name: /Open Project/i })
      await user.click(at(openButtons, 0))
      
      expect(mockNavigate).toHaveBeenCalledWith('/projects/proj_1')
    })
  })

  describe('delete project', () => {
    it('opens confirm modal when delete button is clicked', async () => {
      await expectDeleteConfirmOpen()
    })

    it('names the project it is about to delete', async () => {
      await expectDeleteConfirmOpen()

      expect(screen.getByTestId('confirm-modal')).toHaveTextContent('Delete the project “Q1 Product Improvements”?')
    })

    it('deletes project when confirmed', async () => {
      const user = await expectDeleteConfirmOpen()
      
      await user.click(screen.getByRole('button', { name: /Confirm Delete/i }))
      
      await waitFor(() => {
        expect(mockDeleteProject).toHaveBeenCalledExactlyOnceWith('proj_1')
      })
    })

    it('closes confirm modal when cancelled', async () => {
      const user = await expectDeleteConfirmOpen()
      
      await user.click(screen.getByRole('button', { name: /Cancel/i }))
      
      await waitFor(() => {
        expect(screen.queryByTestId('confirm-modal')).not.toBeInTheDocument()
      })
    })
  })

  describe('API calls', () => {
    it('fetches projects on mount', async () => {
      renderProjects()
      
      await waitFor(() => {
        expect(mockGetProjects).toHaveBeenCalledWith()
      })
    })
  })

  // Visibility in the create payload, the card's visibility badge and owner,
  // and the delete control gated on can_manage.
  describe('sharing UI', () => {
    const base = {
      description: '',
      status: 'active',
      created_at: '2025-01-15T10:00:00Z',
      updated_at: '2025-01-15T10:00:00Z',
      persona_count: 0,
      document_count: 0,
    }

    const sharingProjects = [
      {
        ...base,
        project_id: 'mine',
        name: 'Mine',
        visibility: 'private',
        owner: { sub: 'sub-me', username: 'me', email: 'me@example.com' },
        access: { role: 'owner', can_view: true, can_edit: true, can_manage: true },
      },
      {
        ...base,
        project_id: 'shared',
        name: 'Shared',
        visibility: 'public',
        owner: { sub: 'sub-o', username: '', email: 'other@example.com' },
        access: { role: 'editor', can_view: true, can_edit: true, can_manage: false },
      },
      // Legacy-shaped: no sharing fields at all.
      { ...base, project_id: 'legacy', name: 'Legacy' },
    ]

    function card(name: string): HTMLElement {
      const heading = screen.getByRole('heading', { name })
      const root = heading.closest<HTMLElement>('.card')
      if (root === null) throw new Error(`no card for ${name}`)
      return root
    }

    async function renderSharingList() {
      mockGetProjects.mockResolvedValue({ projects: sharingProjects })
      renderProjects()
      await screen.findByRole('heading', { name: 'Mine' })
    }

    it('shows a visibility badge on every card, defaulting legacy rows to Public', async () => {
      await renderSharingList()

      expect(within(card('Mine')).getByTestId('project-visibility-badge')).toHaveAttribute('data-visibility', 'private')
      expect(within(card('Mine')).getByTestId('project-visibility-badge')).toHaveTextContent('Private')
      expect(within(card('Shared')).getByTestId('project-visibility-badge')).toHaveTextContent('Public')
      expect(within(card('Legacy')).getByTestId('project-visibility-badge')).toHaveTextContent('Public')
    })

    it('shows the owner, falling back to email when there is no username', async () => {
      await renderSharingList()

      expect(within(card('Mine')).getByText('Owner: me')).toBeInTheDocument()
      expect(within(card('Shared')).getByText('Owner: other@example.com')).toBeInTheDocument()
      expect(within(card('Legacy')).queryByText(/Owner:/)).not.toBeInTheDocument()
    })

    it('narrows to Mine, searches, and says when nothing matches (no empty grid)', async () => {
      await renderSharingList()
      const user = userEvent.setup()

      await user.click(screen.getByRole('button', { name: 'Mine', pressed: false }))
      expect(screen.queryByRole('heading', { name: 'Shared' })).not.toBeInTheDocument()
      await user.click(screen.getByRole('button', { name: 'All' }))
      await user.type(screen.getByRole('searchbox', { name: 'Search projects' }), 'zzz')
      expect(screen.getByText('No projects match "zzz".')).toBeInTheDocument()
      await user.click(screen.getByRole('button', { name: 'Show all projects' }))
      expect(screen.getByRole('heading', { name: 'Legacy' })).toBeInTheDocument()
    })

    it('offers delete only where the caller can manage', async () => {
      await renderSharingList()
      const user = userEvent.setup()

      await user.click(within(card('Mine')).getByRole('button', { name: 'Actions for Mine' }))
      expect(screen.getByRole('menuitem', { name: 'Delete project Mine' })).toBeInTheDocument()
      await user.click(within(card('Shared')).getByRole('button', { name: 'Actions for Shared' }))
      expect(screen.queryByRole('menuitem', { name: /Delete project/ })).not.toBeInTheDocument()
      expect(within(card('Legacy')).queryByRole('button', { name: /Actions for/ })).not.toBeInTheDocument()
    })

    it('defaults a new project to Private and explains both choices', async () => {
      await openCreateModal()
      expect(screen.getByRole('radio', { name: /Private/ })).toBeChecked()
      expect(screen.getByText('Only the owner, invited members, and admins can see it.')).toBeInTheDocument()
      expect(screen.getByText('Everyone in this workspace can view and edit it.')).toBeInTheDocument()
    })

    it.each([
      { choice: /Private/, name: 'Secret', visibility: 'private' },
      { choice: /Public/, name: 'Open', visibility: 'public' },
    ])('sends $visibility when chosen', async ({ choice, name, visibility }) => {
      const user = await openCreateModal()
      await typeProjectName(user, name)
      await user.click(screen.getByRole('radio', { name: choice }))
      await submitCreateForm(user)

      await waitFor(() => expect(mockCreateProject).toHaveBeenCalledWith({ name, description: '', visibility }))
    })
  })
})
