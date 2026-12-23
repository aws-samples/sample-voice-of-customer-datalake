/**
 * @fileoverview Test support for Results' Download: answer the mocked `downloadResponsesCsv` with a CSV of `body`, and
 * give jsdom (which has neither) a `URL.createObjectURL` answering `blob:csv` and a `URL.revokeObjectURL`.
 *
 * @module pages/FeedbackForms/test/csvDownloadStub
 */
import { vi } from 'vitest'

interface DownloadMock {
  mockResolvedValue(answer: { blob: Blob; filename: string | null }): unknown
}

export function stubCsvDownload(downloadResponsesCsv: DownloadMock, body: string): void {
  downloadResponsesCsv.mockResolvedValue({ blob: new Blob([body]), filename: null })
  Object.defineProperty(URL, 'createObjectURL', { value: vi.fn(() => 'blob:csv'), configurable: true })
  Object.defineProperty(URL, 'revokeObjectURL', { value: vi.fn(), configurable: true })
}
