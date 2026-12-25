import {
  describe, it, expect, vi, beforeEach,
} from 'vitest'
import {
  render, screen, waitFor,
} from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createQueryWrapper } from '../Categories/categories-fixtures'
import { sourceRunMocks } from './scrapers-fixtures'
import GeneratorConfigModal from './GeneratorConfigModal'
// Imported rather than restated — see PluginConfigModal.test.tsx for the reason.
import { ADMIN_ONLY } from '@test/adminOnly'
import type { PluginManifest } from '../../plugins/types'

const mockGetIntegrationCredentials = vi.fn<(...args: unknown[]) => unknown>()
const mockUpdateIntegrationCredentials = vi.fn<(...args: unknown[]) => unknown>()

vi.mock('../../api/client', () => ({
  api: {
    getIntegrationCredentials: (s: string, keys: string[]) => mockGetIntegrationCredentials(s, keys),
    updateIntegrationCredentials: (s: string, creds: Record<string, string>) => mockUpdateIntegrationCredentials(s, creds),
    runSource: (s: string) => sourceRunMocks.runSource(s),
    getSourceRunStatus: (s: string) => sourceRunMocks.getSourceRunStatus(s),
  },
}))

const createWrapper = () => createQueryWrapper()

const plugin: PluginManifest = {
  id: 'synthetic_reviews',
  name: 'Synthetic Data Review Generator',
  icon: 'Synthetic',
  description: 'Generate realistic synthetic customer reviews with AI.',
  category: 'synthetic',
  config: [
    {
      key: 'company_name', label: 'Company / Brand Name', type: 'text', required: true, placeholder: 'Acme Corp', secret: false,
    },
    {
      key: 'product_name', label: 'Product / Service Name', type: 'text', required: true, placeholder: 'Acme App', secret: false,
    },
    {
      key: 'num_reviews', label: 'Number of Reviews', type: 'text', required: false, placeholder: '10', secret: false,
    },
  ],
  setup: {
    title: 'Synthetic Setup', color: 'blue', steps: ['Step 1'],
  },
  hasIngestor: true,
  hasWebhook: false,
  hasS3Trigger: false,
  version: '1.0.0',
  enabled: true,
}

describe('GeneratorConfigModal', () => {
  const onClose = vi.fn()

  /** Renders the modal for an admin; returns the user that drives it. */
  const renderForAdmin = () => {
    const user = userEvent.setup()
    render(<GeneratorConfigModal plugin={plugin} onClose={onClose} isAdmin={true} />, { wrapper: createWrapper() })
    return user
  }

  beforeEach(() => {
    vi.clearAllMocks()
    mockGetIntegrationCredentials.mockResolvedValue({})
    mockUpdateIntegrationCredentials.mockResolvedValue({ success: true })
    sourceRunMocks.runSource.mockResolvedValue({
      success: true, message: 'Triggered', source: 'synthetic_reviews', execution_id: 'e1',
    })
    sourceRunMocks.getSourceRunStatus.mockResolvedValue({ source: 'synthetic_reviews', status: 'running', items_found: 0 })
  })

  it('renders the plugin name and config fields from the manifest', () => {
    render(<GeneratorConfigModal plugin={plugin} onClose={onClose} isAdmin={true} />, { wrapper: createWrapper() })
    expect(screen.getByText('Synthetic Data Review Generator')).toBeInTheDocument()
    expect(screen.getByText('Company / Brand Name')).toBeInTheDocument()
    expect(screen.getByText('Product / Service Name')).toBeInTheDocument()
  })

  it('disables Generate until required fields are filled', () => {
    render(<GeneratorConfigModal plugin={plugin} onClose={onClose} isAdmin={true} />, { wrapper: createWrapper() })
    expect(screen.getByRole('button', { name: /generat/i })).toBeDisabled()
  })

  it('saves config and triggers a run when Generate is clicked', async () => {
    const user = renderForAdmin()

    await user.type(screen.getByPlaceholderText('Acme Corp'), 'Acme Corp')
    await user.type(screen.getByPlaceholderText('Acme App'), 'Acme App')

    const generateButton = screen.getByRole('button', { name: /generat/i })
    expect(generateButton).not.toBeDisabled()
    await user.click(generateButton)

    await waitFor(() => {
      expect(mockUpdateIntegrationCredentials).toHaveBeenCalledWith(
        'synthetic_reviews',
        expect.objectContaining({ company_name: 'Acme Corp', product_name: 'Acme App' }),
      )
    })
    expect(sourceRunMocks.runSource).toHaveBeenCalledWith('synthetic_reviews')
  })

  it('calls onClose when the Close button is clicked', async () => {
    const user = renderForAdmin()
    await user.click(screen.getByRole('button', { name: /close/i }))
    expect(onClose).toHaveBeenCalledTimes(1)
  })

  it('disables Generate button and does not issue credentials query when isAdmin is false', async () => {
    render(<GeneratorConfigModal plugin={plugin} onClose={onClose} isAdmin={false} />, { wrapper: createWrapper() })

    // The Generate button is off for non-admins regardless of field state (aria-disabled: it says why).
    const generateButton = screen.getByRole('button', { name: /generat/i })
    expect(generateButton).toHaveAttribute('aria-disabled', 'true')
    expect(generateButton).toHaveAccessibleDescription(ADMIN_ONLY)

    // Give queries time to fire if they were going to.
    await new Promise((resolve) => setTimeout(resolve, 50))
    expect(mockGetIntegrationCredentials).not.toHaveBeenCalled()
  })
})
