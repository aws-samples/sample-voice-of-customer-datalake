/**
 * `/feature-requests`: the feedback boards as cards (name, template, audience, request count, Copy
 * link with its toast, Open), the admin-only ⋯ menu (Copy link, Edit, Pause / Archive, or Restore / Delete once
 * archived: two buttons a row, design system rule 10) and gear, and a pre-boards
 * `?request=<id>` link opening that request on its board.
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { renderWithQueryClient } from '@test/query-client'
import { ApiError } from '../../lib/errors'
import { SearchProbe } from './search-probe-fixtures'
import { ADMIN, APP_USER, BOARD_USER, fakeBoard, fixtureBoard, fixtureRequest } from './feature-board-fixtures'
import type { BoardViewer, FeatureRequestsApi } from '../../api/featureRequestsApi'
import { ACME } from '../../test/workspaceFixtures'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'

const app: { api: FeatureRequestsApi | null } = vi.hoisted(() => ({ api: null }))
/** The deployment's admins group, as Administration's route reads it (store/authStore.ts useIsAdmin). */
const auth = vi.hoisted(() => ({ deploymentAdmin: true }))
vi.mock('../../store/authStore', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../store/authStore')>(),
  useIsAdmin: () => auth.deploymentAdmin,
}))
vi.mock('./boardContext', async (importOriginal) => {
  const original = await importOriginal<typeof import('./boardContext')>()
  return { ...original, get APP_BOARD_HOST() { return { api: app.api, basePath: '/feature-requests', session: 'app' } } }
})
// The Insights tab itself is InsightsTab.test's: here only what the page hands it.
vi.mock('./InsightsTab', () => ({
  default: ({ boards, isAdmin }: { boards: readonly unknown[]; isAdmin: boolean }) => (
    <p data-testid="insights-stub">{`${boards.length} boards, admin ${String(isAdmin)}`}</p>
  ),
}))
import Page from './FeatureRequests'

const SALES = fixtureBoard('sales', { board_id: 'brd_sales', slug: 'sales-feature-requests', name: 'Sales feature requests', request_count: 3 })
const SERVICE = fixtureBoard('service', {
  name: 'Customer service issues', request_count: 1,
  audience: { mode: 'list', domains: ['acme.example'], emails: ['pat.lee@example.org', 'kim@example.org'] },
})
const BETA = fixtureBoard('beta', { name: 'Beta feedback', audience: { mode: 'anyone', domains: undefined, emails: undefined } })

/** The page as `viewer` at `entry`; `arrange` adjusts the fake API before anything is fetched. */
function renderPage(viewer: BoardViewer, entry = '/feature-requests', arrange?: (api: FeatureRequestsApi) => void) {
  const board = fakeBoard(viewer, [fixtureRequest('fr_9', { board_id: 'brd_service' })], {}, { boards: [SALES, SERVICE, BETA] })
  arrange?.(board.api)
  app.api = board.api
  renderWithQueryClient(
    <MemoryRouter initialEntries={[entry]}>
      <Routes>
        {/* As routes.tsx declares them: the list, its Insights tab and a request looked up by its id, then a board. */}
        {['/feature-requests', '/feature-requests/insights', '/feature-requests/requests/*'].map((path) => (
          <Route key={path} path={path} element={<Page />} />
        ))}
        <Route path="/feature-requests/:slug/*" element={<p>Board page</p>} />
      </Routes>
      <SearchProbe />
    </MemoryRouter>,
  )
  return board
}

const card = async (name: string) => within(await screen.findByTestId(`board-card-${name}`))

/** An admin's ⋯ menu on the board `name` (its card's `id`), opened: its items' words. */
async function openAdminMenu(id: string, name: string): Promise<string[]> {
  await userEvent.click((await card(id)).getByRole('button', { name: `More actions for ${name}` }))
  return screen.getAllByRole('menuitem').map((item) => item.textContent)
}

/**
 * Edit, from the admin's ⋯ menu on Customer service issues: the link it is (so it opens in a new tab too) and where a
 * click lands.
 */
async function editServiceBoard(): Promise<[string | null, string | null]> {
  await openAdminMenu('brd_service', 'Customer service issues')
  const edit = screen.getByRole('menuitem', { name: 'Edit' })
  const href = edit.getAttribute('href')
  await userEvent.click(edit)
  return [href, screen.getByTestId('search').textContent]
}

/** An admin's board list with no boards yet: it links to where boards are made, `name` to `href`. */
async function expectNoBoardsLink(name: string, href: string) {
  renderPage(ADMIN, '/feature-requests', (api) => {
    vi.mocked(api.listBoards).mockResolvedValue({ boards: [], viewer: ADMIN, brand_name: '' })
  })
  expect(await screen.findByRole('link', { name })).toHaveAttribute('href', href)
}

/** The boards listing answers every board archived (Delete is offered only then). */
function archivedBoards(api: FeatureRequestsApi): void {
  vi.mocked(api.listBoards).mockResolvedValue({
    boards: [SALES, SERVICE, BETA].map((entry) => ({ ...entry, archived: true })), viewer: ADMIN, brand_name: '',
  })
}

beforeEach(() => {
  app.api = null
})

describe('the board cards', () => {
  it('shows each board with its template, audience in words and request count', async () => {
    renderPage(ADMIN)
    const sales = await card('brd_sales')
    expect(sales.getByRole('heading', { name: 'Sales feature requests' })).toBeInTheDocument()
    expect(sales.getByText('People at your company')).toBeInTheDocument()
    expect(sales.getByText('3')).toBeInTheDocument()
  })

  it('names a list audience by its counts for an admin (singular for one), and an open one in words', async () => {
    renderPage(ADMIN)
    const service = await card('brd_service')
    expect(service.getByText('Customer service issues', { selector: '.badge' })).toBeInTheDocument()
    expect(service.getByText('1 domain, 2 people')).toBeInTheDocument()
    expect((await card('brd_beta')).getByText('Anyone with a verified email')).toBeInTheDocument()
  })

  it('names a list audience in words when the API sends only its mode (non-admins)', async () => {
    renderPage(APP_USER, '/feature-requests', (api) => {
      vi.mocked(api.listBoards).mockResolvedValue({
        boards: [{ ...SERVICE, audience: { mode: 'list', domains: undefined, emails: undefined } }], viewer: APP_USER, brand_name: '',
      })
    })
    expect((await card('brd_service')).getByText('Invited domains and people')).toBeInTheDocument()
  })

  it('copies the share link and says so in a toast', async () => {
    const user = userEvent.setup()
    renderPage(APP_USER)
    await user.click((await card('brd_service')).getByRole('button', { name: 'Copy link to Customer service issues' }))
    await expect(navigator.clipboard.readText()).resolves.toBe('https://voc.example.com/board/service-board')
    expect(await screen.findByText('Link copied')).toBeInTheDocument()
  })

  it('opens a board on its own page', async () => {
    renderPage(APP_USER)
    expect((await card('brd_beta')).getByRole('link', { name: 'Open Beta feedback' })).toHaveAttribute('href', '/feature-requests/beta-board')
  })
})

describe('admin-only controls', () => {
  it('give an admin Edit (the board editor) and the gear to Boards', async () => {
    renderPage(ADMIN)
    expect(await screen.findByRole('link', { name: 'Configure boards' })).toHaveAttribute('href', '/admin/access/boards')
    expect(await editServiceBoard()).toStrictEqual(['/admin/access/boards/brd_service', '/admin/access/boards/brd_service'])
  })

  /** The page as the board admin: Edit on Customer service issues and the boards' gear are offered. */
  async function expectBoardAdminControls() {
    renderPage(ADMIN)
    expect(await openAdminMenu('brd_service', 'Customer service issues')).toContain('Edit')
    expect(screen.getByRole('link', { name: 'Configure boards' })).toBeInTheDocument()
  }

  it.each([
    ['in a workspace, to its admin who is not in the deployment\'s admins group (8.00.00)', ACME],
    ['outside a workspace, whatever the group check says, as before', null],
  ] as const)('give the server\'s board admin Edit and the gear %s', async (_where, workspace) => {
    setCurrentWorkspace(workspace)
    auth.deploymentAdmin = false
    try {
      await expectBoardAdminControls()
    } finally {
      setCurrentWorkspace(null)
      auth.deploymentAdmin = true
    }
  })

  it("lead a workspace's admin to its own boards on its settings page, Edit and the gear (8.00.00)", async () => {
    setCurrentWorkspace(ACME)
    try {
      renderPage(ADMIN)
      expect(await screen.findByRole('link', { name: 'Configure boards' })).toHaveAttribute('href', '/workspace-settings/boards')
      expect(await editServiceBoard()).toStrictEqual(['/workspace-settings/boards/brd_service', '/workspace-settings/boards/brd_service'])
    } finally {
      setCurrentWorkspace(null)
    }
  })

  it("link a workspace's admin with no boards yet to its settings page's boards", async () => {
    setCurrentWorkspace(ACME)
    try {
      await expectNoBoardsLink('Workspace settings → Feedback boards', '/workspace-settings/boards')
    } finally {
      setCurrentWorkspace(null)
    }
  })

  it('give an admin Pause and Archive on a board in use, but no Delete', async () => {
    renderPage(ADMIN)
    expect(await openAdminMenu('brd_service', 'Customer service issues')).toStrictEqual(['Copy link', 'Edit', 'Pause', 'Archive'])
    // Beside Open, the ⋯ menu alone: two buttons a row (design system rule 10).
    expect((await card('brd_service')).getAllByRole('button').map((button) => button.getAttribute('aria-label')))
      .toStrictEqual(['More actions for Customer service issues'])
  })

  it('offers Restore and Delete only once a board is archived', async () => {
    renderPage(ADMIN, '/feature-requests', archivedBoards)
    expect((await card('brd_sales')).getByText('Archived')).toBeInTheDocument()
    expect(await openAdminMenu('brd_sales', 'Sales feature requests')).toStrictEqual(['Copy link', 'Edit', 'Restore', 'Delete'])
  })

  it.each([
    ['an app user', APP_USER],
    ['a board-pool user', BOARD_USER],
    ['a board-pool viewer the API calls admin', { ...BOARD_USER, is_admin: true }],
  ] as const)('are hidden from %s', async (_who, viewer) => {
    renderPage(viewer)
    const service = await card('brd_service')
    expect(service.queryByRole('button', { name: /^More actions for/ })).not.toBeInTheDocument()
    expect(service.queryByRole('button', { name: /^(Delete|Pause|Archive)/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Configure boards' })).not.toBeInTheDocument()
  })

  it('deletes a board with requests from its card after the name is typed, then refetches the boards', async () => {
    const user = userEvent.setup()
    const board = renderPage(ADMIN, '/feature-requests', archivedBoards)
    vi.mocked(board.api.deleteBoard)
      .mockResolvedValueOnce({ done: false, deleted: 2, remaining: 1 })
      .mockResolvedValueOnce({ done: true, deleted: 1, remaining: 0 })
    await openAdminMenu('brd_sales', 'Sales feature requests')
    await user.click(screen.getByRole('menuitem', { name: 'Delete' }))
    const dialog = within(screen.getByRole('dialog'))
    expect(dialog.getByRole('button', { name: 'Delete' })).toBeDisabled()
    await user.type(dialog.getByRole('textbox', { name: 'Type the board name to confirm' }), 'Sales feature requests')
    await user.click(dialog.getByRole('button', { name: 'Delete' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    expect(vi.mocked(board.api.deleteBoard).mock.calls).toStrictEqual([['brd_sales', { withRequests: true }], ['brd_sales', { withRequests: true }]])
    await waitFor(() => expect(board.api.listBoards).toHaveBeenCalledTimes(2))
  })

  it('switches the card dialog to type-the-name when an empty-looking board has requests (409)', async () => {
    const user = userEvent.setup()
    const board = renderPage(ADMIN, '/feature-requests', archivedBoards)
    vi.mocked(board.api.deleteBoard).mockRejectedValueOnce(new ApiError(409, 'board_not_empty'))
    await openAdminMenu('brd_beta', 'Beta feedback')
    await user.click(screen.getByRole('menuitem', { name: 'Delete' }))
    await user.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Delete' }))
    expect(await screen.findByRole('textbox', { name: 'Type the board name to confirm' })).toBeInTheDocument()
    expect(board.api.deleteBoard).toHaveBeenCalledExactlyOnceWith('brd_beta')
  })

  it('links an admin with no boards yet to Administration → Privacy & access → Boards', async () => {
    await expectNoBoardsLink('Administration → Privacy & access → Boards', '/admin/access/boards')
  })
})

describe('a request known only by its id', () => {
  it('opens the request on its board, at its path', async () => {
    renderPage(APP_USER, '/feature-requests/requests/fr_9')
    expect(await screen.findByText('Board page')).toBeInTheDocument()
    expect(screen.getByTestId('search')).toHaveTextContent(/^\/feature-requests\/service-board\/fr_9$/)
  })

  it('reads a request without a board as the seeded board', async () => {
    renderPage(APP_USER, '/feature-requests/requests/fr_9', (api) => {
      vi.mocked(api.getRequest).mockResolvedValue({ request: fixtureRequest('fr_9'), supports: [] })
    })
    expect(await screen.findByText('Board page')).toBeInTheDocument()
  })

  it('says the request no longer exists when it is gone', async () => {
    renderPage(APP_USER, '/feature-requests/requests/fr_gone', (api) => {
      vi.mocked(api.getRequest).mockRejectedValue(new ApiError(404))
    })
    expect(await screen.findByRole('alert')).toHaveTextContent('This request no longer exists.')
    await waitFor(() => expect(screen.getByRole('link', { name: 'Back to the boards' })).toHaveAttribute('href', '/feature-requests'))
  })

  it('reads no request from the list\'s query (no pre-boards `?request=` link is redirected)', async () => {
    renderPage(APP_USER, '/feature-requests?request=fr_9')
    expect(await screen.findByRole('tab', { name: 'Boards' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.queryByText('Board page')).toBeNull()
  })
})

describe('the page tabs', () => {
  it('opens on Boards', async () => {
    renderPage(ADMIN)
    expect(await screen.findByRole('tab', { name: 'Boards' })).toHaveAttribute('aria-selected', 'true')
    expect(screen.queryByTestId('insights-stub')).not.toBeInTheDocument()
  })

  it('opens Insights at its path with the boards and the admin flag', async () => {
    renderPage(ADMIN, '/feature-requests/insights')
    expect(await screen.findByRole('tab', { name: 'Insights' })).toHaveAttribute('aria-selected', 'true')
    expect(await screen.findByText('3 boards, admin true')).toBeInTheDocument()
  })

  it('in a workspace opens its own Insights, with the admin’s Enrich (7.493.00: the enrich acts in the workspace)', async () => {
    setCurrentWorkspace(ACME)
    try {
      renderPage(ADMIN, '/feature-requests/insights')
      expect(await screen.findByText('3 boards, admin true')).toBeInTheDocument()
    } finally {
      setCurrentWorkspace(null)
    }
  })

  it('reads no tab from the query (no `?tab=insights` link of before is redirected)', async () => {
    renderPage(ADMIN, '/feature-requests?tab=insights')
    expect(await screen.findByRole('tab', { name: 'Boards' })).toHaveAttribute('aria-selected', 'true')
  })

  it('switches tabs by path, and leaving Insights drops its view', async () => {
    const user = userEvent.setup()
    renderPage(ADMIN, '/feature-requests/insights?board=brd_sales&days=30')
    await user.click(await screen.findByRole('tab', { name: 'Boards' }))
    expect(screen.getByTestId('search')).toHaveTextContent(/^\/feature-requests$/)
    await user.click(screen.getByRole('tab', { name: 'Insights' }))
    expect(screen.getByTestId('search')).toHaveTextContent(/^\/feature-requests\/insights$/)
  })
})
