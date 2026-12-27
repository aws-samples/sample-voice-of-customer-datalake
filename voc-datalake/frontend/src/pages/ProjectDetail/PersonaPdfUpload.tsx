/**
 * @fileoverview The persona import's PDF step (8.01.00, G187): one PDF, picked or dropped on the zone.
 *
 * The file goes base64 to `POST …/personas/import` as `input_type: 'pdf'` (useModalState `handleFileChange`). The API
 * reads its text with the Documents Library's extraction before any job starts, and refuses a PDF with nothing to read
 * (scanned pages, a locked or broken file) in words the modal shows, so this step checks only that the file is a PDF:
 * anything else is refused here with "PDF files only" and never sent.
 *
 * @module pages/ProjectDetail/PersonaPdfUpload
 */
import clsx from 'clsx'
import { AlertCircle, CheckCircle, Upload } from 'lucide-react'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import type { ChangeEvent, DragEvent } from 'react'

/** The one media type the step takes (shared/persona_import.py `PDF_MEDIA_TYPE`). */
const PDF_MEDIA_TYPE = 'application/pdf'

export default function PersonaPdfUpload({ fileName, onFileChange }: Readonly<{
  fileName: string
  onFileChange: (file: File) => void
}>) {
  const { t } = useTranslation('projectDetail')
  const [refused, setRefused] = useState(false)
  const [dragActive, setDragActive] = useState(false)
  const take = (file: File | undefined) => {
    if (file === undefined) return
    const isPdf = file.type === PDF_MEDIA_TYPE
    setRefused(!isPdf)
    if (isPdf) onFileChange(file)
  }
  const onDrag = (event: DragEvent<HTMLDivElement>, active: boolean) => {
    // Without preventDefault the browser navigates to the dropped file and takes the modal with it.
    event.preventDefault()
    setDragActive(active)
  }
  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    onDrag(event, false)
    take(event.dataTransfer.files[0])
  }
  const onPick = (event: ChangeEvent<HTMLInputElement>) => {
    take(event.target.files?.[0])
    // Picking the same file again after a refusal still reports it.
    event.target.value = ''
  }

  return (
    <div>
      <h3 className="font-medium mb-3">{t('importPersona.uploadPdf')}</h3>
      <label className="block">
        <div
          data-testid="persona-pdf-dropzone"
          className={clsx(
            'border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors',
            dragActive || fileName !== '' ? 'border-accent/40 bg-accent-subtle' : 'border-border-strong hover:border-accent/40',
          )}
          onDragEnter={(event) => onDrag(event, true)}
          onDragOver={(event) => onDrag(event, true)}
          onDragLeave={(event) => onDrag(event, false)}
          onDrop={onDrop}
        >
          {fileName === '' ? (
            <div>
              <Upload size={32} className="mx-auto mb-2 text-muted" aria-hidden />
              <p className="text-text">{t('importPersona.clickToUpload')}</p>
              <p className="text-sm text-muted mt-1">{t('importPersona.pdfOnly')}</p>
            </div>
          ) : (
            <div>
              <CheckCircle size={32} className="mx-auto mb-2 text-accent" aria-hidden />
              <p className="font-medium text-accent-text">{fileName}</p>
              <p className="text-sm text-muted mt-1">{t('importPersona.clickToChange')}</p>
            </div>
          )}
        </div>
        <input
          type="file"
          accept={`${PDF_MEDIA_TYPE},.pdf`}
          aria-label={t('importPersona.uploadPdf')}
          className="hidden"
          onChange={onPick}
        />
      </label>
      {refused ? (
        <div role="alert" className="mt-2 text-xs text-danger inline-flex items-center gap-1">
          <AlertCircle size={12} aria-hidden /> {t('importPersona.pdfOnly')}
        </div>
      ) : null}
    </div>
  )
}
