import type { ComponentProps } from 'react'
/**
 * @fileoverview Tests for S3Browser component
 */
import { describe, it, expect, vi } from 'vitest'
import { act, screen } from '@testing-library/react'
import { render } from '@test/test-utils'
import userEvent from '@testing-library/user-event'
import S3Browser from './S3Browser'
import { at } from '@test/defined'
import { ACME } from '@test/workspaceFixtures'
import { setCurrentWorkspace } from '../../workspace/currentWorkspace'

const mockData = {
  bucket: 'voc-raw-data',
  prefix: 'raw/',
  objects: [
    { key: 'webscraper', fullKey: 'raw/webscraper/', size: 0, lastModified: '2025-01-01T00:00:00Z', isFolder: true },
    { key: 'Acme Android_android', fullKey: 'raw/Acme Android_android/', size: 0, lastModified: '2025-01-01T00:00:00Z', isFolder: true },
    { key: 'feedback-001.json', fullKey: 'raw/feedback-001.json', size: 1024, lastModified: '2025-01-15T10:30:00Z', isFolder: false },
    { key: 'image.png', fullKey: 'raw/image.png', size: 2048, lastModified: '2025-01-15T11:00:00Z', isFolder: false },
  ],
}

// Outside `raw/`, where existing objects may still be edited.
const editableData = {
  bucket: 'voc-raw-data',
  prefix: 'exports/',
  objects: [
    { key: 'report.json', fullKey: 'exports/report.json', size: 1024, lastModified: '2025-01-15T10:30:00Z', isFolder: false },
    { key: 'chart.png', fullKey: 'exports/chart.png', size: 2048, lastModified: '2025-01-15T11:00:00Z', isFolder: false },
  ],
}

describe('S3Browser', () => {
  const defaultProps: ComponentProps<typeof S3Browser> = {
    path: [],
    data: mockData,
    loading: false,
    onNavigateToFolder: vi.fn(),
    onNavigateUp: vi.fn(),
    onNavigateToBreadcrumb: vi.fn(),
    onView: vi.fn(),
    onEdit: vi.fn(),
    onDownload: vi.fn(),
  }

  describe('rendering', () => {
    it('renders bucket name in breadcrumb', () => {
      render(<S3Browser {...defaultProps} />)

      expect(screen.getByText('voc-raw-data')).toBeInTheDocument()
    })

    it('renders folders', () => {
      render(<S3Browser {...defaultProps} />)

      expect(screen.getByText('Web scraper')).toHaveAccessibleDescription('webscraper')
      // Live finding: a connector folder read `Acme Android_android`.
      expect(screen.getByText('Acme (Android)')).toHaveAccessibleDescription('Acme Android_android')
    })

    // In a workspace the API answers keys relative to the workspace's root (ws/{ws}/), so the same listing reads
    // the same on both paths: the folder labels do not depend on the place.
    it('labels the same top folders the same inside a workspace and outside every workspace', () => {
      const root = { bucket: 'voc-raw-data', prefix: '', objects: ['exports', 'library', 'raw', 'silver'].map((key) => (
        { key, size: 0, lastModified: '', isFolder: true }
      )) }
      const labels = () => ['Exports', 'Library', 'Raw', 'Silver'].map((label) => screen.getByText(label).textContent)
      const outside = render(<S3Browser {...defaultProps} data={root} />)
      const deploymentLabels = labels()
      outside.unmount()
      act(() => setCurrentWorkspace(ACME))
      try {
        render(<S3Browser {...defaultProps} data={root} />)

        expect(labels()).toStrictEqual(deploymentLabels)
      } finally {
        act(() => setCurrentWorkspace(null))
      }
    })

    it('names a persona avatar folder by the persona and when it was made, never its raw id', () => {
      const avatars = { bucket: 'voc-raw-data', prefix: 'avatars/', objects: [
        { key: 'persona_20261024123456_00000000_1', fullKey: 'avatars/persona_20261024123456_00000000_1/', size: 0, lastModified: '2026-10-24T12:34:56Z', isFolder: true },
      ] }
      render(<S3Browser {...defaultProps} path={['avatars']} data={avatars} />)

      const row = screen.getByText(/^Persona 2 · Oct 24, 2026/)
      expect(row).toHaveAccessibleDescription('persona_20261024123456_00000000_1')
    })

    // 5.35.02 e2e: an imported persona's folder (`persona_<stamp>_<hex>`, no batch index) showed its raw id.
    it.each([
      ['an imported persona', 'persona_20261024123456_ab12cd34'],
      ['a pre-suffix persona', 'persona_20261024123456'],
    ])('names %s avatar folder by when it was made, never its raw id', (_kind, id) => {
      const avatars = { bucket: 'voc-raw-data', prefix: 'avatars/', objects: [
        { key: id, fullKey: `avatars/${id}/`, size: 0, lastModified: '2026-10-24T12:34:56Z', isFolder: true },
      ] }
      render(<S3Browser {...defaultProps} path={['avatars']} data={avatars} />)

      expect(screen.getByText(/^Persona · Oct 24, 2026/)).toHaveAccessibleDescription(id)
    })

    it('renders files with size', () => {
      render(<S3Browser {...defaultProps} />)

      expect(screen.getByText('feedback-001.json')).toBeInTheDocument()
      expect(screen.getByText(/1\.0 KB/)).toBeInTheDocument()
    })

    it('renders path breadcrumbs', () => {
      render(<S3Browser {...defaultProps} path={['raw', 'webscraper']} />)

      expect(screen.getByText('Raw')).toBeInTheDocument()
      expect(screen.getByText('webscraper')).toBeInTheDocument()
    })

    it('shows back button when in subfolder', () => {
      render(<S3Browser {...defaultProps} path={['raw']} />)

      expect(screen.getByText('Back')).toBeInTheDocument()
    })

    it('hides back button at root', () => {
      render(<S3Browser {...defaultProps} path={[]} />)

      expect(screen.queryByText('Back')).not.toBeInTheDocument()
    })
  })

  describe('loading state', () => {
    it('shows loading spinner when loading', () => {
      render(<S3Browser {...defaultProps} loading={true} />)

      expect(document.querySelector('.animate-spin')).toBeInTheDocument()
    })
  })

  describe('empty state', () => {
    it('shows empty message when no objects', () => {
      render(<S3Browser {...defaultProps} data={{ ...mockData, objects: [] }} />)

      expect(screen.getByText('No files found')).toBeInTheDocument()
    })
  })

  describe('navigation', () => {
    it('calls onNavigateToFolder when folder clicked', async () => {
      const onNavigateToFolder = vi.fn()
      const user = userEvent.setup()

      render(<S3Browser {...defaultProps} onNavigateToFolder={onNavigateToFolder} />)

      await user.click(screen.getByText('Web scraper'))
      expect(onNavigateToFolder).toHaveBeenCalledWith('webscraper')
    })

    it('calls onNavigateUp when back button clicked', async () => {
      const onNavigateUp = vi.fn()
      const user = userEvent.setup()

      render(<S3Browser {...defaultProps} path={['raw']} onNavigateUp={onNavigateUp} />)

      await user.click(screen.getByText('Back'))
      expect(onNavigateUp).toHaveBeenCalledExactlyOnceWith(expect.objectContaining({ type: 'click' }))
    })

    it('calls onNavigateToBreadcrumb when breadcrumb clicked', async () => {
      const onNavigateToBreadcrumb = vi.fn()
      const user = userEvent.setup()

      render(<S3Browser {...defaultProps} path={['raw', 'webscraper']} onNavigateToBreadcrumb={onNavigateToBreadcrumb} />)

      await user.click(screen.getByText('Raw'))
      expect(onNavigateToBreadcrumb).toHaveBeenCalledWith(0)
    })

    it('calls onNavigateToBreadcrumb with -1 when bucket clicked', async () => {
      const onNavigateToBreadcrumb = vi.fn()
      const user = userEvent.setup()

      render(<S3Browser {...defaultProps} onNavigateToBreadcrumb={onNavigateToBreadcrumb} />)

      await user.click(screen.getByText('voc-raw-data'))
      expect(onNavigateToBreadcrumb).toHaveBeenCalledWith(-1)
    })
  })

  describe('file actions', () => {
    it('calls onView when file clicked', async () => {
      const onView = vi.fn()
      const user = userEvent.setup()

      render(<S3Browser {...defaultProps} onView={onView} />)

      await user.click(screen.getByText('feedback-001.json'))
      expect(onView).toHaveBeenCalledWith('raw/feedback-001.json')
    })

    it('calls onView when view button clicked', async () => {
      const onView = vi.fn()
      const user = userEvent.setup()

      render(<S3Browser {...defaultProps} onView={onView} />)

      const viewButtons = screen.getAllByRole('button', { name: 'View' })
      await user.click(at(viewButtons, 0))
      expect(onView).toHaveBeenCalledWith('raw/feedback-001.json')
    })

    it('calls onEdit when edit button clicked on a non-raw object', async () => {
      const onEdit = vi.fn()
      const user = userEvent.setup()

      render(<S3Browser {...defaultProps} data={editableData} onEdit={onEdit} />)

      // An editable file's Download and Edit are in its ⋯ menu, beside View (two controls a row, rule 10).
      await user.click(screen.getByRole('button', { name: 'More actions for report.json' }))
      expect(screen.getAllByRole('menuitem').map((item) => item.textContent)).toStrictEqual(['Download', 'Edit'])
      await user.click(screen.getByRole('menuitem', { name: 'Edit' }))
      expect(onEdit).toHaveBeenCalledWith('exports/report.json')
    })

    it('never offers to edit an existing raw object (raw data is immutable)', () => {
      render(<S3Browser {...defaultProps} />)

      expect(screen.queryByRole('button', { name: 'Edit' })).not.toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /^More actions for/ })).not.toBeInTheDocument()
    })

    it.each(['prototypes', 'silver', 'engineering'])('offers no edit under the read-only %s/ (the API refuses it)', (prefix) => {
      const data = { bucket: 'voc-raw-data', prefix: `${prefix}/`, objects: [
        { key: 'a.json', fullKey: `${prefix}/a.json`, size: 10, lastModified: '2025-01-15T10:30:00Z', isFolder: false },
      ] }
      render(<S3Browser {...defaultProps} path={[prefix]} data={data} />)

      expect(screen.getByRole('button', { name: 'View' })).toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /^More actions for/ })).not.toBeInTheDocument()
    })

    it('offers no edit in a workspace, where only raw/ is written and raw/ is write-once', () => {
      act(() => setCurrentWorkspace(ACME))
      try {
        render(<S3Browser {...defaultProps} path={['exports']} data={editableData} />)

        expect(screen.getAllByRole('button', { name: 'View' })).toHaveLength(2)
        expect(screen.queryByRole('button', { name: /^More actions for/ })).not.toBeInTheDocument()
      } finally {
        act(() => setCurrentWorkspace(null))
      }
    })

    it('offers no delete action (customer data is never deleted)', () => {
      render(<S3Browser {...defaultProps} data={editableData} />)

      expect(screen.queryByLabelText('Delete')).not.toBeInTheDocument()
      expect(screen.queryByRole('button', { name: /delete/i })).not.toBeInTheDocument()
    })

    it('calls onDownload when download button clicked', async () => {
      const onDownload = vi.fn()
      const user = userEvent.setup()

      render(<S3Browser {...defaultProps} onDownload={onDownload} />)

      const downloadButtons = screen.getAllByRole('button', { name: 'Download' })
      await user.click(at(downloadButtons, 0))
      expect(onDownload).toHaveBeenCalledWith('raw/feedback-001.json', 'feedback-001.json')
    })

    it('does not show edit button for image files', () => {
      render(<S3Browser {...defaultProps} data={editableData} />)

      // The json file has the ⋯ menu with Edit; the image keeps its Download button
      expect([screen.getAllByRole('button', { name: /^More actions for/ }).map((button) => button.getAttribute('aria-label')),
        screen.getAllByRole('button', { name: 'Download' }).length]).toStrictEqual([['More actions for report.json'], 1])
    })
  })

  describe('file size formatting', () => {
    it('formats bytes correctly', () => {
      const smallFile = {
        ...mockData,
        objects: [{ key: 'small.json', fullKey: 'small.json', size: 500, lastModified: '2025-01-01', isFolder: false }],
      }

      render(<S3Browser {...defaultProps} data={smallFile} />)
      expect(screen.getByText(/500 B/)).toBeInTheDocument()
    })

    it('formats KB correctly', () => {
      render(<S3Browser {...defaultProps} />)
      expect(screen.getByText(/1\.0 KB/)).toBeInTheDocument()
    })

    it('formats MB correctly', () => {
      const largeFile = {
        ...mockData,
        objects: [{ key: 'large.json', fullKey: 'large.json', size: 2 * 1024 * 1024, lastModified: '2025-01-01', isFolder: false }],
      }

      render(<S3Browser {...defaultProps} data={largeFile} />)
      expect(screen.getByText(/2\.0 MB/)).toBeInTheDocument()
    })
  })

  describe('what a raw file is about', () => {
    it('leads with the review title and date when the listing knows them, keeping the file name', () => {
      const data = { bucket: 'b', prefix: 'raw/x/2026/01/04', objects: [{
        key: 'a81f.json', fullKey: 'raw/x/2026/01/04/a81f.json', size: 400, lastModified: '2026-01-05T00:00:00Z',
        isFolder: false, summary: { title: 'Battery drains overnight', date: '2026-01-04T08:00:00Z' },
      }] }
      render(<S3Browser {...defaultProps} path={['raw', 'x', '2026']} data={data} />)

      expect(screen.getByText('Battery drains overnight')).toHaveAccessibleDescription('a81f.json')
      // The file name stays on the second line (the tooltip's copy of it is hidden).
      expect(screen.getByText(/a81f\.json •/)).toBeInTheDocument()
      expect(screen.getByText(/Jan 4, 2026/)).toBeInTheDocument()
    })

    it('keeps date folders as they are below the source level', () => {
      const data = { bucket: 'b', prefix: 'raw/x', objects: [{ key: '2026', size: 0, lastModified: '', isFolder: true }] }
      render(<S3Browser {...defaultProps} path={['raw', 'x']} data={data} />)

      expect(screen.getByText('2026')).toBeInTheDocument()
    })
  })
})
