/**
 * @fileoverview What a persona import's upload zone says: "click to upload" with the formats it takes, or the chosen
 * file's name with "click to change". Shared by the image step (ImportPersonaModal) and the PDF step
 * (PersonaPdfUpload), whose zones differ only in what they accept.
 *
 * @module pages/ProjectDetail/UploadZoneStatus
 */
import { CheckCircle, Upload } from 'lucide-react'
import { useTranslation } from 'react-i18next'

export default function UploadZoneStatus({ fileName, formatsHint }: Readonly<{
  /** The chosen file's name; '' while none is chosen. */
  fileName: string
  /** The formats line shown before a file is chosen, already translated. */
  formatsHint: string
}>) {
  const { t } = useTranslation('projectDetail')
  if (fileName === '') {
    return (
      <div>
        <Upload size={32} className="mx-auto mb-2 text-muted" aria-hidden />
        <p className="text-text">{t('importPersona.clickToUpload')}</p>
        <p className="text-sm text-muted mt-1">{formatsHint}</p>
      </div>
    )
  }
  return (
    <div>
      <CheckCircle size={32} className="mx-auto mb-2 text-accent" aria-hidden />
      <p className="font-medium text-accent-text">{fileName}</p>
      <p className="text-sm text-muted mt-1">{t('importPersona.clickToChange')}</p>
    </div>
  )
}
