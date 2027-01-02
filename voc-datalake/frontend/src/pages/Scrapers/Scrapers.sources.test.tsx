/**
 * @fileoverview The Data sources page's other entrances: the API endpoint missing, Refresh, a plugin's dialog opened
 * from New Source (with or without a preset page) or from an app's Edit, removing an app after a confirmation, an
 * app's run, the generator, and the paste / JSON / CSV imports (each upload's close refreshes the import history).
 */
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import i18n from 'i18next'
import { createQueryWrapper } from '../Categories/categories-fixtures'
import { accountTabPath } from '../Account/accountSections'
import type { PluginManifest } from '../../plugins/types'

const mockDeleteAppConfig = vi.fn<(pluginId: string, appId: string) => Promise<unknown>>()
const mockRunSource = vi.fn<(pluginId: string, appIdentifier: string) => Promise<unknown>>()
vi.mock('../../api/client', () => ({
  api: {
    deleteAppConfig: (pluginId: string, appId: string) => mockDeleteAppConfig(pluginId, appId),
    runSource: (pluginId: string, appIdentifier: string) => mockRunSource(pluginId, appIdentifier),
  },
}))

const mockGetScrapers = vi.fn<() => Promise<unknown>>()
vi.mock('../../api/scrapersApi', () => ({ scrapersApi: { getScrapers: () => mockGetScrapers() } }))

const endpoint = { value: 'https://api.example.com' }
vi.mock('../../store/configStore', () => ({ useConfigStore: () => ({ config: { apiEndpoint: endpoint.value } }) }))

vi.mock('../../store/authStore', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../store/authStore')>(),
  useIsAdmin: () => true,
}))

const mockSetManualImportOpen = vi.fn<(open: boolean) => void>()
vi.mock('../../store/manualImportStore', () => ({
  useManualImportStore: () => ({ setIsModalOpen: mockSetManualImportOpen, isModalOpen: false }),
}))

const mockRefreshHistory = vi.fn<() => void>()
vi.mock('../../api/importHistoryApi', async (importOriginal) => ({
  ...await importOriginal<typeof import('../../api/importHistoryApi')>(),
  useRefreshImportHistory: () => mockRefreshHistory,
}))

const iosPlugin: PluginManifest = {
  id: 'app_reviews_ios', name: 'iOS App Reviews', icon: 'iOS', config: [],
  hasIngestor: true, hasWebhook: false, hasS3Trigger: false, enabled: true,
}
vi.mock('../../plugins', () => ({
  getPluginManifests: () => [iosPlugin],
  getSyntheticPlugins: () => [],
}))

vi.mock('./AppConfigList', () => ({
  default: ({ plugins, onEditPlugin, onDeleteApp, onRunApp }: {
    plugins: PluginManifest[]
    onEditPlugin: (p: PluginManifest, appId: string) => void
    onDeleteApp: (pluginId: string, appId: string) => void
    onRunApp: (pluginId: string, appIdentifier: string) => Promise<unknown>
  }) => (
    <div>
      {plugins.map((p) => (
        <div key={p.id}>
          <button onClick={() => onEditPlugin(p, 'app-1')}>Edit app</button>
          <button onClick={() => onDeleteApp(p.id, 'app-1')}>Delete app</button>
          <button onClick={() => { void onRunApp(p.id, '123456') }}>Run app</button>
        </div>
      ))}
    </div>
  ),
}))

vi.mock('./TemplateSelector', () => ({
  default: ({ onSelectPlugin, onSelectGenerator, onManualImport, onJsonUpload, onCsvUpload }: {
    onSelectPlugin: (plugin: PluginManifest, preset?: Readonly<Record<string, string>>) => void
    onSelectGenerator: (plugin: PluginManifest) => void
    onManualImport: () => void
    onJsonUpload: () => void
    onCsvUpload: () => void
  }) => (
    <div data-testid="template-selector">
      <button onClick={() => onSelectPlugin(iosPlugin)}>Pick plugin</button>
      <button onClick={() => onSelectPlugin(iosPlugin, { method: 'bedrock_web_search' })}>Pick preset page</button>
      <button onClick={() => onSelectGenerator(iosPlugin)}>Pick generator</button>
      <button onClick={onManualImport}>Paste reviews</button>
      <button onClick={onJsonUpload}>Upload JSON</button>
      <button onClick={onCsvUpload}>Upload CSV</button>
    </div>
  ),
}))

vi.mock('./PluginConfigModal', () => ({
  default: ({ plugin, focusAppId, addPreset, onClose }: {
    plugin: PluginManifest
    focusAppId?: string
    addPreset?: Readonly<Record<string, string>>
    onClose: () => void
  }) => (
    <div role="dialog" aria-label={`${plugin.name} settings`}>
      <p>{`focus: ${focusAppId ?? 'none'}`}</p>
      <p>{`preset: ${JSON.stringify(addPreset ?? null)}`}</p>
      <button onClick={onClose}>Close plugin</button>
    </div>
  ),
}))

vi.mock('./GeneratorConfigModal', () => ({
  default: ({ plugin, onClose }: { plugin: PluginManifest; onClose: () => void }) => (
    <div role="dialog" aria-label={`${plugin.name} generator`}><button onClick={onClose}>Close generator</button></div>
  ),
}))

/** An upload dialog double: shown while open, with its own Close. */
function uploadDouble(label: string) {
  return {
    default: ({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) => (isOpen
      ? <div role="dialog" aria-label={label}><button onClick={onClose}>{`Close ${label}`}</button></div>
      : null),
  }
}
vi.mock('./JsonUploadModal', () => uploadDouble('JSON upload'))
vi.mock('./CsvUploadModal', () => uploadDouble('CSV upload'))
vi.mock('./ManualImportModal', () => ({ default: () => null }))
vi.mock('./ImportHistory', () => ({ default: () => null }))

import Scrapers from './Scrapers'

const S = (key: string) => i18n.t(key, { ns: 'scrapers' })

async function renderPage() {
  const user = userEvent.setup()
  render(<Scrapers />, { wrapper: createQueryWrapper(['/scrapers']) })
  await screen.findByText(S('empty.title'))
  return user
}

/** Render the page, open New Source and press `choice` in the selector. */
async function choose(choice: string) {
  const user = await renderPage()
  await user.click(screen.getByRole('button', { name: S('newSource') }))
  await user.click(within(screen.getByTestId('template-selector')).getByRole('button', { name: choice }))
  return user
}

beforeEach(() => {
  endpoint.value = 'https://api.example.com'
  mockGetScrapers.mockResolvedValue({ scrapers: [] })
  mockDeleteAppConfig.mockResolvedValue({ success: true })
  mockRunSource.mockResolvedValue({ success: true })
})

describe('Scrapers without an API endpoint', () => {
  it('asks to configure the endpoint first and links to the preferences', () => {
    endpoint.value = ''
    render(<Scrapers />, { wrapper: createQueryWrapper(['/scrapers']) })
    expect(screen.getByText(S('configureApiFirst'))).toBeInTheDocument()
    expect(screen.getByRole('link', { name: i18n.t('goToSettings', { ns: 'common' }) }))
      .toHaveAttribute('href', accountTabPath('preferences'))
    expect(mockGetScrapers.mock.calls).toStrictEqual([])
  })
})

describe('Scrapers header', () => {
  // (an admin's Refresh and Import a file share the header's More menu: two buttons a row, rule 10)
  const MORE = i18n.t('actions.more', { ns: 'common' })

  it('reads the sources again on Refresh', async () => {
    const user = await renderPage()
    await user.click(screen.getByRole('button', { name: MORE }))
    await user.click(screen.getByRole('menuitem', { name: S('refresh') }))
    await waitFor(() => expect(mockGetScrapers).toHaveBeenCalledTimes(2))
  })

  it('offers the import wizard to an admin', async () => {
    const user = await renderPage()
    await user.click(screen.getByRole('button', { name: MORE }))
    expect(screen.getByRole('menuitem', { name: S('importWizard.open') })).toHaveAttribute('href', '/scrapers/import')
  })
})

describe('Scrapers plugin dialog', () => {
  it('opens a plugin picked in New Source with no focus and no preset, closing the selector', async () => {
    await choose('Pick plugin')
    const dialog = within(screen.getByRole('dialog', { name: 'iOS App Reviews settings' }))
    expect(dialog.getByText('focus: none')).toBeInTheDocument()
    expect(dialog.getByText('preset: null')).toBeInTheDocument()
    expect(screen.queryByTestId('template-selector')).not.toBeInTheDocument()
  })

  it('opens the add form with the preset a source tile carries', async () => {
    await choose('Pick preset page')
    expect(screen.getByText('preset: {"method":"bedrock_web_search"}')).toBeInTheDocument()
  })

  it('opens an app\'s Edit focused on that app', async () => {
    const user = await renderPage()
    await user.click(screen.getByRole('button', { name: 'Edit app' }))
    const dialog = within(screen.getByRole('dialog', { name: 'iOS App Reviews settings' }))
    expect(dialog.getByText('focus: app-1')).toBeInTheDocument()
    expect(dialog.getByText('preset: null')).toBeInTheDocument()
  })

  it('closes the plugin dialog', async () => {
    const user = await choose('Pick plugin')
    await user.click(screen.getByRole('button', { name: 'Close plugin' }))
    expect(screen.queryByRole('dialog', { name: 'iOS App Reviews settings' })).not.toBeInTheDocument()
  })
})

describe('Scrapers app actions', () => {
  /** Render the page and press the app's Delete: the confirmation it opens. */
  async function askToDeleteApp() {
    const user = await renderPage()
    await user.click(screen.getByRole('button', { name: 'Delete app' }))
    return { user, dialog: screen.getByRole('dialog', { name: S('appCard.deleteConfirmTitle') }) }
  }

  it('asks before removing an app', async () => {
    const { dialog } = await askToDeleteApp()
    expect(within(dialog).getByText(S('appCard.deleteConfirmMessage'))).toBeInTheDocument()
    expect(mockDeleteAppConfig).not.toHaveBeenCalledWith('app_reviews_ios', 'app-1')
  })

  it('removes the app once confirmed and closes the confirmation', async () => {
    const { user, dialog } = await askToDeleteApp()
    await user.click(within(dialog).getByRole('button', { name: S('deleteConfirmLabel') }))
    await waitFor(() => expect(mockDeleteAppConfig).toHaveBeenCalledWith('app_reviews_ios', 'app-1'))
    await waitFor(() => expect(screen.queryByRole('dialog', { name: S('appCard.deleteConfirmTitle') })).not.toBeInTheDocument())
  })

  it('keeps the app when the confirmation is cancelled', async () => {
    const { user, dialog } = await askToDeleteApp()
    await user.click(within(dialog).getByRole('button', { name: i18n.t('cancel', { ns: 'common' }) }))
    expect(screen.queryByRole('dialog', { name: S('appCard.deleteConfirmTitle') })).not.toBeInTheDocument()
    expect(mockDeleteAppConfig).not.toHaveBeenCalledWith('app_reviews_ios', 'app-1')
  })

  it('runs an app through the source run route', async () => {
    const user = await renderPage()
    await user.click(screen.getByRole('button', { name: 'Run app' }))
    expect(mockRunSource).toHaveBeenCalledWith('app_reviews_ios', '123456')
  })
})

describe('Scrapers generator and imports', () => {
  it('opens the generator from New Source and closes it again', async () => {
    const user = await choose('Pick generator')
    await user.click(screen.getByRole('button', { name: 'Close generator' }))
    expect(screen.queryByRole('dialog', { name: 'iOS App Reviews generator' })).not.toBeInTheDocument()
    expect(screen.queryByTestId('template-selector')).not.toBeInTheDocument()
  })

  it('opens the paste import from New Source', async () => {
    await choose('Paste reviews')
    expect(mockSetManualImportOpen).toHaveBeenCalledWith(true)
    expect(screen.queryByTestId('template-selector')).not.toBeInTheDocument()
  })

  it.each([
    ['Upload JSON', 'JSON upload'],
    ['Upload CSV', 'CSV upload'],
  ])('%s opens its dialog, and closing it refreshes the import history', async (choice, label) => {
    const user = await choose(choice)
    await user.click(screen.getByRole('button', { name: `Close ${label}` }))
    expect(screen.queryByRole('dialog', { name: label })).not.toBeInTheDocument()
    expect(mockRefreshHistory).toHaveBeenCalledWith()
  })
})
