import type { ComponentProps } from 'react'
/**
 * @fileoverview Tests for SourceCard component
 * @module pages/Settings/SourceCard.test
 */
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from 'i18next'
import { renderWithQueryClient } from '../../test/query-client'
import SourceCard from './SourceCard'
// Imported rather than restated: the subject of these assertions is the admin GATE,
// not the wording, so a later decision to translate the tooltip must not fail them.
import { ADMIN_ONLY } from '@test/adminOnly'
import type { PluginManifest, SetupInfo } from '../../plugins/types'
import { expectScheduleToggleLocked, sourceScheduleMocks } from '../Scrapers/scrapers-fixtures'
import { ConfigScopeContext } from '../../workspace/configScope'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'
import { ACME } from '@test/workspaceFixtures'
import type { RequestScope } from '../../api/baseUrl'

// Mock API
const mockGetIntegrationStatus = vi.fn<(...args: unknown[]) => unknown>()
const mockGetSourcesStatus = vi.fn<(...args: unknown[]) => unknown>()
const mockUpdateIntegrationCredentials = vi.fn<(...args: unknown[]) => unknown>()
const { enableSource: mockEnableSource, disableSource: mockDisableSource } = sourceScheduleMocks

vi.mock('../../api/client', () => ({
  api: {
    getIntegrationStatus: () => mockGetIntegrationStatus(),
    getSourcesStatus: () => mockGetSourcesStatus(),
    updateIntegrationCredentials: (source: string, creds: Record<string, string>) =>
      mockUpdateIntegrationCredentials(source, creds),
    enableSource: (source: string) => sourceScheduleMocks.enableSource(source),
    disableSource: (source: string) => sourceScheduleMocks.disableSource(source),
  },
}))

/** Inside a workspace, its admin role decides (useBrandEditRight); null: outside one, the deployment's `admins`. */
const workspaceRole = vi.hoisted((): { adminThere: boolean | null } => ({ adminThere: null }))
vi.mock('./useBrandEditRight', () => ({
  useBrandEditRight: (isDeploymentAdmin: boolean) => workspaceRole.adminThere ?? isDeploymentAdmin,
}))

// Mock S3ImportExplorer
vi.mock('../../components/S3ImportExplorer/S3ImportExplorer', () => ({
  default: () => <div data-testid="s3-import-explorer">S3 Import Explorer</div>,
}))

const MOCK_SETUP: SetupInfo = {
  title: 'Setup Instructions',
  color: 'blue',
  steps: ['Step 1', 'Step 2', 'Step 3'],
}

const mockManifest: PluginManifest = {
  id: 'test_source',
  name: 'Test Source',
  icon: 'Synthetic',
  enabled: true,
  description: 'Test source description',
  config: [
    { key: 'api_key', label: 'API Key', type: 'password', required: true, secret: true },
    { key: 'business_id', label: 'Business ID', type: 'text', placeholder: 'Enter ID', required: false, secret: false },
  ],
  webhooks: [
    { name: 'Test Webhook', events: ['created', 'updated'], docUrl: 'https://docs.example.com' },
  ],
  setup: MOCK_SETUP,
  hasIngestor: true,
  hasWebhook: true,
  hasS3Trigger: false,
}


type SourceCardProps = ComponentProps<typeof SourceCard>

/** Renders the card for an admin against the default endpoint; `overrides` replace any prop. */
function renderCard(overrides: Partial<SourceCardProps> = {}) {
  return renderWithQueryClient(<SourceCard manifest={mockManifest} apiEndpoint="https://api.example.com" isAdmin {...overrides} />)
}

/** `renderCard`, then opens the card by its header (named after the manifest). */
async function renderExpanded(overrides: Partial<SourceCardProps> = {}, header: RegExp = /test source/i) {
  const user = userEvent.setup()
  renderCard(overrides)
  await user.click(screen.getByRole('button', { name: header }))
  return user
}

/** Opens the card (as admin, save succeeding), types `apiKey` and clicks Save. */
async function saveApiKey(apiKey: string) {
  mockUpdateIntegrationCredentials.mockResolvedValue({ success: true })
  const user = await renderExpanded()
  await user.type(screen.getByPlaceholderText('Enter api key'), apiKey)
  await user.click(screen.getByRole('button', { name: /save/i }))
}

describe('SourceCard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGetIntegrationStatus.mockResolvedValue({ test_source: { configured: false } })
    mockGetSourcesStatus.mockResolvedValue({ sources: { test_source: { enabled: false } } })
  })

  describe('Header', () => {
    it('renders source name and icon', () => {
      renderCard()

      expect(screen.getByText('Test Source')).toBeInTheDocument()
      // Known manifest icons render as a lucide glyph inside the icon tile, not as raw emoji.
      const tile = screen.getByTestId('source-icon')
      expect(tile.querySelector('svg')).not.toBeNull()
    })

    it('wraps a long source name instead of cutting it off (it has no tooltip)', () => {
      renderCard()
      const name = screen.getByText('Test Source')
      expect(name).not.toHaveClass('truncate')
      expect(name).toHaveClass('break-words')
    })

    it('renders a fallback icon, never the raw manifest string, for an unknown icon word', () => {
      renderCard({ manifest: { ...mockManifest, icon: 'Satellite' } })

      const tile = screen.getByTestId('source-icon')
      expect(tile).toHaveTextContent('')
      expect(tile.querySelector('svg')).not.toBeNull()
    })

    it('names the enable switch after the source and exposes the expand state', async () => {
      const user = userEvent.setup()
      renderCard()

      expect(screen.getByRole('checkbox', { name: /Test Source Disabled/i })).toBeInTheDocument()
      const expand = screen.getByRole('button', { name: /test source/i })
      expect(expand).toHaveAttribute('aria-expanded', 'false')
      await user.click(expand)
      expect(expand).toHaveAttribute('aria-expanded', 'true')
    })

    it('has no icon-only button without a name in its header row', () => {
      const { container } = renderCard()
      const unnamed = [...container.querySelectorAll('button')].filter((button) => button.textContent.trim() === '' && !button.hasAttribute('aria-label'))
      expect(unnamed).toStrictEqual([])
    })

    it('renders description when provided', () => {
      renderCard()

      expect(screen.getByText('Test source description')).toBeInTheDocument()
    })

    it('shows connected badge when source is configured', async () => {
      mockGetIntegrationStatus.mockResolvedValue({ test_source: { configured: true } })

      renderCard()

      await waitFor(() => {
        expect(screen.getByText('Connected')).toBeInTheDocument()
      })
    })

    it('shows enabled/disabled toggle', () => {
      renderCard()

      expect(screen.getByRole('checkbox')).toBeInTheDocument()
      expect(screen.getByText('Disabled')).toBeInTheDocument()
    })

    it('does not call getIntegrationStatus when isAdmin is false', async () => {
      renderCard({ isAdmin: false })

      // Give the query time to fire if it were going to.
      await new Promise((resolve) => setTimeout(resolve, 50))

      expect(mockGetIntegrationStatus).not.toHaveBeenCalled()
    })
  })

  describe('Expand/Collapse', () => {
    it('expands card when header is clicked', async () => {
      await renderExpanded()

      expect(screen.getByText('Connection settings')).toBeInTheDocument()
      // An ordinary source's token stays in view, not under Advanced.
      expect(screen.getByText('Connection settings').closest('details')).toBeNull()
    })

    // Live finding: the web scraper card showed "Scraper Configurations (JSON)" up front.
    it('keeps the web scraper\'s raw configuration under a collapsed Advanced', async () => {
      await renderExpanded({ manifest: { ...mockManifest, id: 'webscraper', name: 'Web Scraper' } }, /web scraper/i)

      const advanced = screen.getByText('Advanced').closest('details')
      expect(advanced).not.toHaveAttribute('open')
      expect(advanced).toContainElement(screen.getByText('Connection settings'))
    })

    it('shows webhooks section when expanded', async () => {
      await renderExpanded()

      expect(screen.getByText('Webhooks')).toBeInTheDocument()
      expect(screen.getByText('Test Webhook')).toBeInTheDocument()
    })

    it('shows setup instructions when expanded', async () => {
      await renderExpanded()

      expect(screen.getByText('Setup Instructions')).toBeInTheDocument()
      expect(screen.getByText('Step 1')).toBeInTheDocument()
    })
  })

  describe('Enable/Disable Toggle', () => {
    it('enables source when toggle is clicked', async () => {
      const user = userEvent.setup()
      mockEnableSource.mockResolvedValue({ enabled: true })

      renderCard()

      await user.click(screen.getByRole('checkbox'))

      await waitFor(() => {
        expect(mockEnableSource).toHaveBeenCalledWith('test_source')
      })
    })

    it('disables source when toggle is unchecked', async () => {
      const user = userEvent.setup()
      mockGetSourcesStatus.mockResolvedValue({ sources: { test_source: { enabled: true } } })
      mockDisableSource.mockResolvedValue({ enabled: false })

      renderCard()

      await waitFor(() => {
        expect(screen.getByRole('checkbox')).toBeChecked()
      })

      await user.click(screen.getByRole('checkbox'))

      await waitFor(() => {
        expect(mockDisableSource).toHaveBeenCalledWith('test_source')
      })
    })

    it('disables toggle when no API endpoint', () => {
      renderCard({ apiEndpoint: '' })

      expect(screen.getByRole('checkbox')).toBeDisabled()
    })

    /**
     * The Enabled toggle calls `PUT /sources/{source}/enable|disable`, which is
     * admin-gated server-side. It shipped enabled for a non-admin: rendered with
     * `isAdmin={false}` the checkbox was not disabled and one click issued one
     * `enableSource` call, whose 403 `toggleEnabled`'s empty `catch` swallows — so
     * the checkbox silently reverted with no message.
     *
     * This is the only UI entrance to those two routes outside the Scrapers modal.
     * The two cases assert the REQUEST is not issued, not merely that `disabled` is
     * present, matching `Scrapers/AppConfigComponents.test.tsx`; the surrounding
     * `isAdmin={true}` cases above are the positive control, so disabling the toggle
     * for everyone cannot pass.
     */
    describe('when the user is not an admin', () => {
      it('disables the toggle and issues no request when it is clicked', async () => {
        const user = userEvent.setup()

        renderCard({ isAdmin: false })

        // The observable that matters: no 403 was provoked.
        await expectScheduleToggleLocked(user)
      })

      it('explains why the toggle is disabled', () => {
        renderCard({ isAdmin: false })

        // On the label, the switch's visible part (its input is the sr-only peer).
        expect(screen.getByRole('checkbox').closest('label')).toHaveAccessibleDescription(ADMIN_ONLY)
      })

      it('gives the toggle no admin-only reason for an admin', () => {
        /** Non-vacuity for the case above: a title rendered unconditionally would
         *  satisfy it while telling an admin their access is refused. */
        renderCard()

        expect(screen.getByRole('checkbox').closest('label')).not.toHaveAccessibleDescription(ADMIN_ONLY)
      })
    })
  })

  // A plugin whose manifest declares no schedule has no rule: GET /sources/status says `exists: false`, and the
  // switch it used to show answered 500 (now 400, integrations_handler require_schedule) when flipped.
  describe('a source without a schedule', () => {
    it('says an S3 import runs on upload, with no switch to flip', async () => {
      mockGetSourcesStatus.mockResolvedValue({ sources: { s3_import: { enabled: false, exists: false } } })
      renderCard({ manifest: { ...mockManifest, id: 's3_import', name: 'S3 Bulk Import', hasS3Trigger: true } })

      expect(await screen.findByText('Runs on upload')).toBeInTheDocument()
      expect(screen.queryByRole('checkbox')).not.toBeInTheDocument()
      expect(screen.queryByText('Disabled')).not.toBeInTheDocument()
    })

    it('says any other one runs on demand, and never asks to enable it', async () => {
      mockGetSourcesStatus.mockResolvedValue({ sources: { test_source: { enabled: false, exists: false } } })
      renderCard()

      expect(await screen.findByText('Runs on demand — no schedule')).toBeInTheDocument()
      expect(screen.queryByRole('checkbox')).not.toBeInTheDocument()
      expect(mockEnableSource).not.toHaveBeenCalled()
    })

    it('the control: a source with a rule keeps its switch', async () => {
      mockGetSourcesStatus.mockResolvedValue({ sources: { test_source: { enabled: true, exists: true } } })
      renderCard()

      await waitFor(() => { expect(screen.getByRole('checkbox')).toBeChecked() })
      expect(screen.queryByText(/Runs on/)).not.toBeInTheDocument()
    })
  })

  describe('Credentials Section', () => {
    it('renders credential fields', async () => {
      await renderExpanded()

      expect(screen.getByText('API Key')).toBeInTheDocument()
      expect(screen.getByText('Business ID')).toBeInTheDocument()
      expect(screen.getByPlaceholderText('Enter api key')).toBeInTheDocument()
      expect(screen.getByPlaceholderText('Enter ID')).toBeInTheDocument()
    })

    it('toggles password visibility', async () => {
      const user = await renderExpanded()

      const apiKeyInput = screen.getByPlaceholderText('Enter api key')
      expect(apiKeyInput).toHaveAttribute('type', 'password')

      await user.click(screen.getByRole('button', { name: /show/i }))

      expect(apiKeyInput).toHaveAttribute('type', 'text')
    })

    it('saves credentials when save button is clicked', async () => {
      await saveApiKey('secret-key')

      await waitFor(() => {
        expect(mockUpdateIntegrationCredentials).toHaveBeenCalledWith('test_source', { api_key: 'secret-key' })
      })
    })

    it('says "Saved" after saving, until the credentials are edited again (no timer)', async () => {
      await saveApiKey('secret-key')

      expect(await screen.findByText('Saved')).toHaveAttribute('role', 'status')
      await userEvent.type(screen.getByPlaceholderText('Enter api key'), 'x')
      expect(screen.queryByText('Saved')).not.toBeInTheDocument()
    })

    /**
     * `Save to Secrets Manager` calls `PUT /integrations/{source}/credentials`,
     * which `require_admin` gates server-side. Unlike the Enabled toggle above,
     * that route was ALREADY gated before this PR, so the button has always
     * behaved this way — measured before the fix, as a non-admin: `disabled` was
     * false, there was no `title`, one click issued 1 `updateIntegrationCredentials`
     * call, and because `updateCredentialsMutation` has an `onSuccess` but no
     * `onError` the 403 rendered nothing at all. The button simply never became
     * `Saved!`, so a non-admin typed a credential and got no indication it was
     * refused — the same silent-discard shape `ScraperEditor`'s Save had.
     *
     * This was the last ungated UI entrance to an admin-gated route.
     *
     * The first case asserts the REQUEST is not issued rather than only that
     * `disabled` is present, matching the toggle cases above and
     * `Scrapers/AppConfigComponents.test.tsx`. The `isAdmin={true}` cases above
     * ('saves credentials when save button is clicked') are its positive control,
     * so disabling Save for everyone cannot pass.
     */
    describe('when the user is not an admin', () => {
      /** Expand the card and enter a credential, so Save's only remaining
       *  disable reason is the admin gate — `Object.keys(credentials).length === 0`
       *  disables it on an untouched form regardless of who is looking. */
      async function expandAndType(user: ReturnType<typeof userEvent.setup>, isAdmin: boolean) {
        renderCard({ isAdmin })
        await user.click(screen.getByRole('button', { name: /test source/i }))
        await user.type(screen.getByPlaceholderText('Enter api key'), 'secret-key')
        return screen.getByRole('button', { name: /save/i })
      }

      it('turns save off, focusable, and issues no credential write when it is clicked', async () => {
        const user = userEvent.setup()
        const save = await expandAndType(user, false)

        expect(save).toHaveAttribute('aria-disabled', 'true')

        await user.click(save)

        // The observable that matters: no 403 was provoked, so there is no
        // silently-swallowed failure to present as success.
        expect(mockUpdateIntegrationCredentials).not.toHaveBeenCalled()
      })

      it('explains why save is disabled', async () => {
        const user = userEvent.setup()
        const save = await expandAndType(user, false)

        expect(save).toHaveAccessibleDescription(ADMIN_ONLY)
      })

      it('gives save no admin-only reason for an admin', async () => {
        /** Non-vacuity for the case above: a title rendered unconditionally would
         *  satisfy it while telling an administrator their access is refused. */
        const user = userEvent.setup()
        const save = await expandAndType(user, true)

        expect(save).not.toHaveAccessibleDescription(ADMIN_ONLY)
      })

      it('leaves the credential fields editable and gates only Save', async () => {
        /** The gate's BOUNDARY, not the gate. A non-admin can already read these
         *  fields — `GET /integrations/status` is what is admin-gated, not the
         *  form — so freezing them would hide state rather than protect it. And
         *  without this, "disable everything for a non-admin" would pass every
         *  case above.
         *
         *  Save is asserted to be the ONLY control carrying the admin-only
         *  reason, which is what pins the gate's extent. */
        const user = userEvent.setup()
        mockGetIntegrationStatus.mockResolvedValue({ test_source: { configured: true } })
        await expandAndType(user, false)

        expect(screen.getByPlaceholderText('Enter api key')).toBeEnabled()
        expect(screen.getByPlaceholderText('Enter ID')).toBeEnabled()

        // Show/Hide is a local view toggle: it stays usable and, unlike Save,
        // carries no admin-only reason.
        const show = screen.getByRole('button', { name: /show/i })
        expect(show).toBeEnabled()
        expect(show).not.toHaveAccessibleDescription(ADMIN_ONLY)
      })
    })
  })

  describe('Webhooks Section', () => {
    it('displays webhook URL', async () => {
      await renderExpanded({ apiEndpoint: 'https://api.example.com/' })

      expect(screen.getByText('https://api.example.com/webhooks/test_source')).toBeInTheDocument()
    })

    it('copies webhook URL to clipboard', async () => {
      const user = await renderExpanded({ apiEndpoint: 'https://api.example.com/' })

      await user.click(screen.getByRole('button', { name: 'Copy webhook URL' }))

      // user-event's clipboard stub records what the card wrote.
      expect(await navigator.clipboard.readText()).toBe('https://api.example.com/webhooks/test_source')
    })

    describe("in a workspace (8.00.00): the scope's own endpoint", () => {
      afterEach(() => { setCurrentWorkspace(null) })

      async function expandIn(scope: RequestScope) {
        setCurrentWorkspace(ACME)
        const user = userEvent.setup()
        renderWithQueryClient(
          <ConfigScopeContext.Provider value={scope}>
            <SourceCard manifest={mockManifest} apiEndpoint="https://api.example.com/" isAdmin />
          </ConfigScopeContext.Provider>)
        await user.click(screen.getByRole('button', { name: /test source/i }))
        return user
      }

      it("shows and copies the workspace's endpoint in its scope", async () => {
        const user = await expandIn('workspace')
        const url = `https://api.example.com/webhooks/test_source/${ACME.id}`
        expect(screen.getByText(url)).toBeInTheDocument()
        await user.click(screen.getByRole('button', { name: 'Copy webhook URL' }))
        expect(await navigator.clipboard.readText()).toBe(url)
      })

      it("shows the deployment's endpoint in the deployment's scope", async () => {
        await expandIn('deployment')
        expect(screen.getByText('https://api.example.com/webhooks/test_source')).toBeInTheDocument()
        expect(screen.queryByText(/webhooks\/test_source\/ws_/)).not.toBeInTheDocument()
      })
    })

    it('shows documentation link when provided', async () => {
      await renderExpanded()

      const docsLink = screen.getByRole('link', { name: /docs/i })
      expect(docsLink).toHaveAttribute('href', 'https://docs.example.com')
    })
  })

  describe('S3 Import Source', () => {
    const s3Manifest: PluginManifest = {
      id: 's3_import',
      name: 'S3 Import',
      icon: 'Package',
      enabled: true,
      config: [],
      hasIngestor: true,
      hasWebhook: false,
      hasS3Trigger: true,
    }

    it('renders S3ImportExplorer for an admin', async () => {
      await renderExpanded({ manifest: s3Manifest }, /s3 bulk import/i)

      expect(screen.getByTestId('s3-import-explorer')).toBeInTheDocument()
    })

    it('shows a non-admin the admin-only notice instead of the explorer (every /s3-import route is admin-only)', async () => {
      await renderExpanded({ manifest: s3Manifest, isAdmin: false }, /s3 bulk import/i)

      expect(screen.queryByTestId('s3-import-explorer')).not.toBeInTheDocument()
      const notice = screen.getByText(i18n.t('components:s3Import.adminOnly'))
      expect(notice).toBeVisible()
    })

    // The S3 import API acts in the workspace the header names, for its admins (7.86.00): in the workspace scope the
    // workspace's admin role decides, in the deployment's scope the deployment's `admins` group, as before.
    describe('in a place', () => {
      afterEach(() => { workspaceRole.adminThere = null })

      async function openIn(scope: RequestScope, isAdmin: boolean) {
        const user = userEvent.setup()
        renderWithQueryClient(
          <ConfigScopeContext.Provider value={scope}>
            <SourceCard manifest={s3Manifest} apiEndpoint="https://api.example.com" isAdmin={isAdmin} />
          </ConfigScopeContext.Provider>)
        await user.click(screen.getByRole('button', { name: /s3 bulk import/i }))
      }

      it("shows a workspace's admin who is no deployment admin the explorer in the workspace scope", async () => {
        workspaceRole.adminThere = true
        await openIn('workspace', false)
        expect(screen.getByTestId('s3-import-explorer')).toBeInTheDocument()
      })

      it("shows a deployment admin who is only a viewer of the workspace the admin-only notice there", async () => {
        workspaceRole.adminThere = false
        await openIn('workspace', true)
        expect(screen.queryByTestId('s3-import-explorer')).not.toBeInTheDocument()
        expect(screen.getByText(i18n.t('components:s3Import.adminOnly'))).toBeVisible()
      })

      it("keeps the deployment scope to the deployment's admins, whatever the workspace role", async () => {
        workspaceRole.adminThere = false
        await openIn('deployment', true)
        expect(screen.getByTestId('s3-import-explorer')).toBeInTheDocument()
      })

      it("refuses the deployment scope to a workspace's admin who is no deployment admin", async () => {
        workspaceRole.adminThere = true
        await openIn('deployment', false)
        expect(screen.queryByTestId('s3-import-explorer')).not.toBeInTheDocument()
        expect(screen.getByText(i18n.t('components:s3Import.adminOnly'))).toBeVisible()
      })
    })
  })

  // frontend-27: in the workspace's scope the integration routes need the caller's admin role THERE
  // (integrations_handler.py: the deployment's `admins` grants nothing); the card's status read and Save follow it.
  describe("the credentials in the workspace's scope", () => {
    afterEach(() => { workspaceRole.adminThere = null })

    async function openWorkspaceCard(isAdmin: boolean) {
      const user = userEvent.setup()
      renderWithQueryClient(
        <ConfigScopeContext.Provider value="workspace">
          <SourceCard manifest={mockManifest} apiEndpoint="https://api.example.com" isAdmin={isAdmin} />
        </ConfigScopeContext.Provider>)
      await user.click(screen.getByRole('button', { name: /test source/i }))
      await user.type(screen.getByPlaceholderText('Enter api key'), 'secret-key')
      return { user, save: screen.getByRole('button', { name: /save/i }) }
    }

    it("lets a workspace's admin who is no deployment admin read the status and save", async () => {
      workspaceRole.adminThere = true
      mockUpdateIntegrationCredentials.mockResolvedValue({ success: true })
      const { user, save } = await openWorkspaceCard(false)
      expect(save).not.toHaveAttribute('aria-disabled')
      await user.click(save)
      expect(mockUpdateIntegrationCredentials).toHaveBeenCalledExactlyOnceWith('test_source', { api_key: 'secret-key' })
      expect(mockGetIntegrationStatus).toHaveBeenCalledWith()
    })

    it('gates Save and reads no status for a deployment admin who is only an editor of the workspace', async () => {
      workspaceRole.adminThere = false
      const { user, save } = await openWorkspaceCard(true)
      expect(save).toHaveAttribute('aria-disabled', 'true')
      await user.click(save)
      expect(mockUpdateIntegrationCredentials).not.toHaveBeenCalled()
      expect(mockGetIntegrationStatus).not.toHaveBeenCalled()
    })

    it('says a refused save in words, never nothing', async () => {
      workspaceRole.adminThere = true
      mockUpdateIntegrationCredentials.mockRejectedValue(new Error('API Error: 403'))
      const { user, save } = await openWorkspaceCard(false)
      await user.click(save)
      expect(await screen.findByRole('alert')).toHaveTextContent('Could not save these settings. Try again.')
    })
  })

  describe('Setup Instructions panel', () => {
    // Labels vs status (design-system rule 15): the manifest's `setup.color` names a
    // plugin, not a state, so every plugin's instructions sit in the same neutral panel.
    it('is neutral for the default colour', async () => {
      await renderExpanded()

      const instructionsSection = screen.getByText('Setup Instructions').closest('div')
      expect(instructionsSection).toHaveClass('bg-bg-accent', 'border-border')
      expect(instructionsSection?.className).not.toMatch(/bg-(?:info|warn|ok|aim)-subtle/)
    })

    it('stays neutral when the manifest asks for orange', async () => {
      const user = userEvent.setup()
      const orangeManifest: PluginManifest = {
        ...mockManifest,
        setup: { ...MOCK_SETUP, color: 'orange' },
      }

      renderCard({ manifest: orangeManifest })

      await user.click(screen.getByRole('button', { name: /test source/i }))

      const instructionsSection = screen.getByText('Setup Instructions').closest('div')
      expect(instructionsSection).toHaveClass('bg-bg-accent', 'border-border')
      expect(instructionsSection?.className).not.toMatch(/warn/)
    })
  })

  describe('Multiline Fields', () => {
    it('renders textarea for multiline fields', async () => {
      const user = userEvent.setup()
      const multilineManifest: PluginManifest = {
        id: 'test_source',
        name: 'Test',
        icon: 'Synthetic',
        enabled: true,
        config: [{ key: 'config', label: 'Config', type: 'textarea', placeholder: 'Enter config', required: false, secret: false }],
        hasIngestor: true,
        hasWebhook: false,
        hasS3Trigger: false,
      }

      renderCard({ manifest: multilineManifest })

      await user.click(screen.getByRole('button', { name: /test/i }))

      const textarea = screen.getByPlaceholderText('Enter config')
      expect(textarea.tagName.toLowerCase()).toBe('textarea')
    })
  })
})

describe('SourceCard — one /sources/status call per page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGetIntegrationStatus.mockResolvedValue({})
  })

  it('shares one status read across every card, each card showing its own entry', async () => {
    // Production made 5 identical calls on the plugins tab, one per card,
    // queuing from 1.5 s to 4.0 s (QA perf track).
    mockGetSourcesStatus.mockResolvedValue({ sources: { test_source: { enabled: true }, other_source: { enabled: false } } })
    const other: PluginManifest = { ...mockManifest, id: 'other_source', name: 'Other Source' }

    renderWithQueryClient(
      <>
        <SourceCard manifest={mockManifest} apiEndpoint="https://api.example.com" isAdmin />
        <SourceCard manifest={other} apiEndpoint="https://api.example.com" isAdmin />
      </>,
    )

    await waitFor(() => {
      expect(screen.getAllByRole('checkbox')[0]).toBeChecked()
    })
    expect(screen.getAllByRole('checkbox')[1]).not.toBeChecked()
    expect(mockGetSourcesStatus).toHaveBeenCalledExactlyOnceWith()
  })
})
