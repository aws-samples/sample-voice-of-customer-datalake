/**
 * @fileoverview JSON file upload modal for bulk feedback import.
 * @module pages/Scrapers/JsonUploadModal
 */
import clsx from 'clsx'
import { Upload, Download, FileJson, AlertCircle, CheckCircle, Loader2, Trash2 } from 'lucide-react'
import RatingStars from '../../components/RatingStars'
import {
  useId, useState, useRef, useCallback, type DragEvent,
} from 'react'
import { useTranslation } from 'react-i18next'
import { scrapersApi } from '../../api/scrapersApi'
import { useRefreshImportHistory } from '../../api/importHistoryApi'
import { useInvalidateFeedbackData } from '../../api/invalidateFeedbackData'
import {
  filePositions, parseJsonFeedback, downloadJsonTemplate, validateFileBasics,
} from './jsonUploadSchema'
import type { JsonFeedbackItem, SkippedItem } from './jsonUploadSchema'
import ModalShell from '../../components/ModalShell/ModalShell'
import SourceDialogHeader from './SourceDialogHeader'
import JsonSkippedItems from './JsonSkippedItems'
import UnredactedRows from './UnredactedRows'
import RadarSourcePicker from './RadarSourcePicker'
import ImportPolicyNote from './ImportPolicyNote'
import { useRadarBrandLabel } from './useRadarBrands'
import { Tooltip } from '../../components/Tooltip/Tooltip'

// ============================================
// Sub-components
// ============================================

/** The items the server left out for their redaction (7.71.04): how many, and the named ones by file position. */
interface LeftOut {
  readonly count: number
  readonly names: readonly string[]
}

function SuccessView({
  count, leftOut, radarKey, onClose,
}: Readonly<{
  count: number;
  leftOut: LeftOut | null;
  /** The Radar brand key the items went to, `''` for our own feedback. */
  radarKey: string;
  onClose: () => void
}>) {
  const { t } = useTranslation('scrapers')
  const radarBrand = useRadarBrandLabel(radarKey)
  return (
    <div className="text-center py-8">
      <CheckCircle className="mx-auto h-12 w-12 text-ok mb-4" />
      <h3 className="text-lg font-medium text-text-strong mb-2">{t('jsonUpload.itemsImported', { count })}</h3>
      <p className="text-sm text-muted mb-6">
        {radarBrand === undefined ? t('jsonUpload.pipelineNote') : t('csvUpload.pipelineNoteRadar', { brand: radarBrand })}
      </p>
      {leftOut === null ? null : <UnredactedRows count={leftOut.count} names={leftOut.names} noun="items" />}
      <button onClick={onClose} className="btn btn-primary">{t('jsonUpload.done')}</button>
    </div>
  )
}

function FormatGuide() {
  const { t } = useTranslation('scrapers')
  return (
    <div className="p-4 bg-bg-accent rounded-lg space-y-3">
      <div className="flex items-center justify-between">
        <div className="text-sm font-medium text-text">{t('jsonUpload.formatGuide')}</div>
        <button onClick={downloadJsonTemplate} className="flex items-center gap-1.5 text-sm text-accent-text hover:text-accent-hover font-medium">
          <Download size={14} /> {t('jsonUpload.downloadTemplate')}
        </button>
      </div>
      <div className="text-xs text-muted space-y-1.5">
        <p><span className="font-medium text-text">text</span> — {t('jsonUpload.fieldText')}</p>
        <p><span className="font-medium text-text">id</span> — {t('jsonUpload.fieldId')}</p>
        <p><span className="font-medium text-text">source</span> — {t('jsonUpload.fieldSource')}</p>
        <p><span className="font-medium text-text">timestamp</span> — {t('jsonUpload.fieldTimestamp')}</p>
        <p><span className="text-muted">{t('jsonUpload.optionalFields')}</span></p>
        <p className="text-muted">{t('jsonUpload.templateNote')}</p>
        <ImportPolicyNote className="text-muted" />
      </div>
    </div>
  )
}

function PreviewItem({
  item, index,
}: Readonly<{
  item: JsonFeedbackItem;
  index: number
}>) {
  return (
    <div className="px-3 py-2 text-sm">
      <div className="flex items-center gap-2 mb-1">
        <span className="text-xs text-muted font-mono w-6">#{index + 1}</span>
        {item.rating != null && <RatingStars rating={Math.round(item.rating)} size={12} />}
        {item.source != null && item.source !== '' ? <span className="text-xs bg-bg-hover text-muted px-1.5 py-0.5 rounded-sm">{item.source}</span> : null}
        {(item.user_id != null && item.user_id !== '') || (item.author != null && item.author !== '') ? <span className="text-xs text-muted">{item.user_id ?? item.author}</span> : null}
      </div>
      <p className="text-text line-clamp-2">{item.text}</p>
    </div>
  )
}

function PreviewList({ items }: Readonly<{ items: JsonFeedbackItem[] }>) {
  const { t } = useTranslation('scrapers')
  if (items.length === 0) return null
  return (
    <div>
      <h4 className="text-sm font-medium text-text mb-2">
        {t('jsonUpload.preview', { count: items.length })}
      </h4>
      <div className="border rounded-lg divide-y max-h-60 overflow-y-auto">
        {items.slice(0, 20).map((item, i) => (
          <PreviewItem key={item.id} item={item} index={i} />
        ))}
        {items.length > 20 && (
          <div className="px-3 py-2 text-xs text-muted text-center">{t('jsonUpload.moreItems', { count: items.length - 20 })}</div>
        )}
      </div>
    </div>
  )
}

function DropZone({
  isDragging, fileName, fileInputRef, onDragOver, onDragLeave, onDrop, onFileSelect, onReset,
}: Readonly<{
  isDragging: boolean;
  fileName: string | null;
  fileInputRef: React.RefObject<HTMLInputElement | null>
  onDragOver: (e: DragEvent<HTMLButtonElement>) => void;
  onDragLeave: () => void;
  onDrop: (e: DragEvent<HTMLButtonElement>) => void
  onFileSelect: (e: React.ChangeEvent<HTMLInputElement>) => void;
  onReset: () => void
}>) {
  const { t } = useTranslation('scrapers')
  const hasFile = fileName != null && fileName !== ''
  return (
    <div className="relative">
    <button type="button" onDragOver={onDragOver} onDragLeave={onDragLeave} onDrop={onDrop} onClick={() => fileInputRef.current?.click()}
      className={clsx('border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors w-full',
        isDragging && 'border-accent bg-accent-subtle', !isDragging && hasFile && 'border-ok/30 bg-ok-subtle',
        !isDragging && !hasFile && 'border-border-strong hover:border-border-strong hover:bg-bg-hover')}>
      <input ref={fileInputRef} type="file" accept=".json" onChange={onFileSelect} className="hidden" />
      {hasFile ? (
        <div className="flex items-center justify-center gap-2 pr-8">
          <FileJson size={20} className="text-ok" />
          <span className="text-sm font-medium text-ok">{fileName}</span>
        </div>
      ) : (
        <>
          <Upload size={24} className="mx-auto text-muted mb-2" />
          <p className="text-sm text-text">{t('jsonUpload.dropHint')}</p>
          <p className="text-xs text-muted mt-1">{t('jsonUpload.dropLimits')}</p>
        </>
      )}
    </button>
    {/* A sibling, not a child: a button inside a button is invalid HTML. */}
    {hasFile ? (
      <Tooltip kind="label" content={t('jsonUpload.removeFile')}>
        <button type="button" onClick={onReset} aria-label={t('jsonUpload.removeFile')}
          className="icon-btn absolute right-3 top-1/2 -translate-y-1/2">
          <Trash2 size={14} className="text-muted" aria-hidden="true" />
        </button>
      </Tooltip>
    ) : null}
    </div>
  )
}

function UploadFooter({
  isUploading, itemCount, onImport, onClose,
}: Readonly<{
  isUploading: boolean;
  itemCount: number;
  onImport: () => void;
  onClose: () => void
}>) {
  const { t } = useTranslation('scrapers')
  return (
    <div className="dialog-footer">
      <button onClick={onClose} className="btn btn-secondary">{t('jsonUpload.cancel')}</button>
      <button onClick={onImport} disabled={itemCount === 0 || isUploading} className="btn btn-primary">
        {isUploading
          ? <><Loader2 size={16} className="animate-spin" /> {t('jsonUpload.importing')}</>
          : <><Upload size={16} /> {t('jsonUpload.importItems', { count: itemCount })}</>}
      </button>
    </div>
  )
}

// ============================================
// Component
// ============================================

interface JsonUploadModalProps {
  readonly isOpen: boolean;
  readonly onClose: () => void
}

export default function JsonUploadModal({
  isOpen, onClose,
}: JsonUploadModalProps) {
  const { t } = useTranslation('scrapers')
  const titleId = useId()
  const [items, setItems] = useState<JsonFeedbackItem[]>([])
  const [skipped, setSkipped] = useState<SkippedItem[]>([])
  const [validationErrors, setValidationErrors] = useState<string[]>([])
  const [fileName, setFileName] = useState<string | null>(null)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadResult, setUploadResult] = useState<{
    success: boolean;
    count: number;
    leftOut: LeftOut | null
  } | null>(null)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [isDragging, setIsDragging] = useState(false)
  // A Radar brand key: the items are another brand's reviews (docs/radar.md); '' = our own.
  const [radarKey, setRadarKey] = useState('')
  const fileInputRef = useRef<HTMLInputElement>(null)
  const invalidateFeedbackData = useInvalidateFeedbackData()
  const refreshImportHistory = useRefreshImportHistory()

  const reset = useCallback(() => {
    setItems([]); setSkipped([]); setValidationErrors([]); setFileName(null)
    setIsUploading(false); setUploadResult(null); setUploadError(null); setIsDragging(false)
  }, [])

  const handleClose = () => {
    reset(); setRadarKey(''); onClose()
  }

  const processFile = useCallback((file: File) => {
    setUploadResult(null); setUploadError(null)
    const basicError = validateFileBasics(file)
    if (basicError != null && basicError !== '') {
      setValidationErrors([basicError]); return
    }
    const fail = (errors: string[]) => {
      setValidationErrors(errors); setItems([]); setSkipped([]); setFileName(null)
    }
    const reader = new FileReader()
    reader.onload = (e) => {
      const content = e.target?.result
      if (typeof content !== 'string') {
        fail(['Could not read file content']); return
      }
      try {
        const parsed = parseJsonFeedback(content)
        if (!parsed.ok) {
          fail(parsed.errors); return
        }
        // Invalid items are listed and left out; the valid ones stay importable.
        setItems(parsed.data); setSkipped(parsed.skipped); setValidationErrors([]); setFileName(file.name)
      } catch {
        fail(['Invalid JSON — could not parse file'])
      }
    }
    reader.readAsText(file)
  }, [])

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file != null) {
      processFile(file)
    }
    e.target.value = ''
  }
  const handleDrop = (e: DragEvent<HTMLButtonElement>) => {
    e.preventDefault(); setIsDragging(false)
    const file = e.dataTransfer.files.item(0)
    if (file != null) processFile(file)
  }

  const handleImport = async () => {
    if (items.length === 0 || isUploading) return
    setIsUploading(true); setUploadError(null)
    try {
      const result = await scrapersApi.uploadJsonFeedback(items.map((item) => ({ ...item })), undefined, radarKey === '' ? undefined : radarKey)
      if (result.success) {
        const left = result.redaction_unavailable
        setUploadResult({
          success: true,
          count: result.imported_count,
          leftOut: left === undefined ? null : { count: left.count, names: filePositions(left.rows, skipped).map(String) },
        })
        invalidateFeedbackData({ afterIngest: true })
      } else {
        setUploadError('Import failed')
      }
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Import failed')
    } finally {
      setIsUploading(false)
      refreshImportHistory() // the upload's run, done or failed, behind the dialog still open
    }
  }

  if (!isOpen) return null

  return (
    // ModalShell owns the backdrop click (and Escape) that a full-screen
    // "Close modal" button used to provide — off while an import is in flight.
    <ModalShell isOpen onClose={handleClose} ariaLabelledBy={titleId} dismissable={!isUploading} panelClassName="max-w-2xl max-h-[90vh]">
        <SourceDialogHeader titleId={titleId} title={t('jsonUpload.title')} icon={FileJson} onClose={handleClose} />
        <div className="dialog-body space-y-4">
          {uploadResult?.success === true ? <SuccessView count={uploadResult.count} leftOut={uploadResult.leftOut} radarKey={radarKey} onClose={handleClose} /> : (
            <>
              <FormatGuide />
              <RadarSourcePicker value={radarKey} onChange={setRadarKey} disabled={isUploading} />
              <DropZone isDragging={isDragging} fileName={fileName} fileInputRef={fileInputRef}
                onDragOver={(e) => {
                  e.preventDefault(); setIsDragging(true)
                }} onDragLeave={() => setIsDragging(false)}
                onDrop={handleDrop} onFileSelect={handleFileSelect} onReset={reset} />
              {validationErrors.length > 0 && (
                <div className="p-3 bg-danger-subtle border border-danger/30 rounded-lg">
                  <div className="flex items-start gap-2">
                    <AlertCircle size={16} className="text-danger mt-0.5 flex-shrink-0" />
                    <div className="text-sm text-danger space-y-1">{validationErrors.map((err) => (<div key={err}>{err}</div>))}</div>
                  </div>
                </div>
              )}
              <JsonSkippedItems skipped={skipped} />
              <PreviewList items={items} />
              {uploadError != null && uploadError !== '' ? <div className="p-3 bg-danger-subtle border border-danger/30 rounded-lg text-sm text-danger flex items-start gap-2">
                <AlertCircle size={16} className="mt-0.5 flex-shrink-0" /><span>{uploadError}</span>
              </div> : null}
            </>
          )}
        </div>
        {uploadResult?.success !== true && <UploadFooter isUploading={isUploading} itemCount={items.length} onImport={() => void handleImport()} onClose={handleClose} />}
    </ModalShell>
  )
}
