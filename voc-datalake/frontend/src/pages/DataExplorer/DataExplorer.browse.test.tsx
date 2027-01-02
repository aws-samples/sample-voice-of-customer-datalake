/**
 * @fileoverview Browsing in the Data Explorer: the raw files' folders and breadcrumbs, the bucket picker (which
 * starts again at the bucket's top), opening, creating and downloading a raw file in the chosen bucket, saving a
 * raw file as text, and on the processed tab the source and search filters and the record editor (which names the
 * raw object a record was made from). The listings, the S3 calls and the saves are doubles; what is checked is
 * what the page asks them for.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { TestRouter } from '@test/TestRouter'
import { renderWithQueryClient } from '@test/query-client'
import { configStoreModule, feedbackItem } from '../Categories/categories-fixtures'
import { downloadS3File, openS3Creator, openS3Editor } from './s3Handlers'
import type { FeedbackItem } from '../../api/types'
import type { EditModalState } from './EditModal'

/** Every argument list the page read its listings with, oldest first. */
const queryCalls = vi.hoisted(() => {
  const calls: unknown[][] = []
  return calls
})
const saves = vi.hoisted(() => ({ s3: vi.fn(), feedback: vi.fn() }))

vi.mock('./useDataExplorerQueries', () => import('./data-explorer-fixtures').then(({ dataExplorerQueriesResult }) => ({
  useDataExplorerQueries: (...args: unknown[]) => {
    queryCalls.push(args)
    return {
      ...dataExplorerQueriesResult(),
      bucketsData: { buckets: [{ id: 'raw-data', label: 'Raw Data' }, { id: 'archive', label: 'Archive' }] },
      sourcesData: { sources: { webscraper: 4, manual_import: 1 } },
    }
  },
})))

vi.mock('./useDataExplorerMutations', () => ({
  useDataExplorerMutations: () => ({
    saveS3Mutation: { mutate: saves.s3, reset: () => undefined, isPending: false, error: null },
    saveFeedbackMutation: { mutate: saves.feedback, reset: () => undefined, isPending: false, error: null },
  }),
}))

vi.mock('./s3Handlers', () => ({
  openS3Editor: vi.fn((key: string, mode: 'view' | 'edit', _bucket: string, show: (state: EditModalState) => void) => {
    show({ isOpen: true, mode, type: 's3', key, data: { text: 'Late parcel' } })
    return Promise.resolve()
  }),
  openS3Creator: vi.fn((path: readonly string[], _place: string, show: (state: EditModalState) => void) => {
    show({ isOpen: true, mode: 'create', type: 's3', key: `${path.join('/')}/new.json`, data: {} })
  }),
  downloadS3File: vi.fn(() => Promise.resolve()),
}))

vi.mock('../../store/configStore', () => configStoreModule())
vi.mock('./DataQualitySection', () => ({ default: () => null }))
vi.mock('./FeedbackFieldsPanel', () => ({ default: () => null }))

vi.mock('./S3Browser', () => ({
  default: (props: Readonly<{
    path: string[]
    onNavigateToFolder: (folder: string) => void
    onNavigateUp: () => void
    onNavigateToBreadcrumb: (index: number) => void
    onView: (key: string) => void
    onEdit: (key: string) => void
    onDownload: (key: string, filename: string) => void
  }>) => (
    <nav aria-label="Raw files">
      <p>{`At /${props.path.join('/')}`}</p>
      <button type="button" onClick={() => props.onNavigateToFolder('raw')}>Open raw</button>
      <button type="button" onClick={() => props.onNavigateToFolder('2026')}>Open 2026</button>
      <button type="button" onClick={props.onNavigateUp}>Up one folder</button>
      <button type="button" onClick={() => props.onNavigateToBreadcrumb(-1)}>Crumb: top</button>
      <button type="button" onClick={() => props.onNavigateToBreadcrumb(0)}>Crumb: first folder</button>
      <button type="button" onClick={() => props.onView('raw/a.json')}>View a.json</button>
      <button type="button" onClick={() => props.onEdit('raw/a.json')}>Edit a.json</button>
      <button type="button" onClick={() => props.onDownload('raw/a.json', 'a.json')}>Download a.json</button>
    </nav>
  ),
}))

vi.mock('./ProcessedFeedbackView', () => ({
  default: ({ onView, onEdit }: Readonly<{ onView: (item: FeedbackItem) => void; onEdit: (item: FeedbackItem) => void }>) => (
    <div>
      <button type="button" onClick={() => onView(RAW_LINKED)}>View linked record</button>
      <button type="button" onClick={() => onEdit(feedbackItem({ feedback_id: 'fb-3' }))}>Edit plain record</button>
    </div>
  ),
}))

vi.mock('./EditModal', () => ({
  default: ({ mode, type, s3Key, feedbackId, s3RawUri, onSave, onClose }: Readonly<{
    mode: string; type: string; s3Key?: string; feedbackId?: string; s3RawUri?: string
    onSave: (content: unknown, sync?: boolean) => void; onClose: () => void
  }>) => (
    <div role="dialog" aria-label="Editor">
      <p>{`${mode} ${type} ${s3Key ?? feedbackId ?? ''}`}</p>
      <p>{`Raw object: ${s3RawUri ?? 'none'}`}</p>
      <button type="button" onClick={() => onSave('{"text":"Edited"}', true)}>Save as text</button>
      <button type="button" onClick={() => onSave({ text: 'Edited' })}>Save as object</button>
      <button type="button" onClick={onClose}>Close editor</button>
    </div>
  ),
}))

import DataExplorer from './DataExplorer'

/** A processed record that names the raw object it was made from. */
const RAW_LINKED = { ...feedbackItem({ feedback_id: 'fb-2' }), s3_raw_uri: 's3://voc-raw/raw/webscraper/fb-2.json' }

/** The listing arguments of the latest render: view, bucket, folder path, source filter, search. */
const lastQuery = () => queryCalls.at(-1)

function renderAt(entry = '/data-explorer') {
  const user = userEvent.setup()
  renderWithQueryClient(<TestRouter initialEntries={[entry]}><DataExplorer /></TestRouter>)
  return user
}

/** Into raw/2026 on the S3 tab. */
async function openNestedFolder() {
  const user = renderAt()
  await user.click(screen.getByRole('button', { name: 'Open raw' }))
  await user.click(screen.getByRole('button', { name: 'Open 2026' }))
  return user
}

beforeEach(() => {
  queryCalls.length = 0
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('browsing the raw files', () => {
  it('walks into folders and lists the folder it is in', async () => {
    await openNestedFolder()
    expect(screen.getByText('At /raw/2026')).toBeInTheDocument()
    expect(lastQuery()).toStrictEqual(['s3-raw', 'raw-data', ['raw', '2026'], '', ''])
  })

  it.each([
    ['Up one folder', 'At /raw'],
    ['Crumb: first folder', 'At /raw'],
    ['Crumb: top', 'At /'],
  ])('goes back with %s', async (button, shown) => {
    const user = await openNestedFolder()
    await user.click(screen.getByRole('button', { name: button }))
    expect(screen.getByText(shown)).toBeInTheDocument()
  })

  it('starts at the top of a bucket picked from the bucket list', async () => {
    const user = await openNestedFolder()
    await user.selectOptions(screen.getByRole('combobox', { name: 'Bucket' }), 'archive')
    expect(screen.getByText('At /')).toBeInTheDocument()
    expect(lastQuery()).toStrictEqual(['s3-raw', 'archive', [], '', ''])
  })
})

describe('a raw file', () => {
  it.each([
    ['View a.json', 'view'],
    ['Edit a.json', 'edit'],
  ])('opens with %s in the chosen bucket', async (button, mode) => {
    const user = renderAt()
    await user.selectOptions(screen.getByRole('combobox', { name: 'Bucket' }), 'archive')
    await user.click(screen.getByRole('button', { name: button }))
    expect(openS3Editor).toHaveBeenCalledWith('raw/a.json', mode, 'archive', expect.any(Function))
    expect(screen.getByRole('dialog', { name: 'Editor' })).toHaveTextContent(`${mode} s3 raw/a.json`)
  })

  it('opens no editor when its preview cannot be read', async () => {
    const logged = vi.spyOn(console, 'error').mockImplementation(() => undefined)
    vi.mocked(openS3Editor).mockRejectedValueOnce(new Error('preview failed'))
    const user = renderAt()
    await user.click(screen.getByRole('button', { name: 'View a.json' }))
    await waitFor(() => expect(logged).toHaveBeenCalledWith(new Error('preview failed')))
    expect(screen.queryByRole('dialog', { name: 'Editor' })).not.toBeInTheDocument()
  })

  it('downloads from the chosen bucket under its own name', async () => {
    const user = renderAt()
    await user.click(screen.getByRole('button', { name: 'Download a.json' }))
    expect(downloadS3File).toHaveBeenCalledWith('raw/a.json', 'a.json', 'raw-data')
  })

  it('is created as a new file in the folder being browsed', async () => {
    const user = renderAt()
    await user.click(screen.getByRole('button', { name: 'Open raw' }))
    await user.click(screen.getByRole('button', { name: 'New File' }))
    expect(openS3Creator).toHaveBeenCalledWith(['raw'], 'deployment', expect.any(Function))
    expect(screen.getByRole('dialog', { name: 'Editor' })).toHaveTextContent('create s3 raw/new.json')
  })

  it.each([
    ['Save as text', '{"text":"Edited"}', true],
    ['Save as object', JSON.stringify({ text: 'Edited' }, null, 2), undefined],
  ])('is saved under its key with %s', async (button, content, syncToDynamo) => {
    const user = renderAt()
    await user.click(screen.getByRole('button', { name: 'Edit a.json' }))
    await user.click(screen.getByRole('button', { name: button }))
    expect(saves.s3).toHaveBeenCalledWith({ key: 'raw/a.json', content, syncToDynamo })
    expect(saves.feedback).not.toHaveBeenCalled()
  })

  it('closes its editor without a save', async () => {
    const user = renderAt()
    await user.click(screen.getByRole('button', { name: 'Edit a.json' }))
    await user.click(screen.getByRole('button', { name: 'Close editor' }))
    expect(screen.queryByRole('dialog', { name: 'Editor' })).not.toBeInTheDocument()
    expect(saves.s3).not.toHaveBeenCalled()
  })
})

describe('the processed feedback tab', () => {
  it('filters the records by the source picked', async () => {
    const user = renderAt('/data-explorer/processed')
    await user.selectOptions(screen.getByRole('combobox', { name: 'Source' }), 'webscraper')
    expect(lastQuery()).toStrictEqual(['dynamodb-processed', 'raw-data', [], 'webscraper', ''])
  })

  it('searches the records for what is typed', async () => {
    const user = renderAt('/data-explorer/processed')
    await user.type(screen.getByRole('searchbox', { name: 'Search feedback' }), 'late')
    expect(lastQuery()).toStrictEqual(['dynamodb-processed', 'raw-data', [], '', 'late'])
  })

  it('offers no bucket picker and no new file', () => {
    renderAt('/data-explorer/processed')
    expect(screen.queryByRole('combobox', { name: 'Bucket' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'New File' })).not.toBeInTheDocument()
  })

  it.each([
    ['View linked record', 'view dynamodb fb-2', 'Raw object: s3://voc-raw/raw/webscraper/fb-2.json'],
    ['Edit plain record', 'edit dynamodb fb-3', 'Raw object: none'],
  ])('opens a record with %s, naming the raw object it came from', async (button, opened, raw) => {
    const user = renderAt('/data-explorer/processed')
    await user.click(screen.getByRole('button', { name: button }))
    expect(screen.getByText(opened)).toBeInTheDocument()
    expect(screen.getByText(raw)).toBeInTheDocument()
  })
})
